#!/usr/bin/env python3
"""Read-only reconciliation of Telegraph route IDs and registration IDs.

Inputs are public receipt metadata, not private credentials, and no calls to ask.
The archived owner-reported Anchor purchase remains separate from this live
registry readback. Current mappings cannot establish historical mappings alone.
"""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError

NODE="https://devnode.telegraphprotocol.com"
PAIRS={"302":"6204","9002":"6121","7441":"4424","76441":"4880","20260828":"6255",
       "4433":"6126","190069":"4664","78021":"5433","731002":"5298"}
INTENTS=("LLM_OUTPUT_EVALUATION_GENERAL","SECURITY_REVIEW_GENERAL","CRYPTO_PRICE_USD",
         "CURRENCY_EXCHANGE_CONVERT","SANCTIONS_SCREENING_MATCH_GENERAL")
SIGNAL="0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6"
RECEIPT="0x6e7bd620a4289fcf8080fc3aa788f45caf719ec1926d8496c92bba1c19831177"
ID_KEYS={"id","miner_id","registration_id","registrationid","registrationId","minerId","miner",
         "engine_id","engine_miner_id","provider_id","slug","name","intent_name","receipt_hash","signal_hash",
         "activation_status","verified"}
# Emit only paths to allowlisted scalar fields. Never publish endpoint URLs,
# credentials, payer addresses, source payloads or unbounded raw response.
def identifiers(obj,path="",depth=0):
    if depth>8:return []
    out=[]
    if isinstance(obj,dict):
        for k,v in obj.items():
            p=path+"."+k if path else k
            if k in ID_KEYS and type(v) in (str,int,bool) and len(str(v))<=150:
                out.append({"path":p,"value":v})
            elif isinstance(v,(dict,list)) and k not in {"result","answer","payload","query","request","response","yaml","auth","headers","endpoints"}:
                out.extend(identifiers(v,p,depth+1))
    elif isinstance(obj,list):
        for i,v in enumerate(obj[:2000]):out.extend(identifiers(v,f"{path}[{i}]",depth+1))
    return out

def fetch(path):
    url=NODE+path
    try:
        with urlopen(Request(url,headers={"Accept":"application/json","User-Agent":"FALSUM-read-only-identity-audit/1.0"}),timeout=20) as r:
            raw=r.read(8_000_001)
            if r.status!=200 or r.geturl()!=url or len(raw)>8_000_000:raise ValueError("invalid response")
        value=json.loads(raw)
        return value,{"status":200,"sha256":hashlib.sha256(raw).hexdigest(),"top_keys":sorted(value) if isinstance(value,dict) else None}
    except (OSError,ValueError,TypeError) as e:
        return None,{"status":e.code if isinstance(e,HTTPError) else None,"error":type(e).__name__}

def matching_objects(obj,depth=0):
    if depth>8:return []
    result=[]
    if isinstance(obj,dict):
        ids={str(v) for k,v in obj.items() if k in ID_KEYS and type(v) in (int,str)}
        if ids.intersection(PAIRS) or ids.intersection(PAIRS.values()):
            result.append({k:v for k,v in obj.items() if k in ID_KEYS and type(v) in (str,int,bool) and len(str(v))<=150})
        for k,v in obj.items():
            if k not in {"result","answer","payload","request","response","yaml","auth","headers","endpoints"} and isinstance(v,(dict,list)):
                result.extend(matching_objects(v,depth+1))
    elif isinstance(obj,list):
        for x in obj[:2000]:result.extend(matching_objects(x,depth+1))
    return result

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    records=[]
    for path in ["/api/miners"]+["/api/miners/"+r for r in PAIRS.values()]+["/engine/v1/intents/"+i+"/miners" for i in INTENTS]:
        v,meta=fetch(path)
        records.append({"path":path,**meta,"matching_objects":matching_objects(v)})
    signal,meta=fetch("/engine/v1/signal/"+SIGNAL)
    evidence={"path":"/engine/v1/signal/"+SIGNAL,**meta,"identifier_fields":identifiers(signal)[:150]}
    report={"classification":"PUBLIC_REGISTRY_IDENTITY_READBACK","observed_historical_pairs":PAIRS,"records":records,"historical_signal":evidence,
            "expected_receipt_hash":RECEIPT,"historical_mapping_proven":False,"cryptographic_receipt_verified":False,
            "network_ranking_use_proven":False,"paid_request_performed":False,
            "limitations":["Historical pair observations are supplied capture metadata, not registry proof.",
              "Current registry association is not proof it held at purchase time.",
              "Signal and receipt hash equality require authentic source bytes and protocol verification. No such proof inferred."]}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(report,sort_keys=True))
    return 0 if any(x["status"]==200 for x in records) else 2
if __name__=="__main__":raise SystemExit(main())
