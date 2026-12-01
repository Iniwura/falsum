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

def intent_readback():
    url="https://devnode.telegraphprotocol.com/engine/v1/intents"
    try:
        with urlopen(Request(url,headers={"User-Agent":"FALSUM-read-only/1.0","Accept":"application/json"}),timeout=15) as r:
            raw=r.read(4_000_001)
            m.require(r.status==200 and r.geturl()==url and len(raw)<=4_000_000,"unexpected Intent response")
        data=json.loads(raw)
        if isinstance(data,dict):
            data=data.get("intents",data.get("data",[]))
        m.require(isinstance(data,list),"unrecognized registry response shape")
        rows=[r for r in data if isinstance(r,dict) and r.get("intent_name",r.get("name"))=="CRYPTO_TRANSFER_VERIFY_GENERAL"]
        return {"status":"OBSERVED" if len(rows)==1 else "NOT_UNIQUELY_OBSERVED",
                "matching_records":len(rows),"record_keys":sorted(rows[0]) if len(rows)==1 else [],
                "onchain_usable_not_inferred":True}
    except (OSError,ValueError,TypeError,KeyError) as e:
        return {"status":"HOLD_UNVERIFIED","reason":type(e).__name__+": "+str(e)[:180]}

def discover():
    # The first supported transaction in the original 40-row recent finalized
    # System Program roster is used. Every examined row and exclusion is counted.
    # No assertion of representative sampling, provider score, or actual invoice.
    errors=Counter()
    discovery=[]
    for url in m.RPC_SOURCES:
        try:
            m.require(m.rpc(url,"getGenesisHash",[])==m.GENESIS,"wrong discovery chain")
            rows=m.rpc(url,"getSignaturesForAddress",[m.SYSTEM,{"limit":40,"commitment":"finalized"}])
            m.require(isinstance(rows,list) and 0<len(rows)<=40,"no bounded discovery roster")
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
    result={"classification":"PUBLIC_READ_ONLY_NATIVE_SOL_REPLAY","intent_registry":intent_readback(),**discover()}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["status"]=="VERIFIED_PUBLIC_TRANSFER_REPLAY" else 2
if __name__=="__main__":raise SystemExit(main())
