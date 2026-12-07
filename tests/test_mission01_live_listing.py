import base64
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path

from falsum import mission01_live_listing as m


def b58(raw):
    n = int.from_bytes(raw, "big")
    out = ""
    while n:
        n, remainder = divmod(n, 58)
        out = m.ALPHABET[remainder] + out
    return "1" * (len(raw) - len(raw.lstrip(b"\0"))) + out


def account_raw(supply=8174006658804059, authority_byte=7):
    raw = bytearray()
    raw += struct.pack("<I", 1) + bytes([authority_byte]) * 32
    raw += struct.pack("<Q", supply) + bytes([6, 1])
    raw += struct.pack("<I", 1) + bytes([authority_byte + 1]) * 32
    assert len(raw) == 82
    return base64.b64encode(bytes(raw)).decode("ascii")


def response(url, payload, status=200, headers=None, method="GET", body=b""):
    raw = json.dumps(payload, separators=(",", ":")).encode()
    return {"url": url, "method": method, "request_headers": {}, "status": status,
            "headers": {k.lower(): v for k, v in (headers or {}).items()}, "raw": raw,
            "body_bytes": len(raw), "body_sha256": hashlib.sha256(raw).hexdigest(),
            "retrieved_at_utc": "2026-12-05T01:00:00Z"}


def fixture_fetcher(conflict=False, unavailable=None, canonical=True):
    base = "https://node.test"
    detail_url = f"{base}/engine/v1/intents/{m.LIVE_INTENT}"
    miners_url = f"{detail_url}/miners"
    catalogue = {"intents": [{"intent_name": m.LIVE_INTENT, "canonical": canonical,
                               "lifecycle_state": "active", "class": "judgment",
                               "family": "TOKEN_TOTAL_SUPPLY_VERIFY", "miner_count": 2}]}
    detail = {
        "intent_name": m.LIVE_INTENT, "class": "judgment", "family": "TOKEN_TOTAL_SUPPLY_VERIFY",
        "lifecycle": {"state": "active", "since": "2026-12-01T12:09:20Z"},
        "request": {"params": [{"name": "token", "type": "string", "required": True,
                                  "description": "Token symbol or contract address, and its chain"}]},
        "response": {"fields": [{"name": "total_supply", "type": "number", "scored": True,
                                   "unit": "whole tokens", "description": "Current total supply"}]},
    }
    miners = {"count": 2, "intent_id": m.LIVE_INTENT, "miners": [
        {"id": "4955", "slug": "zk-supply-guard", "name": "VerifyWire Pinned Token Supply",
         "compatible": True, "mapping": "code", "cost_per_call": "0.00",
         "compatible_endpoints": ["/supply"]},
        {"id": "6255", "slug": "a1-preflight", "name": "PREFLIGHT Infrastructure Signals",
         "compatible": True, "mapping": "llm", "cost_per_call": "0.00",
         "compatible_endpoints": ["/token-supply"]},
    ]}
    quote = {"x402Version": 2, "resource": {"url": f"{base}{m.ASK_PATH}"}, "accepts": [
        {"scheme": "exact", "network": "eip155:84532",
         "asset": "0x036CbD53842c5426634e7929541eC2318f3dCF7e",
         "payTo": "0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e", "amount": "10000",
         "maxTimeoutSeconds": 60, "extra": {"name": "USDC", "version": "2"}},
    ]}
    quote_header = base64.b64encode(json.dumps(quote).encode()).decode()
    supply = {"jsonrpc": "2.0", "result": {"context": {"apiVersion": "4.4.2", "slot": 100},
              "value": {"amount": "8174006658804059", "decimals": 6,
                         "uiAmountString": "8174006658.804059"}}, "id": 1}
    account = lambda authority=7: {"jsonrpc": "2.0", "result": {"context": {"apiVersion": "4.4.2", "slot": 101},
              "value": {"data": [account_raw(authority_byte=authority), "base64"],
                         "executable": False, "owner": m.TOKEN_PROGRAM, "space": 82}}, "id": 1}

    def fetch(url, *, method="GET", body=None, headers=None, timeout=30.0):
        if unavailable and unavailable in url:
            raise OSError("mock source unavailable")
        if url.endswith("/engine/v1/intents"):
            return response(url, catalogue)
        if url == detail_url:
            return response(url, detail)
        if url == miners_url:
            return response(url, miners)
        if url == f"{base}{m.ASK_PATH}":
            return response(url, {"error": "Payment required"}, status=402,
                            headers={"Payment-Required": quote_header}, method=method,
                            body=body or b"")
        if url == m.DEFAULT_SOLANA_RPC:
            request = json.loads((body or b"{}").decode())
            payload = supply if request["method"] == "getTokenSupply" else account()
            return response(url, payload, method=method, body=body or b"")
        if url == m.INDEPENDENT_SOLANA_RPC:
            return response(url, account(8 if conflict else 7), method=method, body=body or b"")
        raise AssertionError(f"unexpected URL {url}")

    return fetch


