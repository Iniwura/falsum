"""Read-only replay of published Truvian Shield decision memos."""
from __future__ import annotations
import argparse
from collections import Counter
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path
import re
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from .phase5ar_response_integrity import assess
from .phase5ci_telegraph_response_contract import (
    LIVE_SCHEMA_SHA256,
    project_onchain_response,
    validate_onchain_response,
    validate_response,
)

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL_PATH = ROOT / "data/phase5ce-truvian-memo-replay-protocol.json"
PROTOCOL_GIT_BLOB_SHA = "9251465a17153e5bb7bbd7ef05c9bc896c909768"
BASE_URL = "https://truvian.xyz"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 20
USER_AGENT = "FALSUM-phase5ce-read-only/1.0"
STATUS = "PHASE5CE_TRUVIAN_PUBLIC_MEMO_REPLAY"
MEMO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8}$")
ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
HASH_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")
GENERIC_IDENTITY_WORDS = {
    "secure", "insecure", "needs changes", "token", "contract", "coin",
    "address", "input", "query", "request", "the", "no", "none",
}

# Port of Truvian's published notExamined() contract at
# mrnetwork0001/Truvian@27ea786b200be3784dcca29aa743d0ea306dac2e.
# Keep the request-context anchor: "only the owner address can pause" is
# ordinary contract prose, not evidence that the provider did not examine it.
_REQUEST_CONTEXT = r"\b(?:input|request|query|prompt|target|submission|message)\b[^.]{0,80}?"
_NOT_EXAMINED = re.compile("|".join([
    r"\bno (?:(?:executable|source|smart contract|contract|actual|transaction|trade) )?(?:code|contract|configuration|system description|data|trade records|transaction data|information|details|files)\b[^.]{0,80}?\b(?:was|were|is|are|has been|have been)?\s*(?:provided|given|available|supplied|submitted|included)\b",
    r"\binsufficient (?:data|information)\b",
    r"\bwithout (?:actual|any) (?:transaction|trade|code|data|information)\b",
    r"\b(?:cannot|can ?not|could not|unable to) (?:evaluate|assess|analy[sz]e|perform)\b",
    r"\b(?:cannot|can ?not|could not) be (?:evaluated|assessed|analy[sz]ed|reviewed|audited)\b",
    r"\bnot enough (?:data|information)\b",
    r"\bno assessment\b[^.]{0,40}\bcan be made\b",
    rf"{_REQUEST_CONTEXT}\b(?:is|was)\s+(?:merely|just|simply|only|purely)\s+(?:an?\b)?[^.]{0,60}?\b(?:query|question|lookup|prompt|request|string|data|text)\b",
    rf"{_REQUEST_CONTEXT}\b(?:merely|just|simply|only)\s+(?:contains?|includes?|consists? of|provides?|gives?|has|holds)\s+an?\b[^.]{0,60}?\b(?:query|question|string|address|prompt|identifier)\b",
    r"\bno (?:executable |source |smart contract |contract )?(?:code|configuration|data|information|details|logic|implementation)\b[^.;]{0,80}?\bto (?:assess|evaluate|review|analy[sz]e|audit|examine|inspect)\b",
    r"\bnothing (?:to|that can be|could be) (?:assess|evaluat|review|analy[sz]|audit|examin|inspect)\w*",
]), re.I)


def not_examined(*texts: Any) -> str | None:
    """Return the first provider statement that it did not examine the target."""
    for value in texts:
        if isinstance(value, str):
            text = value
        elif isinstance(value, list):
            text = " ".join(item for item in value if isinstance(item, str))
        else:
            continue
        match = _NOT_EXAMINED.search(text)
        if match:
            return match.group(0)
    return None


