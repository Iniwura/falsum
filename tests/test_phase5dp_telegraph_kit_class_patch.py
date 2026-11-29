from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "data" / "phase5dp-telegraph-kit-class-patch-protocol.json"
PATCH = ROOT / "patches" / "phase5dp-telegraph-kit-judgment-class.patch"

EXPECTED_JUDGMENT_FAMILIES = ["B2B_IDENTITY_ENRICHMENT","DOCUMENT_AUTHENTICITY","EMAIL_SECURITY","EVENT_OUTCOME_RESOLUTION","FARE_RULE_VERIFY","INVOICE_LEDGER_RECONCILE","KYC_BIOMETRIC_LIVENESS","LIVE_PORT_CONGESTION","OPTIMAL_EXECUTION_ROUTE","PRODUCT_AUTHENTICITY","RETURN_POLICY_VERIFY","SANCTIONS_SCREENING_MATCH","SECURITY_REVIEW","SHIP_RATE_ETA","URL_SAFE","VENDOR_VERIFY","VULNERABILITY_TRIAGE","WASH_TRADING_DETECTION"]
EXPECTED_HYBRID_FAMILIES = ["MALWARE_DETECTION", "THREAT_INTELLIGENCE"]


class Phase5DPTelegraphKitClassPatchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        self.patch = PATCH.read_text(encoding="utf-8")

    def test_frozen_source_identities_and_complete_mismatch_roster(self) -> None:
        self.assertEqual(
            self.protocol["authority"]["commit"],
            "d0789fe004372341bf53121e9468ee66bd8bd0b2",
        )
        self.assertEqual(
            self.protocol["authority"]["git_blob_sha1"],
            "e1b2e6e46494d1911f4d607c9fa9d7770d715a27",
        )
        self.assertEqual(
            self.protocol["kit"]["commit"],
            "a2f02cd52bff4e2969d5db01658806a2daa22cf5",
        )
        self.assertEqual(
            self.protocol["kit"]["files"]["pkg/adapterbuild/class_test.go"],
            "e8cce71bba72315061b3aa5a8c9d1cce9ea4a651",
        )
        self.assertEqual(
            [row["family"] for row in self.protocol["targets"]],
            EXPECTED_JUDGMENT_FAMILIES,
        )
        for row in self.protocol["targets"]:
            self.assertEqual(row["node_family_class"], "judgment")
            self.assertEqual(row["node_intent_class"], "judgment")
            self.assertEqual(row["kit_before"], "hybrid")
            self.assertEqual(row["proposed"], "judgment")
            self.assertEqual(row["intent"], row["family"] + "_GENERAL")
        self.assertEqual(
            [row["family"] for row in self.protocol["hybrid_controls"]],
            EXPECTED_HYBRID_FAMILIES,
        )
        for row in self.protocol["hybrid_controls"]:
            self.assertEqual(row["node_family_class"], "hybrid")
            self.assertEqual(row["node_intent_class"], "hybrid")

    def test_patch_hash_git_blob_and_exact_scope(self) -> None:
        encoded = self.patch.encode("utf-8")
        digest = hashlib.sha256(encoded).hexdigest()
        self.assertEqual(digest, self.protocol["patch"]["sha256"])
        blob = hashlib.sha1(
            b"blob " + str(len(encoded)).encode("ascii") + bytes([0]) + encoded
        ).hexdigest()
        self.assertEqual(blob, self.protocol["patch"]["git_blob_sha1"])
        paths = re.findall(r"^diff --git a/(.*?) b/", self.patch, flags=re.MULTILINE)
        self.assertEqual(
            sorted(paths),
            sorted(
                [
                    "pkg/scoring/catalog/compiled_class.go",
                    "pkg/scoring/catalog/catalog.go",
                    "pkg/adapterbuild/class_test.go",
                ]
            ),
        )

    def test_all_eighteen_mismatches_are_moved_and_no_hybrid_control_is_moved(self) -> None:
        compiled_diff = self.patch.split(
            "diff --git a/pkg/scoring/catalog/catalog.go",
            maxsplit=1,
        )[0]
        for family in EXPECTED_JUDGMENT_FAMILIES:
            self.assertIn(f'-\t"{family}"', compiled_diff)
        for family in EXPECTED_HYBRID_FAMILIES:
            self.assertNotIn(f'-\t"{family}"', compiled_diff)
        patch = self.protocol["patch"]
        self.assertEqual(patch["whitelist_count_before"], 31)
        self.assertEqual(patch["whitelist_count_after"], 31)
        self.assertEqual(patch["judgment_count_after"], 29)
        self.assertEqual(patch["hybrid_count_after"], 2)
        self.assertEqual(patch["families_changed"], EXPECTED_JUDGMENT_FAMILIES)
        residual = self.protocol["residual_scope"]
        self.assertEqual(residual["audited_class_mismatches_before"], 18)
        self.assertEqual(residual["target_mismatches_addressed"], 18)
        self.assertEqual(residual["remaining_mismatches_within_adapter_whitelist"], 0)
        self.assertEqual(residual["node_judgment_hybrid_families_outside_adapter_whitelist"], 97)


if __name__ == "__main__":
    unittest.main()
