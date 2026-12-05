"""Unpaid Mission 01 exchange-listing preparation.

The preparation reads the live canonical token-supply Intent, its provider
market, an x402 quote, and public Solana JSON-RPC reference data.  It never
creates a payment header, accesses a wallet, or treats a provider result as a
listing clearance.  The output is a local-integrity, tamper-evident memo with
an explicit REVIEW decision.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sqlite3
import struct
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .mission09_heartbeat import init_state
from .mission01_listing_preflight import base_memo as existing_listing_preflight_memo


LIVE_INTENT = "TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL"
DEFAULT_NODE = "https://devnode.telegraphprotocol.com"
DEFAULT_SOLANA_RPC = "https://api.mainnet-beta.solana.com"
INDEPENDENT_SOLANA_RPC = "https://solana-rpc.publicnode.com"
ASK_PATH = "/engine/v1/ask"
TOKEN_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
# Observed from the public mint account.  It is retained as an operator
# input/proxy only; it is not authenticated as a treasury wallet.
DECLARED_TREASURY_WALLET = "BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG"
TOKEN = {
    "name": "USDC",
    "symbol": "USDC",
    "network": "solana-mainnet",
    "mint": TOKEN_MINT,
    "treasury_wallet": DECLARED_TREASURY_WALLET,
}
TARGET_TEXT = f"USDC on Solana at mint {TOKEN_MINT}"
TASK_ID = "mission01-usdc-solana-token-supply"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_MINERS = 2000
MAX_OFFERS = 20
EXPECTED_DECIMALS = 6
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


class LiveListingPreparationError(ValueError):
    """A live contract or independent reference could not be proven."""


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _json_bytes(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _pretty(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True,
                       indent=2, allow_nan=False) + "\n").encode("utf-8")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise LiveListingPreparationError(message)


def fetch_bytes(
    url: str,
    *,
    method: str = "GET",
    body: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Fetch bounded public bytes, preserving HTTP error bodies."""
    request_headers = dict(headers or {})
    request = Request(url, data=body, headers=request_headers, method=method)
    response_headers: Any = {}
    try:
        with urlopen(request, timeout=timeout) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
            status = int(response.status)
            response_headers = response.headers
    except HTTPError as error:
        raw = error.read(MAX_RESPONSE_BYTES + 1)
        status = int(error.code)
        response_headers = error.headers
    except (URLError, TimeoutError, OSError) as error:
        raise LiveListingPreparationError(
            f"public read failed: {type(error).__name__}") from error
    _require(len(raw) <= MAX_RESPONSE_BYTES, "public response exceeds byte limit")
    try:
        normalized_headers = {str(k).lower(): str(v)
                              for k, v in response_headers.items()}
    except AttributeError as error:
        raise LiveListingPreparationError("invalid response headers") from error
    return {
        "url": url,
        "method": method,
        "request_headers": request_headers,
        "status": status,
        "headers": normalized_headers,
        "raw": raw,
        "body_bytes": len(raw),
        "body_sha256": _sha256(raw),
        "retrieved_at_utc": _utc(),
    }


