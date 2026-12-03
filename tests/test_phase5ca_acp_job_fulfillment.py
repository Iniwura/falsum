"""Correct, contradicted, incomplete and adversarial ACP fulfillment cases."""
from copy import deepcopy
import unittest
from falsum import phase5ca_acp_job_fulfillment as ev


class ACPJobFulfillmentTests(unittest.TestCase):
    def test_correct_corporate_due_diligence_is_accepted(self):
        result = ev.evaluate(*ev.demo_bundle("correct"))
        self.assertEqual(result["recommendation"], "ACCEPT")
        self.assertEqual(result["completeness"]["present_required_sections"], 5)
        self.assertEqual(result["completeness"]["present_required_claims"], 5)
        self.assertTrue(all(x["outcome"] == "SUPPORTED" for x in result["claim_results"]))
        self.assertFalse(result["automatic_settlement_authorized"])
        self.assertFalse(result["free_text_semantics_verified"])

    def test_incorrect_claim_is_rejected_against_trusted_source(self):
        result = ev.evaluate(*ev.demo_bundle("incorrect"))
        self.assertEqual(result["recommendation"], "REJECT")
        item = next(x for x in result["claim_results"] if x["claim_id"] == "sanctions_status")
        self.assertEqual((item["outcome"], item["source_value"], item["submitted_value"]), ("CONTRADICTED", "NO_MATCH", "MATCH"))

    def test_incomplete_submission_is_held(self):
        result = ev.evaluate(*ev.demo_bundle("incomplete"))
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("MISSING_REQUIRED_SECTION:litigation", result["reasons"])
        self.assertEqual(next(x for x in result["claim_results"] if x["claim_id"] == "material_litigation")["outcome"], "MISSING")

    def test_submission_digest_mismatch_is_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        submission["executive_summary"] += " tampered"
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("ACP_SUBMISSION_BYTES_NOT_BOUND_TO_HISTORY", result["reasons"])

    def test_custody_digest_mismatch_is_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        custody["source_bundle_digest"] = "0" * 64
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("UNVERIFIED_OR_UNBOUND_BUYER_SIDE_CUSTODY", result["reasons"])

    def test_source_content_tampering_is_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        sources["sources"][2]["snapshot"]["facts"]["sanctions_status"] = "MATCH"
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("SOURCE_CONTENT_DIGEST_MISMATCH", result["reasons"])

    def test_unallowlisted_source_is_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        sources["sources"][0]["source_id"] = "seller-blog"
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("UNTRUSTED_SOURCE_ID", result["reasons"])

    def test_stale_source_is_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        sources["sources"][0]["retrieved_at"] = "2025-01-01"
        custody["source_bundle_digest"] = ev.digest(sources)
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("STALE_SOURCE_SNAPSHOT", result["reasons"])

    def test_conflicting_authoritative_sources_are_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        extra = deepcopy(sources["sources"][2])
        extra["source_id"] = "sanctions-002"
        extra["url"] = "https://sanctions.example.test/archive/001"
        extra["snapshot"]["facts"]["sanctions_status"] = "MATCH"
        extra["snapshot_sha256"] = ev.digest(extra["snapshot"])
        job["source_allowlist"].append({"source_id":"sanctions-002","authority":"sanctions_registry","url":extra["url"]})
        sources["sources"].append(extra)
        # The seller cites only sanctions-001. The evaluator must still inspect
        # the second independently collected source and refuse cherry-picking.
        history["requirement_digest"] = ev.digest(job)
        history["submitted_deliverable_digest"] = ev.digest(submission)
        custody.update(job_digest=ev.digest(job), history_digest=ev.digest(history), source_bundle_digest=ev.digest(sources))
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertEqual(next(x for x in result["claim_results"] if x["claim_id"] == "sanctions_status")["outcome"], "SOURCE_CONFLICT")

    def test_wrong_job_identity_is_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        history["job_id"] = "99999"
        custody["history_digest"] = ev.digest(history)
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("ACP_JOB_PARTICIPANT_OR_IDENTITY_MISMATCH", result["reasons"])

    def test_missing_claim_evidence_is_held(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        submission["claims"][0]["evidence_ids"] = []
        history["submitted_deliverable_digest"] = ev.digest(submission)
        custody["history_digest"] = ev.digest(history)
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("INSUFFICIENT_EVIDENCE_SOURCES:incorporation_status", result["reasons"])

    def test_evaluator_must_be_distinct_from_provider(self):
        job, submission, sources, history, custody = ev.demo_bundle()
        job["evaluator"] = job["provider"]
        result = ev.evaluate(job, submission, sources, history, custody)
        self.assertEqual(result["recommendation"], "HOLD")
        self.assertIn("EVALUATOR_PROVIDER_MUST_BE_DISTINCT", result["reasons"])

    def test_demo_distinguishes_all_three_outcomes(self):
        report = ev.run_demo()
        self.assertTrue(report["all_cases_pass"])
        self.assertEqual({k:v["actual"] for k,v in report["cases"].items()}, {"correct":"ACCEPT","incorrect":"REJECT","incomplete":"HOLD"})


if __name__ == "__main__":
    unittest.main()
