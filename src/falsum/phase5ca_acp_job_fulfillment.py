"""Fail-closed evaluation of an ACP job submission against a buyer contract and trusted sources.

The caller must independently authenticate ACP history and obtain the source bundle.
This module verifies exact bindings and evaluates report completeness and claims; it
never fetches sources, verifies chain settlement, or completes/rejects an ACP job.
"""
from __future__ import annotations
import argparse, hashlib, json, re, sys
from datetime import date
from pathlib import Path
from typing import Any

JOB_SCHEMA = "falsum.acp.fulfillment.job.v1"
SUBMISSION_SCHEMA = "falsum.acp.fulfillment.submission.v1"
SOURCE_SCHEMA = "falsum.acp.fulfillment.sources.v1"
HISTORY_SCHEMA = "falsum.acp.fulfillment.history.v1"
CUSTODY_SCHEMA = "falsum.acp.fulfillment.custody.v1"
RESULT_SCHEMA = "falsum.acp.fulfillment.result.v1"
JOB_FIELDS = {"schema","chain_id","job_id","buyer","provider","evaluator","offering","subject","as_of_date","max_source_age_days","budget_amount","required_sections","required_report_fields","claim_requirements","source_allowlist"}
SUBMISSION_FIELDS = {"schema","chain_id","job_id","buyer","provider","subject","as_of_date","sections","executive_summary","limitations","claims"}
SOURCE_BUNDLE_FIELDS = {"schema","subject","as_of_date","sources"}
SOURCE_FIELDS = {"source_id","authority","url","retrieved_at","http_status","snapshot","snapshot_sha256"}
CLAIM_REQUIREMENT_FIELDS = {"claim_id","section","accepted_authorities","minimum_sources"}
CLAIM_FIELDS = {"claim_id","value","evidence_ids"}
SOURCE_POLICY_FIELDS = {"source_id","authority","url"}
HISTORY_FIELDS = {"schema","chain_id","job_id","buyer","provider","evaluator","status","event_types","requirement_digest","budget_amount","funded_amount","submitted_deliverable_digest"}
CUSTODY_FIELDS = {"schema","status","job_digest","history_digest","source_bundle_digest"}
ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}\Z")
JOB_ID = re.compile(r"[1-9][0-9]{0,77}\Z")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
EXPECTED_EVENTS = ["job.created","requirement","budget.set","job.funded","job.submitted"]


def digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def exact(value: Any, fields: set[str]) -> bool:
    return type(value) is dict and set(value) == fields


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def valid_date(value: Any):
    if not isinstance(value, str): return None
    try: parsed = date.fromisoformat(value)
    except ValueError: return None
    return parsed if parsed.isoformat() == value else None


def valid_amount(value: Any) -> bool:
    return (isinstance(value, str) and re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]{1,6})?", value) is not None
            and any(ch in "123456789" for ch in value))


def result(decision, reasons, job, submission, sources, history, claims=None, counts=None):
    def safe_digest(value):
        try: return digest(value)
        except (TypeError, ValueError, UnicodeError): return None
    return {"schema": RESULT_SCHEMA, "recommendation": decision, "reasons": reasons,
            "claim_results": claims or [], "completeness": counts or {},
            "job_digest": safe_digest(job), "submission_digest": safe_digest(submission),
            "source_bundle_digest": safe_digest(sources), "history_digest": safe_digest(history),
            "scope": "structured report claims and completeness; free-text semantics excluded",
            "free_text_semantics_verified": False,
            "acp_history_authenticated_by_evaluator": False,
            "source_origin_authenticated_by_evaluator": False,
            "onchain_settlement_verified_by_evaluator": False,
            "automatic_settlement_authorized": False}


def hold(reason, job, submission, sources, history):
    return result("HOLD", [reason], job, submission, sources, history)


