import copy
import unittest
from scripts.phase5ea_resq_review_queue import build, validate_review


class ReviewQueueTests(unittest.TestCase):
    def setUp(self):
        self.commit = "a" * 40
        self.protocol = {"source_commit": self.commit, "source_repo": "example/programs",
                         "scanner_commit": "b" * 40, "expected_files": 1,
                         "expected_rules": {"integer_overflow": 1}}
        self.roster = {"commit": self.commit, "repository": "example/programs",
                       "samples": [{"path": "src/lib.rs", "git_blob_sha": "c" * 40}]}
        self.issue = {"file": "src/lib.rs", "line": 4, "column": 1,
                      "rule": "integer_overflow", "severity": "medium",
                      "description": "synthetic tool claim", "evidence": "synthetic source text",
                      "verification": "unverified_tool_finding", "source": {"commit": self.commit}}
        self.response = {"verdict": "Needs changes", "vulnerability_count": 1, "issues": [self.issue]}

    def queue(self):
        return build(self.response, self.roster, self.protocol)

    def test_stable_pointer_only_queue(self):
        q = self.queue()
        self.assertEqual(q, self.queue())
        self.assertEqual(q["finding_count"], 1)
        self.assertIn("#L4", q["findings"][0]["source_url"])
        self.assertNotIn("synthetic source text", str(q))
        self.assertNotIn("synthetic tool claim", str(q))
        self.assertFalse(q["independent_review_completed"])

    def test_duplicate_finding_rejected(self):
        self.protocol["expected_rules"]["integer_overflow"] = 2
        self.response["issues"].append(copy.deepcopy(self.issue))
        self.response["vulnerability_count"] = 2
        with self.assertRaisesRegex(ValueError, "duplicate finding"):
            self.queue()

    def test_drift_and_invalid_anchor_rejected(self):
        self.issue["line"] = 0
        with self.assertRaisesRegex(ValueError, "anchor"):
            self.queue()
        self.issue["line"] = 4
        self.issue["rule"] = "other"
        with self.assertRaisesRegex(ValueError, "rule counts"):
            self.queue()

    def test_review_accounting_never_claims_independence(self):
        q = self.queue()
        sub = {"queue_sha256": q["queue_sha256"], "decisions": []}
        self.assertEqual(validate_review(q, sub)["missing"], 1)
        sub["decisions"] = [{"finding_id": q["findings"][0]["finding_id"],
                             "decision": "insufficient_evidence", "rationale": "unknown reachability",
                             "source_evidence": "pinned line 4"}]
        result = validate_review(q, sub)
        self.assertTrue(result["complete"])
        self.assertFalse(result["reviewer_independence_verified"])
        self.assertFalse(result["accuracy_claimed"])
        sub["decisions"].append(copy.deepcopy(sub["decisions"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_review(q, sub)

    def test_tampering_and_missing_rationale_rejected(self):
        q = self.queue()
        sub = {"queue_sha256": q["queue_sha256"], "decisions": [
            {"finding_id": q["findings"][0]["finding_id"], "decision": "supported",
             "rationale": "", "source_evidence": "line 4"}]}
        with self.assertRaisesRegex(ValueError, "rationale"):
            validate_review(q, sub)
        q["findings"][0]["line"] = 9
        with self.assertRaisesRegex(ValueError, "contents changed"):
            validate_review(q, sub)


if __name__ == "__main__":
    unittest.main()
