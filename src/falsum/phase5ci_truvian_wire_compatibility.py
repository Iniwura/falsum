"""Read-only replay of Truvian memos against Telegraph's frozen live wire contract."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from typing import Any

from .phase5ce_truvian_memo_replay import (
    ADDRESS_RE,
    ReplayError,
    _security_purchase,
    assess_truvian_fields,
    fetch_memo,
    load_protocol as load_phase5ce_protocol,
    parse_json,
    truvian_security_decision,
    verify_memo,
)

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = ROOT / "data/phase5ci-truvian-wire-compatibility-protocol.json"
CONTRACT_PATH = ROOT / "data/phase5ci-security-review-wire-contract.json"
PROTOCOL_GIT_BLOB_SHA = "9fab43b4f980c9a974fd5d2cb73909502f71db25"
CONTRACT_GIT_BLOB_SHA = "01faed47666a867b03831c8a7d1b2a22eb03c5e8"
STATUS = "PHASE5CI_TRUVIAN_LIVE_WIRE_COMPATIBILITY"
RESPONSE_FIELDS = ("verdict", "vulnerability_count", "issues", "summary")
VERDICTS = ("Secure", "Needs changes", "Insecure")


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ReplayError(message)


def git_blob_sha(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _load_pinned_json(path: Path, expected_blob: str, label: str) -> dict[str, Any]:
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise ReplayError(f"frozen {label} is unavailable") from exc
    need(git_blob_sha(raw) == expected_blob, f"frozen {label} Git blob changed")
    value = parse_json(raw)
    need(type(value) is dict, f"frozen {label} must be a JSON object")
    return value


def load_protocol() -> dict[str, Any]:
    protocol = _load_pinned_json(PROTOCOL_PATH, PROTOCOL_GIT_BLOB_SHA, "Phase 5CI protocol")
    need(protocol.get("phase") == "5CI", "unexpected Phase 5CI protocol")
    need(protocol.get("status") == "PRECOMMITTED_TRUVIAN_LIVE_WIRE_COMPATIBILITY_PROTOCOL",
         "unexpected Phase 5CI protocol status")
    need(protocol.get("protocol_version") == 1, "unsupported Phase 5CI protocol version")
    need(protocol.get("base_commit") == "bf6bbfb0a4b2a319506bfcec3d09680c27048596",
         "Phase 5CI base commit changed")
    source = protocol.get("source_inputs")
    need(type(source) is dict, "Phase 5CI source inputs are missing")
    roster = source.get("memo_ids")
    need(type(roster) is list and len(roster) == 7
         and all(type(item) is str for item in roster) and len(set(roster)) == 7,
         "Phase 5CI must preserve exactly seven unique memo IDs")
    previous = load_phase5ce_protocol()
    previous_ids = [item["id"] for item in previous["memo_roster"]]
    need(roster == previous_ids, "Phase 5CI memo roster differs from the frozen Phase 5CE roster")
    previous_files = previous["external_source"]["files"]
    preflight_source = next(
        (item for item in previous_files if item["path"] == "src/shield/preflight.ts"),
        None,
    )
    need(type(preflight_source) is dict
         and preflight_source.get("blob") == "3de968c428b2a305032d498627ce5858f9696111",
         "pinned Truvian preflight source identity changed")
    documented_mode = protocol.get("documented_request_mode")
    need(type(documented_mode) is dict
         and documented_mode.get("observed_parameter_names") == ["token"],
         "frozen Phase 5CI request-shape expectation changed")
    # Expose frozen nested inputs as derived fields; the committed JSON stays untouched.
    protocol["memo_ids"] = list(roster)
    protocol["source_contract_parameter_names"] = ["target"]
    protocol["source_contract_blob"] = preflight_source["blob"]
    need(source.get("truvian_commit") == "117e90c6b9024e8f96c0406e4b6f66d59d641422",
         "Truvian source commit changed")
    need(source.get("truvian_readme_blob") == "d50d3375105b495fecff4f730c20594b7f22a51d",
         "pinned Truvian README identity changed")
    need(source.get("intent_schema_sha256") == "5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0",
         "live Intent schema identity changed")
    return protocol


def load_contract(protocol: dict[str, Any] | None = None) -> dict[str, Any]:
    protocol = protocol or load_protocol()
    contract = _load_pinned_json(CONTRACT_PATH, CONTRACT_GIT_BLOB_SHA, "live wire contract")
    need(contract.get("status") == "FROZEN_PUBLIC_SECURITY_REVIEW_WIRE_CONTRACT",
         "unexpected live wire contract status")
    need(contract.get("intent_name") == "SECURITY_REVIEW_GENERAL",
         "wire contract Intent name changed")
    need(contract.get("intent_class") == "judgment", "wire contract Intent class changed")
    need(contract.get("intent_schema_sha256") == protocol["source_inputs"]["intent_schema_sha256"],
         "wire contract schema hash does not match the precommitted protocol")
    request = contract.get("request")
    response = contract.get("response")
    need(type(request) is dict and type(response) is dict, "wire request/response schema is missing")
    need(request.get("params") == [{"name": "target", "type": "string", "required": True}],
         "canonical request contract changed")
    need(request.get("onchain") == [{"name": "target", "type": "string", "max_bytes": 256}],
         "on-chain request contract changed")
    need(response.get("fields") == [
        {"name": "verdict", "type": "enum", "allowed": list(VERDICTS)},
        {"name": "vulnerability_count", "type": "number"},
        {"name": "issues", "type": "list"},
        {"name": "summary", "type": "string"},
    ], "off-chain response contract changed")
    need(response.get("onchain") == [
        {"name": "verdict", "type": "enum", "allowed": list(VERDICTS), "max_bytes": 256},
        {"name": "vulnerability_count", "type": "number"},
    ], "on-chain response projection changed")
    return contract


def _utf8_length(value: str) -> int | None:
    try:
        return len(value.encode("utf-8"))
    except UnicodeEncodeError:
        return None


def classify_request(
    params: Any,
    memo_input: dict[str, Any],
    expected_parameter_names: list[str] | None = None,
) -> dict[str, Any]:
    if type(params) is not dict:
        names: list[str] = []
        kind = "INCOMPATIBLE_REQUEST"
        codes = ["REQUEST_PARAMS_NOT_OBJECT"]
    elif any(type(key) is not str for key in params):
        names = []
        kind = "INCOMPATIBLE_REQUEST"
        codes = ["REQUEST_PARAMETER_NAME_NOT_STRING"]
    else:
        names = sorted(params)
        if names == ["target"]:
            target = params["target"]
            if type(target) is not str or not target.strip():
                codes = ["TARGET_NOT_NONEMPTY_STRING"]
            elif _utf8_length(target) is None:
                codes = ["TARGET_NOT_UTF8_ENCODEABLE"]
            elif _utf8_length(target) > 256:
                codes = ["TARGET_EXCEEDS_256_UTF8_BYTES"]
            else:
                codes = []
            kind = "CANONICAL_REQUEST" if not codes else "INCOMPATIBLE_REQUEST"
        elif names == ["token"]:
            token = params["token"]
            memo_token = memo_input.get("token")
            if (type(token) is str and ADDRESS_RE.fullmatch(token)
                    and type(memo_token) is str and ADDRESS_RE.fullmatch(memo_token)
                    and token.lower() == memo_token.lower()):
                kind = "DOCUMENTED_PROXY_INTENT_REQUEST"
                codes = ["DOCUMENTED_PROXY_TOKEN_PARAMETER"]
            else:
                kind = "INCOMPATIBLE_REQUEST"
                codes = ["PROXY_TOKEN_DOES_NOT_MATCH_MEMO_INPUT"]
        else:
            kind = "INCOMPATIBLE_REQUEST"
            codes = ["REQUEST_PARAMETER_SET_NOT_CANONICAL_OR_DOCUMENTED_PROXY"]

    expectation_match = (
        expected_parameter_names is None
        or names == expected_parameter_names
    )
    expectation_codes = (
        [] if expectation_match else ["PRECOMMITTED_REQUEST_SHAPE_EXPECTATION_MISMATCH"]
    )
    return {
        "kind": kind,
        "parameter_names": names,
        "validation_codes": codes,
        "protocol_expectation_match": expectation_match,
        "protocol_expectation_codes": expectation_codes,
    }

def _valid_number(value: Any) -> bool:
    if type(value) not in (int, float) or value < 0:
        return False
    try:
        return math.isfinite(value)
    except (OverflowError, TypeError):
        return False


def validate_response(fields: Any, purchase_ok: bool | None = None) -> dict[str, Any]:
    """Validate published wire semantics; distinguish a failed purchase from malformed fields."""
    if fields is None and purchase_ok is False:
        return {
            "status": "NOT_RETURNED",
            "schema_valid": False,
            "schema_invalid": False,
            "schema_incomplete": False,
            "validation_codes": [],
            "invalid_codes": [],
            "missing_fields": list(RESPONSE_FIELDS),
            "verdict": None,
            "vulnerability_count": None,
            "issue_count": None,
            "summary_utf8_bytes": None,
            "unknown_field_count": 0,
            "onchain_projection_eligible": False,
            "onchain_projection": None,
        }
    if type(fields) is not dict:
        return {
            "status": "INVALID",
            "schema_valid": False,
            "schema_invalid": True,
            "schema_incomplete": False,
            "validation_codes": ["RESPONSE_NOT_OBJECT"],
            "invalid_codes": ["RESPONSE_NOT_OBJECT"],
            "missing_fields": list(RESPONSE_FIELDS),
            "verdict": None,
            "vulnerability_count": None,
            "issue_count": None,
            "summary_utf8_bytes": None,
            "unknown_field_count": 0,
            "onchain_projection_eligible": False,
            "onchain_projection": None,
        }

    invalid: list[str] = []
    missing: list[str] = []
    verdict: str | None = None
    count: int | float | None = None
    issue_count: int | None = None
    summary_bytes: int | None = None

    if "verdict" not in fields:
        missing.append("verdict")
    elif type(fields["verdict"]) is not str:
        invalid.append("INVALID_VERDICT_ENUM")
    else:
        before = len(invalid)
        verdict_bytes = _utf8_length(fields["verdict"])
        if verdict_bytes is None:
            invalid.append("VERDICT_NOT_UTF8_ENCODEABLE")
        elif verdict_bytes > 256:
            invalid.append("VERDICT_EXCEEDS_256_UTF8_BYTES")
        if fields["verdict"] not in VERDICTS:
            invalid.append("INVALID_VERDICT_ENUM")
        if len(invalid) == before:
            verdict = fields["verdict"]

    if "vulnerability_count" not in fields:
        missing.append("vulnerability_count")
    elif not _valid_number(fields["vulnerability_count"]):
        invalid.append("INVALID_VULNERABILITY_COUNT")
    else:
        count = fields["vulnerability_count"]

    if "issues" not in fields:
        missing.append("issues")
    elif type(fields["issues"]) is not list:
        invalid.append("INVALID_ISSUES_LIST")
    else:
        issue_count = len(fields["issues"])

    if "summary" not in fields:
        missing.append("summary")
    elif type(fields["summary"]) is not str:
        invalid.append("INVALID_SUMMARY_STRING")
    else:
        summary_bytes = _utf8_length(fields["summary"])
        if summary_bytes is None:
            invalid.append("SUMMARY_NOT_UTF8_ENCODEABLE")

    missing_codes = [f"MISSING_{name.upper()}_REQUIREDNESS_UNKNOWN" for name in missing]
    codes = invalid + missing_codes
    if invalid:
        status = "INVALID"
    elif missing:
        status = "INCOMPLETE_REQUIREDNESS_UNKNOWN"
    else:
        status = "VALID"

    projection_eligible = verdict is not None and count is not None
    projection = (
        {"verdict": verdict, "vulnerability_count": count}
        if projection_eligible else None
    )
    return {
        "status": status,
        "schema_valid": status == "VALID",
        "schema_invalid": status == "INVALID",
        "schema_incomplete": status == "INCOMPLETE_REQUIREDNESS_UNKNOWN",
        "validation_codes": codes,
        "invalid_codes": invalid,
        "missing_fields": missing,
        "verdict": verdict,
        "vulnerability_count": count,
        "issue_count": issue_count,
        "summary_utf8_bytes": summary_bytes,
        "unknown_field_count": len(set(fields) - set(RESPONSE_FIELDS)),
        "onchain_projection_eligible": projection_eligible,
        "onchain_projection": projection,
    }


def replay_one(
    memo_id: str,
    fetcher=None,
    verifier=None,
    protocol: dict[str, Any] | None = None,
) -> dict[str, Any]:
    protocol = protocol or load_protocol()
    if fetcher is None or verifier is None:
        from .phase5ce_truvian_memo_replay import request_json
        fetcher = fetcher or request_json
        verifier = verifier or request_json

    envelope = fetch_memo(memo_id, fetcher=fetcher)
    verification = verify_memo(envelope, verifier=verifier)
    memo = envelope["memo"]
    purchase = _security_purchase(memo)
    memo_input = memo["input"]
    request = classify_request(
        purchase.get("params"),
        memo_input,
        protocol["documented_request_mode"]["observed_parameter_names"],
    )
    purchase_ok = purchase.get("ok") is True
    response = validate_response(purchase.get("fields"), purchase_ok=purchase_ok)
    field_status = purchase.get("fieldStatus")
    field_status_names = (
        sorted(name for name in field_status if name in RESPONSE_FIELDS)
        if type(field_status) is dict else []
    )
    falsum = assess_truvian_fields(purchase.get("fields"), memo_input, memo.get("chainReads"))
    truvian, findings = truvian_security_decision(memo["findings"])
    agreement = falsum["decision"] == truvian
    unsafe_clean = (
        falsum["decision"] in ("CLEAN_CANDIDATE", "SCAN_CANDIDATE")
        and truvian in ("REVIEW", "FLAG")
    )
    restrictive = (
        falsum["decision"] == "REVIEW"
        and truvian in ("CLEAN_CANDIDATE", "SCAN_CANDIDATE")
    )
    return {
        "memo_id": memo_id,
        "signature_verified": verification["verified"],
        "memo_sha256": verification["sha256"],
        "request_kind": request["kind"],
        "request_parameter_names": request["parameter_names"],
        "request_validation_codes": request["validation_codes"],
        "request_protocol_expectation_match": request["protocol_expectation_match"],
        "request_protocol_expectation_codes": request["protocol_expectation_codes"],
        "purchase_ok": purchase_ok,
        "field_status_names": field_status_names,
        "response_schema_status": response["status"],
        "response_schema_valid": response["schema_valid"],
        "response_schema_invalid": response["schema_invalid"],
        "response_schema_incomplete": response["schema_incomplete"],
        "response_validation_codes": response["validation_codes"],
        "response_invalid_codes": response["invalid_codes"],
        "response_missing_fields": response["missing_fields"],
        "response_verdict": response["verdict"],
        "vulnerability_count": response["vulnerability_count"],
        "issue_count": response["issue_count"],
        "summary_utf8_bytes": response["summary_utf8_bytes"],
        "unknown_response_field_count": response["unknown_field_count"],
        "onchain_projection_eligible": response["onchain_projection_eligible"],
        "onchain_projection": response["onchain_projection"],
        "falsum_security_decision": falsum["decision"],
        "truvian_security_decision": truvian,
        "truvian_security_finding_count": len(findings),
        "exact_decision_agreement": agreement,
        "unsafe_clean_divergence": unsafe_clean,
        "restrictive_divergence": restrictive,
    }


def replay(
    protocol: dict[str, Any] | None = None,
    contract: dict[str, Any] | None = None,
    fetcher=None,
    verifier=None,
) -> dict[str, Any]:
    protocol = protocol or load_protocol()
    contract = contract or load_contract(protocol)
    rows: list[dict[str, Any]] = []
    failures: list[dict[str, str]] = []
    for memo_id in protocol["memo_ids"]:
        try:
            row = replay_one(memo_id, fetcher=fetcher, verifier=verifier, protocol=protocol)
            rows.append(row)
            if not row["signature_verified"]:
                failures.append({"memo_id": memo_id, "error": "SIGNATURE_NOT_VERIFIED"})
        except (OSError, ReplayError, TypeError, KeyError, ValueError) as exc:
            failures.append({"memo_id": memo_id, "error": str(exc)[:300]})

    request_counts = Counter(row["request_kind"] for row in rows)
    response_counts = Counter(row["response_schema_status"] for row in rows)
    error_codes = Counter()
    protocol_expectation_codes = Counter()
    for row in rows:
        error_codes.update(row["request_validation_codes"])
        error_codes.update(row["response_validation_codes"])
        protocol_expectation_codes.update(row["request_protocol_expectation_codes"])
    signature_count = sum(row["signature_verified"] for row in rows)
    purchase_ok_count = sum(row["purchase_ok"] for row in rows)
    valid_projection_count = sum(row["onchain_projection_eligible"] for row in rows)
    complete = (
        len(rows) == len(protocol["memo_ids"])
        and signature_count == len(rows)
        and not failures
    )
    return {
        "status": STATUS if complete else "BLOCKED",
        "protocol_git_blob_sha": PROTOCOL_GIT_BLOB_SHA,
        "contract_git_blob_sha": CONTRACT_GIT_BLOB_SHA,
        "intent_schema_sha256": contract["intent_schema_sha256"],
        "source": protocol["source_inputs"],
        "sample_sizes": {
            "frozen_memos": len(protocol["memo_ids"]),
            "fetched_memos": len(rows),
            "signature_verified": signature_count,
            "purchases_ok": purchase_ok_count,
            "purchases_not_ok": len(rows) - purchase_ok_count,
            "failures": len(failures),
            "canonical_requests": request_counts["CANONICAL_REQUEST"],
            "documented_proxy_requests": request_counts["DOCUMENTED_PROXY_INTENT_REQUEST"],
            "incompatible_requests": request_counts["INCOMPATIBLE_REQUEST"],
            "request_protocol_expectation_mismatches": sum(
                not row["request_protocol_expectation_match"] for row in rows
            ),
            "response_schema_valid": response_counts["VALID"],
            "response_schema_invalid": response_counts["INVALID"],
            "response_not_returned": response_counts["NOT_RETURNED"],
            "response_requiredness_unknown_incomplete": response_counts["INCOMPLETE_REQUIREDNESS_UNKNOWN"],
            "onchain_projection_eligible": valid_projection_count,
            "onchain_projection_ineligible": len(rows) - valid_projection_count,
        },
        "request_modes": dict(sorted(request_counts.items())),
        "request_contract": {
            "precommitted_expected_parameter_names": protocol["documented_request_mode"]["observed_parameter_names"],
            "pinned_truvian_preflight_parameter_names": protocol["source_contract_parameter_names"],
            "pinned_truvian_preflight_blob": protocol["source_contract_blob"],
            "semantic_proxy_intent": protocol["documented_request_mode"]["proxy_intent"],
            "semantic_proxy_evidence": protocol["documented_request_mode"]["evidence"],
            "interpretation": "The request wire shape is target; the README separately documents the Intent's semantic stand-in. The precommitted token parameter expectation is contradicted by the pinned application source and all seven live memos.",
        },
        "response_schema_statuses": dict(sorted(response_counts.items())),
        "validation_code_totals": dict(sorted(error_codes.items())),
        "protocol_expectation_code_totals": dict(sorted(protocol_expectation_codes.items())),
        "comparison": {
            "exact_falsum_truvian_decision_agreements": sum(row["exact_decision_agreement"] for row in rows),
            "unsafe_clean_divergences": sum(row["unsafe_clean_divergence"] for row in rows),
            "restrictive_divergences": sum(row["restrictive_divergence"] for row in rows),
        },
        "failures": failures,
        "memos": rows,
        "scope": "owner-run read-only compatibility replay of seven precommitted public Truvian memos; not a blind holdout or accuracy benchmark",
        "safety": {
            "paid_calls": False,
            "wallet_transactions_or_signing": False,
            "external_state_mutation": False,
            "new_memo_creation": False,
            "model_inference": False,
            "private_hidden_eval_material": False,
            "raw_token_addresses": False,
            "raw_issue_text": False,
            "raw_summaries": False,
            "full_response_bodies": False,
            "network_write": False,
        },
        "limits": [
            "The pinned README documents SECURITY_REVIEW_GENERAL as a semantic stand-in for SMART_CONTRACT_AUDIT_GENERAL, but the pinned preflight.ts source and all seven live memos use the canonical target request field. The frozen protocol's token-only request-shape expectation is retained and reported as a 7/7 mismatch rather than rewritten.",
            "The live schema does not publish requiredness for every off-chain response field; missing fields are reported as incomplete with requiredness unknown, not silently declared invalid.",
            "The live issues field has no published item schema; only its list shape and item count are checked.",
            "The on-chain projection contains only verdict and vulnerability_count; this local projection does not prove a transaction or state write.",
            "A schema-valid response and a valid memo signature do not establish that the security claims are true.",
            "The comparison with Truvian findings is compatibility context, not independent ground truth, miner accuracy, ranking improvement, or external adoption.",
        ],
    }


def write_once(path: Path, report: dict[str, Any]) -> None:
    need(path.suffix == ".json", "output path must end in .json")
    need(not path.exists() and not path.is_symlink(), "output must be a new path")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = replay()
        write_once(args.out, report)
        print(json.dumps({
            "status": report["status"],
            "sample_sizes": report["sample_sizes"],
            "request_modes": report["request_modes"],
            "response_schema_statuses": report["response_schema_statuses"],
            "validation_code_totals": report["validation_code_totals"],
            "comparison": report["comparison"],
            "request_contract": report["request_contract"],
            "failures": report["failures"],
        }, sort_keys=True, allow_nan=False))
        return 0 if report["status"] == STATUS else 1
    except (OSError, ReplayError, TypeError, KeyError, ValueError) as exc:
        parser.exit(1, "PHASE5CI TRUVIAN WIRE REPLAY FAILED: " + str(exc)[:300] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