def _json_response(result: dict[str, Any], label: str) -> Any:
    try:
        return json.loads(result["raw"].decode("utf-8"))
    except (KeyError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LiveListingPreparationError(f"{label} is not valid JSON") from error


def _header(result: dict[str, Any], name: str) -> str | None:
    headers = result.get("headers")
    if not isinstance(headers, dict):
        return None
    value = headers.get(name.lower())
    return value if isinstance(value, str) else None


def _decode_header(value: str, label: str) -> dict[str, Any]:
    try:
        parsed = json.loads(base64.b64decode(value, validate=True).decode("utf-8"))
    except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise LiveListingPreparationError(f"{label} is not base64 JSON") from error
    _require(isinstance(parsed, dict), f"{label} must be an object")
    return parsed


def _find_field(items: Any, name: str) -> dict[str, Any]:
    _require(isinstance(items, list), "live schema field list is missing")
    matches = [item for item in items
               if isinstance(item, dict) and item.get("name") == name]
    _require(len(matches) == 1, f"live schema field {name!r} is missing or duplicated")
    return matches[0]


def _public_offer(offer: dict[str, Any]) -> dict[str, Any]:
    extra = offer.get("extra")
    return {
        "scheme": offer.get("scheme"),
        "network": offer.get("network"),
        "asset": offer.get("asset"),
        "payTo": offer.get("payTo"),
        "amount": str(offer.get("amount")) if offer.get("amount") is not None else None,
        "maxTimeoutSeconds": offer.get("maxTimeoutSeconds"),
        "extra": {
            "name": extra.get("name") if isinstance(extra, dict) else None,
            "version": extra.get("version") if isinstance(extra, dict) else None,
        },
    }


def _write_exclusive(directory: Path, name: str, raw: bytes) -> None:
    with (directory / name).open("xb") as handle:
        handle.write(raw)


def _write_json(directory: Path, name: str, value: Any) -> None:
    _write_exclusive(directory, name, _pretty(value))


def _base_memo(reason: str = "LIVE_PROVIDER_RESULT_NOT_PURCHASED") -> dict[str, Any]:
    memo = existing_listing_preflight_memo()
    memo.update({
        "schema": "falsum.mission01.listing-decision-memo.v2",
        "decision": "REVIEW",
        "reason": reason,
        "classification": "EXCHANGE_LISTING_UNPAID_PREPARATION",
        "candidate": dict(TOKEN),
        "existing_dependency_preflight": "NOT_RUN_NO_DEPENDENCY_DECLARATION",
        "candidate_selection": {
            "basis": "public Solana mainnet mint with observed initialized SPL Token mint account",
            "mint": TOKEN_MINT,
            "treasury_wallet_role": "operator-declared proxy only; not authenticated as treasury",
        },
        "findings": [],
        "live_intent_verified": False,
        "provider_availability_verified": False,
        "onchain_reference_frozen": False,
        "source_authenticated": False,
        "independent_reference": None,
        "live_intent": None,
        "provider_availability": None,
        "procurement_cost": {
            "currency": "TEST_USDC",
            "paid_request_count": 0,
            "paid_micro_test_usdc": "0",
            "quoted_next_step_micro_test_usdc": None,
            "budget_micro_test_usdc": "0",
            "quote_http_status": None,
            "payment_attempted": False,
            "wallet_accessed": False,
            "wallet_policy": "Rabby only if separately authorized later",
        },
        "uncertainty": [
            "No paid provider response was acquired; provider quality and a useful provider answer remain unverified.",
            "The declared treasury wallet is an operator input/proxy, not authenticated ownership or control.",
            "No contract audit, sanctions screen, market-integrity or authenticity result is established.",
            "On-chain supply is time-varying; the frozen observation is not a permanent supply claim.",
        ],
        "unresolved_domains": [
            "TREASURY_OWNERSHIP_AND_BALANCES",
            "CONTRACT_AUTHENTICITY_AND_CODE_AUDIT",
            "SANCTIONS_AND_COUNTERPARTY_SCREENING",
            "TOKEN_SUPPLY_AND_MARKET_INTEGRITY",
            "LISTING_SPECIFIC_PROVIDER_RESULT",
        ],
        "listing_authorized": False,
        "payment_authorized": False,
        "automatic_action_authorized": False,
        "security_clearance": False,
        "mission_complete": False,
        "competition_eligibility_confirmed": False,
    })
    return memo


def _envelope(memo: dict[str, Any]) -> dict[str, Any]:
    return {
        "memo": memo,
        "memo_sha256": _sha256(_json_bytes(memo)),
        "digest_scope": "CANONICAL_MEMO_LOCAL_INTEGRITY_ONLY",
        "signature_verified": False,
        "external_digest_anchor_verified": False,
    }


def _b58(raw: bytes) -> str:
    number = int.from_bytes(raw, "big")
    out = ""
    while number:
        number, remainder = divmod(number, 58)
        out = ALPHABET[remainder] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + out


def _decode_mint_account(account_result: dict[str, Any], label: str) -> dict[str, Any]:
    payload = _json_response(account_result, label)
    value = payload.get("result", {}).get("value") if isinstance(payload, dict) else None
    _require(isinstance(value, dict), f"{label} has no account value")
    data = value.get("data")
    _require(isinstance(data, list) and len(data) == 2 and data[1] == "base64",
             f"{label} does not contain base64 account data")
    try:
        raw = base64.b64decode(data[0], validate=True)
    except (ValueError, TypeError) as error:
        raise LiveListingPreparationError(f"{label} account data is not base64") from error
    _require(len(raw) == 82, f"{label} is not an SPL Token mint account")
    mint_authority_option = struct.unpack_from("<I", raw, 0)[0]
    mint_authority = _b58(raw[4:36]) if mint_authority_option else None
    supply = struct.unpack_from("<Q", raw, 36)[0]
    decimals = raw[44]
    initialized = raw[45] == 1
    freeze_option = struct.unpack_from("<I", raw, 46)[0]
    freeze_authority = _b58(raw[50:82]) if freeze_option else None
    _require(value.get("owner") == TOKEN_PROGRAM, f"{label} owner is not the SPL Token program")
    _require(isinstance(value.get("space"), int) and value["space"] == 82,
             f"{label} account size is not a mint")
    _require(decimals == EXPECTED_DECIMALS, f"{label} decimals changed")
    _require(initialized, f"{label} mint is not initialized")
    return {
        "owner": value["owner"],
        "space": value["space"],
        "decimals": decimals,
        "initialized": initialized,
        "supply_base_units": str(supply),
        "mint_authority": mint_authority,
        "freeze_authority": freeze_authority,
        "context_slot": payload.get("result", {}).get("context", {}).get("slot"),
        "api_version": payload.get("result", {}).get("context", {}).get("apiVersion"),
    }


def _rpc(
    fetcher: Callable[..., dict[str, Any]],
    url: str,
    method: str,
    params: list[Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    raw_request = _json_bytes(request)
    result = fetcher(url, method="POST", body=raw_request,
                     headers={"Content-Type": "application/json",
                              "User-Agent": "FALSUM-Mission01-live-prep/1.0"})
    payload = _json_response(result, f"Solana {method}")
    _require(result.get("status") == 200 and isinstance(payload, dict)
             and payload.get("jsonrpc") == "2.0" and payload.get("id") == 1
             and not payload.get("error"), f"Solana {method} unavailable or invalid")
    return result, payload


def _reference_evidence(fetcher: Callable[..., dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    supply_result, supply_payload = _rpc(
        fetcher, DEFAULT_SOLANA_RPC, "getTokenSupply",
        [TOKEN_MINT, {"commitment": "finalized"}],
    )
    supply_value = supply_payload.get("result", {}).get("value")
    _require(isinstance(supply_value, dict), "Solana supply result has no value")
    _require(str(supply_value.get("amount", "")).isdigit()
             and supply_value.get("decimals") == EXPECTED_DECIMALS,
             "Solana supply result is malformed")
    supply_summary = {
        "amount_base_units": str(supply_value["amount"]),
        "decimals": supply_value["decimals"],
        "ui_amount_string": supply_value.get("uiAmountString"),
        "context_slot": supply_payload.get("result", {}).get("context", {}).get("slot"),
        "api_version": supply_payload.get("result", {}).get("context", {}).get("apiVersion"),
    }
    account_a_result, _ = _rpc(
        fetcher, DEFAULT_SOLANA_RPC, "getAccountInfo",
        [TOKEN_MINT, {"encoding": "base64", "commitment": "finalized"}],
    )
    account_b_result, _ = _rpc(
        fetcher, INDEPENDENT_SOLANA_RPC, "getAccountInfo",
        [TOKEN_MINT, {"encoding": "base64", "commitment": "finalized"}],
    )
    account_a = _decode_mint_account(account_a_result, "primary mint account")
    account_b = _decode_mint_account(account_b_result, "independent mint account")
    stable_keys = ("owner", "space", "decimals", "initialized",
                   "mint_authority", "freeze_authority")
    _require(all(account_a[key] == account_b[key] for key in stable_keys),
             "conflicting independent Solana mint-account evidence")
    supply_crosscheck = (
        "MATCH" if account_a["supply_base_units"] == supply_summary["amount_base_units"]
        else "TEMPORAL_OBSERVATIONS_DIFFER_ACROSS_SLOTS"
    )
    sources = [
        {
            "source": "Solana public JSON-RPC",
            "url": DEFAULT_SOLANA_RPC,
            "method": "getTokenSupply",
            "http_status": supply_result["status"],
            "response_sha256": supply_result["body_sha256"],
            "body_bytes": supply_result["body_bytes"],
            "context_slot": supply_summary["context_slot"],
            "retrieved_at_utc": supply_result["retrieved_at_utc"],
        },
        {
            "source": "Solana public JSON-RPC",
            "url": DEFAULT_SOLANA_RPC,
            "method": "getAccountInfo",
            "http_status": account_a_result["status"],
            "response_sha256": account_a_result["body_sha256"],
            "body_bytes": account_a_result["body_bytes"],
            "context_slot": account_a["context_slot"],
            "retrieved_at_utc": account_a_result["retrieved_at_utc"],
        },
        {
            "source": "PublicNode Solana JSON-RPC",
            "url": INDEPENDENT_SOLANA_RPC,
            "method": "getAccountInfo",
            "http_status": account_b_result["status"],
            "response_sha256": account_b_result["body_sha256"],
            "body_bytes": account_b_result["body_bytes"],
            "context_slot": account_b["context_slot"],
            "retrieved_at_utc": account_b_result["retrieved_at_utc"],
        },
    ]
    return {
        "schema": "falsum.mission01.independent-solana-reference.v1",
        "network": "solana-mainnet",
        "mint": TOKEN_MINT,
        "token_program": TOKEN_PROGRAM,
        "supply_observation": supply_summary,
        "mint_account": {key: account_a[key] for key in account_a},
        "independent_stable_field_match": True,
        "supply_crosscheck": supply_crosscheck,
        "sources": sources,
    }, [
        {"raw_name": "onchain-supply.rpc.json", "raw": supply_result["raw"]},
        {"raw_name": "onchain-mint.rpc.json", "raw": account_a_result["raw"]},
        {"raw_name": "onchain-mint-independent.rpc.json", "raw": account_b_result["raw"]},
    ]


def _live_contract(
    fetcher: Callable[..., dict[str, Any]], base_url: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    base = base_url.rstrip("/")
    catalogue_url = base + "/engine/v1/intents"
    intent_url = base + "/engine/v1/intents/" + quote(LIVE_INTENT, safe="")
    miners_url = intent_url + "/miners"
    headers = {"Accept": "application/json", "User-Agent": "FALSUM-Mission01-live-prep/1.0"}
    catalogue = fetcher(catalogue_url, method="GET", headers=headers)
    detail = fetcher(intent_url, method="GET", headers=headers)
    miners_result = fetcher(miners_url, method="GET", headers=headers)
    _require(catalogue.get("status") == 200 and detail.get("status") == 200
             and miners_result.get("status") == 200,
             "live Intent/schema/provider read failed")
    catalogue_json = _json_response(catalogue, "Intent catalogue")
    detail_json = _json_response(detail, "Intent detail")
    miners_json = _json_response(miners_result, "provider availability")
    intents = catalogue_json.get("intents") if isinstance(catalogue_json, dict) else None
    entry = next((item for item in intents or []
                  if isinstance(item, dict) and item.get("intent_name") == LIVE_INTENT), None)
    _require(isinstance(entry, dict) and entry.get("canonical") is True
             and entry.get("lifecycle_state") == "active",
             "canonical active live Intent is unavailable")
    _require(detail_json.get("intent_name") == LIVE_INTENT
             and detail_json.get("class") == "judgment",
             "live Intent identity or class changed")
    lifecycle = detail_json.get("lifecycle")
    _require(isinstance(lifecycle, dict) and lifecycle.get("state") == "active",
             "live Intent is not active")
    token_field = _find_field(detail_json.get("request", {}).get("params"), "token")
    _require(token_field.get("type") == "string" and token_field.get("required") is True,
             "live token request schema changed")
    total_supply = _find_field(detail_json.get("response", {}).get("fields"), "total_supply")
    _require(total_supply.get("type") == "number" and total_supply.get("scored") is True,
             "live total_supply response schema changed")
    rows = miners_json.get("miners") if isinstance(miners_json, dict) else None
    _require(isinstance(rows, list) and 0 < len(rows) <= MAX_MINERS,
             "provider availability shape is missing or too large")
    public_rows = []
    compatible_rows = []
    for item in rows:
        if not isinstance(item, dict):
            continue
        row = {
            "id": item.get("id"),
            "slug": item.get("slug"),
            "name": item.get("name"),
            "compatible": item.get("compatible"),
            "mapping": item.get("mapping"),
            "cost_per_call": item.get("cost_per_call"),
            "compatible_endpoints": item.get("compatible_endpoints"),
        }
        public_rows.append(row)
        endpoints = item.get("compatible_endpoints")
        if item.get("compatible") is True and isinstance(endpoints, list) and endpoints:
            compatible_rows.append(row)
    _require(compatible_rows, "no compatible live provider is listed")
    return {
        "live_intent": {
            "name": LIVE_INTENT,
            "catalogue_url": catalogue_url,
            "catalogue_sha256": catalogue["body_sha256"],
            "detail_url": intent_url,
            "detail_sha256": detail["body_sha256"],
            "canonical": True,
            "class": detail_json["class"],
            "family": detail_json.get("family"),
            "lifecycle": lifecycle,
            "request": {"name": token_field["name"], "type": token_field["type"],
                         "required": token_field["required"],
                         "description": token_field.get("description")},
            "response": {"name": total_supply["name"], "type": total_supply["type"],
                          "scored": total_supply["scored"],
                          "description": total_supply.get("description"),
                          "unit": total_supply.get("unit")},
        },
        "provider_availability": {
            "url": miners_url,
            "http_status": miners_result["status"],
            "body_sha256": miners_result["body_sha256"],
            "listed_count": len(public_rows),
            "mapped_compatible_count": len(compatible_rows),
            "providers": compatible_rows,
        },
    }, [
        {"raw_name": "intent-catalogue.raw.json", "raw": catalogue["raw"]},
        {"raw_name": "intent-schema.raw.json", "raw": detail["raw"]},
        {"raw_name": "miner-availability.raw.json", "raw": miners_result["raw"]},
    ]


def _quote(
    fetcher: Callable[..., dict[str, Any]], base_url: str,
) -> tuple[dict[str, Any], dict[str, Any], bytes]:
    ask_url = base_url.rstrip("/") + ASK_PATH
    request = {"intent": LIVE_INTENT, "params": {"token": TARGET_TEXT}}
    request_raw = _json_bytes(request)
    quote_result = fetcher(
        ask_url, method="POST", body=request_raw,
        headers={"Accept": "application/json", "Content-Type": "application/json",
                 "User-Agent": "FALSUM-Mission01-live-prep/1.0"},
    )
    _require(quote_result.get("status") == 402,
             f"unpaid quote expected HTTP 402, got {quote_result.get('status')}")
    quote_header = _header(quote_result, "payment-required")
    _require(quote_header is not None, "unpaid quote lacks payment-required header")
    envelope = _decode_header(quote_header, "payment-required")
    _require(envelope.get("x402Version") == 2
             and envelope.get("resource", {}).get("url") == ask_url,
             "unpaid quote contract changed")
    offers = envelope.get("accepts")
    _require(isinstance(offers, list) and 0 < len(offers) <= MAX_OFFERS,
             "unpaid quote has no valid offers")
    public_offers = [_public_offer(item) for item in offers if isinstance(item, dict)]
    selected = [item for item in public_offers
                if item.get("scheme") == "exact"
                and item.get("network") == "eip155:84532"
                and isinstance(item.get("amount"), str)
                and item["amount"].isdigit()]
    _require(len(selected) == 1, "Rabby-compatible Base Sepolia quote is unavailable or ambiguous")
    selected_offer = selected[0]
    _require(int(selected_offer["amount"]) <= 10000,
             "quote exceeds the unpaid-preparation cap")
    return {
        "url": ask_url,
        "method": "POST",
        "request": request,
        "request_sha256": _sha256(request_raw),
        "http_status": quote_result["status"],
        "body_sha256": quote_result["body_sha256"],
        "header_sha256": _sha256(quote_header.encode("ascii")),
        "x402_version": envelope["x402Version"],
        "quote_envelope": envelope,
        "offers": public_offers,
        "selected_offer": selected_offer,
        "payment_header_sent": False,
        "payment_attempted": False,
    }, {
        "raw_name": "quote-body.raw.json", "raw": quote_result["raw"]
    }, quote_header.encode("ascii")


def _inventory(directory: Path, names: list[str]) -> dict[str, Any]:
    files = []
    captured = _utc()
    for name in names:
        path = directory / name
        _require(path.is_file(), f"preparation inventory missing {name}")
        raw = path.read_bytes()
        files.append({"name": name, "bytes": len(raw), "sha256": _sha256(raw),
                      "captured_at_utc": captured})
    return {
        "schema": "falsum.mission01.preparation-file-inventory.v1",
        "scope": "preparation files only; this inventory file is intentionally excluded",
        "files": files,
    }


def _write_hold(output: Path, reason: str, detail: str) -> dict[str, Any]:
    memo = _base_memo(reason)
    memo["uncertainty"].insert(0, detail)
    envelope = _envelope(memo)
    _write_json(output, "listing-decision-memo.json", envelope)
    _write_exclusive(output, "listing-decision-memo.sha256",
                     (envelope["memo_sha256"] + "\n").encode("ascii"))
    names = ["listing-decision-memo.json", "listing-decision-memo.sha256"]
    inventory = _inventory(output, names)
    _write_json(output, "preparation-inventory.json", inventory)
    return {"status": "HOLD_LIVE_PREPARATION", "error": detail,
            "memo": envelope, "inventory": inventory}


def _prepare_listing(
    *, output: Path, base_url: str, rpc_fetcher: Callable[..., dict[str, Any]],
    fetcher: Callable[..., dict[str, Any]], captured_at_epoch: int | None,
    budget_micro: int, ttl_seconds: int,
) -> dict[str, Any]:
    _require(type(budget_micro) is int and 0 <= budget_micro <= 10**12,
             "invalid budget")
    _require(type(ttl_seconds) is int and 1 <= ttl_seconds <= 86400, "invalid TTL")
    output = output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    live, live_raw = _live_contract(fetcher, base_url)
    reference, reference_raw = _reference_evidence(rpc_fetcher)
    quote_summary, quote_raw, quote_header = _quote(fetcher, base_url)
    request_raw = _json_bytes(quote_summary["request"])
    selected_amount = int(quote_summary["selected_offer"]["amount"])
    captured = captured_at_epoch if captured_at_epoch is not None else int(time.time())
    _require(type(captured) is int and 0 <= captured <= 2**53 - 1,
             "invalid capture timestamp")
    packet = {
        "intent": LIVE_INTENT,
        "target": TOKEN,
        "reference_sha256": _sha256(_json_bytes(reference)),
        "decision": "REVIEW",
        "provider_result_obtained": False,
    }
    packet_raw = _json_bytes(packet)
    manifest = {
        "task_id": TASK_ID,
        "packet_sha256": _sha256(packet_raw),
        "captured_at_epoch": captured,
        "ttl_seconds": ttl_seconds,
        "budget_micro": budget_micro,
        "quote_micro": selected_amount,
        "purchase_state": "NOT_ATTEMPTED",
    }
    manifest_raw = _json_bytes(manifest)
    memo = _base_memo()
    memo.update({
        "source_authenticated": True,
        "live_intent_verified": True,
        "provider_availability_verified": True,
        "onchain_reference_frozen": True,
        "live_intelligence": "TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL",
        "procurement_quote_micro_test_usdc": str(selected_amount),
        "live_intent": live["live_intent"],
        "provider_availability": live["provider_availability"],
        "independent_reference": reference,
        "procurement_cost": {
            "currency": "TEST_USDC",
            "paid_request_count": 0,
            "paid_micro_test_usdc": "0",
            "quoted_next_step_micro_test_usdc": str(selected_amount),
            "budget_micro_test_usdc": str(budget_micro),
            "quote_http_status": quote_summary["http_status"],
            "quote_body_sha256": quote_summary["body_sha256"],
            "quote_header_sha256": quote_summary["header_sha256"],
            "payment_attempted": False,
            "wallet_accessed": False,
            "wallet_policy": "Rabby only if separately authorized later",
        },
        "listing_specific_quote": quote_summary,
        "findings": [
            "The candidate mint is initialized under the SPL Token program with six decimals.",
            "Mint and freeze authorities are present in the frozen public mint-account observations; authority presence is not itself a fraud finding.",
            "The live TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL contract is canonical, active, judgment-class and schema-bound, with compatible providers listed.",
            "Only an unpaid HTTP 402 quote was obtained; no provider answer or listing-specific quality finding exists.",
        ],
        "reason": "LIVE_PROVIDER_RESULT_NOT_PURCHASED",
    })
    _write_exclusive(output, "intent-catalogue.raw.json", live_raw[0]["raw"])
    _write_exclusive(output, "intent-schema.raw.json", live_raw[1]["raw"])
    _write_exclusive(output, "miner-availability.raw.json", live_raw[2]["raw"])
    for item in reference_raw:
        _write_exclusive(output, item["raw_name"], item["raw"])
    _write_exclusive(output, "request.json", request_raw)
    _write_exclusive(output, "quote-body.raw.json", quote_raw["raw"])
    _write_exclusive(output, "quote-header.raw.txt", quote_header)
    # The shared paid adapter reads these exact preparation filenames.  Keep
    # them alongside the raw captures so the preflight inventory cannot pass
    # while the production path later fails on a missing quote file.
    _write_json(output, "quote-headers.json",
                {"payment-required": quote_header.decode("ascii")})
    _write_json(output, "quote.json", quote_summary["quote_envelope"])
    _write_json(output, "quote-summary.json", quote_summary)
    _write_exclusive(output, "packet.json", packet_raw)
    _write_exclusive(output, "manifest.json", manifest_raw)
    _write_json(output, "state-policy.json", {
        "budget_micro": budget_micro, "quote_micro": selected_amount,
        "ttl_seconds": ttl_seconds, "purchase_state": "NOT_ATTEMPTED",
        "payment_authorized": False,
    })
    state_path = output / "state.db"
    db = sqlite3.connect(state_path, isolation_level=None)
    try:
        init_state(db)
    finally:
        db.close()
    envelope = _envelope(memo)
    _write_json(output, "listing-decision-memo.json", envelope)
    _write_exclusive(output, "listing-decision-memo.sha256",
                     (envelope["memo_sha256"] + "\n").encode("ascii"))
    names = [
        "intent-catalogue.raw.json", "intent-schema.raw.json", "miner-availability.raw.json",
        "onchain-supply.rpc.json", "onchain-mint.rpc.json", "onchain-mint-independent.rpc.json",
        "request.json", "quote-body.raw.json", "quote-header.raw.txt", "quote-headers.json",
        "quote.json", "quote-summary.json",
        "packet.json", "manifest.json", "state-policy.json", "state.db",
        "listing-decision-memo.json", "listing-decision-memo.sha256",
    ]
    inventory = _inventory(output, names)
    _write_json(output, "preparation-inventory.json", inventory)
    return {"status": "UNPAID_PREPARATION_COMPLETE", "memo": envelope,
            "inventory": inventory, "manifest": manifest}


def prepare_listing(
    *, output: Path, base_url: str = DEFAULT_NODE,
    fetcher: Callable[..., dict[str, Any]] = fetch_bytes,
    rpc_fetcher: Callable[..., dict[str, Any]] = fetch_bytes,
    captured_at_epoch: int | None = None, budget_micro: int = 0,
    ttl_seconds: int = 300,
) -> dict[str, Any]:
    """Prepare a listing memo; source conflict/unavailability stays REVIEW."""
    try:
        return _prepare_listing(output=output, base_url=base_url,
                                fetcher=fetcher, rpc_fetcher=rpc_fetcher,
                                captured_at_epoch=captured_at_epoch,
                                budget_micro=budget_micro, ttl_seconds=ttl_seconds)
    except LiveListingPreparationError as error:
        output = Path(output).resolve()
        if not output.exists():
            output.mkdir(parents=True, exist_ok=False)
        reason = ("HOLD_CONFLICTING_ONCHAIN_REFERENCE"
                  if "conflicting" in str(error).lower()
                  else "HOLD_LIVE_SOURCE_UNAVAILABLE_OR_INVALID")
        return _write_hold(output, reason, str(error))
    except (OSError, TypeError, ValueError, KeyError, IndexError,
            OverflowError, RecursionError, sqlite3.Error) as error:
        output = Path(output).resolve()
        if not output.exists():
            output.mkdir(parents=True, exist_ok=False)
        return _write_hold(output, "HOLD_LIVE_SOURCE_UNAVAILABLE_OR_INVALID", str(error))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True)
    parser.add_argument("--base-url", default=DEFAULT_NODE)
    parser.add_argument("--budget-micro", type=int, default=0)
    parser.add_argument("--ttl-seconds", type=int, default=300)
    args = parser.parse_args(argv)
    result = prepare_listing(output=Path(args.out), base_url=args.base_url,
                             budget_micro=args.budget_micro,
                             ttl_seconds=args.ttl_seconds)
    print(json.dumps({"status": result["status"],
                      "memo_sha256": result["memo"]["memo_sha256"],
                      "decision": result["memo"]["memo"]["decision"],
                      "reason": result["memo"]["memo"]["reason"]}, sort_keys=True))
    return 0 if result["status"] == "UNPAID_PREPARATION_COMPLETE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