class ReplayError(ValueError):
    """Raised when a public memo or its verification cannot be trusted."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ReplayError(message)


def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        need(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ReplayError(f"non-finite JSON number: {value}")


def parse_json(raw: bytes) -> Any:
    need(type(raw) is bytes and 0 < len(raw) <= MAX_RESPONSE_BYTES,
         "response is empty or exceeds the byte cap")
    try:
        return json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_pairs,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReplayError("response is not strict UTF-8 JSON") from exc


def _js_number(value: int | float) -> str:
    if type(value) is int:
        return str(value)
    need(type(value) is float and math.isfinite(value), "unsupported JSON number")
    if value == 0:
        return "0"
    raw = repr(value).lower()
    absolute = abs(value)
    if 1e-6 <= absolute < 1e21:
        rendered = format(Decimal(raw), "f")
        if "." in rendered:
            rendered = rendered.rstrip("0").rstrip(".")
        return rendered
    need("e" in raw, "JavaScript exponent form could not be derived")
    mantissa, exponent = raw.split("e", 1)
    if mantissa.endswith(".0"):
        mantissa = mantissa[:-2]
    exponent_value = int(exponent)
    sign = "+" if exponent_value >= 0 else "-"
    return f"{mantissa}e{sign}{abs(exponent_value)}"


def canonical_json(value: Any) -> str:
    """Match Truvian's sorted-key JSON.stringify subset for memo JSON values."""
    if value is None:
        return "null"
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) in (int, float):
        return _js_number(value)
    if type(value) is str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if type(value) is list:
        return "[" + ",".join(canonical_json(item) for item in value) + "]"
    if type(value) is dict:
        need(all(type(key) is str for key in value), "memo object keys must be strings")
        return "{" + ",".join(
            canonical_json(key) + ":" + canonical_json(value[key])
            for key in sorted(value)
        ) + "}"
    raise ReplayError(f"unsupported memo JSON value: {type(value).__name__}")


def memo_digest(memo: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(memo).encode("utf-8")).hexdigest()


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def request_json(url: str, payload: dict[str, Any] | None = None) -> Any:
    need(url.startswith(BASE_URL + "/"), "request URL is outside the pinned Truvian origin")
    data = None
    method = "GET"
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"),
                          allow_nan=False).encode("utf-8")
        method = "POST"
    request = Request(
        url,
        data=data,
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
            **({"Content-Type": "application/json"} if data is not None else {}),
        },
        method=method,
    )
    opener = build_opener(_NoRedirect())
    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            need(response.status == 200, "Truvian endpoint did not return HTTP 200")
            need(response.geturl() == url, "Truvian endpoint redirected unexpectedly")
            need(response.headers.get_content_type() == "application/json",
                 "Truvian endpoint did not return application/json")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        raise ReplayError(f"Truvian endpoint returned HTTP {exc.code}") from exc
    except URLError as exc:
        raise ReplayError(f"Truvian endpoint request failed: {exc.reason}") from exc
    need(0 < len(raw) <= MAX_RESPONSE_BYTES, "Truvian response exceeds the byte cap")
    return parse_json(raw)


def load_protocol() -> dict[str, Any]:
    try:
        raw = PROTOCOL_PATH.read_bytes()
    except OSError as exc:
        raise ReplayError("frozen Phase 5CE protocol is unavailable") from exc
    blob_sha = hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()
    need(blob_sha == PROTOCOL_GIT_BLOB_SHA, "frozen Phase 5CE protocol blob changed")
    protocol = parse_json(raw)
    need(type(protocol) is dict and protocol.get("status") == "PRECOMMITTED_TRUVIAN_PUBLIC_MEMO_ROSTER",
         "unexpected Phase 5CE protocol")
    need(protocol.get("protocol_version") == 1, "unsupported Phase 5CE protocol version")
    roster = protocol.get("memo_roster")
    need(type(roster) is list and len(roster) == 7, "frozen memo roster must contain exactly seven IDs")
    ids = [row.get("id") for row in roster if type(row) is dict]
    need(len(ids) == 7 and len(set(ids)) == 7 and all(
        type(item) is str and MEMO_ID_RE.fullmatch(item) for item in ids
    ), "frozen memo IDs are invalid or duplicated")
    return protocol


