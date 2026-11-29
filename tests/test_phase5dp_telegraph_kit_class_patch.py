from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "data" / "phase5dp-telegraph-kit-class-patch-protocol.json"
PATCH = ROOT / "patches" / "phase5dp-telegraph-kit-judgment-class.patch"


class Phase5DPTelegraphKitClassPatchTests(unittest.TestCase):
    def setUp(self) -> None:
        self.protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
        self.patch = PATCH.read_text(encoding="utf-8")

    def test_frozen_source_identities_and_target_contracts(self) -> None:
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
            ["SECURITY_REVIEW", "VULNERABILITY_TRIAGE"],
        )
        for row in self.protocol["targets"]:
            self.assertEqual(row["node_family_class"], "judgment")
            self.assertEqual(row["node_intent_class"], "judgment")
            self.assertEqual(row["kit_before"], "hybrid")
            self.assertEqual(row["proposed"], "judgment")

    def test_patch_hash_and_scope_are_frozen(self) -> None:
        digest = hashlib.sha256(self.patch.encode("utf-8")).hexdigest()
        self.assertEqual(digest, self.protocol["patch"]["sha256"])
        encoded = self.patch.encode("utf-8")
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

    def test_patch_moves_only_the_two_target_families(self) -> None:
        for family in ("SECURITY_REVIEW", "VULNERABILITY_TRIAGE"):
            self.assertIn(f'-\t"{family}"', self.patch)
            self.assertIn(f'+\t"{family}"', self.patch)
        residual = self.protocol["residual_scope"]
        self.assertEqual(residual["audited_class_mismatches_before"], 18)
        self.assertEqual(residual["target_mismatches_addressed"], 2)
        self.assertEqual(residual["remaining_mismatches"], 16)
        self.assertEqual(self.protocol["patch"]["whitelist_count_after"], 31)
        self.assertTrue(self.protocol["patch"]["existing_resolver_test_updated"])


if __name__ == "__main__":
    unittest.main()
