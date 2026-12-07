"""Compare a purchased supply claim to the frozen listing observation, never clear listing."""
import argparse
import hashlib
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
from .mission01_live_listing import TOKEN_MINT, TOKEN_PROGRAM, _json_bytes, _decode_mint_account

def compare(response_path, preparation_dir):
    memo = {"schema":"falsum.mission01.supply-evaluation.v1",
            "decision":"REVIEW","status":"HOLD_REFERENCE_UNAVAILABLE_OR_INVALID",
            "listing_authorized":False,"security_clearance":False,
            "provider_freshness_verified":False,"same_slot_verified":False,
            "automatic_action_authorized":False,"mission_complete":False}
    try:
        root=Path(preparation_dir)
        inventory=json.loads((root/"preparation-inventory.json").read_bytes())
        files={entry["name"]:entry for entry in inventory["files"]}
        def read(name):
            raw=(root/name).read_bytes()
            row=files[name]
            if len(raw)!=row["bytes"] or hashlib.sha256(raw).hexdigest()!=row["sha256"]:
                raise ValueError("preparation digest mismatch")
            return raw
        envelope=json.loads(read("listing-decision-memo.json"))
        original=envelope["memo"]
        if hashlib.sha256(_json_bytes(original)).hexdigest()!=envelope["memo_sha256"]:
            raise ValueError("memo digest mismatch")
        reference=original["independent_reference"]
        if reference["mint"]!=TOKEN_MINT or reference["token_program"]!=TOKEN_PROGRAM or reference["network"]!="solana-mainnet":
            raise ValueError("reference scope")
        sources=reference["sources"]
        names=["onchain-supply.rpc.json","onchain-mint.rpc.json","onchain-mint-independent.rpc.json"]
        for i,name in enumerate(names):
            raw=read(name)
            if hashlib.sha256(raw).hexdigest()!=sources[i]["response_sha256"]:
                raise ValueError("source digest mismatch")
        supply=json.loads(read(names[0]))["result"]
        account_a=_decode_mint_account({"raw":read(names[1])},"primary")
        account_b=_decode_mint_account({"raw":read(names[2])},"independent")
        stable=("owner","space","decimals","initialized","mint_authority","freeze_authority")
        if any(account_a[k]!=account_b[k] for k in stable):
            raise ValueError("conflicting stable mint evidence")
        value=supply["value"]
        slot=supply["context"]["slot"]
        units=value["amount"]
        if type(slot) is not int or slot<=0 or type(units) is not str or not units.isascii() or not units.isdigit() or len(units)>20 or value["decimals"]!=6:
            raise ValueError("invalid supply observation")
        if units!=reference["supply_observation"]["amount_base_units"] or slot!=reference["supply_observation"]["context_slot"]:
            raise ValueError("reference observation mismatch")
        observed=Decimal(units)/Decimal(1000000)
        memo.update(reference_mint=TOKEN_MINT,reference_slot=slot,reference_supply_whole_tokens=str(observed),
                    reference_supply_crosscheck=reference["supply_crosscheck"],reference_memo_sha256=envelope["memo_sha256"])
        raw=Path(response_path).read_bytes()
        memo["provider_projection_sha256"]=hashlib.sha256(raw).hexdigest()
        report=json.loads(raw,parse_float=Decimal,parse_int=Decimal,parse_constant=lambda _: None)
        obj=report.get("result",report) if isinstance(report,dict) else None
        if not isinstance(obj,dict) or "total_supply" not in obj:
            memo["status"]="HOLD_MISSING_SUPPLY"
        else:
            claimed=obj["total_supply"]
            if type(claimed) is not Decimal or not claimed.is_finite() or claimed<0 or claimed>Decimal("18446744073709551615")/Decimal(1000000):
                memo["status"]="HOLD_INVALID_SUPPLY"
            else:
                memo["provider_supply_whole_tokens"]=str(claimed)
                memo["difference_whole_tokens"]=str(claimed-observed)
                memo["status"]="MATCH_FROZEN_OBSERVATION_FRESHNESS_UNVERIFIED" if claimed==observed else "HOLD_TEMPORAL_OR_SCOPE_DIFFERENCE"
        memo["action"]="MANUAL_LISTING_REVIEW"
        memo["uncertainty"]="The live numeric field does not bind a slot or prove current supply; an exact match is only agreement with the frozen observation. Treasury, sanctions, audit and market integrity remain unverified."
    except (OSError,ValueError,TypeError,KeyError,IndexError,AttributeError,InvalidOperation,OverflowError):
        memo["action"]="OBTAIN_VALID_REFERENCE_BEFORE_REVIEW"
    return {"memo":memo,"memo_sha256":hashlib.sha256(_json_bytes(memo)).hexdigest(),"digest_scope":"LOCAL_INTEGRITY_ONLY"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--response",required=True)
    p.add_argument("--preparation",required=True)
    a=p.parse_args()
    print(json.dumps(compare(a.response,a.preparation),sort_keys=True,allow_nan=False))

if __name__=="__main__":
    main()
