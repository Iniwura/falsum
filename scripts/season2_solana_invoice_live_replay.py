#!/usr/bin/env python3
"""Replay one historical public transfer with synthetic invoice identifiers."""
import argparse
import json
from pathlib import Path
import sqlite3
from contextlib import closing
import tempfile
from falsum.solana_invoice_evidence import bind_for_review

CLAIM={"genesis_hash":"5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d",
       "signature":"4sr2NrbVWYGdigW9BCYDSavCv586cAwVvmrLKZJ5matRGTXbsxcYXdDdptBmzwTeV2eXtjAEUCSKFx2sXZbPFuNf",
       "slot":476291831,"source":"295Avbam4qGShBYK7E9H5Ldew4B3WyJGmgmXfiWdeeyV",
       "destination":"3zSXforjHgb3Jaw2C7kZ4sLvXpXDMKt3KjF93Hcgs2Gm","lamports":295000}
def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as t:
        db=Path(t)/"review.sqlite3"
        rows=[bind_for_review(db,invoice,CLAIM) for invoice in ("synthetic-A","synthetic-A","synthetic-B")]
        count=0
        if db.exists():
            with closing(sqlite3.connect(db)) as c:
                count=c.execute("SELECT COUNT(*) FROM payment_review_v1").fetchone()[0]
        success=([x["decision"] for x in rows]==["RECORDED_FOR_REVIEW","ALREADY_RECORDED_FOR_REVIEW","REJECT_TRANSACTION_REUSE"]
                 and count==1 and sum(x["new_binding_recorded"] for x in rows)==1
                 and all(x["review_required"] and not any(x[k] for k in ("payment_release_authorized","security_clearance","invoice_ownership_verified","automated_action_allowed")) for x in rows))
    out={"status":"PASS" if success else "HOLD_OR_FAILURE","results":rows,"persisted_bindings":count,
         "historical_public_transfer":True,"synthetic_invoice_ids":True,"real_invoice_verified":False,
         "database_ephemeral_test_only":True,"new_payment":False,"independent_adoption":False}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with a.out.open("x",encoding="utf-8") as f:json.dump(out,f,indent=2);f.write("\n")
    print(json.dumps(out,sort_keys=True))
    return 0 if success else 2
if __name__=="__main__":raise SystemExit(main())