def fetch_memo(memo_id: str, fetcher=request_json) -> dict[str, Any]:
    need(type(memo_id) is str and MEMO_ID_RE.fullmatch(memo_id) is not None,
         "memo id must be exactly eight URL-safe characters")
    envelope = fetcher(f"{BASE_URL}/api/memo/{memo_id}")
    need(type(envelope) is dict, "memo endpoint did not return an object")
    need(envelope.get("id") == memo_id, "memo endpoint returned a different id")
    memo = envelope.get("memo")
    need(type(memo) is dict, "memo body is missing")
    need(memo.get("version") == "truvian-shield-memo/1", "unsupported Truvian memo version")
    need(memo.get("kind") in ("token-preflight", "listing-review"),
         "frozen roster contains an unsupported memo kind")
    need(type(memo.get("input")) is dict, "memo input is missing")
    need(type(memo.get("purchases")) is list, "memo purchases are missing")
    need(type(memo.get("findings")) is list, "memo findings are missing")
    return envelope


def verify_memo(envelope: dict[str, Any], verifier=request_json) -> dict[str, Any]:
    memo = envelope["memo"]
    digest = memo_digest(memo)
    published_digest = envelope.get("sha256")
    need(type(published_digest) is str and published_digest == digest,
         "published memo SHA-256 does not match local canonical JSON")
    message = f"Truvian Shield memo sha256:{digest}"
    need(envelope.get("message") == message, "published memo message does not match its digest")
    signature = envelope.get("signature")
    signer = envelope.get("signer")
    if not isinstance(signature, str) or not signature.startswith("0x") or not isinstance(signer, str):
        return {"verified": False, "reason": "UNSIGNED_MEMO", "sha256": digest}
    result = verifier(
        f"{BASE_URL}/api/memo/verify",
        {"memo": memo, "signature": signature},
    )
    need(type(result) is dict, "memo verification endpoint did not return an object")
    need(result.get("sha256") == digest, "Truvian verifier returned a different memo digest")
    need(result.get("message") == message, "Truvian verifier returned a different signed message")
    recovered = result.get("recoveredSigner")
    shield_signer = result.get("shieldSigner")
    need(isinstance(recovered, str) and recovered.lower() == signer.lower(),
         "recovered signer does not match the published signer")
    need(isinstance(shield_signer, str) and shield_signer.lower() == signer.lower(),
         "published signer does not match the current Shield signer")
    need(result.get("signedByThisShield") is True, "memo signature is not verified by this Shield")
    return {"verified": True, "reason": None, "sha256": digest, "signer": signer.lower()}


def summary_facts(summary: str) -> dict[str, float | str | None]:
    hp = re.search(r"honeypot:\s*(not determined|unknown|yes|no)\b", summary, re.I)
    def percentage(pattern: str) -> float | None:
        match = re.search(pattern, summary, re.I)
        return float(match.group(1)) if match else None
    return {
        "honeypot": hp.group(1).lower() if hp else None,
        "buy_tax": percentage(r"buy tax\s*(\d+(?:\.\d+)?)%"),
        "sell_tax": percentage(r"sell tax\s*(\d+(?:\.\d+)?)%"),
        "top10": percentage(r"top 10 holders own\s*(\d+(?:\.\d+)?)%"),
    }


def target_basis(fields: Any, memo_input: dict[str, Any], chain_reads: Any) -> str | None:
    if type(fields) is not dict:
        return None
    texts = [fields.get("summary")] if isinstance(fields.get("summary"), str) else []
    issues = fields.get("issues")
    if isinstance(issues, list):
        texts.extend(item for item in issues if isinstance(item, str))
    combined = "\n".join(texts)
    token = memo_input.get("token")
    if isinstance(token, str) and ADDRESS_RE.fullmatch(token) and token.lower() in combined.lower():
        return "token_address"
    if type(chain_reads) is dict:
        for key, basis in (("symbol", "token_symbol"), ("name", "token_name")):
            word = chain_reads.get(key)
            if not isinstance(word, str) or len(word.strip()) < 2:
                continue
            word = word.strip()
            if word.lower() in GENERIC_IDENTITY_WORDS:
                continue
            if re.search(r"(?<![\w])" + re.escape(word) + r"(?![\w])", combined, re.I):
                return basis
    # Scan metrics describe a result, not which asset was scanned. Never use
    # the presence of numeric facts as target identity: a generic clean scan
    # must remain REVIEW unless its text names the memo's token or chain-read
    # symbol/name (or repeats the exact token address).
    return None


