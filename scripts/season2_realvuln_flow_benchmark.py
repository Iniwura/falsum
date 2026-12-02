#!/usr/bin/env python3
"""Retrospective comparison of actual Semgrep reports against external labels.

All human-authored Python repositories from a pinned RealVuln manifest.
Candidate sees only scanner coordinates, CWE and pinned target source.
Ground truth is fetched after candidate decisions and used only by the
unchanged, Git-blob-verified upstream scorer. No reviewed source executed.
"""
from __future__ import annotations
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path,PurePosixPath
import re
import sys
import tempfile
from urllib.parse import quote
from urllib.request import Request,urlopen

from falsum.python_flow_evidence import TARGET_CWES,assess

UPSTREAM="kolega-ai/Real-Vuln-Benchmark"
REV="d376b96b64337de19e01e17a51ddb2f54814f432"
MANIFEST="604d42110726ad071241c4653f15d0dba01dbd20"
SCORER={
    "parsers/base.py":"c58a7d194dd6c09c0ea20cb985831cba115913c0",
    "parsers/semgrep.py":"779754eaaeb50a6f1a924fd1e2c2c8c317337f3c",
    "scorer/assignment.py":"01b055adf04a5306d5622ef019e6f85af722fb6b",
    "scorer/matcher.py":"ed280639deaea75757059a9ace714f9113902956",
}
def need(c,m):
    if not c:raise ValueError(m)

def digest(raw):return hashlib.sha256(raw).hexdigest()
def blob(raw):return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def get(repo,rev,path,limit=12_000_000):
    need(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo),"invalid repository")
    need(re.fullmatch(r"[0-9a-f]{40}",rev),"invalid revision")
    p=PurePosixPath(path)
    need(path and not p.is_absolute() and ".." not in p.parts and "\\" not in path,"invalid relative path")
    url=f"https://raw.githubusercontent.com/{repo}/{rev}/{quote(path,safe='/')}"
    with urlopen(Request(url,headers={"User-Agent":"FALSUM-read-only-study/1.0"}),timeout=25) as r:
        need(r.status==200 and r.geturl()==url,"source response unavailable or redirected")
        raw=r.read(limit+1)
    need(0<len(raw)<=limit,"source byte cap exceeded")
    return raw

def load_scorer(root):
    for pkg in ("parsers","scorer"):
        (root/pkg).mkdir()
        (root/pkg/"__init__.py").write_text("",encoding="utf-8")
    for path,sha in SCORER.items():
        raw=get(UPSTREAM,REV,path)
        need(blob(raw)==sha,"upstream scorer blob mismatch")
        (root/path).write_bytes(raw)
    sys.path.insert(0,str(root))
    from parsers.semgrep import SemgrepParser
    from scorer.matcher import match_findings,load_ground_truth,DEFAULT_MATCHER
    need(DEFAULT_MATCHER=="maximum-v2","upstream scoring mode changed")
    return SemgrepParser,match_findings,load_ground_truth

def source(item):
    repo,rev,path=item
    try:
        raw=get(repo,rev,path,limit=1_000_000)
        return raw.decode("utf-8","strict"),digest(raw),None
    except (OSError,ValueError,UnicodeError) as e:
        return None,None,type(e).__name__

