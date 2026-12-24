import json
from pathlib import Path
from .market import Quote

DEFAULT = Path(__file__).resolve().parents[1] / "fixtures" / "marketplace.json"

def load_fixtures(path=DEFAULT):
    records = json.loads(Path(path).read_text(encoding="utf-8"))
    return validate_fixtures(records)

def validate_fixtures(records):
    if not isinstance(records, list) or not 0 < len(records) <= 200:
        raise ValueError("Provide 1–200 fixtures.")
    validated = []
    seen = set()
    for item in records:
        if not isinstance(item, dict) or set(item) != {"id", "name", "request"} or not isinstance(item["id"], str) or not isinstance(item["name"], str):
            raise ValueError("Each fixture needs id, name and request only.")
        if item["id"] in seen: raise ValueError("Duplicate fixture id.")
        seen.add(item["id"])
        request = Quote.model_validate(item["request"])
        ids = [s.id for s in request.sellers]
        if len(ids) != len(set(ids)): raise ValueError("Duplicate seller id.")
        validated.append({"id": item["id"], "name": item["name"], "request": request.model_dump()})
    return validated
