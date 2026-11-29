from __future__ import annotations

import unittest

from falsum import phase5cd_adversarialeval_source_bound_replay as cd
from falsum import phase5dr_published_adapter_baseline as dr


def make_phase5cd_report(specs):
    rows = []
    for spec in specs:
        number = spec["row_number"]
        rows.append({
            "row_number": number,
            "row_id": spec["row_id"],
            "verdict_only_selected": (
                "abstain" if number == 6 else "rejected" if number == 28 else "chosen"
            ),
            "context_aware_selected": "abstain" if number == 6 else "chosen",
            "falsum_selected": "chosen",
        })
    fields = {
        "verdict_only": "verdict_only_selected",
        "context_aware_semver": "context_aware_selected",
        "falsum_source_bound": "falsum_selected",
    }
    methods = {
        name: cd._metrics([
            {"row_number": row["row_number"], "selected": row[field]}
            for row in rows
        ])
        for name, field in fields.items()
    }
    return {
        "per_pair": rows,
        "methods": methods,
        "external_corpus": {
            "selected_authors": {"reviewer:fexx": 2, "reviewer:lino": 6}
        },
    }


def make_raw_scores(specs):
    rows = []
    for i in range(40):
        if i < 8:
            ident = specs[i]["row_id"]
            row_number = specs[i]["row_number"]
            chosen_wins = row_number not in (6, 33)
        else:
            ident = f"{i + 1:064x}"
            chosen_wins = True
        rows.append({
            "file": "data/test/security_review.test.jsonl",
            "row_id": ident,
            "chosen": 2.0 if chosen_wins else 1.0,
            "rejected": 1.0 if chosen_wins else 2.0,
            "correct": 1.0 if chosen_wins else 0.0,
        })
    return rows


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
        cd_report = make_phase5cd_report(specs)
        report = dr.build_comparison(protocol, cd_report, make_raw_scores(specs))

        external = report["methods"]["published_external_adapter"]
        falsum = report["methods"]["falsum_source_bound"]
        context = report["methods"]["context_aware_semver"]
        verdict = report["methods"]["verdict_only"]
        self.assertEqual(external["pairs"], 8)
        self.assertEqual(external["candidate_answers"], 16)
        self.assertEqual(external["pairwise_correct"], 6)
        self.assertEqual(external["pairwise_accuracy_including_abstentions"], 0.75)
        self.assertEqual(external["false_acceptances_rejected_answers"], 2)
        self.assertEqual(external["false_rejections_chosen_answers"], 2)
        self.assertEqual(external["coverage"], 1.0)
        self.assertEqual(falsum["pairwise_correct"], 8)
        self.assertEqual(falsum["pairwise_accuracy_including_abstentions"], 1.0)
        self.assertEqual(falsum["coverage"], 1.0)
        self.assertEqual(context["pairwise_correct"], 7)
        self.assertEqual(context["pairwise_abstentions"], 1)
        self.assertEqual(verdict["pairwise_correct"], 6)
        self.assertEqual(verdict["pairwise_abstentions"], 1)
        self.assertEqual(report["comparison"]["falsum_minus_published_adapter_pairwise_accuracy"], 0.25)
        self.assertFalse(report["interpretation"]["blind_holdout"])
        self.assertEqual(report["interpretation"]["private_anjoman_overlap"], "UNKNOWN")
        for row in report["per_pair"]:
            self.assertNotIn("chosen", row)
            self.assertNotIn("rejected", row)
            self.assertNotIn("chosen_score", row)
            self.assertNotIn("rejected_score", row)

    def test_raw_score_join_rejects_duplicate_rows(self):
        protocol = dr.frozen_protocol()
        specs = protocol["selection"]["candidate_rows"]
        cd_report = make_phase5cd_report(specs)
        rows = make_raw_scores(specs)
        rows[1]["row_id"] = rows[0]["row_id"]
        with self.assertRaises(dr.BaselineReplayError):
            dr.build_comparison(protocol, cd_report, rows)

    def test_phase5cd_per_pair_and_aggregate_disagreement_fails_closed(self):
        protocol = dr.frozen_protocol()
        specs = protocol["selection"]["candidate_rows"]
        cd_report = make_phase5cd_report(specs)
        cd_report["per_pair"][0]["verdict_only_selected"] = "rejected"
        with self.assertRaises(dr.BaselineReplayError):
            dr.build_comparison(protocol, cd_report, make_raw_scores(specs))


if __name__ == "__main__":
    unittest.main()
