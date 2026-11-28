import json
import subprocess
import tempfile
import unittest
from email.message import Message
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

from falsum.phase5cn_reviewbench_source_disjointness import (
    MAX_HISTORY_BLOB_BYTES,
    ReviewBenchDisjointnessError,
    _find_identity_matches,
    _identity_terms,
    build_queries,
    github_get_json,
    load_history_protocol,
    load_protocol,
    rate_limit_delay,
    run_audit,
    scan_git_history,
)


IDENTITY = {
    "repo": "https://github.com/example/security-repo",
    "pr_number": 42,
    "base": "a" * 40,
    "head": "b" * 40,
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout.strip()


def commit_file(repo: Path, name: str, content: bytes, message: str) -> str:
    (repo / name).write_bytes(content)
    git(repo, "add", name)
    git(repo, "commit", "-m", message)
    return git(repo, "rev-parse", "HEAD")


class Phase5CNReviewBenchSourceDisjointnessTests(unittest.TestCase):
    def _empty_history(self, identities, cutoff_sha, repo_dir, max_blob_bytes):
        return {
            "cutoff_commit": cutoff_sha,
            "commit_count": 0,
            "git_object_count": 0,
            "blob_count": 0,
            "eligible_text_blobs_scanned": 0,
            "skipped_large_blobs": 0,
            "skipped_binary_blobs": 0,
            "skipped_non_utf8_blobs": 0,
            "blob_match_count": 0,
            "commit_message_match_count": 0,
            "match_count": 0,
            "blob_matches": [],
            "commit_message_matches": [],
            "scope": "test",
        }

    def test_history_scan_protocol_is_pinned_to_pre_roster_base(self):
        protocol = load_history_protocol()
        self.assertEqual(protocol["history_cutoff_commit"], "469482da855783aa3a79c40288f55aec4677cdfa")
        self.assertEqual(protocol["source_roster_pr"], 151)
        self.assertFalse(protocol["complete_source_identity_proof_claimed"])

    def test_frozen_roster_produces_eight_identity_queries(self):
        protocol = load_protocol()
        queries = build_queries(protocol)
        self.assertEqual(len(queries), 8)
        self.assertEqual(len({item["repo"] for item in queries}), 8)
        for item in queries:
            self.assertIn(item["repo"], item["query"])
            self.assertIn(item["base"], item["query"])
            self.assertIn(item["head"], item["query"])
            self.assertIn("repo:Iniwura/falsum", item["query"])

    def test_identity_terms_support_cve_ids_and_git_suffix(self):
        identity = {
            "repo": "https://github.com/example/security-repo.git",
            "cve_id": "CVE-2020-12345",
            "base": "a" * 40,
            "head": "b" * 40,
        }
        terms = _identity_terms(identity)
        self.assertIn(b"example/security-repo", terms["repository"])
        self.assertEqual(terms["cve_id"], b"cve-2020-12345")
        self.assertEqual(terms["repository_cve"], b"example/security-repo#cve-2020-12345")
        matches = _find_identity_matches(
            b"See CVE-2020-12345 in example/security-repo and commit " + b"a" * 40,
            [identity],
        )
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["source"], "example/security-repo#CVE-2020-12345")
        self.assertIn("cve_id", matches[0]["matched_terms"])

    def test_git_history_scan_finds_deleted_historical_blob_and_commit_message(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            git(repo, "init", "-q")
            git(repo, "config", "user.name", "FALSUM test")
            git(repo, "config", "user.email", "falsum-test@example.invalid")
            commit_file(repo, "README.md", b"baseline\n", "initial baseline")
            cutoff = git(repo, "rev-parse", "HEAD")
            reference = (
                b"Historical source: https://github.com/example/security-repo#42\n"
                + IDENTITY["base"].encode("ascii") + b"\n"
                + IDENTITY["head"].encode("ascii") + b"\n"
            )
            commit_file(repo, "historical-review.md", reference,
                        "Record example/security-repo#42 historical source")
            git(repo, "rm", "historical-review.md")
            git(repo, "commit", "-m", "Remove old review note")

            before = scan_git_history(
                [IDENTITY], cutoff_sha=cutoff, repo_dir=repo,
                max_blob_bytes=MAX_HISTORY_BLOB_BYTES,
            )
            after = scan_git_history(
                [IDENTITY], cutoff_sha=git(repo, "rev-parse", "HEAD"), repo_dir=repo,
                max_blob_bytes=MAX_HISTORY_BLOB_BYTES,
            )
            self.assertEqual(before["match_count"], 0)
            self.assertGreaterEqual(after["blob_match_count"], 1)
            self.assertGreaterEqual(after["commit_message_match_count"], 1)
            self.assertIn(
                "historical-review.md",
                {item["path"] for item in after["blob_matches"]},
            )

    def test_git_history_scan_counts_binary_and_oversized_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            git(repo, "init", "-q")
            git(repo, "config", "user.name", "FALSUM test")
            git(repo, "config", "user.email", "falsum-test@example.invalid")
            (repo / "binary.bin").write_bytes(b"\x00binary")
            (repo / "large.txt").write_bytes(b"x" * 100)
            git(repo, "add", ".")
            git(repo, "commit", "-m", "binary and large controls")
            report = scan_git_history(
                [IDENTITY], cutoff_sha=git(repo, "rev-parse", "HEAD"),
                repo_dir=repo, max_blob_bytes=32,
            )
            self.assertEqual(report["skipped_binary_blobs"], 1)
            self.assertEqual(report["skipped_large_blobs"], 1)
            self.assertFalse(report["match_count"])

    def test_run_audit_searches_eight_issue_queries_and_preserves_partial_proof(self):
        protocol = load_protocol()
        calls = []

        def fake_request(path, token, query=None):
            calls.append((path, query))
            return {"total_count": 0, "incomplete_results": False, "items": []}

        report = run_audit(
            protocol, "test-token", request_json=fake_request,
            sleep_fn=lambda _: None, history_scanner=self._empty_history,
        )
        self.assertEqual(len(calls), 8)
        self.assertTrue(all(path == "/search/issues" for path, _ in calls))
        self.assertEqual(report["status"],
                         "NO_EXACT_MATCHES_IN_SCANNED_PRE_FREEZE_HISTORY_OR_SEARCHABLE_ISSUES")
        self.assertEqual(report["issue_query_count"], 8)
        self.assertFalse(report["complete_source_identity_proof"])

    def test_any_issue_hit_requires_manual_classification(self):
        protocol = load_protocol()
        calls = []

        def fake_request(path, token, query=None):
            calls.append(query)
            if len(calls) == 1:
                return {
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [{
                        "number": 900,
                        "title": "Possible source identity reference",
                        "html_url": "https://github.com/Iniwura/falsum/issues/900",
                    }],
                }
            return {"total_count": 0, "incomplete_results": False, "items": []}

        report = run_audit(
            protocol, "test-token", request_json=fake_request,
            sleep_fn=lambda _: None, history_scanner=self._empty_history,
        )
        self.assertEqual(report["status"], "MATCHES_REQUIRE_MANUAL_CLASSIFICATION")
        self.assertEqual(report["issue_search_hit_count"], 1)
        self.assertEqual(report["source_results"][0]["items"][0]["number"], 900)

    def test_history_hit_requires_manual_classification(self):
        protocol = load_protocol()

        def fake_history(identities, cutoff_sha, repo_dir, max_blob_bytes):
            return {
                "cutoff_commit": cutoff_sha, "commit_count": 1,
                "git_object_count": 2, "blob_count": 1,
                "eligible_text_blobs_scanned": 1, "skipped_large_blobs": 0,
                "skipped_binary_blobs": 0, "skipped_non_utf8_blobs": 0,
                "blob_match_count": 1, "commit_message_match_count": 0,
                "match_count": 1,
                "blob_matches": [{"source": "example/security-repo#42",
                                  "matched_terms": ["repository"],
                                  "blob_sha": "c" * 40, "path": "old.md"}],
                "commit_message_matches": [], "scope": "test",
            }

        report = run_audit(
            protocol, "test-token",
            request_json=lambda *args, **kwargs: {
                "total_count": 0, "incomplete_results": False, "items": []
            },
            sleep_fn=lambda _: None, history_scanner=fake_history,
        )
        self.assertEqual(report["status"], "MATCHES_REQUIRE_MANUAL_CLASSIFICATION")
        self.assertEqual(report["history_scan"]["match_count"], 1)

    def test_incomplete_issue_search_fails_closed(self):
        protocol = load_protocol()

        report = run_audit(
            protocol, "test-token",
            request_json=lambda *args, **kwargs: {
                "total_count": 0, "incomplete_results": True, "items": []
            },
            sleep_fn=lambda _: None, history_scanner=self._empty_history,
        )
        self.assertEqual(report["status"], "INCOMPLETE_SEARCH")

    def test_api_request_uses_read_only_authenticated_headers(self):
        payload = {"total_count": 0, "incomplete_results": False, "items": []}
        seen = {}

        def fake_open(request, timeout):
            seen["url"] = request.full_url
            seen["authorization"] = request.get_header("Authorization")
            seen["accept"] = request.get_header("Accept")
            seen["version"] = request.get_header("X-github-api-version")
            seen["timeout"] = timeout
            return BytesIO(json.dumps(payload).encode("utf-8"))

        result = github_get_json("/search/issues", "test-token",
                                 query='repo:Iniwura/falsum "owner/repo"',
                                 opener=fake_open)
        self.assertEqual(result, payload)
        self.assertEqual(seen["authorization"], "Bearer test-token")
        self.assertEqual(seen["accept"], "application/vnd.github+json")
        self.assertEqual(seen["version"], "2022-11-28")
        self.assertEqual(seen["timeout"], 30)
        self.assertIn("/search/issues?", seen["url"])

    def test_api_retries_rate_limit_using_retry_after(self):
        payload = {"total_count": 0, "incomplete_results": False, "items": []}
        attempts = []
        sleeps = []

        def fake_open(request, timeout):
            attempts.append(request.full_url)
            if len(attempts) == 1:
                headers = Message()
                headers["Retry-After"] = "21"
                headers["X-RateLimit-Remaining"] = "10"
                headers["X-RateLimit-Reset"] = "1005"
                raise HTTPError(request.full_url, 429, "Too Many Requests", headers, None)
            return BytesIO(json.dumps(payload).encode("utf-8"))

        result = github_get_json("/search/issues", "test-token",
                                 query='repo:Iniwura/falsum "owner/repo"',
                                 opener=fake_open, sleep_fn=sleeps.append)
        self.assertEqual(result, payload)
        self.assertEqual(len(attempts), 2)
        self.assertEqual(sleeps, [22.0])

    def test_zero_retry_after_uses_primary_reset_only_when_quota_is_empty(self):
        headers = Message()
        headers["Retry-After"] = "0"
        headers["X-RateLimit-Reset"] = "1005"
        with patch("falsum.phase5cn_reviewbench_source_disjointness.time.time", return_value=1000):
            self.assertEqual(rate_limit_delay(headers, 0), 60.0)
            headers["X-RateLimit-Remaining"] = "0"
            self.assertEqual(rate_limit_delay(headers, 0), 6.0)

    def test_api_rejects_missing_token(self):
        with self.assertRaisesRegex(ReviewBenchDisjointnessError, "GITHUB_TOKEN"):
            github_get_json("/search/issues", "")
    

if __name__ == "__main__":
    unittest.main()