def validate_job(job):
    if not exact(job, JOB_FIELDS) or job.get("schema") != JOB_SCHEMA: return "INVALID_JOB_CONTRACT_SCHEMA"
    if type(job["chain_id"]) is not int or job["chain_id"] <= 0: return "INVALID_JOB_CHAIN_ID"
    if not isinstance(job["job_id"], str) or JOB_ID.fullmatch(job["job_id"]) is None: return "INVALID_JOB_ID"
    for key in ("buyer","provider","evaluator"):
        value = job[key]
        if not isinstance(value, str) or ADDRESS.fullmatch(value) is None or value.lower() == "0x"+"0"*40:
            return "INVALID_JOB_PARTICIPANT"
    if job["buyer"].lower() == job["provider"].lower(): return "BUYER_PROVIDER_MUST_BE_DISTINCT"
    if job["evaluator"].lower() == job["provider"].lower(): return "EVALUATOR_PROVIDER_MUST_BE_DISTINCT"
    if not nonempty(job["offering"]) or not nonempty(job["subject"]): return "INVALID_JOB_SCOPE"
    if valid_date(job["as_of_date"]) is None: return "INVALID_JOB_AS_OF_DATE"
    if type(job["max_source_age_days"]) is not int or not 0 <= job["max_source_age_days"] <= 3650: return "INVALID_SOURCE_FRESHNESS_POLICY"
    if not valid_amount(job["budget_amount"]): return "INVALID_JOB_BUDGET"
    sections, fields = job["required_sections"], job["required_report_fields"]
    if not isinstance(sections,list) or not sections or any(not nonempty(x) for x in sections) or len(set(sections)) != len(sections): return "INVALID_REQUIRED_SECTIONS"
    if fields != ["executive_summary", "limitations", "as_of_date"]: return "UNSUPPORTED_REQUIRED_REPORT_FIELDS"
    reqs = job["claim_requirements"]
    if not isinstance(reqs,list) or not reqs: return "INVALID_CLAIM_REQUIREMENTS"
    seen=set()
    for item in reqs:
        if not exact(item, CLAIM_REQUIREMENT_FIELDS): return "INVALID_CLAIM_REQUIREMENT"
        if not nonempty(item["claim_id"]) or item["claim_id"] in seen or item["section"] not in sections: return "INVALID_CLAIM_REQUIREMENT_ID_OR_SECTION"
        seen.add(item["claim_id"])
        auth=item["accepted_authorities"]
        if not isinstance(auth,list) or not auth or any(not nonempty(x) for x in auth) or len(set(auth)) != len(auth): return "INVALID_ACCEPTED_AUTHORITIES"
        if type(item["minimum_sources"]) is not int or item["minimum_sources"] < 1: return "INVALID_MINIMUM_SOURCE_COUNT"
    allow=job["source_allowlist"]
    if not isinstance(allow,list) or not allow: return "INVALID_SOURCE_ALLOWLIST"
    ids=set(); authorities=set()
    for item in allow:
        if not exact(item,SOURCE_POLICY_FIELDS): return "INVALID_SOURCE_POLICY_ENTRY"
        if (not nonempty(item["source_id"]) or item["source_id"] in ids or
            not nonempty(item["authority"]) or not isinstance(item["url"],str) or not item["url"].startswith("https://")): return "INVALID_SOURCE_POLICY_ENTRY"
        ids.add(item["source_id"]); authorities.add(item["authority"])
    if any(not set(r["accepted_authorities"]).issubset(authorities) for r in reqs): return "CLAIM_AUTHORITY_NOT_IN_SOURCE_ALLOWLIST"
    return None


