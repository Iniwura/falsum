"""Remote composite-action entry. Never authorizes payment or automated action."""
from __future__ import annotations
import os
from pathlib import Path
import re
import sys

# Isolated interpreter; import from the action's own immutable repository copy.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from falsum.solana_payment_evidence import verify_live

def decimal(name):
    value = os.environ.get(name, "")
    if not re.fullmatch(r"[1-9][0-9]{0,19}", value):
        raise ValueError("invalid decimal")
    return int(value)

def decision():
    try:
        claim = {
            "genesis_hash": os.environ["FALSUM_GENESIS"],
            "signature": os.environ["FALSUM_SIGNATURE"],
            "slot": decimal("FALSUM_SLOT"),
            "source": os.environ["FALSUM_SOURCE"],
            "destination": os.environ["FALSUM_DESTINATION"],
            "lamports": decimal("FALSUM_LAMPORTS"),
        }
        result = verify_live(claim)
        value = result.get("decision")
        if value in {"MATCHED_TRANSFER_EVIDENCE", "REJECT_CLAIM_MISMATCH"}:
            if result.get("public_rpc_fetch_performed") is True and result.get("two_observations_match") is True:
                return value
    except (ValueError, KeyError, OSError, TypeError):
        pass
    return "HOLD_UNVERIFIED"

def main():
    # Only fixed strings reach output/logs. No caller input or RPC payload echo.
    fields = {"decision": decision(), "review-required": "true",
              "payment-release-authorized": "false", "security-clearance": "false",
              "invoice-ownership-verified": "false", "replay-prevention-performed": "false",
              "telegraph-receipt-verified": "false", "automated-action-allowed": "false"}
    with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
        for key, value in fields.items():
            out.write(f"{key}={value}\n")
    print("FALSUM payment evidence: " + fields["decision"] + "; manual review required")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
