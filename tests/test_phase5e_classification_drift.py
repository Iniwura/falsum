from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.phase5e_audit_classification_drift import (  # noqa: E402
    audit_catalog,
    parse_go_string_set,
)


class Phase5EClassDriftTests(unittest.TestCase):
    def test_parse_real_go_map_shape(self) -> None:
        source = """package catalog

var judgmentOrHybrid = map[string]struct{}{
    "SECURITY_REVIEW": {},
    "CODE_REVIEW":     {},
}
"""
        self.assertEqual(
            parse_go_string_set(source, "judgmentOrHybrid"),
            {"SECURITY_REVIEW", "CODE_REVIEW"},
        )

    def test_missing_map_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "not found"):
            parse_go_string_set("package catalog\n", "compiledHybrid")

    def test_duplicate_map_entry_is_rejected(self) -> None:
        source = """var compiledHybrid = map[string]struct{}{
    "SECURITY_REVIEW": {},
    "SECURITY_REVIEW": {},
}
"""
        with self.assertRaisesRegex(ValueError, "duplicate"):
            parse_go_string_set(source, "compiledHybrid")

    def test_audit_distinguishes_match_mismatch_out_of_scope_and_kit_only(self) -> None:
        catalog = [
            {
                "name": "JUDGMENT_MATCH",
                "class": "judgment",
                "on_network": True,
                "intents": [{"name": "JUDGMENT_MATCH_GENERAL", "class": "judgment"}],
            },
            {
                "name": "HYBRID_MATCH",
                "class": "hybrid",
                "on_network": True,
                "intents": [{"name": "HYBRID_MATCH_GENERAL", "class": "hybrid"}],
            },
            {
                "name": "CLASS_MISMATCH",
                "class": "judgment",
                "on_network": True,
                "intents": [{"name": "CLASS_MISMATCH_GENERAL", "class": "judgment"}],
            },
            {
                "name": "OUTSIDE_ADAPTER_SCOPE",
                "class": "judgment",
                "on_network": True,
                "intents": [{"name": "OUTSIDE_ADAPTER_SCOPE_GENERAL", "class": "judgment"}],
            },
            {
                "name": "DETERMINISTIC_MATCH",
                "class": "deterministic",
                "on_network": True,
                "intents": [{"name": "DETERMINISTIC_MATCH_GENERAL", "class": "deterministic"}],
            },
            {
                "name": "OFF_NETWORK",
                "class": "judgment",
                "on_network": False,
                "intents": [],
            },
        ]
        report = audit_catalog(
            catalog,
            kit_adapter_families={
                "JUDGMENT_MATCH",
                "HYBRID_MATCH",
                "CLASS_MISMATCH",
                "KIT_ONLY",
            },
            kit_hybrid_families={"HYBRID_MATCH", "CLASS_MISMATCH"},
        )

        self.assertEqual(report["status"], "BLOCKED_CLASSIFICATION_DRIFT")
        self.assertEqual(report["summary"]["catalog_family_count"], 6)
        self.assertEqual(report["summary"]["on_network_family_count"], 5)
        self.assertEqual(report["summary"]["adapter_family_class_match_count"], 2)
        self.assertEqual(report["summary"]["adapter_family_class_mismatch_count"], 1)
        self.assertEqual(
            report["summary"]["judgment_hybrid_family_outside_adapter_scope_count"],
            1,
        )
        self.assertEqual(
            report["summary"]["deterministic_family_outside_adapter_scope_count"],
            1,
        )
        self.assertEqual(
            report["summary"]["finding_counts"],
            {
                "CLASS_MISMATCH": 1,
                "KIT_ONLY_FAMILY_NOT_ON_NETWORK_CATALOGUE": 1,
            },
        )
        self.assertEqual(len(report["outside_adapter_scope"]), 1)
        self.assertEqual(len(report["deterministic_outside_scope"]), 1)

    def test_child_class_must_match_its_family(self) -> None:
        report = audit_catalog(
            [
                {
                    "name": "SECURITY_REVIEW",
                    "class": "judgment",
                    "on_network": True,
                    "intents": [
                        {"name": "SECURITY_REVIEW_GENERAL", "class": "hybrid"}
                    ],
                }
            ],
            kit_adapter_families={"SECURITY_REVIEW"},
            kit_hybrid_families=set(),
        )
        self.assertEqual(report["summary"]["child_family_class_mismatch_count"], 1)
        self.assertEqual(report["summary"]["adapter_family_class_match_count"], 1)
        self.assertEqual(
            report["findings"][0]["kind"],
            "CHILD_FAMILY_CLASS_MISMATCH",
        )

    def test_duplicate_on_network_family_is_rejected(self) -> None:
        row = {"name": "DUPLICATE", "class": "judgment", "on_network": True}
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            audit_catalog([row, row], {"DUPLICATE"}, set())

    def test_hybrid_map_must_be_subset_of_adapter_map(self) -> None:
        with self.assertRaisesRegex(ValueError, "subset"):
            audit_catalog([], set(), {"NOT_IN_ADAPTER_MAP"})


if __name__ == "__main__":
    unittest.main()
