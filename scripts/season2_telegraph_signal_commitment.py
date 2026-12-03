#!/usr/bin/env python3
"""Verify the historical public Anchor signal commitment and testnet transfer.

Official serialization: https://anjoman.ai/docs/using/x402-inference
Use jq >=1.7 compact sorted JSON, lower-case wallet, HTML escapes, Keccak-256.
A matched public signal is not proof of truth, receipt signature or adoption.
No signing, private credentials, payment, or source payload publication.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path
from urllib.request import Request,urlopen
from Crypto.Hash import keccak

SIGNAL="0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6"
BODY_SHA="b0c41d9003eb7115fabd875ee40902abb0b81532e7276897c00d1a47a68cb91a"
TX="0x3e452d79b21e116daf3612458cdd61ed756b23a3337db057201f798e01161611"
RESULT="44e27ae2-c49c-4e38-bfb8-9b6f02d4a1db"
INTENT="SECURITY_REVIEW_GENERAL"
TARGET="Review anchor-lang 1.0.1 for GHSA-c6rc-8jpp-2fgc applicability"
TOKEN="0x036cbd53842c5426634e7929541ec2318f3dcf7e"
RECIPIENT="0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e"
TRANSFER="0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
RPCS=("https://sepolia.base.org","https://base-sepolia-rpc.publicnode.com")
NODE="https://devnode.telegraphprotocol.com"
def need(condition,reason):
    if not condition:raise ValueError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def k256(raw):
    return "0x"+keccak.new(digest_bits=256,data=raw).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"duplicate JSON key")
        out[k]=v
    return out
def parse(raw):
    return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
def get(url,data=None):
    request=Request(url,data=data,headers={"Content-Type":"application/json","Accept":"application/json","User-Agent":"FALSUM-read-only-signal/1.0"})
    with urlopen(request,timeout=25) as response:
        need(response.status==200 and response.geturl()==url,"unexpected HTTP response")
        raw=response.read(2_000_001)
    need(0<len(raw)<=2_000_000,"response outside size bound")
    return raw
def canonical(raw):
    # Match the documented jq -cjS and sed pipeline byte-for-byte.
    parse(raw)
    result=subprocess.run(["jq","-cjS",".payload | if .wallet_address then .wallet_address |= ascii_downcase else . end"],
                          input=raw,stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=True,timeout=10)
    return result.stdout.replace(b"<",b"\\u003c").replace(b">",b"\\u003e").replace(b"&",b"\\u0026")
def rpc(url,method,params):
    raw=get(url,json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode())
    obj=parse(raw)
    need(obj.get("id")==1 and obj.get("jsonrpc")=="2.0" and not obj.get("error") and obj.get("result") is not None,"invalid RPC response")
    return obj["result"]
def address(s):
    need(isinstance(s,str) and re.fullmatch(r"0x[0-9a-fA-F]{40}",s),"invalid address")
    return s.lower()
def topic(s):return "0x"+address(s)[2:].zfill(64)
def check_chain(url,payer):
    need(int(rpc(url,"eth_chainId",[]),16)==84532,"wrong chain")
    r=rpc(url,"eth_getTransactionReceipt",[TX])
    need(r.get("status")=="0x1" and r.get("transactionHash")==TX,"receipt not successful or wrong transaction")
    matches=[l for l in r["logs"] if l.get("address","").lower()==TOKEN and l.get("transactionHash")==TX
             and l.get("removed") is False and [x.lower() for x in l.get("topics",[])]==[TRANSFER,topic(payer),topic(RECIPIENT)]
             and int(l["data"],16)==10000]
    need(len(matches)==1,"expected one exact token transfer")
    block=rpc(url,"eth_getBlockByNumber",[r["blockNumber"],False])
    finalized=rpc(url,"eth_getBlockByNumber",["finalized",False])
    need(block["hash"]==r["blockHash"] and int(finalized["number"],16)>=int(r["blockNumber"],16),"not canonical finalized block")
    return {"transaction":TX,"block_hash":r["blockHash"],"block":int(r["blockNumber"],16),
            "log_index":int(matches[0]["logIndex"],16),"token":TOKEN,"raw_units":10000,"chain_id":84532}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    report={"classification":"LIVE_SELF_CONTROLLED_HISTORICAL_PUBLIC_SIGNAL","signal_hash":SIGNAL,
            "signal_commitment_verified":False,"receipt_hash_verified":False,"two_rpc_transfer_verified":False,
            "historical_registration_binding_verified":False,"security_clearance":False,
            "independent_adoption":False,"new_payment":False,"errors":[]}
    try:
        need(k256(b"")=="0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470","Keccak self-test failed")
        version=subprocess.check_output(["jq","--version"],text=True,timeout=5).strip()
        v=re.match(r"jq-(\d+)\.(\d+)",version)
        need(v and tuple(map(int,v.groups()))>=(1,7),"jq >=1.7 required")
        report["jq_version"]=version
        raw=get(NODE+"/engine/v1/signal/"+SIGNAL)
        report["body_sha256"]=sha(raw)
        need(report["body_sha256"]==BODY_SHA,"original recorded signal body digest differs")
        d=parse(raw);s=d["signal"];q=d["payload"];r=d["result"]
        need(d["signal_hash"]==s["signal_hash"]==r["signal_hash"]==SIGNAL,"signal reference mismatch")
        need(s["result_id"]==r["id"]==RESULT,"result ID mismatch")
        need(s["tx_hash"]==TX and s["intent_id"]==q["intent_id"]==INTENT,"transaction/Intent mismatch")
        need(str(s["subnet_id"])==str(q["subnet_id"])=="9002" and s["miner_slug"]==q["miner_slug"]=="txlens","routing metadata mismatch")
        payer=address(q["wallet_address"])
        need(address(s["wallet_address"])==payer,"wallet mismatch")
        expected="[intent] "+INTENT+" → "+json.dumps({"target":TARGET},ensure_ascii=False,separators=(",",":"))
        need(q["request"]==r["question"]["text"]==expected,"historical request mismatch")
        need(q["response"]==r["execution"]["result"],"committed response differs from execution result")
        canonical_bytes=canonical(raw)
        report["canonical_sha256"]=sha(canonical_bytes)
        report["canonical_length"]=len(canonical_bytes)
        report["computed_signal_hash"]=k256(canonical_bytes)
        need(report["computed_signal_hash"]==SIGNAL,"independent Keccak commitment mismatch")
        # Change committed request and response separately; ensure digest changes.
        controls=[]
        for field in ("request","response"):
            altered=json.loads(raw)
            altered["payload"][field]="constructed_negative_control"
            changed=canonical(json.dumps(altered,ensure_ascii=False).encode())
            need(k256(changed)!=SIGNAL,"mutation retained commitment")
            controls.append(field)
        report["mutated_commitment_rejected"]=controls
        report["signal_commitment_verified"]=True
        report["node_reported_verified"]=d.get("verification",{}).get("verified") is True
        chains={}
        for url in RPCS:
            try:chains[url]=check_chain(url,payer)
            except (OSError,ValueError,KeyError,TypeError) as e:report["errors"].append({"stage":"chain","source":url,"reason":str(e)[:180]})
        report["chain_sources"]=chains
        report["two_rpc_transfer_verified"]=len(chains)==2 and len({json.dumps(x,sort_keys=True) for x in chains.values()})==1
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        report["errors"].append({"stage":"signal","reason":str(e)[:180]})
    report["status"]="SIGNAL_AND_TRANSFER_CORROBORATED" if report["signal_commitment_verified"] and report["two_rpc_transfer_verified"] else "PARTIAL_OR_UNVERIFIED"
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(report,f,sort_keys=True,indent=2);f.write("\n")
    print(json.dumps(report,sort_keys=True))
    return 0 if report["status"]=="SIGNAL_AND_TRANSFER_CORROBORATED" else 2
if __name__=="__main__":raise SystemExit(main())
