#!/usr/bin/env python3
"""Bounded public Solana read-only replay; no new payment and no real invoice."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
import time
from urllib.request import Request,urlopen
from falsum import solana_payment_evidence as m

# Convenience candidates from public Solana Explorer search results; not a
# random sample. First scan of 80 recent System Program rows found no supported
# transaction. Preserve that failure; do not relax the payment contract.
HISTORICAL = (
    "4zqJTGgSNPxo31mMmmA5o2cAErmZy7zkktaEQCEvx9P2VQM67AGQkRWmPpvCE5HjikTzQ1efYrw4fLbFeMU8RPng",
    "5HgJ6obWDkdMGXiRx8Dm9wLDJa4UHxAPjdRT3d9dnbhtD34GjsQA1xWdyAn4X99rqpNXBmYjofURqr7ED3uqenkm",
    "3KbWnsS7ErtwYPYjqgbB4N4Sd8okLCkoZQXzUtn4ZGMip9EnLXym4NiR8W8KRTFM82SzS8yLuXpw5YHUHhG1dJCk",
)

def node_get(url):
    with urlopen(Request(url,headers={"User-Agent":"FALSUM-read-only/1.0","Accept":"application/json"}),timeout=15) as r:
        raw=r.read(4_000_001)
        m.require(r.status==200 and r.geturl()==url and len(raw)<=4_000_000,"unexpected Intent response")
    return json.loads(raw)

def intent_readback():
    url="https://devnode.telegraphprotocol.com/engine/v1/intents"
    name="CRYPTO_TRANSFER_VERIFY_GENERAL"
    try:
        data=node_get(url)
        if isinstance(data,dict):
            data=data.get("intents",data.get("data",[]))
        m.require(isinstance(data,list),"unrecognized registry response shape")
        rows=[r for r in data if isinstance(r,dict) and r.get("intent_name",r.get("name"))==name]
        if len(rows)!=1:
            return {"status":"NOT_UNIQUELY_OBSERVED","matching_records":len(rows)}
        summary={"status":"OBSERVED","matching_records":1,
                 "lifecycle_state":rows[0].get("lifecycle_state"),
                 "lifecycle_reasons":rows[0].get("lifecycle_reasons"),
                 "miner_count":rows[0].get("miner_count")}
        try:
            detail=node_get(url+"/"+name)
            m.require(isinstance(detail,dict) and detail.get("intent_name")==name,"detail identity mismatch")
            req=detail.get("request");resp=detail.get("response")
            params=req.get("params") if isinstance(req,dict) else None
            fields=resp.get("fields") if isinstance(resp,dict) else None
            summary.update({"schema_complete":isinstance(params,list) and bool(params) and isinstance(fields,list) and bool(fields),
                            "request_params":params,"response_fields":fields,
                            "onchain":detail.get("onchain"),"evaluation":detail.get("evaluation")})
        except (OSError,ValueError,TypeError,KeyError) as e:
            summary["detail_failure"]=type(e).__name__+": "+str(e)[:180]
        return summary
    except (OSError,ValueError,TypeError,KeyError) as e:
        return {"status":"HOLD_UNVERIFIED","reason":type(e).__name__+": "+str(e)[:180]}

def discover():
    # First supported transaction in separately frozen historical convenience
    # roster. Preserve first scan failure in prior workflow; no representativeness
    # or provider-quality claim.
    errors=Counter()
    discovery=[]
    for url in m.RPC_SOURCES:
        try:
            m.require(m.rpc(url,"getGenesisHash",[])==m.GENESIS,"wrong discovery chain")
            rows=[{"signature":sig,"err":None} for sig in HISTORICAL]
            m.require(len(rows)==3,"historical candidate roster changed")
        except (OSError,ValueError,TypeError,KeyError) as e:
            errors[type(e).__name__+": "+str(e)[:120]]+=1;continue
        roster=[r.get("signature") for r in rows if isinstance(r,dict)]
        discovery.append({"source":url,"roster":roster,"examined":0})
        for row in rows:
            discovery[-1]["examined"]+=1
            if not isinstance(row,dict) or row.get("err") is not None:
                errors["unsuccessful_or_malformed_discovery_row"]+=1;continue
            sig=row.get("signature")
            try:
                obs=m.fetch_observation(url,sig)
                claim={k:obs[k] for k in ("genesis_hash","signature","slot","source","destination","lamports")}
                second=next(x for x in m.RPC_SOURCES if x!=url)
                other=m.fetch_observation(second,sig)
                result=m.compare(claim,{url:obs,second:other})
                if result["decision"]!="MATCHED_TRANSFER_EVIDENCE":
                    errors[result["reason"]]+=1;continue
                controls=[]
                # Same authenticated source, changed claim only.
                for key,value in (("lamports",claim["lamports"]+1),("slot",claim["slot"]+1),
                                  ("source",claim["destination"]),("destination",claim["source"]),
                                  ("genesis_hash","wrong-cluster")):
                    changed=dict(claim);changed[key]=value
                    # For address substitution, choose a distinct valid public key
                    # rather than accidentally testing only the self-transfer guard.
                    if key in ("source","destination"):
                        changed[key]=m.SYSTEM
                    check=m.compare(changed,{url:obs,second:other})
                    m.require(check["decision"]!="MATCHED_TRANSFER_EVIDENCE","mutated claim accepted")
                    controls.append({"changed_field":key,"decision":check["decision"],"reason":check["reason"]})
                unavailable=m.compare(claim,{url:obs})
                disagreement=m.compare(claim,{url:obs,second:{**other,"fee_lamports":other["fee_lamports"]+1}})
                m.require(unavailable["decision"]=="HOLD_UNVERIFIED" and disagreement["decision"]=="HOLD_UNVERIFIED","missing/disagreeing RPC accepted")
                return {"status":"VERIFIED_PUBLIC_TRANSFER_REPLAY","claim":claim,"observation":obs,
                        "sources":list(m.RPC_SOURCES),"result":result,"constructed_negative_controls":controls,
                        "missing_source":unavailable["decision"],"source_disagreement":disagreement["decision"],
                        "discovery":discovery,"exclusions":dict(errors),"real_payment_initiated":False,
                        "real_invoice_verified":False,"telegraph_paid_request_performed":False,
                        "live_provider_adoption":False}
            except (OSError,ValueError,TypeError,KeyError) as e:
                errors[type(e).__name__+": "+str(e)[:120]]+=1
            time.sleep(.15)
    return {"status":"HOLD_NO_SUPPORTED_PUBLIC_TRANSFER","discovery":discovery,"exclusions":dict(errors),
            "real_payment_initiated":False,"telegraph_paid_request_performed":False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    result={"classification":"PUBLIC_READ_ONLY_NATIVE_SOL_REPLAY","sample_method":"HISTORICAL_EXPLORER_CONVENIENCE_CANDIDATES","prior_recent_sample_failed":True,"intent_registry":intent_readback(),**discover()}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="VERIFIED_PUBLIC_TRANSFER_REPLAY" else 2
if __name__=="__main__":raise SystemExit(main())
