#!/usr/bin/env python3
"""Read-only independent public chain corroboration of recorded ACP job 83120.

Owner-reported digest inputs are compared against public logs; this does not
read owner bytes, establish independent customer adoption, or verify Telegraph
miner mapping. No wallet, paid RPC, signer, key, or transaction.
"""
from __future__ import annotations
import argparse
import json
import time
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

RPC = "https://mainnet.base.org"
OTHER = "https://base-rpc.publicnode.com"
CONTRACT = "0x238e541bfefd82238730d00a2208e5497f1832e0"
USDC = "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913"
BUYER = "0x811b2fc84d52683716973790f8470aadba44b9da"
PROVIDER = "0x012501f623e8a45c0de5716d1228d2b61f1b3a0c"
JOB = 83120
FIRST, LAST = 64615122, 64621122
START, END = 1796113400, 1796114600
DELIVERABLE = "0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb"
REASON = "0x2398c2cb4c4cf92e5a8d8e31aab0c1b44422ff3bbe34a0243ead31abc0a7b149"
TOPICS = {
    "funded": "0xe3fbcc1ea1bdc559ec7f0347efde7655e58b5f45a30b0e4470a583c3ef5496b3",
    "submitted": "0x80c17db79857f338a6a6df68a6883ecc0ce78e2202fe61ed979733573f40538e",
    "completed": "0x0fd54bd364fa9e67f17b091aefe930932c09fe7651cf5ad02c71a418f3341444",
    "released": "0x21d71db5be59bb9fa133895586b7404307dd33fb93b16db09dc6f1d9d7d231b0",
    "transfer": "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef",
}
def word(x): return "0x" + f"{x:064x}"
def addr(x): return "0x" + x[2:].zfill(64)
def need(condition, reason):
    if not condition: raise ValueError(reason)

def rpc(url, method, params):
    payload = json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode()
    for attempt in range(3):
        try:
            req = Request(url, data=payload, headers={"Content-Type":"application/json","User-Agent":"FALSUM-read-only/1.0"})
            with urlopen(req, timeout=20) as response:
                need(response.status == 200 and response.geturl() == url, "unexpected RPC response")
                raw = response.read(4_000_001)
                need(len(raw) <= 4_000_000, "oversize RPC response")
            body = json.loads(raw)
            need(body.get("id")==1 and not body.get("error") and body.get("result") is not None,
                 method + " RPC result unavailable")
            return body["result"]
        except HTTPError as exc:
            if exc.code != 429 or attempt == 2: raise
            try: delay = max(2, int(exc.headers.get("Retry-After","2")))
            except ValueError: delay = 4
            need(delay <= 30, "rate-limit cooldown exceeds budget")
            time.sleep(delay)
    raise ValueError("RPC attempt limit")

def block(url, n):
    b=rpc(url,"eth_getBlockByNumber",[hex(n) if isinstance(n,int) else n,False])
    return b

def event_matches(l, typ, participant, data):
    return (l.get("address","").lower()==CONTRACT and l.get("removed") is not True
            and [t.lower() for t in l.get("topics",[])]==[TOPICS[typ],word(JOB),addr(participant)]
            and l.get("data","").lower()==data)

def ordered(l): return int(l["blockNumber"],16), int(l["logIndex"],16)
def receipt(url,l):
    r=rpc(url,"eth_getTransactionReceipt",[l["transactionHash"]])
    need(r.get("status")=="0x1" and r.get("transactionHash")==l["transactionHash"] and r.get("blockHash")==l["blockHash"],"receipt identity or status mismatch")
    need(any(x.get("logIndex")==l["logIndex"] and x.get("address","").lower()==l["address"].lower()
             and x.get("topics")==l["topics"] and x.get("data")==l["data"] for x in r["logs"]), "event not present in receipt")
    return r

def outflows(r, sender):
    result=[]
    for l in r["logs"]:
        t=[v.lower() for v in l.get("topics",[])]
        if l.get("address","").lower()==USDC and l.get("removed") is not True and len(t)==3 and t[:2]==[TOPICS["transfer"],addr(sender)]:
            result.append({"to":"0x"+t[2][-40:],"raw":int(l["data"],16)})
    return result