def validate_sources(job, bundle):
    if not exact(bundle,SOURCE_BUNDLE_FIELDS) or bundle.get("schema") != SOURCE_SCHEMA: return None,"INVALID_SOURCE_BUNDLE_SCHEMA"
    if bundle.get("subject") != job["subject"] or bundle.get("as_of_date") != job["as_of_date"]: return None,"SOURCE_BUNDLE_JOB_SCOPE_MISMATCH"
    if not isinstance(bundle["sources"],list) or not bundle["sources"]: return None,"EMPTY_SOURCE_BUNDLE"
    policy={x["source_id"]:x for x in job["source_allowlist"]}; indexed={}; as_of=valid_date(job["as_of_date"])
    for source in bundle["sources"]:
        if not exact(source,SOURCE_FIELDS): return None,"INVALID_SOURCE_RECORD_SCHEMA"
        sid=source["source_id"]
        if not nonempty(sid) or sid in indexed: return None,"DUPLICATE_OR_INVALID_SOURCE_ID"
        allowed=policy.get(sid)
        if allowed is None: return None,"UNTRUSTED_SOURCE_ID"
        if source["authority"] != allowed["authority"] or source["url"] != allowed["url"]: return None,"SOURCE_IDENTITY_NOT_ALLOWLISTED"
        if type(source["http_status"]) is not int or source["http_status"] != 200: return None,"SOURCE_FETCH_NOT_SUCCESSFUL"
        retrieved=valid_date(source["retrieved_at"])
        if retrieved is None or retrieved > as_of: return None,"INVALID_SOURCE_RETRIEVAL_DATE"
        if (as_of-retrieved).days > job["max_source_age_days"]: return None,"STALE_SOURCE_SNAPSHOT"
        body=source["snapshot"]
        if not exact(body,{"subject","facts"}) or body["subject"] != job["subject"]: return None,"SOURCE_CONTENT_SUBJECT_MISMATCH"
        if not isinstance(body["facts"],dict) or not body["facts"] or any(not nonempty(k) or not nonempty(v) for k,v in body["facts"].items()): return None,"INVALID_SOURCE_FACTS"
        if not isinstance(source["snapshot_sha256"],str) or HEX64.fullmatch(source["snapshot_sha256"]) is None or source["snapshot_sha256"] != digest(body): return None,"SOURCE_CONTENT_DIGEST_MISMATCH"
        indexed[sid]=source
    return indexed,None


def validate_history(job, submission, history):
    if not exact(history,HISTORY_FIELDS) or history.get("schema") != HISTORY_SCHEMA: return "INVALID_NORMALIZED_ACP_HISTORY"
    if (type(history["chain_id"]) is not int or history["chain_id"] != job["chain_id"] or
        not isinstance(history["job_id"],str) or history["job_id"] != job["job_id"] or
        not isinstance(history["buyer"],str) or history["buyer"].lower() != job["buyer"].lower() or
        not isinstance(history["provider"],str) or history["provider"].lower() != job["provider"].lower() or
        not isinstance(history["evaluator"],str) or history["evaluator"].lower() != job["evaluator"].lower()): return "ACP_JOB_PARTICIPANT_OR_IDENTITY_MISMATCH"
    if history["status"] != "SUBMITTED": return "ACP_JOB_NOT_IN_SUBMITTED_STATE"
    if history["event_types"] != EXPECTED_EVENTS: return "ACP_LIFECYCLE_ORDER_OR_COMPLETENESS_INVALID"
    if history["requirement_digest"] != digest(job): return "ACP_REQUIREMENT_NOT_BOUND_TO_JOB_CONTRACT"
    if history["budget_amount"] != job["budget_amount"] or history["funded_amount"] != job["budget_amount"]: return "ACP_BUDGET_OR_FUNDING_MISMATCH"
    if history["submitted_deliverable_digest"] != digest(submission): return "ACP_SUBMISSION_BYTES_NOT_BOUND_TO_HISTORY"
    return None