def summary(counts):
    tp,fp,fn,tn=(counts.get(k,0) for k in ("TP","FP","FN","TN"))
    return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,
            "non_scoring_records":counts.get("NS",0),
            "precision":tp/(tp+fp) if tp+fp else None,
            "recall":tp/(tp+fn) if tp+fn else None,
            "f3":100*10*tp/(10*tp+9*fn+fp) if 10*tp+9*fn+fp else None}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    raw=get(UPSTREAM,REV,"benchmark-manifest.json")
    need(blob(raw)==MANIFEST,"manifest blob mismatch")
    manifest=json.loads(raw)
    cohort=sorted((name,r) for name,r in manifest["repos"].items() if r["language"]=="python" and r["authorship"]=="human_authored")
    need(len(cohort)==26,"cohort changed")
    rows=[];totals={k:Counter() for k in ("raw_target","sink_only_target","flow_target","raw_all","flow_all")}
    coverage=Counter();failures=[]
    with tempfile.TemporaryDirectory(prefix="falsum-rv-") as temp:
        root=Path(temp)
        Parser,match,load_gt=load_scorer(root)
        for name,meta in cohort:
            repo=meta["repo_url"].removeprefix("https://github.com/")
            try:
                scan=get(UPSTREAM,REV,f"scan-results/{name}/semgrep/results.json")
                scan_path=root/"scan.json";scan_path.write_bytes(scan)
                all_findings=Parser(repo_slug=name).parse(str(scan_path))
            except (OSError,ValueError,TypeError,KeyError) as e:
                failures.append({"repo":name,"stage":"scanner","error":type(e).__name__})
                continue
            targets=[f for f in all_findings if f.cwe in TARGET_CWES]
            keys=sorted({(repo,meta["commit_sha"],f.file) for f in targets})
            with ThreadPoolExecutor(max_workers=6) as pool:
                sources=dict(zip(keys,pool.map(source,keys)))
            sink=[];flow=[];decisions=[]
            for f in targets:
                code,h,err=sources[(repo,meta["commit_sha"],f.file)]
                obs=assess(code,f.line) if code is not None else {"flow":False,"sink_only":False,"reason":"source_unavailable"}
                if obs["sink_only"]:sink.append(f)
                if obs["flow"]:flow.append(f)
                decisions.append({"file":f.file,"cwe":f.cwe,"line":f.line,"source_sha256":h,
                                  "rule_digest":digest((f.rule_id or "").encode()),"source_error":err,
                                  "decision":obs})
            coverage.update({"scanner_available_repos":1,"target_findings":len(targets),
                             "source_files":len(keys),"retrieved_files":sum(v[0] is not None for v in sources.values()),
                             "target_findings_source_available":sum(d["source_sha256"] is not None for d in decisions)})
            # No reference labels have been supplied to candidate decisions.
            try:
                gt_raw=get(UPSTREAM,REV,f"ground-truth/{name}/ground-truth.json")
                gt_path=root/"gt.json";gt_path.write_bytes(gt_raw)
                gt=load_gt(str(gt_path))
                need(gt["commit_sha"]==meta["commit_sha"],"ground truth target mismatch")
                need(gt["repo_url"].rstrip("/")==meta["repo_url"].rstrip("/"),"ground truth repository mismatch")
                count=Counter("non_scoring" if e.get("scoring")=="non_scoring" else "positive" if e["is_vulnerable"] else "negative" for e in gt["findings"])
                need(count["positive"]==meta["vulnerable_findings"] and count["negative"]==meta["false_positive_traps"] and count["non_scoring"]==meta["non_scoring"],"manifest ground truth counts mismatch")
            except (OSError,ValueError,TypeError,KeyError) as e:
                failures.append({"repo":name,"stage":"ground_truth","error":type(e).__name__})
                continue
            target_gt={**gt,"findings":[e for e in gt["findings"] if TARGET_CWES.intersection(e["acceptable_cwes"]) or e.get("scoring")=="non_scoring"]}
            policies={"raw_target":(targets,target_gt),"sink_only_target":(sink,target_gt),
                      "flow_target":(flow,target_gt),"raw_all":(all_findings,gt),
                      "flow_all":([f for f in all_findings if f.cwe not in TARGET_CWES]+flow,gt)}
            per={}
            for policy,(findings,reference) in policies.items():
                counts=Counter(x.classification for x in match(findings,reference,matcher_version="maximum-v2"))
                totals[policy].update(counts);per[policy]=summary(counts)
            coverage.update({"paired_scored_repos":1,"paired_target_findings":len(targets),
                             "paired_sink_selected":len(sink),"paired_flow_selected":len(flow)})
            rows.append({"repo":name,"target_commit":meta["commit_sha"],"scanner_blob":blob(scan),
                         "ground_truth_blob":blob(gt_raw),"decisions":decisions,"metrics":per})
    report={"classification":"EXTERNAL_RETROSPECTIVE_SCANNER_FINDING_TRIAGE",
            "upstream":UPSTREAM,"revision":REV,"manifest_blob":MANIFEST,"scorer_blobs":SCORER,
            "cohort_size":len(cohort),"target_cwes":sorted(TARGET_CWES),"coverage":dict(coverage),
            "metrics":{k:summary(v) for k,v in totals.items()},"failures":failures,"repos":rows,
            "limitations":["Actual archived Semgrep output, not Telegraph Provider output or an independently run model.",
              "All human-authored Python repos in manifest, intentionally vulnerable teaching apps; prior FALSUM exposure to RealVuln, not blind holdout.",
              "Candidate is a narrow AST source-flow check, not general dataflow or exploitable-vulnerability proof.",
              "Raw-all and flow-all differ only on targeted CWEs; other findings unchanged, not FALSUM approvals.",
              "Holds remove automatic selection for counterfactual scoring, not declarations of safety.",
              "Missing sources held and counted; no silent ground-truth exclusions, label-guided tuning, or claim of network ranking improvement.",
              "Only source hashes and aggregate/per-coordinate metadata reported; no raw code, scanner messages or ground truth descriptions."]}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("repos","limitations")},sort_keys=True))
    return 0 if coverage["paired_scored_repos"] and coverage["paired_target_findings"] else 2
if __name__=="__main__":raise SystemExit(main())
