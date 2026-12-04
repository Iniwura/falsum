import base64
import hashlib
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from falsum.mission09_heartbeat import init_state, tick
from falsum.mission09_live_heartbeat import (
    LIVE_INTENT,
    PAID_CAPTURE_GUARD,
    PAID_CAPTURE_IMPLEMENTATION,
    TARGET,
    TARGET_TEXT,
    prepare_live_task,
)


def encoded(value):
    return base64.b64encode(json.dumps(value, separators=(",", ":")).encode()).decode()


def fixture_fetcher():
    catalogue = {"intents": [{"intent_name": LIVE_INTENT, "canonical": True,
                               "miner_count": 2, "lifecycle_state": "active"}]}
    detail = {
        "intent_name": LIVE_INTENT, "class": "judgment", "lifecycle": {"state": "active"},
        "request": {"params": [{"name": "target", "type": "string", "required": True}]},
        "response": {"fields": [
            {"name": "verdict", "type": "enum", "description": "Security verdict"},
            {"name": "vulnerability_count", "type": "number", "description": "Count"},
            {"name": "issues", "type": "list", "description": "Issues"},
            {"name": "summary", "type": "string", "description": "Summary"},
        ]},
    }
    miners = {"intent_id": LIVE_INTENT, "count": 2, "miners": [
        {"id": "6126", "slug": "livecert", "name": "LiveCert", "compatible": True,
         "cost_per_call": "0.00", "compatible_endpoints": ["/security-review"]},
        {"id": "4787", "slug": "secrev-depsdev", "name": "OSV", "compatible": True,
         "cost_per_call": "0.00", "compatible_endpoints": ["/query"]},
    ]}
    reference = {"vulns": [
        {"id": "GHSA-7mqq-6cf9-v2qp", "aliases": ["CVE-2026-34763"],
         "published": "2026-04-02T20:32:42Z", "modified": "2026-09-10T03:50:43Z",
         "summary": "Rack directory disclosure"},
        {"id": "GHSA-new1-new1-new1", "aliases": [],
         "published": "2026-12-03T00:00:00Z", "modified": "2026-12-03T00:01:00Z",
         "summary": "New Rack advisory"},
    ]}
    quote = {"x402Version": 2, "resource": {"url": "https://node.test/engine/v1/ask"},
             "accepts": [{"scheme": "exact", "network": "eip155:84532", "asset": "0xasset",
                          "payTo": "0xpayee", "amount": "10000", "maxTimeoutSeconds": 60,
                          "extra": {"name": "USDC", "version": "2"}}]}
    payloads = {
        "/engine/v1/intents": (200, catalogue),
        "/engine/v1/intents/SECURITY_REVIEW_GENERAL": (200, detail),
        "/engine/v1/intents/SECURITY_REVIEW_GENERAL/miners": (200, miners),
        "https://api.osv.dev/v1/query": (200, reference),
        "/engine/v1/ask": (402, {"error": "Payment required"}),
    }

    def fetch(url, *, method="GET", body=None, headers=None, timeout=30.0):
        key = url if url.startswith("https://api.osv.dev") else url.replace("https://node.test", "")
        status, payload = payloads[key]
        raw = json.dumps(payload, separators=(",", ":")).encode()
        response_headers = {"payment-required": encoded(quote)} if key == "/engine/v1/ask" else {}
        return {"url": url, "method": method, "request_headers": headers or {},
                "status": status, "headers": response_headers, "raw": raw,
                "body_bytes": len(raw), "body_sha256": hashlib.sha256(raw).hexdigest(),
                "retrieved_at_utc": "2026-12-05T00:00:00Z"}
    return fetch


class LiveHeartbeatTests(unittest.TestCase):
    def test_live_contract_reference_quote_and_heartbeat_are_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            summary = prepare_live_task(output=Path(directory) / "capture",
                                        base_url="https://node.test", fetcher=fixture_fetcher(),
                                        captured_at_epoch=1000)
            self.assertEqual(summary["status"], "UNPAID_PREPARATION_COMPLETE")
            self.assertEqual(summary["intent"], LIVE_INTENT)
            self.assertEqual(summary["target_text"], TARGET_TEXT)
            self.assertEqual(summary["provider_availability"]["listed_count"], 2)
            self.assertEqual(summary["provider_availability"]["mapped_compatible_count"], 1)
            self.assertEqual(summary["independent_reference"]["advisory_count"], 2)
            self.assertEqual(summary["unpaid_quote"]["http_status"], 402)
            self.assertFalse(summary["unpaid_quote"]["payment_header_sent"])
            self.assertFalse(summary["safety"]["paid_post_made"])
            self.assertEqual(summary["heartbeat"]["budget_micro"], 0)
            self.assertEqual(summary["heartbeat"]["quote_micro"], 10000)
            rows = summary["heartbeat"]["rows"]
            self.assertEqual([row["review_reused"] for row in rows], [False, True, True])
            self.assertTrue(summary["heartbeat"]["persistent_restart"])
            self.assertTrue(all(row["procurement"] == "HOLD_INSUFFICIENT_BUDGET" for row in rows))
            self.assertTrue(all(row["payment_authorized"] is False for row in rows))
            self.assertEqual(summary["paid_capture_reuse"]["implementation"], PAID_CAPTURE_IMPLEMENTATION)
            self.assertEqual(summary["paid_capture_reuse"]["single_payment_guard"], PAID_CAPTURE_GUARD)

    def test_live_preflight_rejects_noncanonical_intent_before_quote(self):
        original = fixture_fetcher()
        calls = []

        def altered(url, **kwargs):
            calls.append((url, kwargs.get("method")))
            response = original(url, **kwargs)
            if url.endswith("/engine/v1/intents"):
                payload = json.loads(response["raw"])
                payload["intents"][0]["canonical"] = False
                response["raw"] = json.dumps(payload).encode()
            return response

        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                prepare_live_task(output=Path(directory) / "capture", base_url="https://node.test",
                                  fetcher=altered, captured_at_epoch=1000)
        self.assertNotIn(("https://node.test/engine/v1/ask", "POST"), calls)

    def test_freshness_checks_remain_in_existing_heartbeat(self):
        raw = json.dumps({"intent": LIVE_INTENT, "target": TARGET,
                          "references": ["GHSA-7mqq-6cf9-v2qp"],
                          "response": {"verdict": "Needs changes", "vulnerability_count": 1,
                                       "issues": ["GHSA-7mqq-6cf9-v2qp"], "summary": "reference"}}).encode()
        digest = hashlib.sha256(raw).hexdigest()
        manifest = json.dumps({"task_id": "freshness", "packet_sha256": digest,
                               "captured_at_epoch": 1000, "ttl_seconds": 10,
                               "budget_micro": 0, "quote_micro": 10000,
                               "purchase_state": "NOT_ATTEMPTED"}).encode()
        db = sqlite3.connect(":memory:", isolation_level=None)
        init_state(db)
        self.assertEqual(tick(db, manifest, raw, 999)["decision"], "HOLD_FUTURE_TIMESTAMP")
        self.assertEqual(tick(db, manifest, raw, 1010)["decision"], "HOLD_STALE_PACKET")
        db.close()


if __name__ == "__main__":
    unittest.main()
