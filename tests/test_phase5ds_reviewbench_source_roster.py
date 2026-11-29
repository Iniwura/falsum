import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from falsum.phase5ds_reviewbench_source_roster import (
    LICENSE_ALLOWLIST,
    canonical_repo,
    golden_path,
    git_blob,
    load_protocol,
    prior_repository_inventory,
    security_rows,
    split_for_repo,
)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout.strip()


class Phase5DSReviewBenchSourceRosterTests(unittest.TestCase):
    def test_protocol_is_frozen_before_candidate_work(self):
        protocol = load_protocol()
        self.assertEqual(protocol["dataset"]["commit"],
                         "86b8fd643e7bbcf41d1cdddd54cc450a420075d1")
        self.assertEqual(protocol["dataset"]["manifest_tasks"], 219)
        self.assertFalse(protocol["candidate_training_performed"])
        self.assertFalse(protocol["candidate_inference_performed"])
        self.assertEqual(set(protocol["selection"]["license_allowlist"]),
                         LICENSE_ALLOWLIST)

    def test_golden_path_is_derived_from_pinned_manifest_identity(self):
        row = {
            "nwo": "AA-Factory/aafactory-prototype",
            "pr_number": 17,
            "head": "a1978cb7" + "0" * 32,
        }
        self.assertEqual(
            golden_path(row),
            "golden/AA-Factory_aafactory-prototype_17-a1978cb7.json",
        )

    def test_repository_split_is_stable_and_case_insensitive(self):
        protocol = load_protocol()
        first = split_for_repo("Example/Service", protocol)
        self.assertEqual(first, split_for_repo("example/service", protocol))
        self.assertEqual(first, split_for_repo("Example/Service", protocol))
        self.assertIn(first, {"train", "development", "test"})
        self.assertEqual(canonical_repo("https://github.com/Example/Service.git"), "example/service")

    def test_security_rows_keep_hashes_and_labels_but_not_raw_text(self):
        document = {
            "findings": [
                {
                    "category": "security", "tp_fp": "tp",
                    "title": "SQL injection", "message": "User input reaches query",
                    "file": "src/db.py", "start_line": 12, "end_line": 13,
                    "scope": "pr", "severity": "high", "producer": "llm_review",
                },
                {
                    "category": "security", "tp_fp": "fp",
                    "title": "Unrelated warning", "message": "No exploitable path",
                    "file": "src/api.py", "start_line": 5, "end_line": 5,
                },
                {"category": "correctness", "tp_fp": "tp", "message": "not security"},
                {"category": "security", "tp_fp": "unknown", "message": "unlabeled"},
            ]
        }
        rows = security_rows(
            document, "example/service", 17, "golden/example_service_17-abcdef12.json",
            "a" * 40,
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual([row["label"] for row in rows], ["tp", "fp"])
        self.assertTrue(all(len(row["finding_text_sha256"]) == 64 for row in rows))
        self.assertTrue(all(len(row["finding_id"]) == 64 for row in rows))
        for row in rows:
            self.assertNotIn("title", row)
            self.assertNotIn("message", row)
            self.assertNotIn("text", row)
        self.assertEqual(rows[0]["file"], "src/db.py")
        self.assertEqual(rows[0]["start_line"], 12)

    def test_prior_inventory_extracts_exact_repo_urls_and_ignores_advisory_urls(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            git(repo, "init", "-q")
            git(repo, "config", "user.name", "FALSUM test")
            git(repo, "config", "user.email", "falsum-test@example.invalid")
            data = repo / "data"
            data.mkdir()
            (data / "source.json").write_text(json.dumps({
                "dataset": {"repository": "review-bench/ReviewBench"},
                "source": {"repo": "example/previous-source"},
                "url": "https://github.com/another-owner/another-repo/pull/12",
                "advisory": "https://github.com/advisories/GHSA-xxxx-yyyy-zzzz",
            }), encoding="utf-8")
            git(repo, "add", "data/source.json")
            git(repo, "commit", "-m", "freeze prior source inventory")
            cutoff = git(repo, "rev-parse", "HEAD")
            inventory = prior_repository_inventory(repo, cutoff)
            self.assertIn("example/previous-source", inventory)
            self.assertIn("another-owner/another-repo", inventory)
            self.assertNotIn("review-bench/reviewbench", inventory)
            self.assertFalse(any(name.startswith("advisories/") for name in inventory))

    def test_git_blob_matches_git_object_format(self):
        raw = b"phase5ds frozen bytes\n"
        expected = subprocess.run(
            ["git", "hash-object", "--stdin"], input=raw, check=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        ).stdout.decode("ascii").strip()
        self.assertEqual(git_blob(raw), expected)


if __name__ == "__main__":
    unittest.main()
