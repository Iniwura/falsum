from __future__ import annotations

import json
import os
from pathlib import Path
import unittest

from scripts.phase5ce_verify_truvian_live_run import inspect_run_log, verify_sources

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "data/phase5ce-truvian-live-run-2026-11-30.json"
TRUVIAN_ROOT = Path(os.environ["TRUVIAN_ROOT"]) if os.environ.get("TRUVIAN_ROOT") else None


@unittest.skipUnless(TRUVIAN_ROOT is not None, "requires the pinned public Truvian source checkout")
class PublishedTruvianRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        cls.source_blobs = verify_sources(TRUVIAN_ROOT, cls.protocol["external_app"])
        cls.run_summary = inspect_run_log(TRUVIAN_ROOT, cls.protocol)

    def test_run_is_a_real_security_review_general_application_purchase(self) -> None:
        purchase = self.run_summary["security_purchase"]
        self.assertEqual(purchase["intent"], "SECURITY_REVIEW_GENERAL")
        self.assertEqual(purchase["miner"], "TxLens")
        self.assertEqual(purchase["cost_usd"], 0.02)
        self.assertTrue(purchase["signal_hash_present"])
        self.assertTrue(purchase["receipt_hash_present"])

    def test_application_fails_closed_when_the_security_answer_did_not_examine_the_target(self) -> None:
        self.assertEqual(self.run_summary["app_decision"], "REVIEW")
        self.assertEqual(
            self.run_summary["security_finding"],
            {"rule": "security.not_examined", "severity": "review"},
        )

    def test_signed_memo_reference_is_pinned_to_the_published_run(self) -> None:
        self.assertEqual(self.run_summary["memo"]["id"], "KCuNceVo")
        self.assertEqual(
            self.run_summary["memo"]["sha256"],
            "3a0a74a51ea4885aa86e43e86cbb8879c38adde5188b7aa11607baba67b01279",
        )
        self.assertTrue(self.run_summary["memo"]["signature_present"])
        self.assertTrue(self.run_summary["memo"]["run_log_verification"])

    def test_session_is_explicitly_test_usdc_on_telegraph_devnode(self) -> None:
        self.assertEqual(
            self.run_summary["session_network"],
            "Telegraph devnode, paid in test USDC (Season II)",
        )

    def test_every_pinned_truvian_source_blob_is_present(self) -> None:
        self.assertEqual(
            set(self.source_blobs),
            set(self.protocol["external_app"]["files"]),
        )


if __name__ == "__main__":
    unittest.main()
