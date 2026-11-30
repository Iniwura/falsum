#!/usr/bin/env python3
"""Replay one published Truvian SECURITY_REVIEW_GENERAL application run.

The only live calls are GET of an existing memo and Truvian's free,
non-mutating POST /api/memo/verify. No new Telegraph ask or payment occurs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from falsum.phase5ce_truvian_memo_replay import (
    ReplayError,
    fetch_memo,
    parse_json,
    replay_one,
    verify_memo,
)

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_BLOB_SHA = "ab0d7d22a1f42d5a3794547eec07baf47656a4a0"


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ReplayError(message)


def git_head(root: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def git_blob_sha1(root: Path, relative: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(root), "rev-parse", f"HEAD:{relative}"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def verify_sources(root: Path, source: dict[str, Any]) -> dict[str, str]:
    need(git_head(root) == source["commit"], "Truvian source commit mismatch")
    blobs: dict[str, str] = {}
    for relative, expected in source["files"].items():
        actual = git_blob_sha1(root, relative)
        need(actual == expected, f"Truvian source blob mismatch: {relative}")
        blobs[relative] = actual

    server = (root / "src/shield/server.ts").read_text(encoding="utf-8")
    memo_source = (root / "src/shield/memo.ts").read_text(encoding="utf-8")
    preflight = (root / "src/shield/preflight.ts").read_text(encoding="utf-8")
    integration = (root / "docs/INTEGRATE.md").read_text(encoding="utf-8")
    limits = (root / "src/shield/public/docs/pages/limits.html").read_text(encoding="utf-8")

    need("app.get('/api/memo/:id'" in server, "Truvian memo GET route is absent")
    need("app.post('/api/memo/verify'" in server, "Truvian memo verification route is absent")
    need("Free, no Telegraph request." in server, "Truvian verify route is no longer documented as free")
    need("recomputes the digest" in memo_source, "Truvian memo verifier source changed")
    need("POST https://truvian.xyz/api/memo/verify" in integration and "free" in integration,
         "Truvian integration guide no longer documents free verification")
    need("const examined = notExamined(p.fields.summary, p.fields.issues);" in preflight,
         "Truvian preflight no longer checks whether the security response examined the target")
    need("rule: 'security.not_examined'" in preflight,
         "Truvian source no longer emits the pinned security.not_examined rule")
    need("test USDC" in limits and "Ethereum Sepolia" in limits,
         "Truvian public limits page no longer identifies Telegraph payments as test USDC")

    return blobs


def _find_step(steps: list[dict[str, Any]], name: str) -> dict[str, Any]:
    matches = [item for item in steps if type(item) is dict and item.get("step") == name]
    need(len(matches) == 1, f"expected exactly one run-log step: {name}")
    return matches[0]


def inspect_run_log(root: Path, protocol: dict[str, Any]) -> dict[str, Any]:
    raw = (root / protocol["external_app"]["run_log_path"]).read_bytes()
    need(hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
         == protocol["external_app"]["files"][protocol["external_app"]["run_log_path"]],
         "Truvian run-log Git blob changed")
    steps = parse_json(raw)
    need(type(steps) is list, "Truvian run log must be a JSON array")

    run_spec = protocol["run"]
    run_step = _find_step(steps, run_spec["step"])
    output = run_step.get("result", {}).get("output")
    need(type(output) is dict, "Truvian listing run has no output object")
    need(output.get("decision") == run_spec["app_decision"], "Truvian app decision changed")
    need(run_step.get("at") == run_spec["timestamp"], "Truvian run timestamp changed")
    run_args = run_step.get("result", {}).get("args")
    need(type(run_args) is dict, "Truvian listing run input is missing")
    for key, expected in run_spec["input"].items():
        need(run_args.get(key) == expected, f"Truvian listing input changed: {key}")

    network_step = _find_step(steps, run_spec["network_step"])
    network_output = network_step.get("result", {}).get("output")
    need(type(network_output) is dict, "Truvian session network observation is missing")
    need(network_output.get("network") == run_spec["network"], "Truvian session payment network label changed")

    findings = output.get("findings")
    need(type(findings) is list, "Truvian findings must be a list")
    matching_findings = [
        item for item in findings
        if type(item) is dict and item.get("rule") == run_spec["finding_rule"]
    ]
    need(len(matching_findings) == 1, "expected one security.not_examined finding")
    finding = matching_findings[0]
    need(finding.get("severity") == run_spec["finding_severity"],
         "Truvian security.not_examined severity changed")

    bought = output.get("bought")
    need(type(bought) is list, "Truvian bought list must be an array")
    security = [item for item in bought if type(item) is dict and item.get("fact") == "security"]
    need(len(security) == 1, "expected one security purchase")
    purchase = security[0]
    expected_purchase = run_spec["security_purchase"]
    need(purchase.get("intent") == expected_purchase["intent"], "security purchase Intent changed")
    need(purchase.get("ok") is True, "published security purchase did not succeed")
    need(purchase.get("miner") == expected_purchase["miner_name"], "security miner changed")
    need(round(float(purchase.get("cost_usd", -1)), 2) == expected_purchase["cost_usd"],
         "security purchase cost changed")
    need(purchase.get("signal") == expected_purchase["signal_hash"], "security signal hash changed")
    need(purchase.get("receipt") == expected_purchase["receipt_hash"], "security receipt hash changed")

    memo = output.get("memo")
    need(type(memo) is dict, "Truvian run did not publish a memo reference")
    expected_memo = run_spec["memo"]
    need(memo.get("id") == expected_memo["id"], "Truvian memo ID changed")
    need(memo.get("sha256") == expected_memo["sha256"], "Truvian memo digest changed")
    need(memo.get("signer", "").lower() == expected_memo["signer"].lower(),
         "Truvian memo signer changed")
    need(memo.get("signature") == expected_memo["signature"], "Truvian run-log signature changed")

    verify_step = _find_step(steps, run_spec["verification_step"]["step"])
    verify_output = verify_step.get("result", {}).get("output")
    need(type(verify_output) is dict, "Truvian memo verification output is missing")
    verification = verify_output.get("verification")
    need(type(verification) is dict, "Truvian verification result is missing")
    need(verification.get("signedByThisShield") is True,
         "Truvian run log did not verify its memo signature")
    need(verify_output.get("decision") == run_spec["app_decision"],
         "Truvian verification step and application decision disagree")
    need(verification.get("sha256") == expected_memo["sha256"],
         "Truvian run-log verification digest changed")
    need(verification.get("recoveredSigner", "").lower() == expected_memo["signer"].lower(),
         "Truvian run-log recovered signer changed")

    return {
        "timestamp": run_spec["timestamp"],
        "app_decision": output["decision"],
        "security_finding": {"rule": finding["rule"], "severity": finding["severity"]},
        "security_purchase": {
            "intent": purchase["intent"],
            "miner": purchase["miner"],
            "cost_usd": purchase["cost_usd"],
            "signal_hash_present": True,
            "receipt_hash_present": True,
        },
        "memo": {
            "id": memo["id"],
            "sha256": memo["sha256"],
            "signer": memo["signer"].lower(),
            "signature_present": True,
            "run_log_verification": True,
        },
        "session_network": network_output["network"],
    }


def replay(protocol_path: Path, truvian_root: Path) -> dict[str, Any]:
    protocol_raw = protocol_path.read_bytes()
    protocol_blob = hashlib.sha1(
        f"blob {len(protocol_raw)}\0".encode("ascii") + protocol_raw
    ).hexdigest()
    need(protocol_blob == PROTOCOL_BLOB_SHA, "frozen Truvian live-run protocol blob changed")
    protocol = parse_json(protocol_raw)
    need(type(protocol) is dict and protocol.get("status") == "FROZEN_TRUVIAN_EXTERNAL_SECURITY_RUN_REPLAY",
         "unexpected Truvian live-run protocol")

    source_blobs = verify_sources(truvian_root, protocol["external_app"])
    run_summary = inspect_run_log(truvian_root, protocol)

    memo_id = protocol["run"]["memo"]["id"]
    envelope = fetch_memo(memo_id)
    verification = verify_memo(envelope)
    memo = envelope["memo"]
    need(memo.get("kind") == "listing-review", "fetched Truvian memo kind changed")
    need(memo.get("decision") == protocol["run"]["app_decision"], "fetched Truvian memo decision changed")
    memo_input = memo.get("input")
    need(type(memo_input) is dict, "fetched Truvian memo input is missing")
    for key, expected in protocol["run"]["input"].items():
        need(memo_input.get(key) == expected, f"fetched Truvian memo input changed: {key}")
    need(verification.get("verified") is True, "FALSUM could not verify the existing Truvian memo signature")
    need(verification.get("sha256") == protocol["run"]["memo"]["sha256"],
         "FALSUM-computed memo digest differs from the published run log")
    need(verification.get("signer", "").lower() == protocol["run"]["memo"]["signer"].lower(),
         "FALSUM recovered a different Truvian signer")
    need(envelope.get("signature") == protocol["run"]["memo"]["signature"],
         "public memo signature differs from the pinned run log")

    purchases = memo.get("purchases")
    need(type(purchases) is list, "fetched Truvian memo purchases are missing")
    security = [item for item in purchases if type(item) is dict and item.get("key") == "security"]
    need(len(security) == 1, "fetched memo must contain exactly one security purchase")
    purchase = security[0]
    expected_purchase = protocol["run"]["security_purchase"]
    receipt = purchase.get("receipt")
    need(purchase.get("intent") == expected_purchase["intent"], "memo security Intent differs from run log")
    need(purchase.get("minerName") == expected_purchase["miner_name"], "memo security miner differs from run log")
    need(round(float(purchase.get("costUsd", -1)), 2) == expected_purchase["cost_usd"],
         "memo security cost differs from run log")
    need(purchase.get("signalHash") == expected_purchase["signal_hash"],
         "memo security signal differs from run log")
    need(type(receipt) is dict and receipt.get("hash") == expected_purchase["receipt_hash"],
         "memo security receipt differs from run log")

    # Reuse the verified envelope/result so replay_one applies the exact same
    # FALSUM adapter logic without making a second GET or verification POST.
    def cached_fetcher(url: str) -> dict[str, Any]:
        need(url.endswith(f"/api/memo/{memo_id}"), "unexpected memo fetch URL")
        return envelope

    def cached_verifier(url: str, payload: dict[str, Any]) -> dict[str, Any]:
        need(url.endswith("/api/memo/verify"), "unexpected memo verification URL")
        need(payload.get("memo") == memo and payload.get("signature") == envelope.get("signature"),
             "cached verification payload changed")
        # This value came from the one free, non-mutating verification POST above.
        return {
            "sha256": verification["sha256"],
            "message": f"Truvian Shield memo sha256:{verification['sha256']}",
            "recoveredSigner": verification["signer"],
            "shieldSigner": verification["signer"],
            "signedByThisShield": True,
        }

    result = replay_one(memo_id, fetcher=cached_fetcher, verifier=cached_verifier)
    need(result.get("signature_verified") is True, "FALSUM replay did not retain verified signature status")
    need(result.get("memo_decision") == protocol["run"]["app_decision"],
         "signed memo decision differs from the external application run")
    need(result.get("memo_sha256") == expected_memo_sha(protocol), "FALSUM replay memo digest changed")
    need(result.get("truvian_security_decision") == protocol["replay"]["expected_truvian_decision"],
         "Truvian memo security decision changed")
    need(
        result.get("falsum_security_decision") == protocol["replay"]["expected_falsum_decision"],
        "FALSUM did not fail closed on the published no-examination response; "
        f"decision={result.get('falsum_security_decision')!r}; "
        f"reasons={result.get('falsum_reasons')!r}; "
        f"target_basis={result.get('target_basis')!r}",
    )
    need(result.get("exact_agreement") is protocol["replay"]["expected_exact_agreement"],
         "FALSUM / Truvian compatibility agreement changed")
    need(protocol["run"]["finding_rule"] in result.get("truvian_security_rules", []),
         "fetched memo does not retain the security.not_examined finding")
    need(result.get("security_purchase_ok") is True, "FALSUM replay did not see the successful security purchase")
    need(result.get("security_miner_name") == expected_purchase["miner_name"],
         "FALSUM replay miner does not match the run log")
    need(result.get("signal_hash_present") is True and result.get("receipt_hash_valid") is True,
         "FALSUM replay did not validate signal/receipt shape")
    need(round(float(result.get("receipt_cost_usd", -1)), 2) == expected_purchase["cost_usd"],
         "FALSUM replay security cost differs from the run log")

    return {
        "schema_version": 1,
        "status": "PASS_TRUVIAN_EXTERNAL_RUN_COMPATIBILITY",
        "external_source": {
            "repository": protocol["external_app"]["repo"],
            "commit": protocol["external_app"]["commit"],
            "verified_blobs": source_blobs,
            "run_log_path": protocol["external_app"]["run_log_path"],
            "run_log_blob": protocol["external_app"]["files"][protocol["external_app"]["run_log_path"]],
        },
        "external_run": run_summary,
        "memo_integrity": {
            "memo_id": memo_id,
            "sha256": verification["sha256"],
            "signature_verified": True,
            "signer_matches_run_log": True,
            "verification_method": "one GET existing memo + one free non-mutating POST /api/memo/verify",
        },
        "compatibility": {
            "falsum_decision": result["falsum_security_decision"],
            "falsum_reasons": result["falsum_reasons"],
            "truvian_decision": result["truvian_security_decision"],
            "truvian_security_rules": result["truvian_security_rules"],
            "exact_agreement": result["exact_agreement"],
            "target_basis": result["target_basis"],
            "response_contract_valid": result["telegraph_response_contract_valid"],
            "response_contract_complete": result["telegraph_response_contract_complete"],
            "response_contract_missing_fields": result["telegraph_response_contract_missing_fields"],
            "signal_hash_present": result["signal_hash_present"],
            "receipt_hash_valid": result["receipt_hash_valid"],
        },
        "safety": protocol["safety"],
        "limits": protocol["claim_limits"],
    }


def expected_memo_sha(protocol: dict[str, Any]) -> str:
    return protocol["run"]["memo"]["sha256"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / "data/phase5ce-truvian-live-run-2026-11-30.json")
    parser.add_argument("--truvian-root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    report = replay(args.protocol, args.truvian_root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "memo_id": report["memo_integrity"]["memo_id"],
        "falsum_decision": report["compatibility"]["falsum_decision"],
        "truvian_decision": report["compatibility"]["truvian_decision"],
        "exact_agreement": report["compatibility"]["exact_agreement"],
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
