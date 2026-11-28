import tempfile
import unittest
from pathlib import Path

from falsum.phase5co_ironbee_security_ingestion import (
    IronBeeIngestionError,
    _candidate_index,
    _gold_id_for_text,
    git_blob_sha,
    load_protocol,
    normalize_candidate,
    parse_csv,
)


class Phase5COIronBeeIngestionTests(unittest.TestCase):
    def test_git_blob_sha_matches_git_object_identity(self):
        self.assertEqual(
            git_blob_sha(b"hello\n"),
            "ce013625030ba8dba906f756967f9e9ca394464a",
        )

    def test_frozen_source_roster_is_exact(self):
        protocol = load_protocol()
        selection = protocol["selection"]
        self.assertEqual(len(selection["source_identities"]), 7)
        self.assertEqual(len(selection["candidate_runs"]), 7)
        self.assertEqual(len(selection["security_gold_ids"]), 11)
        self.assertEqual(
            protocol["source_disjointness"]["history_cutoff_commit"],
            "4c2fe7c6b6055b2a1f317022e52bd7bfe88ae4fc",
        )

    def test_candidate_text_maps_to_one_raw_finding(self):
        findings = [
            {"title": "A", "body": "first body"},
            {"title": "B", "body": "second body"},
        ]
        self.assertEqual(
            _candidate_index("B\n\nsecond   body", findings, "fixture"),
            1,
        )

    def test_candidate_mapping_fails_on_missing_or_ambiguous_match(self):
        findings = [
            {"title": "A", "body": "same"},
            {"title": "A", "body": "same"},
        ]
        with self.assertRaises(IronBeeIngestionError):
            _candidate_index("A\n\nsame", findings, "duplicate")
        with self.assertRaises(IronBeeIngestionError):
            _candidate_index("missing", findings, "missing")

    def test_gold_text_must_exist_in_pinned_pr_roster(self):
        rows = {"pr-1": {"gold text": {"golden": "pr-1#g0"}}}
        self.assertEqual(
            _gold_id_for_text("gold text", rows, "pr-1", "fixture"),
            "pr-1#g0",
        )
        with self.assertRaises(IronBeeIngestionError):
            _gold_id_for_text("other", rows, "pr-1", "fixture")

    def test_csv_parser_requires_expected_columns(self):
        rows = parse_csv(
            b"golden,pr,category,text\ng0,p1,security,example\n",
            {"golden", "pr", "category", "text"},
            "fixture.csv",
        )
        self.assertEqual(rows[0]["golden"], "g0")
        with self.assertRaises(IronBeeIngestionError):
            parse_csv(b"golden,pr\ng0,p1\n", {"golden", "category"}, "bad.csv")

    def test_candidate_normalization_only_collapses_whitespace(self):
        self.assertEqual(
            normalize_candidate("title\n\nbody\twith   spaces"),
            "title body with spaces",
        )


if __name__ == "__main__":
    unittest.main()