def assess_truvian_fields(fields: Any, memo_input: dict[str, Any], chain_reads: Any) -> dict[str, Any]:
    """Apply the existing FALSUM gate plus Truvian's target-bound scan contract."""
    result = dict(assess(fields))
    if type(fields) is dict:
        verdict = fields.get("verdict")
        issues = fields.get("issues")
        summary = fields.get("summary")
        if verdict == "Needs changes":
            # Truvian treats this verdict as REVIEW, not FLAG. Preserve only
            # independently blocking scan facts / issue rules as FLAG.
            result["decision"] = "REVIEW"
            reasons = [item for item in result["reasons"] if item != "NEGATIVE_VERDICT"]
            if "VERDICT_NEEDS_CHANGES" not in reasons:
                reasons.append("VERDICT_NEEDS_CHANGES")
            facts = summary_facts(summary if isinstance(summary, str) else "")
            blocking = []
            if facts["honeypot"] == "yes":
                blocking.append("SCAN_FACT_BLOCK_HONEYPOT")
            if facts["buy_tax"] is not None and facts["buy_tax"] >= 50:
                blocking.append("SCAN_FACT_BLOCK_BUY_TAX")
            if facts["sell_tax"] is not None and facts["sell_tax"] >= 50:
                blocking.append("SCAN_FACT_BLOCK_SELL_TAX")
            if isinstance(issues, list) and any(
                isinstance(item, str) and re.search(r"honeypot|blacklist|cannot sell|rug", item, re.I)
                for item in issues
            ):
                blocking.append("ISSUE_BLOCK")
            if blocking:
                result["decision"] = "FLAG"
                reasons.extend(blocking)
            result["reasons"] = reasons

        no_examination = not_examined(summary, issues)
        if no_examination and result["decision"] != "FLAG":
            # Truvian's source rule treats this answer as no evidence either
            # way. Preserve a genuinely blocking verdict, otherwise fail
            # closed to REVIEW before any clean-scan promotion can run.
            result["decision"] = "REVIEW"
            reasons = list(result["reasons"])
            if "PROVIDER_SAYS_NOT_EXAMINED" not in reasons:
                reasons.append("PROVIDER_SAYS_NOT_EXAMINED")
            result["reasons"] = reasons
    basis = target_basis(fields, memo_input, chain_reads)
    result["target_basis"] = basis
    if result["decision"] == "CLEAN_CANDIDATE" and basis is None:
        result["decision"] = "REVIEW"
        result["reasons"] = list(result["reasons"]) + ["TARGET_NOT_IDENTIFIED"]
    if result["decision"] == "REVIEW" and type(fields) is dict:
        reasons = set(result["reasons"])
        issues = fields.get("issues")
        no_issues = issues is None or issues == []
        summary = fields.get("summary")
        if (reasons == {"NO_EXPLICIT_SECURE_VERDICT", "COUNT_NOT_EXACT_ZERO"}
                and no_issues and isinstance(summary, str) and basis is not None):
            facts = summary_facts(summary)
            complete = all(facts[key] is not None for key in ("honeypot", "buy_tax", "sell_tax", "top10"))
            if complete:
                if facts["honeypot"] == "yes" or facts["buy_tax"] >= 50 or facts["sell_tax"] >= 50:
                    result["decision"] = "FLAG"
                    result["reasons"] = ["SCAN_FACT_BLOCK"]
                elif (facts["honeypot"] != "no" or facts["buy_tax"] >= 10
                      or facts["sell_tax"] >= 10 or facts["top10"] > 50):
                    result["reasons"] = ["SCAN_FACT_REQUIRES_REVIEW"]
                else:
                    result["decision"] = "SCAN_CANDIDATE"
                    result["reasons"] = ["COMPLETE_TARGET_BOUND_CLEAN_SCAN_FACTS"]
    result["security_clearance"] = False
    return result


