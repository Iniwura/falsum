import json
import unittest
from email.message import Message
from io import BytesIO
from urllib.error import HTTPError
from unittest.mock import patch

from falsum.phase5cn_reviewbench_source_disjointness import (
    ReviewBenchDisjointnessError,
    rate_limit_delay,
    build_queries,
    github_get_json,
    load_protocol,
    run_audit,
)


class Phase5CNReviewBenchSourceDisjointnessTests(unittest.TestCase):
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

    def test_zero_hits_is_scoped_not_a_complete_disjointness_proof(self):
        protocol = load_protocol()
        calls = []

        def fake_request(path, token, query=None):
            calls.append((path, query))
            if path.endswith("/commits/main"):
                return {"sha": "a" * 40}
            return {"total_count": 0, "incomplete_results": False, "items": []}

        report = run_audit(protocol, "test-token", request_json=fake_request,
                           sleep_fn=lambda _: None)
        self.assertEqual(report["status"], "NO_EXACT_MATCHES_IN_SEARCHED_SURFACES")
        self.assertEqual(report["query_count"], 24)
        self.assertEqual(len(calls), 25)
        self.assertEqual(report["search_hit_count_across_surfaces_not_deduplicated"], 0)
        self.assertFalse(report["complete_source_identity_proof"])
        self.assertIn("Archived workflow artifacts", " ".join(report["limits"]))

    def test_any_search_hit_requires_manual_classification(self):
        protocol = load_protocol()

        def fake_request(path, token, query=None):
            if path.endswith("/commits/main"):
                return {"sha": "b" * 40}
            if path == "/search/code":
                return {
                    "total_count": 1,
                    "incomplete_results": False,
                    "items": [{"path": "docs/possible-overlap.md",
                               "sha": "c" * 40,
                               "html_url": "https://github.com/Iniwura/falsum/blob/main/docs/possible-overlap.md"}],
                }
            return {"total_count": 0, "incomplete_results": False, "items": []}

        report = run_audit(protocol, "test-token", request_json=fake_request,
                           sleep_fn=lambda _: None)
        self.assertEqual(report["status"], "MATCHES_REQUIRE_MANUAL_CLASSIFICATION")
        self.assertEqual(report["search_hit_count_across_surfaces_not_deduplicated"], 8)

    def test_incomplete_search_fails_closed_in_report(self):
        protocol = load_protocol()

        def fake_request(path, token, query=None):
            if path.endswith("/commits/main"):
                return {"sha": "d" * 40}
            return {"total_count": 0, "incomplete_results": True, "items": []}

        report = run_audit(protocol, "test-token", request_json=fake_request,
                           sleep_fn=lambda _: None)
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

        result = github_get_json("/search/code", "test-token",
                                 query='repo:Iniwura/falsum "owner/repo"',
                                 opener=fake_open)
        self.assertEqual(result, payload)
        self.assertEqual(seen["authorization"], "Bearer test-token")
        self.assertEqual(seen["accept"], "application/vnd.github+json")
        self.assertEqual(seen["version"], "2022-11-28")
        self.assertEqual(seen["timeout"], 30)
        self.assertIn("/search/code?", seen["url"])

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

        result = github_get_json("/search/code", "test-token",
                                 query='repo:Iniwura/falsum "owner/repo"',
                                 opener=fake_open, sleep_fn=sleeps.append)
        self.assertEqual(result, payload)
        self.assertEqual(len(attempts), 2)
        self.assertEqual(sleeps, [22.0])

    def test_zero_retry_after_uses_rate_limit_reset_only_when_primary_quota_is_empty(self):
        headers = Message()
        headers["Retry-After"] = "0"
        headers["X-RateLimit-Reset"] = "1005"
        with patch("falsum.phase5cn_reviewbench_source_disjointness.time.time", return_value=1000):
            self.assertEqual(rate_limit_delay(headers, 0), 60.0)
            headers["X-RateLimit-Remaining"] = "0"
            self.assertEqual(rate_limit_delay(headers, 0), 6.0)

    def test_api_rejects_missing_token(self):
        with self.assertRaisesRegex(ReviewBenchDisjointnessError, "GITHUB_TOKEN"):
            github_get_json("/search/code", "")


if __name__ == "__main__":
    unittest.main()