def evaluate(job, submission, source_bundle, history, custody):
    """Evaluate one submitted job; only caller-authenticated inputs can be trusted."""
    try:
        error=validate_job(job)
        if error: return hold(error,job,submission,source_bundle,history)
        if not exact(submission,SUBMISSION_FIELDS) or submission.get("schema") != SUBMISSION_SCHEMA: return hold("INVALID_SUBMISSION_SCHEMA",job,submission,source_bundle,history)
        for field in ("chain_id","job_id","buyer","provider","subject","as_of_date"):
            actual, expected = submission[field], job[field]
            mismatch = (not isinstance(actual,str) or actual.lower()!=expected.lower()) if field in ("buyer","provider") else actual!=expected
            if mismatch: return hold("SUBMISSION_JOB_BINDING_MISMATCH",job,submission,source_bundle,history)
        if not nonempty(submission["executive_summary"]) or len(submission["executive_summary"])>8000: return hold("MISSING_OR_INVALID_EXECUTIVE_SUMMARY",job,submission,source_bundle,history)
        if not isinstance(submission["limitations"],list) or not submission["limitations"] or any(not nonempty(x) for x in submission["limitations"]): return hold("MISSING_OR_INVALID_LIMITATIONS",job,submission,source_bundle,history)
        sections=submission["sections"]
        if not isinstance(sections,list) or any(not nonempty(x) for x in sections) or len(set(sections))!=len(sections): return hold("INVALID_SUBMISSION_SECTIONS",job,submission,source_bundle,history)
        missing_sections=sorted(set(job["required_sections"])-set(sections))
        claims=submission["claims"]
        if not isinstance(claims,list) or any(not exact(x,CLAIM_FIELDS) for x in claims): return hold("INVALID_SUBMISSION_CLAIMS",job,submission,source_bundle,history)
        by_id={}
        for claim in claims:
            if not nonempty(claim["claim_id"]) or claim["claim_id"] in by_id: return hold("DUPLICATE_OR_INVALID_SUBMISSION_CLAIM",job,submission,source_bundle,history)
            by_id[claim["claim_id"]]=claim
        required={x["claim_id"] for x in job["claim_requirements"]}
        if set(by_id)-required: return hold("UNREQUESTED_MATERIAL_CLAIM_PRESENT",job,submission,source_bundle,history)
        source_index,error=validate_sources(job,source_bundle)
        if error: return hold(error,job,submission,source_bundle,history)
        error=validate_history(job,submission,history)
        if error: return hold(error,job,submission,source_bundle,history)
        if not exact(custody,CUSTODY_FIELDS) or custody.get("schema") != CUSTODY_SCHEMA: return hold("INVALID_BUYER_SIDE_CUSTODY",job,submission,source_bundle,history)
        if custody["status"]!="CALLER_VERIFIED" or custody["job_digest"]!=digest(job) or custody["history_digest"]!=digest(history) or custody["source_bundle_digest"]!=digest(source_bundle): return hold("UNVERIFIED_OR_UNBOUND_BUYER_SIDE_CUSTODY",job,submission,source_bundle,history)
        claim_results=[]; holds=[]; contradictions=[]
        for req in job["claim_requirements"]:
            cid=req["claim_id"]; claim=by_id.get(cid)
            if claim is None:
                claim_results.append({"claim_id":cid,"outcome":"MISSING","evidence_ids":[]}); holds.append("MISSING_REQUIRED_CLAIM:"+cid); continue
            refs=claim["evidence_ids"]
            if not isinstance(refs,list) or any(not nonempty(x) for x in refs) or len(set(refs))!=len(refs):
                claim_results.append({"claim_id":cid,"outcome":"INVALID_EVIDENCE_REFERENCES","evidence_ids":[]}); holds.append("INVALID_EVIDENCE_REFERENCES:"+cid); continue
            if len(refs)<req["minimum_sources"]:
                claim_results.append({"claim_id":cid,"outcome":"INSUFFICIENT_EVIDENCE","evidence_ids":refs}); holds.append("INSUFFICIENT_EVIDENCE_SOURCES:"+cid); continue
            invalid=False
            for ref in refs:
                source=source_index.get(ref)
                if source is None or source["authority"] not in req["accepted_authorities"] or not nonempty(source["snapshot"]["facts"].get(cid)):
                    invalid=True; break
            if invalid:
                claim_results.append({"claim_id":cid,"outcome":"UNVERIFIED_EVIDENCE","evidence_ids":refs}); holds.append("UNVERIFIED_EVIDENCE_REFERENCE:"+cid); continue
            # Cross-check every independently collected allowlisted source for this claim,
            # not only the references selected by the seller. This prevents cherry-picking.
            independent_values=[source["snapshot"]["facts"][cid] for source in source_index.values()
                                if source["authority"] in req["accepted_authorities"] and cid in source["snapshot"]["facts"]]
            if len(independent_values)<req["minimum_sources"]:
                claim_results.append({"claim_id":cid,"outcome":"INSUFFICIENT_INDEPENDENT_SOURCES","evidence_ids":refs}); holds.append("INSUFFICIENT_INDEPENDENT_SOURCES:"+cid); continue
            if len(set(independent_values))!=1:
                claim_results.append({"claim_id":cid,"outcome":"SOURCE_CONFLICT","evidence_ids":refs}); holds.append("TRUSTED_SOURCE_CONFLICT:"+cid); continue
            if not nonempty(claim["value"]):
                claim_results.append({"claim_id":cid,"outcome":"INVALID_CLAIM_VALUE","evidence_ids":refs}); holds.append("INVALID_CLAIM_VALUE:"+cid); continue
            if claim["value"]!=independent_values[0]:
                claim_results.append({"claim_id":cid,"outcome":"CONTRADICTED","evidence_ids":refs,"source_value":independent_values[0],"submitted_value":claim["value"]}); contradictions.append("CLAIM_CONTRADICTED_BY_TRUSTED_SOURCE:"+cid)
            else: claim_results.append({"claim_id":cid,"outcome":"SUPPORTED","evidence_ids":refs,"source_value":independent_values[0]})
        counts={"required_sections":len(job["required_sections"]),"present_required_sections":len(job["required_sections"])-len(missing_sections),"required_claims":len(job["claim_requirements"]),"present_required_claims":len(required.intersection(by_id))}
        holds.extend("MISSING_REQUIRED_SECTION:"+x for x in missing_sections)
        if contradictions: return result("REJECT",contradictions,job,submission,source_bundle,history,claim_results,counts)
        if holds: return result("HOLD",holds,job,submission,source_bundle,history,claim_results,counts)
        return result("ACCEPT",["ACP_SUBMISSION_BOUND_TO_BUYER_JOB","ALL_REQUIRED_REPORT_SECTIONS_PRESENT","ALL_REQUIRED_CLAIMS_CORROBORATED_BY_ALLOWLISTED_SOURCES","BUYER_SIDE_CUSTODY_DIGESTS_MATCH"],job,submission,source_bundle,history,claim_results,counts)
    except (KeyError,TypeError,ValueError,UnicodeError,OverflowError):
        return hold("MALFORMED_OR_NON_CANONICAL_INPUT",job,submission,source_bundle,history)


