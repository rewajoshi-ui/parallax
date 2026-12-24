import argparse
import json
from pathlib import Path
from .engine import replay, VERSIONS
from .fixtures import load_fixtures, DEFAULT

def main():
    p = argparse.ArgumentParser(description="Replay marketplace fixtures and gate a candidate release")
    p.add_argument("--candidate", choices=VERSIONS, default="stock-bug")
    p.add_argument("--fixtures", default=str(DEFAULT))
    p.add_argument("--report", type=Path)
    args = p.parse_args()
    try:
        result = replay(load_fixtures(args.fixtures), args.candidate)
    except (ValueError, OSError) as error:
        p.error(str(error))
    for row in result["results"]:
        print(f"{'PASS' if row['passed'] else 'BLOCK'}  {row['id']}  {row['name']}")
        for f in row["findings"]: print(f"  {f['type']}: {f['detail']}")
    if args.report:
        args.report.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Gate: {result['gate']} | {result['passed']}/{result['total']} passed")
    return 0 if result["gate"] == "PASS" else 1

if __name__ == "__main__": raise SystemExit(main())
