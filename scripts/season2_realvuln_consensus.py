#!/usr/bin/env python3
"""External archived scanner comparison, fixed JS cohort, no inference calls.

Evaluate label-blind corroboration against the separately held RealVuln
reference panel. Reproduce positive one-to-one counts and NS treatment, not
the upstream official leaderboard or full semantic adjudication.
"""
from __future__ import annotations
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request,urlopen
from falsum.finding_consensus import normalize,unique,evaluate,maximum_matching

COMMIT="d376b96b64337de19e01e17a51ddb2f54814f432"
BASE=f"https://raw.githubusercontent.com/kolega-ai/Real-Vuln-Benchmark/{COMMIT}/"
MANIFEST="604d42110726ad071241c4653f15d0dba01dbd20"
REPOS=("realvuln-dvna","realvuln-dvws-node","realvuln-ninjasworkout","realvuln-node-api-goat",
       "realvuln-nodegoat","realvuln-nodejs-goof","realvuln-react-security","realvuln-react-test-bench",
       "realvuln-reactvulna","realvuln-simply-vulnerable-react","realvuln-vuln-node-express",
       "realvuln-vulnerable-app-angular","realvuln-vulnerable-node","realvuln-vulnerable-nodejs",
       "realvuln-vulnnodeapp","realvuln-xvna")
SCANNERS={"anthropic":"claude-sonnet-5-cc-agentic-v1","deepseek":"deepseek-v4-flash-agentic-v1",
          "openai":"gpt-5.6-sol-codex-cli","static":"semgrep"}
POLICIES=("raw_primary","dedup_primary","same_file_presence","same_file_cwe_presence",
          "one_corroborator","two_corroborators")
LIMIT=8_000_000

def need(c,msg):
    if not c:raise ValueError(msg)

def blob(raw):return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()

def fetch(path):
    url=BASE+quote(path,safe="/")
    with urlopen(Request(url,headers={"User-Agent":"FALSUM-external-consensus-study/1.0"}),timeout=25) as r:
        need(r.status==200 and r.geturl()==url,"unexpected source response")
        b=r.read(LIMIT+1)
    need(0<len(b)<=LIMIT,"source byte bound")
    return json.loads(b),{"path":path,"git_blob_sha1":blob(b),"sha256":hashlib.sha256(b).hexdigest()}

def location_hit(f,entry,*,allow_missing):
    for l in [{"file":entry["file"],**entry.get("location",{})}]+entry.get("acceptable_locations",[]):
        path=l["file"].replace("\\","/").lstrip("/")
        while path.startswith("./"):path=path[2:]
        if f.file!=path:continue
        start=l.get("start_line");end=l.get("end_line")
        if f.line is None or start is None:
            if allow_missing:return True
        elif start-10<=f.line<=(end if end is not None else start)+10:return True
    return False

def reference_score(rows,gt):
    positives=[g for g in gt if g.get("scoring","scored")=="scored" and g["is_vulnerable"] is True]
    traps=[g for g in gt if g.get("scoring","scored")=="scored" and g["is_vulnerable"] is False]
    ns=[g for g in gt if g.get("scoring")=="non_scoring"]
    need(not traps,"unexpected scored negative in fixed JS cohort")
    need(len(positives)+len(ns)==len(gt),"invalid GT scoring vocabulary")
    edges=[[i for i,g in enumerate(positives) if f.cwe in g["acceptable_cwes"] and location_hit(f,g,allow_missing=True)] for f in rows]
    matched=maximum_matching(edges)
    held=sum(i not in matched and f.line is not None and any(location_hit(f,g,allow_missing=True) for g in ns)
             for i,f in enumerate(rows))
    return {"tp":len(matched),"fp":len(rows)-len(matched)-held,"fn":len(positives)-len(matched),
            "non_scoring_findings":held,"findings":len(rows),"reference_positives":len(positives)}

def metrics(x):
    tp,fp,fn=x["tp"],x["fp"],x["fn"]
    return {**x,"precision":tp/(tp+fp) if tp+fp else None,
            "recall":tp/(tp+fn) if tp+fn else None,
            "f3":10*tp/(10*tp+9*fn+fp) if 10*tp+9*fn+fp else None}

