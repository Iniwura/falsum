import unittest

from falsum import phase5co_ironbee_security_ingestion as co
from falsum.phase5cq_ironbee_source_anchor import (
    _gate_metrics,
    _per_pr_gate_metrics,
    classify_finding_anchor,
    line_in_ranges,
    load_protocol,
    parse_new_hunk_ranges,
    safe_relative_path,
)


class Phase5CQSourceAnchorTests(unittest.TestCase):
    def test_frozen_protocol_binds_the_exact_external_cohort(self):
        protocol = load_protocol()
        self.assertEqual(protocol["expected_input_counts"]["source_prs"], 7)
        self.assertEqual(protocol["expected_input_counts"]["candidate_findings"], 46)
        self.assertEqual(protocol["reference"]["ids"].__len__(), 11)
        self.assertEqual(protocol["source_disjointness"]["exact_repository_identity_overlap"], 0)
        self.assertEqual(protocol["inclusion"]["source_identities"][0]["source_repository"], "calcom/cal.com")
        self.assertIn("protocol_amendment", protocol)

    def test_phase5co_source_roster_matches_frozen_phase5cq_identities(self):
        protocol = load_protocol()
        phase5co = co.load_protocol()
        frozen = {row["pr_id"]: row for row in protocol["inclusion"]["source_identities"]}
        runs = {row["pr_id"]: row for row in phase5co["selection"]["candidate_runs"]}
        self.assertEqual(set(frozen), set(runs))
        for identity in phase5co["selection"]["source_identities"]:
            row = frozen[identity["pr_id"]]
            self.assertEqual(identity["repo"].removeprefix("https://github.com/"), row["source_repository"])
            self.assertEqual(identity["base"], row["base"])
            self.assertEqual(identity["head"], row["head"])
            self.assertEqual(
                identity["mirror_pr_url"],
                f"https://github.com/{row['mirror_repository']}/pull/{row['mirror_pr_number']}",
            )
            self.assertEqual(runs[identity["pr_id"]]["path"], row["candidate_path"])
            self.assertEqual(runs[identity["pr_id"]]["blob"], row["candidate_blob"])
            self.assertEqual(runs[identity["pr_id"]]["prompt_sha"], row["prompt_sha"])

    def test_new_side_hunks_parse_multiple_ranges_and_omitted_counts(self):
        patch = (
            "@@ -2,3 +4,5 @@ first\n"
            " context\n"
            "@@ -20 +30 @@ second\n"
            " context\n"
            "@@ -40,2 +0,0 @@ deleted\n"
        )
        self.assertEqual(parse_new_hunk_ranges(patch), [(4, 8), (30, 30)])
        self.assertTrue(line_in_ranges(8, [(4, 8)]))
        self.assertFalse(line_in_ranges(9, [(4, 8)]))

    def test_missing_or_malformed_patch_has_no_hunk_ranges(self):
        self.assertEqual(parse_new_hunk_ranges(None), [])
        self.assertEqual(parse_new_hunk_ranges("not a unified diff"), [])

    def test_paths_must_be_relative_and_canonical(self):
        self.assertEqual(safe_relative_path("src/app.ts"), "src/app.ts")
        self.assertIsNone(safe_relative_path("../app.ts"))
        self.assertIsNone(safe_relative_path("/src/app.ts"))
        self.assertIsNone(safe_relative_path(r"src\app.ts"))
        self.assertIsNone(safe_relative_path("src/../app.ts"))
        self.assertIsNone(safe_relative_path("src//app.ts"))
        self.assertIsNone(safe_relative_path("src/./app.ts"))

    def test_exact_file_line_and_hunk_are_required_for_falsum_acceptance(self):
        finding = {"file": "src/app.ts", "line": 5}
        files = {
            "src/app.ts": {
                "status": "modified",
                "patch": "@@ -3,2 +4,3 @@\n context\n",
            }
        }
        result = classify_finding_anchor(
            finding, files, {"src/app.ts": "a\nb\nc\nd\ne\nf\n"}
        )
        self.assertTrue(result["source_line_exists"])
        self.assertTrue(result["diff_hunk_anchor"])
        self.assertEqual(result["reason"], "ANCHORED_TO_CHANGED_HUNK")

    def test_source_line_baseline_can_accept_while_falsum_abstains_outside_hunk(self):
        finding = {"file": "src/app.ts", "line": 6}
        files = {
            "src/app.ts": {
                "status": "modified",
                "patch": "@@ -3,2 +4,2 @@\n context\n",
            }
        }
        result = classify_finding_anchor(
            finding, files, {"src/app.ts": "a\nb\nc\nd\ne\nf\n"}
        )
        self.assertTrue(result["source_line_exists"])
        self.assertFalse(result["diff_hunk_anchor"])
        self.assertEqual(result["reason"], "OUTSIDE_DIFF_HUNK")

    def test_missing_patch_is_abstention_not_false_security_verdict(self):
        result = classify_finding_anchor(
            {"file": "src/app.ts", "line": 2},
            {"src/app.ts": {"status": "modified", "patch": None}},
            {"src/app.ts": "a\nb\n"},
        )
        self.assertTrue(result["source_line_exists"])
        self.assertFalse(result["diff_hunk_anchor"])
        self.assertEqual(result["reason"], "NO_USABLE_DIFF_HUNK")

    def test_missing_changed_file_and_removed_file_fail_closed(self):
        source = {"src/app.ts": "a\nb\n"}
        missing = classify_finding_anchor(
            {"file": "other.ts", "line": 1},
            {"src/app.ts": {"status": "modified", "patch": "@@ -1 +1 @@"}},
            source,
        )
        removed = classify_finding_anchor(
            {"file": "src/app.ts", "line": 1},
            {"src/app.ts": {"status": "removed", "patch": "@@ -1 +0,0 @@"}},
            source,
        )
        self.assertEqual(missing["reason"], "NOT_IN_CHANGED_FILE_LIST")
        self.assertEqual(removed["reason"], "REMOVED_FILE")
        self.assertFalse(missing["source_line_exists"])
        self.assertFalse(removed["diff_hunk_anchor"])

    def test_unavailable_source_invalid_line_and_out_of_range_abstain(self):
        files = {"src/app.ts": {"status": "modified", "patch": "@@ -1 +1 @@"}}
        unavailable = classify_finding_anchor(
            {"file": "src/app.ts", "line": 1}, files, {"src/app.ts": None}
        )
        invalid = classify_finding_anchor(
            {"file": "src/app.ts", "line": True}, files, {"src/app.ts": "x\n"}
        )
        out_of_range = classify_finding_anchor(
            {"file": "src/app.ts", "line": 2}, files, {"src/app.ts": "x\n"}
        )
        self.assertEqual(unavailable["reason"], "SOURCE_UNAVAILABLE")
        self.assertEqual(invalid["reason"], "INVALID_LINE")
        self.assertEqual(out_of_range["reason"], "LINE_OUT_OF_RANGE")

    def test_panel_relative_metrics_distinguish_false_accept_and_false_reject(self):
        a, b, c, d = ("pr", 0), ("pr", 1), ("pr", 2), ("pr", 3)
        labels = {
            "all_candidates": {a, b, c, d},
            "panel_security_tp": {a, b},
            "panel_nonsecurity_tp": {c},
            "panel_fp": {d},
            "security_category_nonmatch": {d},
            "security_gold_by_candidate": {a: {"g1"}, b: {"g2"}},
            "panel_security_tp_gold": {"g1", "g2"},
            "panel_security_fn_gold": {"g3"},
        }
        result = _gate_metrics("test", {a, d}, labels, 4)
        self.assertEqual(result["coverage"], "2/4")
        self.assertEqual(result["abstention_rate"], "2/4")
        self.assertEqual(result["panel_security_tp_candidates_retained"], 1)
        self.assertEqual(result["panel_security_tp_candidates_abstained"], 1)
        self.assertEqual(result["panel_false_positive_candidates_retained"], 1)
        self.assertEqual(result["panel_relative_false_accepts"], 1)
        self.assertEqual(result["security_category_nonmatch_candidates_retained"], 1)
        self.assertEqual(result["panel_relative_false_rejects"], 1)
        self.assertEqual(result["panel_matched_security_gold_retained"], 1)
        self.assertEqual(result["panel_unmatched_security_gold_by_judges"], 1)


    def test_per_pr_metrics_are_scoped_to_the_requested_source(self):
        a, b, c, d = ("pr-a", 0), ("pr-a", 1), ("pr-b", 0), ("pr-a", 2)
        labels = {
            "all_candidates": {a, b, c, d},
            "panel_security_tp": {a, b},
            "panel_nonsecurity_tp": {c},
            "panel_fp": {d},
            "security_category_nonmatch": {d},
            "security_gold_by_candidate": {a: {"g1"}, b: {"g2"}},
            "panel_security_tp_gold": {"g1", "g2"},
            "panel_security_fn_gold": {"pr-a#g3", "pr-b#g4"},
        }
        result = _per_pr_gate_metrics("pr-a", "test", {a, d}, labels)
        self.assertEqual(result["accepted_candidates"], 2)
        self.assertEqual(result["abstained_candidates"], 1)
        self.assertEqual(result["panel_unmatched_security_gold_by_judges"], 1)
        self.assertEqual(result["panel_relative_false_accepts"], 1)
        self.assertEqual(result["security_category_nonmatch_candidates_retained"], 1)
        self.assertEqual(result["panel_relative_false_rejects"], 1)


if __name__ == "__main__":
    unittest.main()