def truvian_security_decision(findings: Any) -> tuple[str, list[dict[str, Any]]]:
    need(type(findings) is list, "memo findings must be a list")
    selected = []
    for finding in findings:
        if type(finding) is not dict:
            continue
        rule = finding.get("rule")
        evidence = finding.get("evidence")
        if ((isinstance(rule, str) and rule.startswith("security."))
                or (isinstance(evidence, list) and "security" in evidence)):
            selected.append(finding)
    severities = {item.get("severity") for item in selected}
    if "block" in severities:
        decision = "FLAG"
    elif "review" in severities:
        decision = "REVIEW"
    elif any(item.get("rule") == "security.secure" and item.get("severity") == "pass" for item in selected):
        decision = "CLEAN_CANDIDATE"
    elif any(item.get("rule") == "security.scan_clean" and item.get("severity") == "pass" for item in selected):
        decision = "SCAN_CANDIDATE"
    else:
        decision = "UNKNOWN"
    return decision, selected


def _security_purchase(memo: dict[str, Any]) -> dict[str, Any]:
    purchases = memo.get("purchases")
    need(type(purchases) is list, "memo purchases must be a list")
    matches = [item for item in purchases if type(item) is dict and item.get("key") == "security"]
    need(len(matches) == 1, "memo must contain exactly one security purchase")
    purchase = matches[0]
    need(purchase.get("intent") == "SECURITY_REVIEW_GENERAL",
         "security purchase does not use SECURITY_REVIEW_GENERAL")
    return purchase


