#!/usr/bin/env python3
"""Bounded final source-only comparison; never execute target packages."""
import argparse
import ast
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.error
from urllib.parse import quote

from falsum.solana_dependency_source_review import assess_snapshot, retrieve

ROOT = Path(__file__).resolve().parent.parent
PROTOCOL = ROOT / "data/season2-final-safedeps-protocol.json"
LISTED, EMPTY, HOLD = "ADVISORIES_LISTED", "NO_LISTED_ADVISORIES", "HOLD"

def pinned(root, spec):
    raw = (root / spec["path"]).read_bytes()
    if hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() != spec["blob"]:
        raise ValueError("external source blob mismatch")
    return raw

def load_corpus(raw):
    tree = ast.parse(raw)
    nodes = [n.value for n in tree.body if isinstance(n, ast.Assign)
             and any(isinstance(t, ast.Name) and t.id == "CORPUS" for t in n.targets)]
    if len(nodes) != 1:
        raise ValueError("ambiguous external corpus")
    rows = ast.literal_eval(nodes[0])
    keys = {(r["ecosystem"], r["name"], r["version"]) for r in rows}
    if len(rows) != 25 or len(keys) != 25 or Counter(r["ecosystem"] for r in rows) != {"npm": 13, "PyPI": 12}:
        raise ValueError("cohort changed")
    if any(r["label"] not in {"vulnerable", "safe"} for r in rows):
        raise ValueError("unknown label")
    return rows

def baseline_factory(raw):
    """Execute only the authenticated single-query function, not the external CLI."""
    funcs = [n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == "query_one"]
    if len(funcs) != 1:
        raise ValueError("baseline function missing")
    code = compile(ast.Module(body=funcs, type_ignores=[]), "<pinned safedeps query_one>", "exec")
    def decide(name, version, ecosystem, snapshot):
        if not isinstance(snapshot, dict) or not isinstance(snapshot.get("vulns", []), list):
            return HOLD
        def replay(url, payload):
            if url != "https://api.osv.dev/v1/query" or payload != {"package":{"name":name,"ecosystem":ecosystem},"version":version}:
                raise ValueError("baseline request not matched")
            return snapshot
        namespace = {"_post": replay, "OSV_QUERY_URL": "https://api.osv.dev/v1/query", "urllib": __import__("urllib"), "OSVError": RuntimeError}
        exec(code, namespace)
        return LISTED if namespace["query_one"](name, version, ecosystem) else EMPTY
    return decide

def evaluate(target, baseline):
    # Do not pass reference labels to either method.
    eco, name, version = target
    request = json.dumps({"package":{"name":name,"ecosystem":eco},"version":version},separators=(",",":")).encode()
    osv, om = retrieve("https://api.osv.dev/v1/query", request)
    base = baseline(name,version,eco,osv)
    result = {"decision":HOLD,"reason":"unsupported_ecosystem"}
    rm = hm = {"status":"not_needed"}
    if eco == "npm":
        purl = f"pkg:npm/{name}@{version}"
        registry, rm = retrieve("https://api.deps.dev/v3/systems/NPM/packages/"+quote(name,safe="")+"/versions/"+quote(version,safe=""))
        result = assess_snapshot(purl,registry,osv)
        if result["decision"] == HOLD and result["advisory_ids"]:
            url = "https://registry.npmjs.org/" + quote(name,safe="@")
            history, hm = retrieve(url)
            if hm.get("error") == "response_exceeds_bound":
                first = hm
                history, hm = retrieve(url,max_bytes=32_000_000)
                hm = {**hm,"initial_attempt":first}
            result = assess_snapshot(purl,registry,osv,history)
        assert not any(result[k] for k in ("install_authorized","security_clearance","payment_release_authorized"))
    return {"baseline":base,"candidate":result["decision"],"candidate_reason":result["reason"],"osv":om,"registry":rm,"history":hm}

def metrics(rows, method):
    n = len(rows)
    counts = Counter()
    for r in rows:
        d = r[method]
        if d == HOLD:
            counts["hold"] += 1
        elif d == r["reference"]:
            counts["correct"] += 1
        elif d == LISTED:
            counts["false_listed"] += 1
        elif d == EMPTY:
            counts["false_no_listed"] += 1
        else:
            raise ValueError("unexpected decision")
    c = {k:counts[k] for k in ("correct","false_listed","false_no_listed","hold")}
    decided = n-c["hold"]
    return {**c,"n":n,"coverage":decided/n,"correct_over_all":c["correct"]/n,"selective_accuracy":c["correct"]/decided if decided else None}

def summary(rows):
    b,c = metrics(rows,"baseline"),metrics(rows,"candidate")
    wins = sum(r["candidate"] == r["reference"] and r["baseline"] != r["reference"] for r in rows)
    losses = sum(r["baseline"] == r["reference"] and r["candidate"] != r["reference"] for r in rows)
    success = (c["correct"]>b["correct"] and c["coverage"]>=b["coverage"]
               and c["false_listed"]+c["false_no_listed"]<=b["false_listed"]+b["false_no_listed"])
    return {"baseline":b,"candidate":c,"paired_correct_gains":wins,"paired_correct_losses":losses,"superiority_gate":success}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--external",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    protocol=json.loads(PROTOCOL.read_text())
    source=protocol["source"]
    head=subprocess.check_output(["git","rev-parse","HEAD"],cwd=a.external,text=True).strip()
    if head != source["revision"]:
        raise ValueError("external revision mismatch")
    rows=load_corpus(pinned(a.external,source["corpus"]))
    baseline=baseline_factory(pinned(a.external,source["baseline"]))
    targets=[(r["ecosystem"],r["name"],r["version"]) for r in rows]
    with ThreadPoolExecutor(max_workers=5) as pool:
        results=list(pool.map(lambda t:evaluate(t,baseline),targets))
    scored=[{"ecosystem":t[0],"name":t[1],"version":t[2],"reference":LISTED if r["label"]=="vulnerable" else EMPTY,**o}
            for t,r,o in zip(targets,rows,results,strict=True)]
    report={"status":"FINAL_BOUNDED_SOURCE_COMPARISON","source_commit":head,
            "candidate_revision":protocol["candidate_revision"],"all":summary(scored),
            "primary_npm":summary([r for r in scored if r["ecosystem"]=="npm"]),
            "pypi_unsupported":summary([r for r in scored if r["ecosystem"]=="PyPI"]),
            "rows":scored,"limitations":["June 29 labels compared with current source observations; discrepancies may be drift, not error.","Shared OSV truth; no independent human gold or blind holdout.","Candidate has extra registry evidence; same OSV observation, not identical total inputs.","Source-only detection, not paid provider semantic grading.","No production changes or authorization."]}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f: json.dump(report,f,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2))
    print(json.dumps([{"target":f'{r["ecosystem"]}:{r["name"]}@{r["version"]}',"reference":r["reference"],"baseline":r["baseline"],"candidate":r["candidate"],"reason":r["candidate_reason"],"osv_http":r["osv"].get("http")} for r in scored],indent=2))
if __name__=="__main__":
    main()
