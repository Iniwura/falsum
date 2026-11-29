import unittest
from io import BytesIO
from unittest.mock import patch

from falsum.phase5cm_reviewbench_security_ingestion import (
    MAX_SOURCE_BYTES,
    ReviewBenchIngestionError,
    fetch_pinned,
    git_blob,
    load_protocol,
)


class Phase5CMReviewBenchSecurityIngestionTests(unittest.TestCase):
    def test_git_blob_matches_git_empty_blob(self):
        self.assertEqual(git_blob(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")

    def test_frozen_protocol_is_intact(self):
        protocol = load_protocol()
        self.assertEqual(protocol["selection"]["selected_pr_count"], 8)
        self.assertEqual(protocol["expected_counts"]["security_findings"], 52)
        self.assertEqual(protocol["source_disjointness"]["checked_file_count"], 34)
        self.assertEqual(protocol["source_disjointness"]["exact_name_matches_found"], 0)
        self.assertEqual(
            protocol["scoring_gate"]["candidate_traces"],
            "NOT_PUBLISHED_AS_COMPLETE_PRODUCER_SPECIFIC_TRACES",
        )

    def test_pinned_fetch_accepts_bounded_payload_and_checks_git_blob(self):
        raw = b"x" * 250_000
        protocol = {
            "dataset": {
                "repository": "review-bench/ReviewBench",
                "commit": "86b8fd643e7bbcf41d1cdddd54cc450a420075d1",
            }
        }
        with patch(
            "falsum.phase5cm_reviewbench_security_ingestion.urlopen",
            return_value=BytesIO(raw),
        ) as mocked:
            self.assertEqual(fetch_pinned(protocol, "golden/example.json", git_blob(raw)), raw)
        mocked.assert_called_once_with(
            "https://raw.githubusercontent.com/review-bench/ReviewBench/"
            "86b8fd643e7bbcf41d1cdddd54cc450a420075d1/golden/example.json",
            timeout=30,
        )

    def test_pinned_fetch_rejects_payload_over_one_megabyte(self):
        raw = b"x" * (MAX_SOURCE_BYTES + 1)
        protocol = {
            "dataset": {
                "repository": "review-bench/ReviewBench",
                "commit": "86b8fd643e7bbcf41d1cdddd54cc450a420075d1",
            }
        }
        with patch(
            "falsum.phase5cm_reviewbench_security_ingestion.urlopen",
            return_value=BytesIO(raw),
        ):
            with self.assertRaisesRegex(ReviewBenchIngestionError, "bounded 1 MB limit"):
                fetch_pinned(protocol, "golden/example.json", git_blob(raw))


if __name__ == "__main__":
    unittest.main()