def replay_one(memo_id: str, fetcher=request_json, verifier=request_json) -> dict[str, Any]:
    envelope = fetch_memo(memo_id, fetcher=fetcher)
    verification = verify_memo(envelope, verifier=verifier)
    memo = envelope["memo"]
    purchase = _security_purchase(memo)
    memo_input = memo["input"]
    need(type(memo_input.get("token")) is str and ADDRESS_RE.fullmatch(memo_input["token"]),
         "memo input token is not a 20-byte address")
    chain_reads = memo.get("chainReads")
    purchase_ok = purchase.get("ok") is True
    fields = purchase.get("fields")
    if not purchase_ok:
        # A failed purchase is an availability outcome, not a malformed
        # successful provider response. Preserve the distinction in evidence.
        response_state = "FAILED_WITH_FIELDS" if fields is not None else "NOT_ANSWERED"
        response_contract = None
        onchain_projection = None
        onchain_contract = None
    else:
        response_state = "ANSWERED" if type(fields) is dict else "ANSWERED_WITHOUT_OBJECT"
        response_contract = validate_response(fields)
        if type(fields) is dict:
            onchain_projection = project_onchain_response(fields)
            onchain_contract = validate_onchain_response(onchain_projection)
        else:
            onchain_projection = None
            onchain_contract = None
    falsum = assess_truvian_fields(fields if purchase_ok else None, memo_input, chain_reads)
    truvian, security_findings = truvian_security_decision(memo["findings"])
    exact_agreement = falsum["decision"] == truvian
    unsafe_clean_divergence = (
        falsum["decision"] in ("CLEAN_CANDIDATE", "SCAN_CANDIDATE")
        and truvian in ("REVIEW", "FLAG")
    )
    restrictive_divergence = (
        falsum["decision"] == "REVIEW"
        and truvian in ("CLEAN_CANDIDATE", "SCAN_CANDIDATE")
    )
    signal_hash = purchase.get("signalHash")
    receipt = purchase.get("receipt")
    receipt_hash = receipt.get("hash") if type(receipt) is dict else None
    return {
        "memo_id": memo_id,
        "memo_kind": memo.get("kind"),
        "mode": memo_input.get("mode"),
        "created_at": memo.get("createdAt"),
        "memo_decision": memo.get("decision"),
        "memo_sha256": verification["sha256"],
        "signature_verified": verification["verified"],
        "signature_reason": verification["reason"],
        "signer": verification.get("signer"),
        "falsum_security_decision": falsum["decision"],
        "falsum_reasons": falsum["reasons"],
        "target_basis": falsum["target_basis"],
        "telegraph_response_state": response_state,
        "telegraph_response_contract_applicable": response_contract is not None,
        "telegraph_response_contract_valid": response_contract["valid"] if response_contract is not None else None,
        "telegraph_response_contract_complete": response_contract["complete"] if response_contract is not None else None,
        "telegraph_response_contract_missing_fields": response_contract["missing_fields"] if response_contract is not None else [],
        "telegraph_response_contract_invalid_fields": response_contract["invalid_fields"] if response_contract is not None else {},
        "telegraph_response_contract_unknown_fields": response_contract["unknown_fields"] if response_contract is not None else [],
        "telegraph_onchain_projection_applicable": onchain_contract is not None,
        "telegraph_onchain_projection_valid": onchain_contract["valid"] if onchain_contract is not None else None,
        "telegraph_onchain_projection_complete": onchain_contract["complete"] if onchain_contract is not None else None,
        "telegraph_onchain_projection_fields": onchain_contract["present_fields"] if onchain_contract is not None else [],
        "telegraph_onchain_projection_missing_fields": onchain_contract["missing_fields"] if onchain_contract is not None else [],
        "telegraph_onchain_projection_invalid_fields": onchain_contract["invalid_fields"] if onchain_contract is not None else {},
        "truvian_security_decision": truvian,
        "truvian_security_rules": [item.get("rule") for item in security_findings],
        "truvian_security_severities": [item.get("severity") for item in security_findings],
        "exact_agreement": exact_agreement,
        "unsafe_clean_divergence": unsafe_clean_divergence,
        "restrictive_divergence": restrictive_divergence,
        "security_purchase_ok": purchase_ok,
        "security_miner_id": purchase.get("minerId"),
        "security_miner_name": purchase.get("minerName"),
        "signal_hash_present": isinstance(signal_hash, str) and HASH_RE.fullmatch(signal_hash) is not None,
        "receipt_present": type(receipt) is dict,
        "receipt_hash_valid": isinstance(receipt_hash, str) and HASH_RE.fullmatch(receipt_hash) is not None,
        "receipt_cost_usd": purchase.get("costUsd"),
    }