def run_repo(repo,entry):
    results={};hashes=[];errors=[]
    for family,slug in SCANNERS.items():
        path=f"scan-results/{repo}/{slug}/"+("results.json" if family=="static" else "run-1.json")
        try:
            data,h=fetch(path)
            results[family]=normalize(data,prefix=f"repos/{repo}/" if family=="static" else "")
            hashes.append(h)
        except (OSError,ValueError,KeyError,TypeError) as e:
            errors.append({"input":path,"error":type(e).__name__+": "+str(e)[:140]})
    if errors:return {"repo":repo,"status":"INCOMPLETE_INPUTS","errors":errors,"inputs":hashes}
    # Freeze every candidate selection BEFORE opening the reference labels.
    chosen={};support_counts={}
    for primary in SCANNERS:
        original=results[primary];rows=unique(original)
        others={n:r for n,r in results.items() if n!=primary}
        other_rows=[r for v in others.values() for r in v]
        files={r.file for r in other_rows}
        keys={(r.file,r.cwe) for r in other_rows}
        decisions=evaluate(rows,others)
        chosen[primary]={
            "raw_primary":original,
            "dedup_primary":rows,
            "same_file_presence":[r for r in rows if r.file in files],
            "same_file_cwe_presence":[r for r in rows if (r.file,r.cwe) in keys],
            "one_corroborator":[rows[d["index"]] for d in decisions if len(d["supporters"])>=1],
            "two_corroborators":[rows[d["index"]] for d in decisions if len(d["supporters"])>=2],
        }
        support_counts[primary]=dict(Counter(len(d["supporters"]) for d in decisions))
    try:
        gt,h=fetch(f"ground-truth/{repo}/ground-truth.json")
        hashes.append(h)
        need(gt["repo_id"] in (repo,repo.removeprefix("realvuln-")) and gt["commit_sha"]==entry["commit_sha"] and gt["repo_url"]==entry["repo_url"],"reference identity mismatch")
        need(gt["language"]=="javascript" and gt["authorship"]=="human_authored","reference cohort mismatch")
        labels=gt["findings"]
        need(sum(g["is_vulnerable"] is True and g.get("scoring","scored")=="scored" for g in labels)==entry["vulnerable_findings"],"manifest count mismatch")
        need(len({g["id"] for g in labels})==len(labels),"duplicate reference ID")
        scores={p:{name:reference_score(v,labels) for name,v in policies.items()} for p,policies in chosen.items()}
    except (OSError,ValueError,KeyError,TypeError) as e:
        return {"repo":repo,"status":"INCOMPLETE_REFERENCE","error":type(e).__name__+": "+str(e)[:180],"inputs":hashes}
    return {"repo":repo,"status":"COMPLETE","target_commit":entry["commit_sha"],"inputs":hashes,
            "scores":scores,"support_counts":support_counts,
            "reference_sources":dict(Counter(g.get("evidence",{}).get("source","missing") for g in labels))}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    manifest,h=fetch("benchmark-manifest.json")
    need(h["git_blob_sha1"]==MANIFEST,"manifest blob mismatch")
    need(tuple(sorted(k for k,v in manifest["repos"].items() if v["language"]=="javascript" and v["authorship"]=="human_authored"))==tuple(sorted(REPOS)),"cohort changed")
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda k:run_repo(k,manifest["repos"][k]),REPOS))
    complete=[r for r in rows if r["status"]=="COMPLETE"]
    sums={}
    for primary in SCANNERS:
        sums[primary]={}
        for policy in POLICIES:
            c=Counter()
            for r in complete:c.update(r["scores"][primary][policy])
            sums[primary][policy]=metrics({k:c[k] for k in ("tp","fp","fn","non_scoring_findings","findings","reference_positives")})
    report={"classification":"EXTERNAL_ARCHIVED_SCANNER_CORROBORATION_RETROSPECTIVE",
            "dataset_commit":COMMIT,"manifest":h,"roster":list(REPOS),"scanners":SCANNERS,
            "complete_repos":len(complete),"incomplete_repos":len(rows)-len(complete),
            "all_scanners_required_for_comparison":True,"aggregate_by_primary":sums,"records":rows,
            "limitations":["Fixed retrospective, not source-blind or same-Intent network responses.",
             "Coverage-based scanner selection, not score selection; no tuning.",
             "Archived outputs are not new inference calls; distinct model/tool families do not guarantee independent errors.",
             "Reference scoring is local maximum-cardinality positive matching, exact CWE + location ±10, NS exclusion; ties may differ from upstream maximum-weight matcher.",
             "Unmatched findings are reference-panel FPs, not proof of safety. Holds are not true negatives.",
             "No raw findings, source snippets, model credentials or payment fields emitted. Commit-pinned inputs are hashed; no signed upstream provenance.",
             "No semantic correctness, automatic clearance, ranking or production adoption claims."]}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps({"incomplete":[{k:v for k,v in row.items() if k not in ("inputs","scores","support_counts")} for row in rows if row["status"]!="COMPLETE"]},sort_keys=True))
    print(json.dumps({k:v for k,v in report.items() if k not in ("records","limitations")},sort_keys=True))
    return 0 if len(complete)==len(REPOS) else 2
if __name__=="__main__":raise SystemExit(main())