def scan(url):
    need(int(rpc(url,"eth_chainId",[]),16)==8453,"wrong chain")
    for n,t in ((FIRST,START),(LAST,END)):
        b=block(url,n)
        need(int(b["number"],16)==n and int(b["timestamp"],16)==t, "pinned window mismatch")
    logs=[]
    for lo in range(FIRST,LAST+1,1000):
        logs.extend(rpc(url,"eth_getLogs",[{"address":CONTRACT,"fromBlock":hex(lo),"toBlock":hex(min(lo+999,LAST)),"topics":[None,word(JOB)]}]))
        time.sleep(1.25)
    print(json.dumps({"source":url,"job_logs":len(logs),"topic_counts":{t:sum(l.get("topics",[""])[0].lower()==v for l in logs) for t,v in TOPICS.items()}}),flush=True)
    found={}
    for typ,participant,data in (("funded",BUYER,word(10000)),("submitted",PROVIDER,DELIVERABLE),("completed",BUYER,REASON),("released",PROVIDER,word(9000))):
        candidates=[l for l in logs if event_matches(l,typ,participant,data)]
        need(len(candidates)==1,"expected one matching "+typ+" event")
        found[typ]=candidates[0]
    need(ordered(found["funded"])<ordered(found["submitted"])<ordered(found["completed"]),"chronology mismatch")
    need(found["completed"]["transactionHash"]==found["released"]["transactionHash"],"release transaction mismatch")
    return found

def check_receipts(url, events):
    need(int(rpc(url,"eth_chainId",[]),16)==8453,"wrong receipt chain")
    f,s,c=[receipt(url,events[t]) for t in ("funded","submitted","completed")]
    need(any(event_matches(l,"released",PROVIDER,word(9000)) for l in c["logs"]),"release absent")
    need(outflows(f,BUYER).count({"to":CONTRACT,"raw":10000})==1,"funding transfer mismatch")
    payouts=outflows(c,CONTRACT)
    need(payouts.count({"to":PROVIDER,"raw":9000})==1 and sum(p["raw"] for p in payouts)==10000,"payout mismatch")
    finalized=block(url,"finalized")
    final_number=int(finalized["number"],16)
    need(all(int(r["blockNumber"],16)<=final_number for r in (f,s,c)), "receipt not finalized according to RPC")
    # Verify receipts against canonical block hashes at the given heights.
    for r in (f,s,c):
        b=block(url,int(r["blockNumber"],16))
        need(b["hash"]==r["blockHash"],"receipt block not canonical")
    return {"fund_tx":f["transactionHash"],"submit_tx":s["transactionHash"],"complete_tx":c["transactionHash"],
            "fund_block_hash":f["blockHash"],"submit_block_hash":s["blockHash"],"complete_block_hash":c["blockHash"],
            "funded_raw":10000,"provider_raw":9000,"other_outflows":[p for p in payouts if p["to"]!=PROVIDER]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report={"classification":"LIVE_SELF_CONTROLLED","chain_id":8453,"job_id":JOB,
            "deliverable_digest_expected":DELIVERABLE,"completion_digest_expected":REASON,
            "owner_raw_bytes_read":False,"independent_customer_adoption":False,"miner_mapping_verified":False,
            "security_clearance":False,"chain_receipts_verified":False,"two_rpc_corroborated":False,"attempts":[]}
    events=None
    used=None
    for url in (RPC,OTHER):
        try:
            events=scan(url);used=url;break
        except (OSError,ValueError,KeyError,TypeError) as exc:
            report["attempts"].append({"source":url,"stage":"log_scan","failure":type(exc).__name__+": "+str(exc)[:240]})
    if events is not None:
        try:
            report["receipt_summary"]=check_receipts(used,events)
            report["receipt_source"]=used
            report["chain_receipts_verified"]=True
            other=OTHER if used==RPC else RPC
            try:
                second=check_receipts(other,events)
                need(second==report["receipt_summary"],"independent RPC result differs")
                report["two_rpc_corroborated"]=True
                report["second_receipt_source"]=other
            except (OSError,ValueError,KeyError,TypeError) as exc:
                report["attempts"].append({"source":other,"stage":"receipt_corroboration","failure":type(exc).__name__+": "+str(exc)[:240]})
        except (OSError,ValueError,KeyError,TypeError) as exc:
            report["attempts"].append({"source":used,"stage":"receipt_check","failure":type(exc).__name__+": "+str(exc)[:240]})
    report["status"]="VERIFIED" if report["chain_receipts_verified"] else "HOLD_UNVERIFIED"
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("x",encoding="utf-8") as f: json.dump(report,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(report,sort_keys=True),flush=True)
    return 0 if report["chain_receipts_verified"] else 2
if __name__=="__main__": raise SystemExit(main())