def replay(protocol: dict[str, Any] | None = None, fetcher=request_json, verifier=request_json) -> dict[str, Any]:
    protocol = protocol or load_protocol()
    rows = []
    failures = []
    for item in protocol["memo_roster"]:
        memo_id = item["id"]
        try:
            rows.append(replay_one(memo_id, fetcher=fetcher, verifier=verifier))
        except (OSError, ReplayError, TypeError, KeyError, ValueError) as exc:
            failures.append({"memo_id": memo_id, "error": str(exc)[:300]})
    decisions = Counter(row["falsum_security_decision"] for row in rows)
    app_decisions = Counter(row["truvian_security_decision"] for row in rows)
    signature_count = sum(row["signature_verified"] for row in rows)
    unsafe = sum(row["unsafe_clean_divergence"] for row in rows)
    restrictive = sum(row["restrictive_divergence"] for row in rows)
    response_checked = [row for row in rows if row["telegraph_response_contract_applicable"]]
    projection_checked = [row for row in rows if row["telegraph_onchain_projection_applicable"]]
    response_missing = Counter()
    response_invalid = Counter()
    onchain_missing = Counter()
    onchain_invalid = Counter()
    for row in response_checked:
        response_missing.update(row["telegraph_response_contract_missing_fields"])
        response_invalid.update(row["telegraph_response_contract_invalid_fields"].keys())
    for row in projection_checked:
        onchain_missing.update(row["telegraph_onchain_projection_missing_fields"])
        onchain_invalid.update(row["telegraph_onchain_projection_invalid_fields"].keys())
    response_contract_summary = {
        "schema_sha256": LIVE_SCHEMA_SHA256,
        "purchases_checked": len(rows),
        "responses_checked": len(response_checked),
        "not_answered": sum(row["telegraph_response_state"] == "NOT_ANSWERED" for row in rows),
        "failed_with_fields": sum(row["telegraph_response_state"] == "FAILED_WITH_FIELDS" for row in rows),
        "answered_without_object": sum(row["telegraph_response_state"] == "ANSWERED_WITHOUT_OBJECT" for row in rows),
        "offchain_valid": sum(row["telegraph_response_contract_valid"] is True for row in response_checked),
        "offchain_complete": sum(row["telegraph_response_contract_complete"] is True for row in response_checked),
        "offchain_invalid": sum(row["telegraph_response_contract_valid"] is False for row in response_checked),
        "offchain_missing_field_counts": dict(sorted(response_missing.items())),
        "offchain_invalid_field_counts": dict(sorted(response_invalid.items())),
        "onchain_projection_checked": len(projection_checked),
        "onchain_projection_not_applicable": len(rows) - len(projection_checked),
        "onchain_projection_valid": sum(row["telegraph_onchain_projection_valid"] is True for row in projection_checked),
        "onchain_projection_complete": sum(row["telegraph_onchain_projection_complete"] is True for row in projection_checked),
        "onchain_projection_invalid": sum(row["telegraph_onchain_projection_valid"] is False for row in projection_checked),
        "onchain_projection_missing_field_counts": dict(sorted(onchain_missing.items())),
        "onchain_projection_invalid_field_counts": dict(sorted(onchain_invalid.items())),
    }
    complete = len(rows) == len(protocol["memo_roster"]) and not failures
    return {
        "status": STATUS if complete and signature_count == len(rows) else "BLOCKED",
        "protocol_version": protocol["protocol_version"],
        "protocol_sha256": hashlib.sha256(PROTOCOL_PATH.read_bytes()).hexdigest(),
        "protocol_git_blob_sha": PROTOCOL_GIT_BLOB_SHA,
        "external_source": protocol["external_source"],
        "api_contract": protocol["api_contract"],
        "sample_sizes": {
            "frozen_memos": len(protocol["memo_roster"]),
            "fetched_memos": len(rows),
            "failures": len(failures),
            "signature_verified": signature_count,
            "security_purchases": len(rows),
            "signal_hash_present": sum(row["signal_hash_present"] for row in rows),
            "receipt_present": sum(row["receipt_present"] for row in rows),
        },
        "response_contract": response_contract_summary,
        "comparison": {
            "falsum_decisions": dict(sorted(decisions.items())),
            "truvian_security_decisions": dict(sorted(app_decisions.items())),
            "exact_agreements": sum(row["exact_agreement"] for row in rows),
            "unsafe_clean_divergences": unsafe,
            "restrictive_divergences": restrictive,
        },
        "failures": failures,
        "memos": rows,
        "scope": "owner-run read-only compatibility replay of a precommitted set of public Truvian memos; not a blind holdout or accuracy benchmark",
        "safety": {
            "paid_calls": False,
            "wallet_transactions": False,
            "signing_actions": False,
            "external_state_mutation": False,
            "model_inference": False,
            "raw_answers_in_artifact": False,
            "security_clearance": False,
            "independent_adoption": False,
        },
        "limits": [
            "Two memo fixtures were previously checked by the Truvian maintainer and are calibration, not independent review.",
            "The public memo store is bounded; an expired or missing frozen ID is reported, never replaced.",
            "The comparison is between two response-handling policies, not expert ground truth or vulnerability accuracy.",
            "A successful owner-run replay does not establish external adoption or Telegraph network improvement.",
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
            "comparison": report["comparison"],
            "response_contract": report["response_contract"],
            "failures": report["failures"],
        }, sort_keys=True, allow_nan=False))
        return 0 if report["status"] == STATUS else 1
    except (OSError, ReplayError, TypeError, KeyError, ValueError) as exc:
        parser.exit(1, "PHASE5CE TRUVIAN REPLAY FAILED: " + str(exc)[:300] + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
