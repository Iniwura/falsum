"""Bounded Mission 14 source-backed dependency triage and optional paid replay."""
import argparse
import json
from pathlib import Path
import subprocess
from . import phase5au_solana_anchor_evidence as anchor

FIELDS = {"ecosystem", "package", "reference", "installed_version", "candidate_version"}
BOUNDS = ((1, 0, 0), (1, 0, 2))
RUNTIME = "https://github.com/Iniwura/falsum/actions/runs/45490186795"
ROOT = Path(__file__).resolve().parents[2]
BLOB = "6330f908c7aedcfb1fb335aee605939e843cebc6"
RECEIPT = "0x6e7bd620a4289fcf8080f63aa788f45caf719ec1926d8496c92bba1c19831177"


def triage(case, fetch=anchor.source_bytes):
    result = {
        "schema": "falsum.mission14.patch-triage.v1",
        "classification": "OPERATOR_DECLARED_DEPENDENCY",
        "status": "HOLD",
        "reason": "INVALID_OR_UNSUPPORTED_INPUT",
        "installed_action": "HOLD",
        "candidate_action": "HOLD",
        "source_authenticated": False,
        "historical_runtime_reference": None,
        "runtime_reexecuted": False,
        "telegraph_status": "HOLD_NOT_VERIFIED",
        "historical_purchase_replay_verified": False,
        "new_paid_request": False,
        "deployed_inventory_authenticated": False,
        "reward_review": "NOT_ESTABLISHED",
        "security_clearance": False,
        "automatic_remediation_authorized": False,
        "deployment_authorized": False,
        "payout_authorized": False,
        "mission_complete": False,
    }
    if type(case) is not dict or set(case) != FIELDS:
        return result
    if (case["ecosystem"], case["package"]) != ("crates.io", "anchor-lang"):
        return result
    if case["reference"] not in (anchor.ADVISORY, anchor.CVE):
        return result
    installed = anchor.exact_version(case["installed_version"])
    candidate = anchor.exact_version(case["candidate_version"])
    if installed is None or candidate is None:
        return result
    if candidate < installed:
        result["reason"] = "DOWNGRADE_OR_REVERSED_TRANSITION"
        return result
    try:
        evidence = anchor.audit(fetch=fetch)
        if (evidence["original_git_sources_verified"] != 3
                or evidence["original_test_definitions_verified"] != 4
                or evidence["source_bound_matches"] != 12):
            raise ValueError("incomplete pinned-source evidence")
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError):
        result["reason"] = "PINNED_SOURCE_UNAVAILABLE_OR_INVALID"
        return result
    result.update(source_authenticated=True, target=case.copy(),
                  source_blobs=[{"key": x["key"], "commit": x["commit"], "blob": x["blob"]}
                                for x in evidence["sources"]],
                  historical_runtime_reference=RUNTIME,
                  reference_interval={"introduced": "1.0.0", "fixed": "1.0.2"})
    def classify(v):
        return anchor.classify({"ecosystem": case["ecosystem"], "package": case["package"],
                                "reference": case["reference"], "version": v}, BOUNDS)
    installed_state = classify(case["installed_version"])
    candidate_state = classify(case["candidate_version"])
    result.update(installed_applicability=installed_state, candidate_applicability=candidate_state)
    if installed_state != "APPLICABLE":
        result["reason"] = "NO_APPLICABLE_FINDING_FOR_PINNED_ADVISORY"
        return result
    result.update(status="REVIEW_REQUIRED", installed_action="BLOCK_AFFECTED_VERSION",
                  reward_review="MANUAL_KNOWN_ADVISORY_REVIEW_ONLY")
    if candidate_state == "APPLICABLE":
        result.update(reason="CANDIDATE_STILL_AFFECTED", candidate_action="BLOCK_INSUFFICIENT_PATCH")
    elif candidate_state == "INAPPLICABLE" and candidate >= BOUNDS[1] and candidate > installed:
        result.update(reason="CANDIDATE_OUTSIDE_PINNED_AFFECTED_INTERVAL",
                      candidate_action="REVIEW_PATCH_CANDIDATE")
    else:
        result["reason"] = "CANDIDATE_NOT_ESTABLISHED"
    return result


def historical_support(result, capture, out):
    """Invoke existing exact-capture verifier; never consume a supplied verdict file."""
    target = result.get("target", {})
    if (result["source_authenticated"] is not True
            or target.get("installed_version") != "1.0.1"):
        result["telegraph_status"] = "HOLD_HISTORICAL_SCOPE_MISMATCH"
        return result
    try:
        proc = subprocess.run(
            ["node", str(ROOT / "scripts/mission10-cost-per-verified-answer.mjs"),
             str(capture), str(out)], cwd=ROOT, capture_output=True,
            timeout=150, check=True)
        if len(proc.stdout) > 1000000:
            raise ValueError("oversized replay output")
        replay = anchor.parse(proc.stdout)
        purchase = replay["purchase"]
        if not (replay["schema"] == "falsum.mission10.cost-report.v1"
                and replay["status"] == "HISTORICAL_PURCHASE_REPLAY_VERIFIED"
                and replay["classification"] == "LIVE_SELF_CONTROLLED_HISTORICAL_REPLAY"
                and replay["intent"] == "SECURITY_REVIEW_GENERAL"
                and replay["target"] == "anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc"
                and replay["evidence"]["advisory_git_blob"] == BLOB
                and replay["evidence"]["historical_transfer_corroborated"] is True
                and purchase["receipt_hash"] == RECEIPT
                and purchase["network"] == "eip155:84532"
                and purchase["currency"] == "TEST_USDC"
                and purchase["amount_micro"] == "10000"
                and purchase["decision"] == "REJECT"
                and replay["new_paid_request"] is False):
            raise ValueError("replay mismatch")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        result["telegraph_status"] = "HOLD_HISTORICAL_REPLAY_UNAVAILABLE_OR_INVALID"
        return result
    result.update(telegraph_status="HISTORICAL_REJECTED_REPORT_VERIFIED",
                  historical_purchase_replay_verified=True,
                  historical_purchase={"receipt_hash": RECEIPT, "network": "eip155:84532",
                                       "currency": "TEST_USDC", "amount_micro": "10000",
                                       "decision": "REJECT", "latency_ms": None,
                                       "same_purchase_as_mission10": True,
                                       "additional_cost_micro": "0",
                                       "candidate_version_review_purchased": False})
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in sorted(FIELDS):
        p.add_argument("--" + name.replace("_", "-"), required=True)
    p.add_argument("--capture", type=Path)
    p.add_argument("--replay-out", type=Path)
    args = vars(p.parse_args(argv))
    capture, out = args.pop("capture"), args.pop("replay_out")
    if (capture is None) != (out is None):
        p.error("--capture and --replay-out must be provided together")
    result = triage(args)
    if capture is not None:
        historical_support(result, capture, out)
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0 if (result["source_authenticated"] and
                 (capture is None or result["historical_purchase_replay_verified"])) else 2


if __name__ == "__main__":
    raise SystemExit(main())