class LiveListingPreparationTests(unittest.TestCase):
    def test_realistic_candidate_live_contract_reference_and_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            result = m.prepare_listing(output=Path(directory) / "capture",
                                       base_url="https://node.test",
                                       fetcher=fixture_fetcher(),
                                       rpc_fetcher=fixture_fetcher(),
                                       captured_at_epoch=1000)
            self.assertEqual(result["status"], "UNPAID_PREPARATION_COMPLETE")
            envelope = result["memo"]
            memo = envelope["memo"]
            self.assertEqual(memo["decision"], "REVIEW")
            self.assertTrue(memo["live_intent_verified"])
            self.assertTrue(memo["provider_availability_verified"])
            self.assertTrue(memo["onchain_reference_frozen"])
            self.assertEqual(memo["candidate"]["mint"], m.TOKEN_MINT)
            self.assertEqual(memo["provider_availability"]["mapped_compatible_count"], 2)
            self.assertEqual(memo["procurement_cost"]["paid_micro_test_usdc"], "0")
            self.assertEqual(memo["procurement_cost"]["quoted_next_step_micro_test_usdc"], "10000")
            self.assertFalse(memo["listing_authorized"])
            self.assertEqual(envelope["memo_sha256"], hashlib.sha256(
                m._json_bytes(memo)).hexdigest())
            names = [item["name"] for item in result["inventory"]["files"]]
            self.assertIn("quote-summary.json", names)
            self.assertIn("state.db", names)
            self.assertNotIn("preparation-inventory.json", names)
            self.assertEqual(set(names), {
                "intent-catalogue.raw.json", "intent-schema.raw.json", "miner-availability.raw.json",
                "onchain-supply.rpc.json", "onchain-mint.rpc.json", "onchain-mint-independent.rpc.json",
                "request.json", "quote-body.raw.json", "quote-header.raw.txt", "quote-headers.json",
                "quote.json", "quote-summary.json",
                "packet.json", "manifest.json", "state-policy.json", "state.db",
                "listing-decision-memo.json", "listing-decision-memo.sha256",
            })

    def test_conflicting_independent_mint_evidence_holds(self):
        with tempfile.TemporaryDirectory() as directory:
            result = m.prepare_listing(output=Path(directory) / "conflict",
                                       base_url="https://node.test",
                                       fetcher=fixture_fetcher(),
                                       rpc_fetcher=fixture_fetcher(conflict=True),
                                       captured_at_epoch=1000)
            self.assertEqual(result["status"], "HOLD_LIVE_PREPARATION")
            self.assertEqual(result["memo"]["memo"]["reason"],
                             "HOLD_CONFLICTING_ONCHAIN_REFERENCE")
            self.assertFalse(result["memo"]["memo"]["onchain_reference_frozen"])
            self.assertFalse(result["memo"]["memo"]["listing_authorized"])

    def test_unavailable_provider_or_reference_holds_without_payment(self):
        for unavailable in ("/miners", m.DEFAULT_SOLANA_RPC):
            with self.subTest(unavailable=unavailable), tempfile.TemporaryDirectory() as directory:
                result = m.prepare_listing(output=Path(directory) / "unavailable",
                                           base_url="https://node.test",
                                           fetcher=fixture_fetcher(unavailable=unavailable),
                                           rpc_fetcher=fixture_fetcher(unavailable=unavailable),
                                           captured_at_epoch=1000)
                self.assertEqual(result["status"], "HOLD_LIVE_PREPARATION")
                self.assertFalse(result["memo"]["memo"]["payment_authorized"])
                self.assertEqual(result["memo"]["memo"]["procurement_cost"]["paid_request_count"], 0)

    def test_noncanonical_or_schema_less_intent_holds(self):
        with tempfile.TemporaryDirectory() as directory:
            result = m.prepare_listing(output=Path(directory) / "noncanonical",
                                       base_url="https://node.test",
                                       fetcher=fixture_fetcher(canonical=False),
                                       rpc_fetcher=fixture_fetcher(),
                                       captured_at_epoch=1000)
            self.assertEqual(result["status"], "HOLD_LIVE_PREPARATION")
            self.assertEqual(result["memo"]["memo"]["reason"],
                             "HOLD_LIVE_SOURCE_UNAVAILABLE_OR_INVALID")


if __name__ == "__main__":
    unittest.main()