def _source(sid, authority, url, subject, facts):
    body={"subject":subject,"facts":facts}
    return {"source_id":sid,"authority":authority,"url":url,"retrieved_at":"2026-12-02","http_status":200,"snapshot":body,"snapshot_sha256":digest(body)}


def demo_bundle(case="correct"):
    """Construct a fictional, reproducible corporate due-diligence example."""
    if case not in {"correct","incorrect","incomplete"}: raise ValueError("unknown demo case")
    buyer,provider,evaluator="0x"+"1"*40,"0x"+"2"*40,"0x"+"3"*40
    subject="Northstar Holdings Ltd (synthetic demonstration entity)"
    policies=[
      ("registry-001","companies_registry","https://registry.example.test/company/001"),
      ("ownership-001","beneficial_ownership_register","https://ownership.example.test/company/001"),
      ("sanctions-001","sanctions_registry","https://sanctions.example.test/search/001"),
      ("court-001","court_registry","https://courts.example.test/company/001"),
      ("accounts-001","audited_financial_statement","https://filings.example.test/company/001/2025")]
    requirements=[
      ("incorporation_status","identity","companies_registry","registry-001"),
      ("ultimate_beneficial_owner","ownership","beneficial_ownership_register","ownership-001"),
      ("sanctions_status","sanctions","sanctions_registry","sanctions-001"),
      ("material_litigation","litigation","court_registry","court-001"),
      ("latest_fiscal_year_revenue","financials","audited_financial_statement","accounts-001")]
    job={"schema":JOB_SCHEMA,"chain_id":84532,"job_id":"90001","buyer":buyer,"provider":provider,"evaluator":evaluator,"offering":"corporateDueDiligence","subject":subject,"as_of_date":"2026-12-03","max_source_age_days":90,"budget_amount":"0.01","required_sections":["identity","ownership","sanctions","litigation","financials"],"required_report_fields":["executive_summary","limitations","as_of_date"],"claim_requirements":[{"claim_id":c,"section":s,"accepted_authorities":[a],"minimum_sources":1} for c,s,a,_ in requirements],"source_allowlist":[{"source_id":sid,"authority":auth,"url":url} for sid,auth,url in policies]}
    facts=[{"incorporation_status":"ACTIVE"},{"ultimate_beneficial_owner":"Avery Quinn"},{"sanctions_status":"NO_MATCH"},{"material_litigation":"NONE_FOUND"},{"latest_fiscal_year_revenue":"12500000 GBP"}]
    sources={"schema":SOURCE_SCHEMA,"subject":subject,"as_of_date":job["as_of_date"],"sources":[_source(sid,auth,url,subject,fact) for (sid,auth,url),fact in zip(policies,facts)]}
    claims=[{"claim_id":cid,"value":next(iter(fact.values())),"evidence_ids":[sid]} for (cid,_,_,sid),fact in zip(requirements,facts)]
    sections=list(job["required_sections"])
    if case=="incorrect": claims[2]["value"]="MATCH"
    if case=="incomplete": sections.remove("litigation"); claims=[x for x in claims if x["claim_id"]!="material_litigation"]
    submission={"schema":SUBMISSION_SCHEMA,"chain_id":job["chain_id"],"job_id":job["job_id"],"buyer":buyer,"provider":provider,"subject":subject,"as_of_date":job["as_of_date"],"sections":sections,"executive_summary":"Synthetic due-diligence report covering identity, ownership, sanctions, litigation and financial statements.","limitations":["Synthetic fixture only; no real company or external registry was queried."],"claims":claims}
    history={"schema":HISTORY_SCHEMA,"chain_id":job["chain_id"],"job_id":job["job_id"],"buyer":buyer,"provider":provider,"evaluator":evaluator,"status":"SUBMITTED","event_types":list(EXPECTED_EVENTS),"requirement_digest":digest(job),"budget_amount":job["budget_amount"],"funded_amount":job["budget_amount"],"submitted_deliverable_digest":digest(submission)}
    custody={"schema":CUSTODY_SCHEMA,"status":"CALLER_VERIFIED","job_digest":digest(job),"history_digest":digest(history),"source_bundle_digest":digest(sources)}
    return job,submission,sources,history,custody


