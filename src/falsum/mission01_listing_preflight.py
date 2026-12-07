"""Exchange listing dependency preflight. No listing approval or chain writes."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys

from . import mission14_patch_triage as dependency
from . import phase5au_solana_anchor_evidence as anchor
from .agent_evidence_heartbeat import unique_pairs, invalid_constant

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
FIELDS = {"network", "candidate_contract", "treasury_wallet", "ecosystem",
          "package", "declared_version", "reference"}
MAX_INPUT = 8192
UNRESOLVED = ("DEPLOYED_DEPENDENCY_INVENTORY", "CONTRACT_AUTHENTICITY_AND_CODE_AUDIT",
              "TREASURY_OWNERSHIP_AND_BALANCES", "SANCTIONS_AND_COUNTERPARTY_SCREENING",
              "TOKEN_SUPPLY_AND_MARKET_INTEGRITY", "LIVE_LISTING_SPECIFIC_INTELLIGENCE")


def public_key(value):
    """Canonical base58 public-key syntax only; not proof of account existence."""
    if type(value) is not str or not 32 <= len(value) <= 44:
        return False
    n = 0
    for c in value:
        if c not in ALPHABET:
            return False
        n = n * 58 + ALPHABET.index(c)
    zeros = len(value) - len(value.lstrip("1"))
    return zeros + (n.bit_length() + 7) // 8 == 32


def canonical_bytes(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"),
                      allow_nan=False).encode("utf-8")


def envelope(memo):
    return {"memo": memo, "memo_sha256": hashlib.sha256(canonical_bytes(memo)).hexdigest(),
            "digest_scope": "CANONICAL_MEMO_LOCAL_INTEGRITY_ONLY",
            "signature_verified": False, "external_digest_anchor_verified": False}


def base_memo():
    return {"schema": "falsum.mission01.listing-preflight.v1",
            "decision": "REVIEW", "reason": "INVALID_OR_UNSUPPORTED_DECLARATION",
            "classification": "OPERATOR_DECLARED_DEPENDENCY_PRECHECK",
            "candidate": None, "source_authenticated": False,
            "dependency_applicability": "NOT_ESTABLISHED", "source_blobs": [],
            "unresolved_domains": list(UNRESOLVED),
            "deployed_inventory_authenticated": False,
            "contract_exists_verified": False, "treasury_verified": False,
            "sanctions_screened": False, "token_supply_verified": False,
            "listing_specific_paid_receipt": None, "new_paid_requests": 0,
            "additional_test_usdc_micro": "0", "total_due_diligence_cost": None,
            "live_intelligence": None, "live_intent_verified": False,
            "provider_availability_verified": False, "onchain_reference_frozen": False,
            "procurement_quote_micro_test_usdc": None,
            "listing_authorized": False, "payment_authorized": False,
            "automatic_action_authorized": False, "security_clearance": False,
            "mission_complete": False, "competition_eligibility_confirmed": False}


def preflight(raw, fetch=anchor.source_bytes):
    memo = base_memo()
    try:
        if type(raw) is not bytes or len(raw) > MAX_INPUT:
            return envelope(memo)
        case = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs,
                          parse_constant=invalid_constant)
        if type(case) is not dict or set(case) != FIELDS:
            return envelope(memo)
        if (case["network"] != "solana-mainnet"
                or not public_key(case["candidate_contract"])
                or not public_key(case["treasury_wallet"])
                or case["candidate_contract"] == case["treasury_wallet"]
                or (case["ecosystem"], case["package"]) != ("crates.io", "anchor-lang")
                or case["reference"] not in (anchor.ADVISORY, anchor.CVE)
                or anchor.exact_version(case["declared_version"]) is None):
            return envelope(memo)
        memo["candidate"] = case.copy()
        # A source-backed declaration check is not a deployed token audit.
        triage = dependency.triage({
            "ecosystem": case["ecosystem"], "package": case["package"],
            "reference": case["reference"], "installed_version": case["declared_version"],
            "candidate_version": case["declared_version"]}, fetch=fetch)
        if triage["source_authenticated"] is not True:
            memo["reason"] = "PINNED_SOURCE_UNAVAILABLE_OR_INVALID"
            return envelope(memo)
        applicability = triage["installed_applicability"]
        if applicability not in ("APPLICABLE", "INAPPLICABLE"):
            memo["reason"] = "DEPENDENCY_APPLICABILITY_UNRESOLVED"
            return envelope(memo)
        memo.update(source_authenticated=True,
                    source_blobs=triage["source_blobs"],
                    dependency_applicability=applicability,
                    reference_interval=triage["reference_interval"])
        if applicability == "APPLICABLE" and triage["installed_action"] == "BLOCK_AFFECTED_VERSION":
            memo.update(decision="REJECT_DECLARED_DEPENDENCY_PRECHECK",
                        reason="DECLARED_VERSION_IN_PINNED_AFFECTED_INTERVAL")
        else:
            memo["reason"] = "NO_APPLICABLE_FINDING_FOR_PINNED_ADVISORY_OTHER_DOMAINS_UNRESOLVED"
        return envelope(memo)
    except (ValueError, TypeError, KeyError, OSError, AttributeError, IndexError, OverflowError, RecursionError):
        return envelope(base_memo())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args(argv)
    try:
        result = preflight(sys.stdin.buffer.read(MAX_INPUT + 1))
    except OSError:
        result = envelope(base_memo())
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    # Process status only: no decision authorizes listing.
    return 0 if result["memo"]["source_authenticated"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
