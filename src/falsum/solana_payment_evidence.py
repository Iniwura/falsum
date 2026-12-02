"""Fail-closed, read-only Solana native payment evidence verification.

Scope: finalized mainnet-beta transactions containing exactly one direct
System Program transfer, optionally with Compute Budget instructions. This
is a receipt-evidence component, NOT an escrow release or payment authorizer.
The trusted caller supplies the expected transaction and payment terms.
No private key, wallet, paid API, signature creation or transaction submission.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import time

GENESIS = "5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d"
SYSTEM = "11111111111111111111111111111111"
COMPUTE = "ComputeBudget111111111111111111111111111111"
RPC_SOURCES = ("https://solana-rpc.publicnode.com", "https://api.mainnet.solana.com")
BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
MAX_LAMPORTS = 2**64 - 1
MAX_RESPONSE = 4_000_000

class EvidenceError(ValueError):
    pass

def require(condition: bool, message: str) -> None:
    if not condition:
        raise EvidenceError(message)

def base58_bytes(value: object, size: int) -> bytes:
    require(isinstance(value, str) and 1 <= len(value) <= 90, "invalid base58 field")
    n = 0
    for c in value:
        require(c in BASE58, "invalid base58 alphabet")
        n = n * 58 + BASE58.index(c)
    b = b"\0" * (len(value) - len(value.lstrip("1")))
    b += n.to_bytes((n.bit_length() + 7)//8, "big")
    require(len(b) == size, "invalid base58 byte length")
    return b

def uint(value: object, *, positive=False) -> int:
    require(type(value) is int and int(positive) <= value <= MAX_LAMPORTS, "invalid unsigned integer")
    return value

def exact_dict(value: object, keys: set[str]) -> dict:
    require(isinstance(value, dict) and set(value) == keys, "unexpected claim fields")
    return value

def normalized_claim(claim: object) -> dict:
    c = exact_dict(claim, {"genesis_hash","signature","slot","source","destination","lamports"})
    require(c["genesis_hash"] == GENESIS, "unsupported cluster")
    base58_bytes(c["signature"],64)
    base58_bytes(c["source"],32)
    base58_bytes(c["destination"],32)
    require(c["source"] != c["destination"],"self-transfer is not in scope")
    uint(c["slot"],positive=True)
    uint(c["lamports"],positive=True)
    return dict(c)

def rpc(url: str, method: str, params: list) -> Any:
    require(url in RPC_SOURCES, "unapproved RPC endpoint")
    require(method in {"getGenesisHash","getTransaction","getSignatureStatuses","getSignaturesForAddress","getSlot","getBlock"}, "unapproved RPC method")
    payload = json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params}).encode()
    for attempt in range(2):
        try:
            req = Request(url,data=payload,headers={"Content-Type":"application/json","User-Agent":"FALSUM-solana-evidence/1.0"})
            with urlopen(req,timeout=18) as response:
                require(response.status==200 and response.geturl()==url,"unexpected RPC HTTP response")
                limit = 16_000_000 if method == "getBlock" else MAX_RESPONSE
                raw = response.read(limit+1)
            require(len(raw)<=limit,"oversized RPC response")
            body = json.loads(raw)
            require(isinstance(body,dict) and body.get("jsonrpc")=="2.0" and body.get("id")==1 and not body.get("error") and "result" in body,
                    "RPC returned error or malformed response")
            return body["result"]
        except HTTPError as exc:
            if exc.code!=429 or attempt: raise
            try: wait=max(2,int(exc.headers.get("Retry-After","2")))
            except ValueError: wait=4
            require(wait<=20,"RPC cooldown exceeds limit")
            time.sleep(wait)
    raise EvidenceError("RPC attempt limit")

def observation(tx: object, signature: str, genesis: str) -> dict:
    """Extract one native SOL transfer only when full balance effects reconcile."""
    require(genesis==GENESIS,"RPC cluster mismatch")
    base58_bytes(signature,64)
    require(isinstance(tx,dict),"transaction missing")
    slot=uint(tx.get("slot"),positive=True)
    require(tx.get("version") in ("legacy",0),"unsupported transaction version")
    body=tx.get("transaction")
    meta=tx.get("meta")
    require(isinstance(body,dict) and isinstance(meta,dict),"transaction metadata missing")
    require("err" in meta and meta["err"] is None,"transaction failed or status missing")
    signatures=body.get("signatures")
    require(isinstance(signatures,list) and signatures and signatures[0]==signature,"signature mismatch")
    for sig in signatures: base58_bytes(sig,64)
    msg=body.get("message")
    require(isinstance(msg,dict),"message missing")
    base58_bytes(msg.get("recentBlockhash"),32)
    keys=msg.get("accountKeys")
    require(isinstance(keys,list) and 2<=len(keys)<=64,"invalid account keys")
    by_address={}
    for k in keys:
        require(isinstance(k,dict) and type(k.get("signer")) is bool and type(k.get("writable")) is bool,"unparsed or malformed account")
        a=k.get("pubkey")
        base58_bytes(a,32)
        require(a not in by_address,"duplicate account key")
        by_address[a]=k
    addresses=list(by_address)
    require(sum(k["signer"] for k in keys)==len(signatures),"signature count inconsistent")
    payer=addresses[0]
    require(by_address[payer]["signer"] and by_address[payer]["writable"],"invalid fee payer")
    instructions=msg.get("instructions")
    require(isinstance(instructions,list) and 1<=len(instructions)<=10,"unsupported instruction count")
    transfers=[]
    for ins in instructions:
        require(isinstance(ins,dict),"invalid instruction")
        program=ins.get("programId")
        if program==COMPUTE:
            continue
        require(program==SYSTEM,"non-system instruction outside simple transfer scope")
        parsed=ins.get("parsed")
        require(isinstance(parsed,dict) and parsed.get("type")=="transfer","not direct native transfer")
        info=exact_dict(parsed.get("info"),{"source","destination","lamports"})
        src,dst=info["source"],info["destination"]
        base58_bytes(src,32);base58_bytes(dst,32)
        amt=uint(info["lamports"],positive=True)
        require(src!=dst and src in by_address and dst in by_address,"invalid transfer accounts")
        require(by_address[src]["signer"] and by_address[src]["writable"] and by_address[dst]["writable"],"transfer account privileges mismatch")
        transfers.append((src,dst,amt))
    require(len(transfers)==1,"exactly one transfer required")
    require("innerInstructions" in meta and meta["innerInstructions"]==[],"inner instruction recording absent or nonempty")
    # Native payment scope excludes all SPL balance changes. Metadata must be present.
    require(meta.get("preTokenBalances")==[] and meta.get("postTokenBalances")==[],"token-balance metadata absent or nonempty")
    src,dst,amt=transfers[0]
    pre,post=meta.get("preBalances"),meta.get("postBalances")
    require(isinstance(pre,list) and isinstance(post,list) and len(pre)==len(post)==len(keys),"balance metadata missing")
    fee=uint(meta.get("fee"))
    expected={a:0 for a in addresses}
    expected[src]-=amt
    expected[dst]+=amt
    expected[payer]-=fee
    for a,b,c in zip(addresses,pre,post):
        require(uint(c)-uint(b)==expected[a],"unexpected balance effect")
    return {"genesis_hash":genesis,"signature":signature,"slot":slot,"source":src,"destination":dst,
            "lamports":amt,"fee_lamports":fee,"fee_payer":payer,"recent_blockhash":msg["recentBlockhash"],
            "transaction_digest":hashlib.sha256(json.dumps(body,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()}

def fetch_observation(url: str, signature: str) -> dict:
    genesis=rpc(url,"getGenesisHash",[])
    require(genesis==GENESIS,"wrong RPC genesis")
    status=rpc(url,"getSignatureStatuses",[[signature],{"searchTransactionHistory":True}])
    require(isinstance(status,dict) and isinstance(status.get("value"),list) and len(status["value"])==1,"invalid status response")
    st=status["value"][0]
    require(isinstance(st,dict) and st.get("confirmationStatus")=="finalized" and "err" in st and st["err"] is None,"not finalized successful")
    tx=rpc(url,"getTransaction",[signature,{"commitment":"finalized","encoding":"jsonParsed","maxSupportedTransactionVersion":0}])
    obs=observation(tx,signature,genesis)
    require(st.get("slot")==obs["slot"],"status/transaction slot mismatch")
    return obs

def compare(claim: object, observations: object) -> dict:
    """Never authorize money movement, even when evidence matches."""
    base={"classification":"NATIVE_SOL_PAYMENT_EVIDENCE_ONLY","decision":"HOLD_UNVERIFIED",
          "security_clearance":False,"payment_release_authorized":False,
          "invoice_ownership_verified":False,"replay_prevention_performed":False,
          "telegraph_receipt_verified":False}
    try:
        c=normalized_claim(claim)
        require(isinstance(observations,dict) and set(observations)==set(RPC_SOURCES),"two configured RPC observations required")
        first,second=(observations[u] for u in RPC_SOURCES)
        require(isinstance(first,dict) and isinstance(second,dict) and first==second,"RPC disagreement")
        required=set(c)|{"fee_lamports","fee_payer","recent_blockhash","transaction_digest"}
        require(set(first)==required,"observation shape mismatch")
        # This function compares extracted evidence; it does not authenticate
        # caller-supplied objects. Only verify_live fetches both RPCs itself.
        for k in c:
            if first[k]!=c[k]:
                return {**base,"decision":"REJECT_CLAIM_MISMATCH","reason":k,"two_observations_match":True}
        return {**base,"decision":"MATCHED_TRANSFER_EVIDENCE","reason":"exact_claim_and_two_observations_match",
                "two_observations_match":True,"observed":first}
    except (EvidenceError,KeyError,TypeError,ValueError) as exc:
        return {**base,"reason":str(exc)[:200],"two_observations_match":False}

def verify_live(claim: object) -> dict:
    try:
        c=normalized_claim(claim)
        obs={url:fetch_observation(url,c["signature"]) for url in RPC_SOURCES}
        return {**compare(c,obs),"public_rpc_fetch_performed":True,"sources":list(RPC_SOURCES)}
    except (EvidenceError,OSError,KeyError,TypeError,ValueError) as exc:
        return {"classification":"NATIVE_SOL_PAYMENT_EVIDENCE_ONLY","decision":"HOLD_UNVERIFIED",
                "reason":str(exc)[:200],"security_clearance":False,"payment_release_authorized":False,
                "invoice_ownership_verified":False,"replay_prevention_performed":False,
                "telegraph_receipt_verified":False,"public_rpc_fetch_performed":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--claim",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    require(a.claim.is_file() and not a.claim.is_symlink() and a.claim.stat().st_size<=16000,"invalid claim file")
    result=verify_live(json.loads(a.claim.read_text(encoding="utf-8")))
    with a.out.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,sort_keys=True);f.write("\n")
    print(json.dumps(result,sort_keys=True))
    return 0 if result["decision"]=="MATCHED_TRANSFER_EVIDENCE" else 2

if __name__=="__main__": raise SystemExit(main())
