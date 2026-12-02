import unittest

from falsum.phase5cq_ironbee_panel_relative_transfer import (
    bm25_scores,
    pairwise_metrics,
    parse_patch_lines,
    source_context,
    TransferError,
)


class Phase5CQDiffTests(unittest.TestCase):
    def test_parse_patch_tracks_new_file_lines_and_additions(self):
        patch = "\n".join([
            "@@ -10,2 +10,3 @@",
            " before()",
            "+added_security_check()",
            " after()",
        ])
        lines = parse_patch_lines(patch)
        self.assertEqual(lines[10], ("before()", False))
        self.assertEqual(lines[11], ("added_security_check()", True))
        self.assertEqual(lines[12], ("after()", False))

    def test_added_code_line_with_leading_plus_is_not_treated_as_header(self):
        patch = "@@ -0,0 +1,1 @@\n+++marker"
        lines = parse_patch_lines(patch)
        self.assertEqual(lines[1], ("++marker", True))

    def test_source_context_requires_added_cited_line(self):
        patch = "\n".join([
            "@@ -1,2 +1,3 @@",
            " before()",
            "+verify_signature(token)",
            " after()",
        ])
        context = source_context(patch, 2, 1, 1)
        self.assertIn("2: verify_signature(token)", context)
        with self.assertRaises(TransferError):
            source_context(patch, 1, 1, 1)

    def test_source_context_rejects_missing_line(self):
        patch = "@@ -1 +1 @@\n+verify_signature(token)"
        with self.assertRaises(TransferError):
            source_context(patch, 2, 1, 1)


class Phase5CQMetricTests(unittest.TestCase):
    def test_bm25_prefers_candidate_terms_present_in_source_context(self):
        records = [
            {"source_context": "verify signature token nonce", "candidate_text": "verify signature nonce"},
            {"source_context": "render html template safely", "candidate_text": "verify signature nonce"},
        ]
        scores = bm25_scores(records)
        self.assertGreater(scores[0], scores[1])

    def test_pairwise_metrics_counts_ties_as_half(self):
        records = [
            {"pr_id": "a", "panel_security_positive": True, "score": 1.0},
            {"pr_id": "a", "panel_security_positive": False, "score": 1.0},
            {"pr_id": "b", "panel_security_positive": True, "score": 2.0},
            {"pr_id": "b", "panel_security_positive": False, "score": 1.0},
        ]
        result = pairwise_metrics(records, "score")
        self.assertEqual(result["pair_count"], 2)
        self.assertEqual(result["correct_pair_equivalents"], 1.5)
        self.assertEqual(result["micro_pairwise_concordance"], 0.75)
        self.assertEqual(result["macro_pr_pairwise_concordance"], 0.75)

    def test_pairwise_metrics_excludes_pr_without_both_classes(self):
        records = [
            {"pr_id": "a", "panel_security_positive": False, "score": 1.0},
            {"pr_id": "a", "panel_security_positive": False, "score": 2.0},
            {"pr_id": "b", "panel_security_positive": True, "score": 3.0},
            {"pr_id": "b", "panel_security_positive": False, "score": 1.0},
        ]
        result = pairwise_metrics(records, "score")
        self.assertEqual(result["pair_count"], 1)
        self.assertEqual(result["micro_pairwise_concordance"], 1.0)
        self.assertEqual(result["macro_pr_pairwise_concordance"], 1.0)


if __name__ == "__main__":
    unittest.main()
