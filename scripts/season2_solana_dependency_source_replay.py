#!/usr/bin/env python3
"""Source-only diagnostic against the full historical Solana dependency cohort."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
from falsum.solana_dependency_source_review import review

P=Path(__file__).resolve().parents[1]/"data/season2-solana-dependency-source-review-protocol.json"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def blob(raw):return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source-root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    protocol=json.loads(P.read_text())
    need(subprocess.check_output(["git","rev-parse","HEAD"],cwd=a.source_root,text=True).strip()==protocol["source_commit"],"wrong source commit")
    for path,sha in protocol["blobs"].items():
        need(blob((a.source_root/path).read_bytes())==sha,"source blob mismatch")
    cases=json.loads((a.source_root/"mind/solana-test-v2/cases.json").read_bytes())["cases"]
    targets=[c["target"] for c in cases]
    need(len(targets)==len(set(targets))==21,"cohort changed")
    started=datetime.now(timezone.utc).isoformat()
    # Pass only target strings, never historical labels or provider responses.
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(review,targets))
    finished=datetime.now(timezone.utc).isoformat()
    spec=importlib.util.spec_from_file_location("upstream_score",a.source_root/"mind/solana-test-v2/score.py")
    scorer=importlib.util.module_from_spec(spec);spec.loader.exec_module(scorer)
    calls=[json.loads(s) for s in (a.source_root/"bench/out/solana-v2/calls.ndjson").read_text().splitlines() if s.strip()]
    need(len(calls)==57,"call roster changed")
    by={(c["case"],c["arm"]):c for c in calls}
    need(len(by)==57,"duplicate archived call")
    dec=json.loads((a.source_root/"bench/out/solana-v2/decisions.json").read_bytes())["decisions"]
    need(len(dec)==21 and {d["target"] for d in dec}==set(targets),"decision roster changed")
    def trusted(cid,arm):
        c=by.get((cid,arm),{}).get("result")
        return scorer.VERDICT.get(c.get("verdict")) if isinstance(c,dict) else None
    mapping={"ADVISORIES_LISTED":"BLOCK","NO_LISTED_ADVISORIES":"PASS","HOLD":"FLAG"}
    methods={"historical_listing":{c["target"]:trusted(c["id"],"listing") for c in cases},
             "historical_ranked":{c["target"]:trusted(c["id"],"ranked") for c in cases},
             "historical_verified_reask":{d["target"]:d["verified_decision"] for d in dec},
             "current_source_only":{t:mapping[r["decision"]] for t,r in zip(targets,results)},
             "paired_prior_policy":{t:mapping[r["prior_policy_decision"]] for t,r in zip(targets,results)}}
    metrics={k:scorer.grade(v,cases) for k,v in methods.items()}
    need([metrics[k]["correct"] for k in ("historical_listing","historical_ranked","historical_verified_reask")]==[8,6,20],"published baseline changed")
    for r in results:
        need(r["decision"]==r["prior_policy_decision"] or (r["prior_policy_decision"]=="HOLD" and r["decision"]=="ADVISORIES_LISTED" and r["npm_publication_history"] is True),"unapproved policy transition")
    rows=[]
    for c,r in zip(cases,results):
        need(not r["install_authorized"] and not r["security_clearance"] and not r["payment_release_authorized"],"safety boundary")
        historical=set(c["truth"]["osv_ids"])
        rows.append({"target":c["target"],"case_type":c["type"],"historical_reference":c["truth"]["affected"],
                     "historical_advisory_ids":sorted(historical),"source_observation":r,
                     "advisory_id_snapshot_differs":set(r["advisory_ids"])!=historical,
                     "historical_decisions":{k:v[c["target"]] for k,v in methods.items() if k!="current_source_only"}})
    report={"status":"SOURCE_ONLY_DIAGNOSTIC_COMPLETE","source_commit":protocol["source_commit"],"started":started,"finished":finished,
            "cases":21,"metrics":metrics,"rows":rows,"source_drift_possible":True,"new_paid_calls":False,"blind_holdout":False,
            "same_input_provider_comparison":False,"security_clearance":False,"independent_adoption":False,
            "limitations":["Current source-only query vs historical paid provider outputs; different inputs, time and cost model.",
                           "OSV is shared with historical reference, so this is not independently measured semantic evaluator superiority.",
                           "Historical PASS/BLOCK/FLAG mapping is only for comparison, not authorization.",
                           "Previously inspected case list, some targets overlap earlier FALSUM work; no blind holdout.",
                           "Unavailable or incomplete sources hold; no third-party raw answer or payment data in report."]}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps({"status":report["status"],"metrics":metrics,"rows":[{"target":r["target"],"decision":r["source_observation"]["decision"],"reason":r["source_observation"]["reason"],"deps_dev":r["source_observation"]["deps_dev"],"osv":r["source_observation"]["osv"],"prior_policy":r["source_observation"]["prior_policy_decision"],"npm_history":r["source_observation"]["npm_history_source"],"drift":r["advisory_id_snapshot_differs"]} for r in rows]},sort_keys=True))
    return 0
if __name__=="__main__":raise SystemExit(main())
