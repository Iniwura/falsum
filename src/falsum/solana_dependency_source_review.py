"""Exact-release source-only advisory review for npm and Cargo.

No install approval, package execution or reliance on provider answer text.
The empty-query result is bounded to the observed advisory snapshot.
"""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
import re
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request,urlopen

SYSTEMS={"npm":("npm","NPM"),"cargo":("crates.io","CARGO")}

def parse_target(target):
    m=re.fullmatch(r"pkg:(npm|cargo)/([A-Za-z0-9@_./-]+)@([A-Za-z0-9.+-]+)",target)
    if not m:raise ValueError("unsupported target")
    system,name,version=m.groups()
    if system=="cargo" and not re.fullmatch(r"[A-Za-z0-9_-]+",name):raise ValueError("invalid cargo name")
    if system=="npm" and not re.fullmatch(r"(?:@[a-z0-9_.-]+/)?[a-z0-9_.-]+",name):raise ValueError("invalid npm name")
    if any(x in {".",".."} for x in name.split("/")):raise ValueError("invalid name")
    return system,name,version

def retrieve(url,data=None,*,max_bytes=8_000_000):
    if type(max_bytes) is not int or not 1 <= max_bytes <= 32_000_000:
        raise ValueError("invalid response bound")
    try:
        req=Request(url,data=data,headers={"Accept":"application/json","Content-Type":"application/json","User-Agent":"FALSUM-source-review/1.0"})
        with urlopen(req,timeout=18) as r:
            if r.status!=200 or r.geturl()!=url:return None,{"error":"unexpected_http_response"}
            raw=r.read(max_bytes+1)
        if len(raw)>max_bytes:return None,{"error":"response_exceeds_bound","max_bytes":max_bytes}
        doc=json.loads(raw.decode("utf-8","strict"))
        return doc,{"http":200,"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw)}
    except HTTPError as e:return None,{"http":e.code}
    except (OSError,ValueError,TypeError) as e:return None,{"error":type(e).__name__}

def npm_publication_history(name, version, doc):
    """Registry timestamps corroborate historical publication, not availability."""
    if not isinstance(doc,dict) or doc.get("name",doc.get("_id"))!=name:
        return False
    if "_id" in doc and doc["_id"]!=name:
        return False
    times=doc.get("time")
    timestamp=times.get(version) if isinstance(times,dict) else None
    if not isinstance(timestamp,str):
        return False
    try:
        parsed=datetime.fromisoformat(timestamp.replace("Z","+00:00"))
        return parsed.tzinfo is not None and parsed <= datetime.now(timezone.utc)
    except ValueError:
        return False

def assess_snapshot(target,registry,osv,history=None):
    """Pure decision contract: never authorizes install or payment."""
    system,name,version=parse_target(target)
    eco,ds=SYSTEMS[system]
    out={"decision":"HOLD","reason":"source_unavailable","install_authorized":False,"security_clearance":False,"payment_release_authorized":False,
         "registry_exact_version":False,"explicit_historical_version":False,"npm_publication_history":False,"advisory_ids":[]}
    key=registry.get("versionKey") if isinstance(registry,dict) else None
    out["registry_exact_version"]=isinstance(key,dict) and key.get("system")==ds and key.get("name")==name and key.get("version")==version
    if not isinstance(osv,dict) or set(osv)-{"vulns","next_page_token","nextPageToken"} or osv.get("next_page_token") or osv.get("nextPageToken"):return {**out,"reason":"incomplete_or_invalid_query"}
    records=osv.get("vulns",[])
    if not isinstance(records,list):return {**out,"reason":"invalid_query_records"}
    ids=set()
    explicit=False
    for record in records:
        if not isinstance(record,dict) or not isinstance(record.get("id"),str) or not record["id"] or record.get("withdrawn"):
            return {**out,"reason":"invalid_or_withdrawn_advisory"}
        if record["id"] in ids:return {**out,"reason":"duplicate_advisory"}
        affected=record.get("affected")
        if not isinstance(affected,list):return {**out,"reason":"missing_affected"}
        matches=[a for a in affected if isinstance(a,dict) and isinstance(a.get("package"),dict) and a["package"].get("ecosystem")==eco and a["package"].get("name")==name]
        if not matches:return {**out,"reason":"advisory_target_unbound"}
        explicit=explicit or any(isinstance(a.get("versions"),list) and version in a["versions"] for a in matches)
        ids.add(record["id"])
    out["advisory_ids"]=sorted(ids)
    out["explicit_historical_version"]=explicit
    out["npm_publication_history"]=system=="npm" and npm_publication_history(name,version,history)
    if ids and (out["registry_exact_version"] or explicit or out["npm_publication_history"]):
        return {**out,"decision":"ADVISORIES_LISTED","reason":"exact_release_with_listed_advisories"}
    if not ids and out["registry_exact_version"]:
        return {**out,"decision":"NO_LISTED_ADVISORIES","reason":"exact_release_empty_query"}
    return {**out,"reason":"release_existence_unconfirmed"}

def review(target):
    system,name,version=parse_target(target)
    eco,ds=SYSTEMS[system]
    registry,rm=retrieve("https://api.deps.dev/v3/systems/"+ds+"/packages/"+quote(name,safe="")+"/versions/"+quote(version,safe=""))
    body=json.dumps({"package":{"name":name,"ecosystem":eco},"version":version},separators=(",",":")).encode()
    osv,om=retrieve("https://api.osv.dev/v1/query",body)
    history=None
    hm={"status":"not_needed"}
    baseline=assess_snapshot(target,registry,osv)
    if system=="npm" and baseline["decision"]=="HOLD" and baseline["advisory_ids"]:
        history_url="https://registry.npmjs.org/"+quote(name,safe="@")
        history,hm=retrieve(history_url)
        if hm.get("error")=="response_exceeds_bound":
            first=hm
            history,hm=retrieve(history_url,max_bytes=32_000_000)
            hm={**hm,"initial_attempt":first}
    return {**assess_snapshot(target,registry,osv,history),"deps_dev":rm,"osv":om,"npm_history_source":hm,"prior_policy_decision":baseline["decision"]}
