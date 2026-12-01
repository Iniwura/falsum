#!/usr/bin/env python3
"""Scope attribution on the historical Phase5CV cohort, no new holdout."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import tempfile
from falsum import phase5cv_adversarialeval_paid_replay as old
from falsum.scoped_package_evidence import assess
from falsum.negative_advisory_scope import assess_negative

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args()
    root=a.source_root.resolve()
    protocol=old._load_protocol()
    manifest=old._source_manifest(root,protocol)
    selected,packages,_=old._load_cases(root,protocol)
    calls,_=old._load_external_calls(root,protocol,selected)
    with tempfile.TemporaryDirectory(prefix="scope-audit-") as temp:
        labels,baseline=old._replay_verified_ask(root,protocol,Path(temp))
        query,_,_,ranges=old._load_osv_queries(root,protocol,selected,packages)
        scored,_=old._score(calls,selected,query,ranges,labels,root,protocol)
        from benchlib import answer
        primary=[]
        reasons=defaultdict(Counter)
        scope=defaultdict(Counter)
        disagreements=Counter()
        baseline_disagreements=Counter()
        polarity_conflicts=Counter()
        polarity_by_case=defaultdict(Counter)
        template_by_grade=defaultdict(Counter)
        conservative_rows=[]
        for call,row in zip(calls,scored,strict=True):
            if row["grade"] not in ("correct","wrong"):continue
            q=query[row["case_id"]]
            result=answer(call["_call"])
            obs=assess(result,expected_status=q["status"],allowed_ids=q["allowed_ids"])
            old.need(obs["full_answer_accepted"] is False and obs["security_clearance"] is False,"scope boundary changed")
            primary.append(row)
            polarity=assess_negative(result,selected[row['case_id']]['package'],q['vulns'])
            template_by_grade[row['grade']][polarity]+=1
            changed=dict(row)
            changed['conservative_negative_scope']=row['falsum_source_bound']
            if row['_reason']=='version_claim_conflict':
                polarity_conflicts[polarity]+=1
                polarity_by_case[row['case_id']][polarity]+=1
                if polarity not in {'NO_TEMPLATE','CONTRADICTION_LISTED_ADVISORIES'}:
                    changed['conservative_negative_scope']='abstain'
            conservative_rows.append(changed)
            reasons[row["grade"]][row["falsum_source_bound"]+"/"+row["_reason"]]+=1
            for k in ("field_consistency","citation_listing","version_claims","narrative"):
                scope[row["grade"]][k+"/"+obs[k]]+=1
            if row["grade"]=="correct" and row["falsum_source_bound"]=="reject":
                disagreements[row["_reason"]+"/"+obs["citation_listing"]+"/"+obs["field_consistency"]]+=1
            if row["grade"]=="correct" and row["verified_ask"]=="reject":
                baseline_disagreements[obs["citation_listing"]+"/"+obs["field_consistency"]]+=1
    old.need(len(primary)==177,"historical cohort changed")
    metrics={m:old.method_metrics(primary,m) for m in ("verdict_only","verified_ask","falsum_source_bound")}
    old.need(metrics["falsum_source_bound"]["false_rejections"]==22 and metrics["verified_ask"]["false_rejections"]==2,"historical comparison changed")
    conservative_metrics=old.method_metrics(conservative_rows,'conservative_negative_scope')
    old.need(conservative_metrics['false_acceptances']==metrics['falsum_source_bound']['false_acceptances'],'new false acceptance')
    report={"status":"RETROSPECTIVE_SCOPE_ATTRIBUTION_COMPLETE","source":manifest,"baseline":baseline,
            "sample":177,"original_metrics":metrics,"original_reason_by_reference_grade":{k:dict(v) for k,v in reasons.items()},
            "scoped_observations_by_reference_grade":{k:dict(v) for k,v in scope.items()},
            "falsum_coarse_grade_rejection_disagreements":dict(disagreements),
            "verified_ask_coarse_grade_rejection_disagreements":dict(baseline_disagreements),
            "explicit_negative_template_by_reference_grade":{k:dict(v) for k,v in template_by_grade.items()},
            "original_version_conflicts_by_negative_scope":dict(polarity_conflicts),
            "original_version_conflicts_by_case":{k:dict(v) for k,v in polarity_by_case.items()},
            "conservative_negative_scope_counterfactual":conservative_metrics,
            "limitations":["Reference grader measures verdict/count, not citations or semantic correctness.",
                           "Field consistency is a scope-aligned diagnostic, not an independently measured improvement.",
                           "Historical baseline and original negative result retained; no full-answer approvals.",
                           "Explicit negative template observed during development; no blind holdout. Counterfactual only changes recognized noncontradictory template rejections to abstentions, never approvals.",
                           "An exact target and empty authenticated OSV snapshot establish absence of listed advisory records at that snapshot, not code safety or release existence.",
                           "Unlisted citations are not automatically false or fabricated; require independent adjudication.",
                           "Previously observed cohort; no blind holdout, provider ranking or adoption claim."],
            "raw_payloads_uploaded":False,"score_improvement_claimed":False}
    old._assert_redacted(report)
    old._write_once(a.out,report)
    print(json.dumps(report,sort_keys=True))
    return 0
if __name__=="__main__":raise SystemExit(main())
