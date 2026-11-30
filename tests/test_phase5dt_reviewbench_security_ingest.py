from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import phase5dt_reviewbench_security_ingest as ingest


class ReviewBenchIngestUnitTests(unittest.TestCase):
    def test_git_blob_hash_uses_git_blob_header(self) -> None:
        payload = b"ReviewBench\n"
        expected = hashlib.sha1(b"blob 12\0" + payload).hexdigest()
        self.assertEqual(ingest.git_blob_sha1(payload), expected)

    def test_owner_is_parsed_from_exact_github_repository_url(self) -> None:
        self.assertEqual(
            ingest.owner_from_repo_url("https://github.com/PierreJanineh/TechDebtMCP"),
            "PierreJanineh",
        )

    def test_non_github_or_non_repository_url_is_rejected(self) -> None:
        for url in (
            "https://example.com/PierreJanineh/TechDebtMCP",
            "https://github.com/PierreJanineh",
            "https://github.com/PierreJanineh/TechDebtMCP/issues/1",
        ):
            with self.subTest(url=url), self.assertRaises(ingest.IngestError):
                ingest.owner_from_repo_url(url)

    def test_blob_mismatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "source.txt").write_text("changed\n", encoding="utf-8")
            with self.assertRaises(ingest.IngestError):
                ingest.read_pinned(root, {
                    "path": "source.txt",
                    "git_blob_sha1": "0" * 40,
                })

    def test_path_traversal_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "checkout"
            root.mkdir()
            outside = Path(directory) / "outside.txt"
            outside.write_text("must not be read\n", encoding="utf-8")
            with self.assertRaises(ingest.IngestError):
                ingest.read_pinned(root, {
                    "path": "../outside.txt",
                    "git_blob_sha1": ingest.git_blob_sha1(outside.read_bytes()),
                })

    def test_protocol_freezes_eight_repositories_and_semgrep_exclusion(self) -> None:
        protocol = ingest.DEFAULT_PROTOCOL
        data = __import__("json").loads(protocol.read_text(encoding="utf-8"))
        self.assertEqual(data["external_source"]["commit"], "86b8fd643e7bbcf41d1cdddd54cc450a420075d1")
        self.assertEqual(data["selection"]["security_prs"], 8)
        self.assertEqual(data["selection"]["unique_source_owners"], 8)
        reference = data["selection"]["reference_filter"]
        self.assertEqual(reference["primary_reference_findings"], 42)
        self.assertEqual(reference["primary_reference_tp"], 26)
        self.assertEqual(reference["primary_reference_fp"], 16)
        self.assertEqual(reference["excluded_semgrep_findings"], 10)

    def test_full_manifest_addendum_freezes_source_owner_disjointness(self) -> None:
        data = __import__("json").loads(ingest.DEFAULT_ADDENDUM.read_text(encoding="utf-8"))
        manifest = data["external_source"]["manifest"]
        self.assertEqual(manifest["pull_requests"], 219)
        self.assertEqual(manifest["unique_repository_owners"], 177)
        self.assertEqual(data["observed"]["selected_owner_occurrences_in_full_manifest"], 1)
        self.assertEqual(len(data["frozen_security_cohort_owners"]), 8)
        self.assertTrue(data["observed"]["source_owner_disjoint_within_full_reviewbench_manifest"])

    def test_local_protocol_and_addendum_blobs_are_pinned(self) -> None:
        self.assertEqual(
            ingest.git_blob_sha1(ingest.DEFAULT_PROTOCOL.read_bytes()),
            ingest.EXPECTED_PROTOCOL_BLOB_SHA1,
        )
        self.assertEqual(
            ingest.git_blob_sha1(ingest.DEFAULT_ADDENDUM.read_bytes()),
            ingest.EXPECTED_ADDENDUM_BLOB_SHA1,
        )


if __name__ == "__main__":
    unittest.main()