def run_demo():
    expected={"correct":"ACCEPT","incorrect":"REJECT","incomplete":"HOLD"}; cases={}
    for name,decision in expected.items():
        r=evaluate(*demo_bundle(name)); cases[name]={"expected":decision,"actual":r["recommendation"],"pass":r["recommendation"]==decision,"reasons":r["reasons"],"claim_results":r["claim_results"],"completeness":r["completeness"],"automatic_settlement_authorized":r["automatic_settlement_authorized"],"free_text_semantics_verified":r["free_text_semantics_verified"]}
    return {"classification":"CONSTRUCTED_DEMONSTRATION_ONLY","cases":cases,"all_cases_pass":all(x["pass"] for x in cases.values())}


def read_json(path):
    raw=path.read_bytes()
    if len(raw)>2_000_000: raise ValueError("input exceeds 2 MB")
    def pairs(items):
        out={}
        for k,v in items:
            if k in out: raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda x: (_ for _ in ()).throw(ValueError("invalid JSON constant")))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo",action="store_true",help="run the correct, incorrect and incomplete synthetic cases")
    for name in ("job","submission","sources","history","custody"): parser.add_argument("--"+name,type=Path)
    args=parser.parse_args(argv)
    try:
        if args.demo:
            report=run_demo(); print(json.dumps(report,sort_keys=True,indent=2)); return 0 if report["all_cases_pass"] else 1
        paths=[getattr(args,n) for n in ("job","submission","sources","history","custody")]
        if any(x is None for x in paths): parser.error("provide --demo or all of --job --submission --sources --history --custody")
        report=evaluate(*(read_json(p) for p in paths)); print(json.dumps(report,sort_keys=True,indent=2)); return 0
    except (OSError,UnicodeError,ValueError,TypeError) as exc:
        print("ACP FULFILLMENT EVALUATOR FAILED CLOSED: "+str(exc)[:300],file=sys.stderr); return 2

if __name__=="__main__": raise SystemExit(main())
