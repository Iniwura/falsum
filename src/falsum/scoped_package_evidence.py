"""Scoped exact-version evidence assessment, not full security-answer grading."""
from __future__ import annotations
import math
from .phase5cv_adversarialeval_paid_replay import ADVISORY_ID, version_claims

def assess(result: object, *, expected_status: str, allowed_ids: set[str]) -> dict:
    """Trusted exact-version reference is supplied by the authenticated caller.

    Separate coarse verdict/count consistency from citation listing and
    narrative evaluation. Never claim semantic correctness or clearance.
    """
    out={"field_consistency":"HOLD","citation_listing":"NOT_ASSESSED",
         "version_claims":"NOT_ASSESSED","narrative":"NOT_ASSESSED",
         "full_answer_accepted":False,"security_clearance":False}
    if expected_status not in {"affected","unaffected"} or not isinstance(result,dict):
        return out
    verdict=result.get("verdict")
    count=result.get("vulnerability_count")
    if verdict not in {"Secure","Needs changes","Insecure"} or type(count) not in (int,float):
        return out
    if isinstance(count,float) and (not math.isfinite(count) or not count.is_integer()):
        return out
    if count<0:
        return out
    valid=((verdict in {"Needs changes","Insecure"} and count>=1) if expected_status=="affected"
           else (verdict=="Secure" and count==0))
    out["field_consistency"]="MATCH" if valid else "CONTRADICTION"
    issues=result.get("issues")
    summary=result.get("summary")
    if issues is None:issues=[]
    if summary is None:summary=""
    if not isinstance(issues,list) or any(not isinstance(x,str) for x in issues) or not isinstance(summary,str):
        out["citation_listing"]="MALFORMED"
        return out
    text=" ".join([*issues,summary])
    cited={i.upper() for i in ADVISORY_ID.findall(text)}
    if not cited:
        out["citation_listing"]="NO_RECOGNIZED_IDS"
    elif cited <= allowed_ids:
        out["citation_listing"]="ALL_RECOGNIZED_IDS_LISTED"
    else:
        out["citation_listing"]="UNLISTED_IDS_REQUIRE_REVIEW"
    out["version_claims"]="PRESENT_UNASSESSED" if version_claims(text) else "NONE_RECOGNIZED"
    return out
