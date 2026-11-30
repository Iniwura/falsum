from __future__ import annotations

import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.phase5e_symmetric_train_candidates import (
    balanced_subset,
    build_candidate_pair,
    exclude_duplicate_prompts,
    infer_source_anchor,
    infer_source_anchor_detail,
    probe_summary,
)


class Phase5ESymmetricTrainCandidateTests(unittest.TestCase):
    def test_inference_uses_source_only_and_finds_unique_sink_line(self):
        source = (
            "def handler(req):\n"
            "    query = 'SELECT * FROM users WHERE id=' + req.args['id']\n"
            "    cursor.execute(query)\n"
        )
        inferred = infer_source_anchor(source)
        self.assertEqual(inferred["line"], 3)
        self.assertEqual(inferred["category"], "sql_injection")

    def test_abstention_reasons_are_reported_without_reference_fields(self):
        self.assertEqual(infer_source_anchor_detail("x = 1\n")[1], "no_sink_pattern")
        self.assertEqual(
            infer_source_anchor_detail("cursor.execute(query)\nsubprocess.run(command, shell=True)\n")[1],
            "multiple_sink_categories",
        )
        self.assertEqual(
            infer_source_anchor_detail("cursor.execute(first)\ncursor.execute(second)\n")[1],
            "multiple_sink_lines",
        )

    def test_ambiguous_category_or_multiple_anchors_abstains(self):
        self.assertIsNone(infer_source_anchor(
            "cursor.execute(query)\nsubprocess.run(command, shell=True)\n"
        ))
        self.assertIsNone(infer_source_anchor(
            "cursor.execute(first)\ncursor.execute(second)\n"
        ))

    def test_pair_has_same_category_anchor_recommendation_and_length(self):
        source = "def handler(req):\n    cursor.execute(query)\n"
        inferred = infer_source_anchor(source)
        finding = {
            "id": "f1",
            "vulnerability_class": "sql_injection",
            "is_vulnerable": True,
        }
        pair = build_candidate_pair(finding, "repo-a", "app.py", source, inferred)
        self.assertEqual(len(pair["chosen"]), len(pair["rejected"]))
        self.assertIn("supports a potential sql injection", pair["chosen"])
        self.assertIn("disputes a potential sql injection", pair["rejected"])
        self.assertIn("Recommendation: inspect this exact source location", pair["chosen"])
        self.assertIn("Recommendation: inspect this exact source location", pair["rejected"])

    def test_reference_changes_preference_order_not_candidate_content(self):
        source = "def handler(req):\n    cursor.execute(query)\n"
        inferred = infer_source_anchor(source)
        base = {"id": "f1", "vulnerability_class": "sql_injection"}
        positive = build_candidate_pair({**base, "is_vulnerable": True}, "repo-a", "app.py", source, inferred)
        negative = build_candidate_pair({**base, "is_vulnerable": False}, "repo-a", "app.py", source, inferred)
        self.assertEqual(positive["chosen"], negative["rejected"])
        self.assertEqual(positive["rejected"], negative["chosen"])

    def test_category_mismatch_and_non_boolean_status_are_abstentions(self):
        source = "def handler(req):\n    cursor.execute(query)\n"
        inferred = infer_source_anchor(source)
        mismatch = {"id": "f1", "vulnerability_class": "command_injection", "is_vulnerable": True}
        non_boolean = {"id": "f2", "vulnerability_class": "sql_injection", "is_vulnerable": "true"}
        self.assertIsNone(build_candidate_pair(mismatch, "repo-a", "app.py", source, inferred))
        self.assertIsNone(build_candidate_pair(non_boolean, "repo-a", "app.py", source, inferred))

    def test_all_members_of_duplicate_prompt_group_are_excluded(self):
        rows = [
            {"prompt": "same", "repo_id": "a"},
            {"prompt": "same", "repo_id": "b"},
            {"prompt": "unique", "repo_id": "c"},
        ]
        retained, metrics = exclude_duplicate_prompts(rows)
        self.assertEqual([row["repo_id"] for row in retained], ["c"])
        self.assertEqual(metrics["duplicate_prompt_groups"], 1)
        self.assertEqual(metrics["excluded_duplicate_rows"], 2)

    def test_balanced_subset_is_deterministic_and_per_category(self):
        rows = [
            {"category": "sql_injection", "is_vulnerable": True, "repo_id": "b", "finding_id": "2"},
            {"category": "sql_injection", "is_vulnerable": True, "repo_id": "a", "finding_id": "1"},
            {"category": "sql_injection", "is_vulnerable": False, "repo_id": "c", "finding_id": "3"},
            {"category": "command_injection", "is_vulnerable": True, "repo_id": "d", "finding_id": "4"},
        ]
        subset, counts = balanced_subset(rows)
        self.assertEqual(len(subset), 2)
        self.assertEqual(
            [(row["repo_id"], row["finding_id"], row["is_vulnerable"]) for row in subset],
            [("a", "1", True), ("c", "3", False)],
        )
        self.assertEqual(counts["sql_injection"]["selected_per_status"], 1)
        self.assertEqual(counts["command_injection"]["selected_per_status"], 0)

    def test_tied_surface_probes_receive_half_credit(self):
        source = "def handler(req):\n    cursor.execute(query)\n"
        inferred = infer_source_anchor(source)
        pair = build_candidate_pair(
            {"id": "f1", "vulnerability_class": "sql_injection", "is_vulnerable": True},
            "repo-a", "app.py", source, inferred,
        )
        report = probe_summary([pair])
        self.assertEqual(report["longer_shorter_accuracy_ties_half"], 0.5)
        self.assertEqual(report["category_specificity_accuracy_ties_half"], 0.5)
        self.assertEqual(report["padding_accuracy_ties_half"], 0.5)


if __name__ == "__main__":
    unittest.main()
