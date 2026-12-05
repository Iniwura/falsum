"""Connect purchased Mission 14 evidence, authorized triage and reward simulation."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from .mission14_severity_triage import evaluate_response, load_reference


def _digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def load_authorized_target(path: str | Path) -> dict[str, Any]:
    target = json.loads(Path(path).read_text(encoding="utf-8"))
    if target.get("schema") != "falsum.mission14.authorized-review-target.v1":
        raise ValueError("unsupported target authorization")
    if target.get("cve_id") != "CVE-2023-25915":
        raise ValueError("target CVE mismatch")
    authorization = target.get("authorization")
    if not isinstance(authorization, dict) or authorization.get("mode") != "offline-review-only":
        raise ValueError("review-only authorization required")
    required = {"read-purchased-evidence", "triage-severity", "simulate-reward-decision"}
    if set(authorization.get("scope", [])) != required:
        raise ValueError("authorization scope mismatch")
    if set(authorization.get("excludes", [])) != {"exploit", "deploy", "trade", "payout", "automatic-remediation"}:
        raise ValueError("authorization exclusions mismatch")
    asset = target.get("asset")
    if not isinstance(asset, dict) or {
        "vendor", "product", "firmware_version", "firmware_cpe", "hardware_cpe"
    } != set(asset):
        raise ValueError("authorized target applicability fields missing")
    return target


def evaluate_target_applicability(target: dict[str, Any], reference: dict[str, Any]) -> dict[str, Any]:
    """Bind the review fixture to the NVD CPE configuration without claiming deployment."""
    asset = target.get("asset", {})
    nvd = reference.get("independent_sources", {}).get("nvd_primary", {})
    applicability = nvd.get("applicability", {})
    checks = {
        "vendor": asset.get("vendor") == "danfoss",
        "product": asset.get("product") == "ak-sm_800a",
        "firmware_cpe": asset.get("firmware_cpe") == "cpe:2.3:o:danfoss:ak-sm_800a_firmware:3.3:*:*:*:*:*:*:*",
        "firmware_interval": asset.get("firmware_version") == applicability.get("firmware_version_end_including") == "3.3",
        "hardware_cpe": asset.get("hardware_cpe") == applicability.get("hardware_cpe"),
    }
    applicable = all(checks.values())
    return {
        "source": applicability.get("source"),
        "checks": checks,
        "applicable": applicable,
        "verified": applicable,
        "authorized_fixture_only": target.get("asset_class") == "operator-controlled-review-fixture",
        "deployed_asset_presence_verified": False,
        "decision": "APPLICABLE_TO_AUTHORIZED_REVIEW_FIXTURE" if applicable else "HOLD_TARGET_APPLICABILITY",
    }


def _simulate_reward(evidence: dict[str, Any], applicability: dict[str, Any], severity: dict[str, Any]) -> dict[str, Any]:
    """Return a finding-dependent simulation; never authorizes a payout."""
    if not applicability["applicable"]:
        decision = "HOLD_TARGET_NOT_APPLICABLE"
        basis = "authorized target does not satisfy the NVD CPE applicability binding"
    elif severity.get("score_verified") is not True:
        decision = "HOLD_FINDING_NOT_VALIDATED"
        basis = "authoritative severity is not verified for the purchased finding"
    elif evidence.get("status") != "PAID_CAPTURE_COMPLETE":
        decision = "HOLD_NO_PAYOUT_CAPTURE_INCOMPLETE"
        basis = "validated applicability and severity are present, but the historical paid capture remains incomplete"
    elif severity.get("decision") == "PRIORITIZE_IMMEDIATE_REVIEW":
        decision = "SIMULATED_REWARD_ELIGIBLE"
        basis = "validated applicable finding with immediate-review severity"
    else:
        decision = "HOLD_FINDING_NOT_REWARDABLE"
        basis = "validated target does not meet the configured reward finding condition"
    return {
        "schema": "falsum.mission14.simulated-reward-decision.v1",
        "decision": decision,
        "amount_micro_test_usdc": "0",
        "basis": basis,
        "finding_validated": applicability["applicable"] and severity.get("score_verified") is True,
        "payout_authorized": False,
        "bounty_mutation": False,
    }


def run_connected_workflow(evidence: dict[str, Any], target: dict[str, Any], reference: dict[str, Any] | None = None) -> dict[str, Any]:
    if evidence.get("schema") != "falsum.mission14.paid-result-evidence.v1":
        raise ValueError("unexpected paid evidence")
    if evidence.get("status") != "HOLD_CAPTURE_INCOMPLETE":
        raise ValueError("historical capture status changed")
    paid = evidence.get("paid_response")
    settlement = evidence.get("settlement_verification")
    if not isinstance(paid, dict) or not isinstance(settlement, dict) or settlement.get("verified") is not True:
        raise ValueError("purchased evidence is not settled")
    if paid.get("actual_cost_micro_test_usdc") != "10000" or settlement.get("amount_micro_test_usdc") != "10000":
        raise ValueError("purchased cost mismatch")
    if target.get("cve_id") != evidence["target"]["cve_id"]:
        raise ValueError("authorized target does not match purchased evidence")
    reference = reference or load_reference()
    severity = evaluate_response({"cvss_base_score": paid.get("score")}, authority="NVD_PRIMARY", reference=reference)
    applicability = evaluate_target_applicability(target, reference)
    target_triage = {
        "target_id": target["target_id"],
        "cve_id": target["cve_id"],
        "authorization_verified": True,
        "scope": target["authorization"]["scope"],
        "applicability_verified": applicability["verified"],
        "triage_decision": "REVIEW_TARGET_DUE_TO_KEV" if applicability["applicable"] and severity.get("decision") == "PRIORITIZE_IMMEDIATE_REVIEW" else "HOLD_TARGET_TRIAGE",
        "automatic_action_authorized": False,
    }
    reward = _simulate_reward(evidence, applicability, severity)
    return {
        "schema": "falsum.mission14.connected-triage-workflow.v1",
        "purchased_evidence": {
            "transaction_hash": settlement["transaction_hash"],
            "signal_hash": paid["signal_hash"],
            "response_sha256": paid["response_sha256"],
            "amount_micro_test_usdc": paid["actual_cost_micro_test_usdc"],
            "settlement_verified": settlement["verified"],
            "capture_status": evidence["status"],
        },
        "severity_evaluation": severity,
        "target_applicability": applicability,
        "authorized_target_triage": target_triage,
        "simulated_reward": reward,
        "connected": True,
        "new_paid_request": False,
        "wallet_signature": False,
        "exploitation_performed": False,
        "deployment_performed": False,
        "security_clearance": False,
        "mission_complete": False,
        "target_digest": _digest(target),
        "limitations": ["The paid capture is settlement-verified but remains HOLD_CAPTURE_INCOMPLETE.", "The target applicability is verified only against the NVD CPE configuration for an offline review fixture; deployed asset presence is not verified.", "Reward logic is finding-dependent simulation only and cannot issue a payout or mutate a bounty."],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--target", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    result = run_connected_workflow(json.loads(args.evidence.read_text(encoding="utf-8")), load_authorized_target(args.target))
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"schema": result["schema"], "out": str(args.out), "connected": result["connected"], "triage": result["authorized_target_triage"]["triage_decision"], "reward": result["simulated_reward"]["decision"], "new_paid_request": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
