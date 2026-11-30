from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.phase5e_verify_official_docs_class_contract import (  # noqa: E402
    classify_kit,
    live_node_class,
    parse_go_string_set,
    parse_prefix_class,
    verify_family_inheritance,
)


class Phase5EOfficialDocsClassContractTests(unittest.TestCase):
    def test_security_review_is_judgment_in_the_official_seeded_prefix_table(self) -> None:
        source = """### Prefixes seeded at genesis

| Kind | Prefixes |
|---|---|
| Deterministic (1) | `WEATHER_CHECK`, `FX_NOW` |
| Hybrid (2) | `URL_SCAN`, `CVE_LOOKUP` |
| Judgment (3) | `CODE_REVIEW`, `SECURITY_REVIEW`, `FACT_CHECK` |

### _GENERAL intents
"""
        kind, rows = parse_prefix_class(source, "SECURITY_REVIEW")
        self.assertEqual(kind, "judgment")
        self.assertIn("SECURITY_REVIEW", rows["judgment"])
        self.assertNotIn("SECURITY_REVIEW", rows["hybrid"])

    def test_prefix_class_must_be_unambiguous(self) -> None:
        source = """### Prefixes seeded at genesis
| Judgment (3) | `SECURITY_REVIEW` |
| Hybrid (2) | `SECURITY_REVIEW` |
### _GENERAL intents
"""
        with self.assertRaisesRegex(ValueError, "exactly one"):
            parse_prefix_class(source, "SECURITY_REVIEW")

    def test_adapter_guide_requires_parent_child_and_node_class_rules(self) -> None:
        source = (
            "Every intent has the same class as its parent family, so the "
            "class shown by `GET /engine/v1/intents/<intent>` is the class your "
            "adapter is tested by. Register on the **family**, not on a child."
        )
        result = verify_family_inheritance(source)
        self.assertEqual(
            result,
            {
                "child_inherits_parent_class": True,
                "node_detail_class_is_adapter_class": True,
                "register_on_parent_family": True,
            },
        )

    def test_missing_official_class_rule_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "contract statements missing"):
            verify_family_inheritance("Register on the family, not on a child.")

    def test_pinned_kit_compiled_hybrid_map_wins_over_judgment_fallback(self) -> None:
        adapter = parse_go_string_set(
            """var judgmentOrHybrid = map[string]struct{}{
                "SECURITY_REVIEW": {},
                "CODE_REVIEW": {},
            }
            """,
            "judgmentOrHybrid",
        )
        hybrid = parse_go_string_set(
            """var compiledHybrid = map[string]struct{}{
                "SECURITY_REVIEW": {},
            }
            """,
            "compiledHybrid",
        )
        self.assertEqual(classify_kit("SECURITY_REVIEW", adapter, hybrid), "hybrid")
        self.assertEqual(classify_kit("CODE_REVIEW", adapter, hybrid), "judgment")
        self.assertEqual(classify_kit("NOT_LISTED", adapter, hybrid), "not-listed")

    def test_live_node_requires_matching_intent_class_and_onchain_readiness(self) -> None:
        self.assertEqual(
            live_node_class(
                {
                    "intent_name": "SECURITY_REVIEW_GENERAL",
                    "class": "judgment",
                    "onchain": {"ready": True},
                },
                "SECURITY_REVIEW_GENERAL",
            ),
            ("judgment", True),
        )
        with self.assertRaisesRegex(ValueError, "not on-chain ready"):
            live_node_class(
                {"intent_name": "SECURITY_REVIEW_GENERAL", "class": "judgment", "onchain": {"ready": False}},
                "SECURITY_REVIEW_GENERAL",
            )
        with self.assertRaisesRegex(ValueError, "expected"):
            live_node_class(
                {"intent_name": "CODE_REVIEW_GENERAL", "class": "judgment", "onchain": {"ready": True}},
                "SECURITY_REVIEW_GENERAL",
            )


if __name__ == "__main__":
    unittest.main()
