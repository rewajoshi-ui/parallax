"""Repeat deterministic seeded scenarios; no production claims."""
import argparse, json, statistics, time
from pathlib import Path
from .engine import replay, VERSIONS
from .fixtures import load_fixtures
EXPECTED = {
    "fixed": set(),
    "stock-bug": {"stock-01", "budget-02"},
    "budget-bug": {"budget-02"},
    "schema-bug": {"stock-01","budget-02","tie-03","empty-04","edge-05","stable-06"},
    "error": {"stock-01","budget-02","tie-03","empty-04","edge-05","stable-06"}
}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--repeats",type=int,default=10)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    if not 1 <= args.repeats <= 100: parser.error("repeats must be 1–100")
    fixtures=load_fixtures()
    totals={"TP":0,"TN":0,"FP":0,"FN":0}
    times=[]
    per_variant={}
    for version in VERSIONS:
        outcomes={k:0 for k in totals}
        for _ in range(args.repeats):
            start=time.perf_counter_ns()
            report=replay(fixtures,version)
            times.append((time.perf_counter_ns()-start)/1e6)
            for result in report["results"]:
                expected=result["id"] in EXPECTED[version]; blocked=not result["passed"]
                key="TP" if expected and blocked else "FN" if expected else "FP" if blocked else "TN"
                totals[key]+=1;outcomes[key]+=1
        per_variant[version]=outcomes
    ordered=sorted(times)
    result={"repeats_per_variant":args.repeats,"unique_fixtures":len(fixtures),"variants":len(VERSIONS),
            "fixture_evaluations":sum(totals.values()),"confusion":totals,"per_variant":per_variant,
            "median_suite_ms":round(statistics.median(times),3),"p95_suite_ms":round(ordered[(95*len(ordered)+99)//100-1],3),
            "scope":"Repeated deterministic synthetic fixtures, in-process HTTP clients; suite includes baseline and candidate requests, validation and diff."}
    print(json.dumps(result,indent=2))
    if args.output: args.output.write_text(json.dumps(result,indent=2),encoding="utf-8")
    return int(totals["FP"]+totals["FN"]>0)
if __name__=="__main__": raise SystemExit(main())
