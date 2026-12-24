"""Replay local test fixtures; no live traffic or credentials."""
from time import perf_counter_ns
from typing import Any
from jsonschema import Draft202012Validator
from fastapi.testclient import TestClient
from .market import build_market

VERSIONS = ("fixed", "stock-bug", "budget-bug", "schema-bug", "error")
SCHEMA = {"type": "object", "required": ["seller_id", "price", "days", "trace_id"],
          "properties": {"seller_id": {"type": ["string", "null"]},
                         "price": {"type": ["integer", "null"], "minimum": 0},
                         "days": {"type": ["integer", "null"], "minimum": 0},
                         "trace_id": {"type": "string"}},
          "additionalProperties": False}
VALIDATOR = Draft202012Validator(SCHEMA)
IGNORED = {"trace_id"}

def business_violations(request: dict, response: Any) -> list[str]:
    if not isinstance(response, dict):
        return ["Response must be an object."]
    if not all(key in response for key in ("seller_id", "price", "days")):
        return ["Missing fields to validate recommendation."]
    eligible = [s for s in request["sellers"] if s["price"] <= request["budget"] and s["in_stock"]]
    expected = min(eligible, key=lambda s: (s["price"], s["days"], s["id"]), default=None)
    violations = []
    chosen = next((s for s in request["sellers"] if s["id"] == response["seller_id"]), None)
    if response["seller_id"] is not None:
        if chosen is None:
            violations.append("Selected seller was not in the request.")
        else:
            if not chosen["in_stock"]: violations.append("Selected seller is out of stock.")
            if chosen["price"] > request["budget"]: violations.append("Selected seller exceeds the budget.")
            if response["price"] != chosen["price"] or response["days"] != chosen["days"]:
                violations.append("Quoted terms do not match the selected seller.")
    if expected is None:
        if any(response[k] is not None for k in ("seller_id", "price", "days")):
            violations.append("No eligible seller exists; all quote fields must be null.")
    elif response["seller_id"] != expected["id"]:
        violations.append(f"Expected eligible seller {expected['id']} based on price, delivery and ID.")
    return violations

def body_diff(old: Any, new: Any, path: str = "") -> list[dict]:
    out = []
    if isinstance(old, dict) and isinstance(new, dict):
        for key in sorted(old.keys() | new.keys()):
            if not path and key in IGNORED:
                continue
            p = f"{path}/{key}"
            if key not in old: out.append({"path": p, "kind": "added", "before": None, "after": new[key]})
            elif key not in new: out.append({"path": p, "kind": "removed", "before": old[key], "after": None})
            else: out.extend(body_diff(old[key], new[key], p))
    elif isinstance(old, list) and isinstance(new, list):
        for i in range(max(len(old), len(new))):
            p = f"{path}/{i}"
            if i >= len(old): out.append({"path": p, "kind": "added", "before": None, "after": new[i]})
            elif i >= len(new): out.append({"path": p, "kind": "removed", "before": old[i], "after": None})
            else: out.extend(body_diff(old[i], new[i], p))
    elif type(old) != type(new) or old != new:
        out.append({"path": path or "/", "kind": "changed", "before": old, "after": new})
    return out

def execute(client: TestClient, fixture: dict) -> dict:
    start = perf_counter_ns()
    response = client.post("/quote", json=fixture["request"])
    elapsed = (perf_counter_ns() - start) / 1e6
    return {"status": response.status_code, "body": response.json(), "latency_ms": round(elapsed, 3)}

def replay(fixtures: list[dict], candidate: str) -> dict:
    if candidate not in VERSIONS: raise ValueError("Unknown candidate")
    results = []
    with TestClient(build_market("baseline")) as old, TestClient(build_market(candidate)) as new:
        for fixture in fixtures:
            baseline, current = execute(old, fixture), execute(new, fixture)
            diffs = body_diff(baseline["body"], current["body"])
            findings = []
            for label, response in (("baseline", baseline), ("candidate", current)):
                if response["status"] != 200:
                    findings.append({"type": "status", "detail": f"{label} returned HTTP {response['status']}; expected 200."})
                    continue
                for error in VALIDATOR.iter_errors(response["body"]):
                    findings.append({"type": "schema", "detail": f"{label}: {error.message}"})
                for error in business_violations(fixture["request"], response["body"]):
                    findings.append({"type": "business", "detail": f"{label}: {error}"})
            if diffs:
                findings.append({"type": "diff", "detail": f"{len(diffs)} meaningful response field change(s)."})
            results.append({"id": fixture["id"], "name": fixture["name"], "request": fixture["request"],
                            "baseline": baseline, "candidate": current, "diffs": diffs,
                            "findings": findings, "passed": not findings})
    passed = sum(r["passed"] for r in results)
    return {"candidate": candidate, "gate": "PASS" if passed == len(results) else "BLOCK",
            "total": len(results), "passed": passed, "failed": len(results) - passed,
            "ignored_fields": sorted(IGNORED), "results": results}
