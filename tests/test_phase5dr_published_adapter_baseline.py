from __future__ import annotations

import unittest

from falsum import phase5dr_published_adapter_baseline as dr


class Phase5DRTests(unittest.TestCase):
    def test_protocol_is_frozen_and_binds_exact_eight_rows(self):
        protocol = dr.frozen_protocol()
        self.assertEqual(len(protocol["selection"]["candidate_rows"]), 8)
        self.assertEqual(protocol["selection"]["pairs"], 8)
        self.assertEqual(protocol["selection"]["candidate_answers"], 16)
        self.assertFalse(protocol["selection"]["blind_holdout"])
        self.assertEqual(protocol["selection"]["private_anjoman_overlap"], "UNKNOWN")

    def test_published_score_selection_is_strict_and_abstains_on_tie(self):
        self.assertEqual(dr.select_from_scores(2.0, 1.0), "chosen")
        self.assertEqual(dr.select_from_scores(1.0, 2.0), "rejected")
        self.assertEqual(dr.select_from_scores(1.0, 1.0), "abstain")
        with self.assertRaises(dr.BaselineReplayError):
            dr.select_from_scores(float("nan"), 1.0)

    def test_four_arm_join_uses_same_eight_rows_and_sanitizes_answers(self):
        protocol = dr.frozen_protocol()
        specs = protocol["selection"]["candidate_rows"]
        cd_rows = []
        candidate_ids = {row["row_id"] for row in specs}
        for spec in specs:
            cd_rows.append({
                "row_number": spec["row_number"],
                "row_id": spec["row_id"],
                "verdict_only_selected": "chosen",
                "context_aware_selected": "chosen",
                "falsum_selected": "chosen",
            })
        cd_report = {
            "per_pair": cd_rows,
            "methods": {
                "verdict_only": {"pairs": 8, "pairwise_accuracy_including_abstentions": 0.75},
                "context_aware_semver": {"pairs": 8, "pairwise_accuracy_including_abstentions": 0.875},
                "falsum_source_bound": {
                    "pairs": 8,
                    "pairwise_correct": 8,
                    "pairwise_accuracy_including_abstentions": 1.0,
                },
            },
            "external_corpus": {
                "selected_authors": {"reviewer:fexx": 2, "reviewer:lino": 6}
            },
        }
        raw_scores = []
        for i in range(40):
            ident = specs[i % 8]["row_id"] if i < 8 else f"{i + 1:064x}"
            # The pinned eight-row order has six chosen-score wins and two
            # rejected-score wins. Remaining rows are irrelevant to the join.
            chosen_wins = i not in (1, 4)
            raw_scores.append({
                "file": "data/test/security_review.test.jsonl",
                "row_id": ident,
                "chosen": 2.0 if chosen_wins else 1.0,
                "rejected": 1.0 if chosen_wins else 2.0,
                "correct": 1.0 if chosen_wins else 0.0,
            })
        # Replace the first eight IDs with the exact frozen roster in order.
        for i, spec in enumerate(specs):
            raw_scores[i]["row_id"] = spec["row_id"]

        report = dr.build_comparison(protocol, cd_report, raw_scores)
        self.assertEqual(report["candidate_sample"]["pairs"], 8)
        self.assertEqual(report["candidate_sample"]["answers"], 16)
        self.assertEqual(report["methods"]["published_external_adapter"]["pairwise_correct"], 6)
        self.assertEqual(report["methods"]["published_external_adapter"]["pairwise_accuracy_including_abstentions"], 0.75)
        self.assertEqual(report["comparison"]["falsum_source_bound_correct_pairs"], 8)
        self.assertEqual(report["comparison"]["falsum_minus_published_adapter_pairwise_accuracy"], 0.25)
        self.assertFalse(report["interpretation"]["blind_holdout"])
        self.assertEqual(report["interpretation"]["private_anjoman_overlap"], "UNKNOWN")
        for row in report["per_pair"]:
            self.assertNotIn("chosen", row)
            self.assertNotIn("rejected", row)
            self.assertNotIn("chosen_score", row)
            self.assertNotIn("rejected_score", row)
        self.assertEqual({row["row_id"] for row in report["per_pair"]}, candidate_ids)

    def test_raw_score_join_rejects_duplicate_or_missing_rows(self):
        protocol = dr.frozen_protocol()
        specs = protocol["selection"]["candidate_rows"]
        cd_report = {
            "per_pair": [{
                "row_number": s["row_number"],
                "row_id": s["row_id"],
                "verdict_only_selected": "chosen",
                "context_aware_selected": "chosen",
                "falsum_selected": "chosen",
            } for s in specs],
            "methods": {
                "verdict_only": {"pairs": 8, "pairwise_accuracy_including_abstentions": 1.0},
                "context_aware_semver": {"pairs": 8, "pairwise_accuracy_including_abstentions": 1.0},
                "falsum_source_bound": {"pairs": 8, "pairwise_correct": 8,
                                        "pairwise_accuracy_including_abstentions": 1.0},
            },
            "external_corpus": {"selected_authors": {"reviewer:fexx": 2, "reviewer:lino": 6}},
        }
        rows = [{
            "file": "data/test/security_review.test.jsonl",
            "row_id": f"{i + 1:064x}",
            "chosen": 2.0,
            "rejected": 1.0,
            "correct": 1.0,
        } for i in range(40)]
        rows[0]["row_id"] = specs[0]["row_id"]
        rows[1]["row_id"] = specs[0]["row_id"]
        with self.assertRaises(dr.BaselineReplayError):
            dr.build_comparison(protocol, cd_report, rows)


if __name__ == "__main__":
    unittest.main()
