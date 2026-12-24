# Architecture

## Problem in plain English

A developer changes the marketplace selection logic. The new service still responds successfully with correctly shaped JSON. But it now chooses a cheaper seller that has no stock, causing a purchase failure downstream. Status and schema checks alone do not catch this. Parallax treats **business behavior** as part of the release contract.

## Data flow

```text
synthetic fixture JSON → validation → same request to baseline + candidate
    → capture HTTP status, JSON and request latency
    → JSON schema + business invariants + field-level diff
    → PASS/BLOCK + explainable findings
    → browser inspector / JSON report / CLI exit code
```

The server is a FastAPI application. Its `POST /api/replay` endpoint takes a candidate name and optionally local synthetic fixtures. In-process FastAPI TestClient instances send actual ASGI HTTP requests to two separate application instances. This avoids external infrastructure and keeps the experiment deterministic. There is no live customer data, arbitrary remote target, AI inference, authentication, or billable service.

### Per-layer design

1. **Fixture validation:** accept bounded structured synthetic fixtures, reject duplicate fixture or seller IDs; Pydantic validates amounts, stock flags and required fields. Imported values remain local in memory. A missing or invalid fixture must not silently pass.
2. **Replay:** an immutable logical fixture is sent to both versions. Capture both outcomes and timing. FastAPI validates request bodies.
3. **Schema contract:** jsonschema checks the expected structure and types, including required response properties. HTTP status is checked independently.
4. **Business invariant:** recompute the expected cheapest *available* seller within the budget; tie-break on delivery days and seller ID. Validate selected seller, stock, budget, and quoted terms; if none are eligible, all quote fields should be null.
5. **Field diff:** recurse into dict/list structures, recording added, deleted and changed fields; only the root trace_id is ignored. A change to a nested trace_id is not ignored. Strict comparisons intentionally flag all other differences. This is conservative and may flag legitimate new behavior; those changes need deliberate contract review.
6. **Gate:** block if baseline or candidate fails a contract or has meaningful differences. The CLI returns a non-zero exit code; the GitHub Actions workflow demonstrates this mechanism.
7. **UI:** no client-side mock findings. It calls the replay API and shows the returned reports, status codes, findings, request data, and differences. Export generates JSON from that report.

### Why not deep equality only?

Some fields vary harmlessly (request IDs). Some apparently valid responses violate rules. A naive response comparator would flag trace IDs and cannot explain a business violation. Schema plus domain rules plus explicitly configured ignored fields make differences actionable.

### Limits and next steps

The API domain is deliberately small. An enterprise extension would need authorization and sanitization before capturing real traffic, isolated test dependencies, side-effect-free request replay, version references and contract review, secrets management, timeouts, rate limits, redaction at source, fixture retention, and distributed runs. Do not replay live customer actions without a separate safe test environment. Do not use raw production logs. The latency metric is in-process suite runtime rather than external network performance.
