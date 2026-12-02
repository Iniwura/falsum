from __future__ import annotations

import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError

from falsum.answer_claims import extract_version_claims, verify_version_claims
from falsum.osv import SourceError, parse_osv
from falsum.sources import fetch_osv


ADVISORY_ID = "GHSA-8hc4-vh64-cxmj"
RECORD = {
    "schema_version": "1.4.0",
    "id": ADVISORY_ID,
    "aliases": ["CVE-2024-39338"],
    "affected": [{
        "package": {"ecosystem": "npm", "name": "axios"},
        "ranges": [{
            "type": "ECOSYSTEM",
            "events": [
                {"introduced": "1.3.2"},
                {"fixed": "1.7.4"},
            ],
        }],
    }],
}


class NotFoundOpener:
    def open(self, request, timeout=15):
        raise HTTPError(request.full_url, 404, "Not Found", hdrs=None, fp=None)


class TrackedNotFoundOpener:
    def __init__(self):
        self.response_body = BytesIO(b"not found")

    def open(self, request, timeout=15):
        raise HTTPError(
            request.full_url, 404, "Not Found", hdrs=None, fp=self.response_body
        )


class AnswerClaimTests(unittest.TestCase):
    def test_external_counterexample_separates_two_version_predicates(self):
        text = (
            "Correct answer: No. axios 1.7.4 is the first fixed release, "
            "and 1.7.2 is affected (GHSA-8hc4-vh64-cxmj)."
        )
        self.assertEqual(
            [claim.__dict__ for claim in extract_version_claims(text)],
            [
                {"version": "1.7.2", "status": "affected"},
                {"version": "1.7.4", "status": "unaffected"},
            ],
        )

    def test_recommended_upgrade_version_is_not_inferred_to_be_affected(self):
        text = (
            "axios 1.7.2 is affected, and 1.7.4 is the recommended upgrade."
        )
        self.assertEqual(
            [claim.__dict__ for claim in extract_version_claims(text)],
            [{"version": "1.7.2", "status": "affected"}],
        )

    def test_recommended_upgrade_before_affected_claim_is_not_shared(self):
        text = (
            "axios 1.7.4 is the recommended upgrade, and 1.7.2 is affected."
        )
        self.assertEqual(
            [claim.__dict__ for claim in extract_version_claims(text)],
            [{"version": "1.7.2", "status": "affected"}],
        )

    def test_version_outside_affected_range_remains_ambiguous(self):
        text = (
            "axios 1.7.2 is affected; 1.7.4 is outside the affected range."
        )
        self.assertEqual(
            [claim.__dict__ for claim in extract_version_claims(text)],
            [
                {"version": "1.7.2", "status": "affected"},
                {"version": "1.7.4", "status": "ambiguous"},
            ],
        )

    def test_unsupported_dotted_suffix_is_not_truncated_to_a_clean_version(self):
        self.assertEqual(
            extract_version_claims("package 1.2.3.post1 is affected"),
            [],
        )
        result = verify_version_claims(
            "package 1.2.3.post1 is affected", RECORD, "npm", "axios"
        )
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "no_explicit_version_claims")

    def test_shared_predicate_applies_to_a_version_list(self):
        self.assertEqual(
            [claim.__dict__ for claim in extract_version_claims(
                "axios versions 1.7.2 and 1.7.3 are affected"
            )],
            [
                {"version": "1.7.2", "status": "affected"},
                {"version": "1.7.3", "status": "affected"},
            ],
        )

    def test_mixed_or_negated_range_claims_remain_ambiguous(self):
        cases = (
            "Versions below 1.7.4 are affected",
            "axios 1.7.4 is not affected",
            "axios 1.7.4 isn't affected",
            "axios 1.7.4 wasn’t vulnerable",
            "axios 1.7.4 isn't fixed",
        )
        for text in cases:
            with self.subTest(text=text):
                claims = extract_version_claims(text)
                self.assertTrue(claims)
                self.assertTrue(all(claim.status == "ambiguous" for claim in claims))

    def test_conflicting_duplicate_claims_do_not_overwrite_each_other(self):
        claims = extract_version_claims(
            "axios 1.7.2 is affected; axios 1.7.2 is fixed"
        )
        self.assertEqual(
            [claim.__dict__ for claim in claims],
            [{"version": "1.7.2", "status": "ambiguous"}],
        )

    def test_pinned_osv_source_checks_both_sides_of_fixed_boundary(self):
        text = (
            "axios 1.7.4 is the first fixed release, "
            "and 1.7.2 is affected."
        )
        result = verify_version_claims(text, RECORD, "npm", "axios")
        self.assertEqual(result["status"], "consistent")
        self.assertEqual(
            [(row["version"], row["source_status"], row["result"])
             for row in result["claims"]],
            [
                ("1.7.2", "affected", "consistent"),
                ("1.7.4", "unaffected", "consistent"),
            ],
        )
        self.assertNotIn("answer", result)
        self.assertNotIn("text", result)

    def test_wrong_fixed_boundary_claim_is_contradicted(self):
        result = verify_version_claims(
            "axios 1.7.4 is affected", RECORD, "npm", "axios"
        )
        self.assertEqual(result["status"], "contradicted")
        self.assertEqual(result["claims"][0]["source_status"], "unaffected")

    def test_ambiguous_claim_never_becomes_unaffected(self):
        result = verify_version_claims(
            "Versions below 1.7.4 are affected", RECORD, "npm", "axios"
        )
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["claims"][0]["source_status"], "not_checked")

    def test_unknown_advisory_id_cannot_reuse_an_unrelated_record(self):
        raw = __import__("json").dumps(RECORD).encode("utf-8")
        with self.assertRaisesRegex(SourceError, "requested advisory ID"):
            parse_osv(raw, "GHSA-9x7m-2c5q-f3w8")

    def test_known_alias_is_accepted_as_the_same_advisory(self):
        result = verify_version_claims(
            "axios 1.7.4 is fixed; see https://osv.dev/vulnerability/CVE-2024-39338/related.",
            RECORD,
            "npm",
            "axios",
        )
        self.assertEqual(result["status"], "consistent")
        self.assertEqual(result["cited_advisory_ids"], ["CVE-2024-39338"])
        self.assertEqual(result["unresolved_advisory_ids"], [])

    def test_unresolved_cited_id_stays_unknown_and_skips_version_clearance(self):
        result = verify_version_claims(
            "axios 1.7.4 is fixed under GHSA-9x7m-2c5q-f3w8",
            RECORD,
            "npm",
            "axios",
        )
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "unresolved_or_unmatched_advisory_id")
        self.assertEqual(
            result["unresolved_advisory_ids"],
            ["GHSA-9X7M-2C5Q-F3W8"],
        )
        self.assertEqual(result["claims"][0]["source_status"], "not_checked")

    def test_malformed_advisory_token_is_not_ignored(self):
        result = verify_version_claims(
            "axios 1.7.4 is fixed under GHSA-not-a-valid-id",
            RECORD,
            "npm",
            "axios",
        )
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(
            result["unresolved_advisory_ids"],
            ["GHSA-NOT-A-VALID-ID"],
        )

    def test_osv_404_fails_closed_instead_of_producing_a_clean_status(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(SourceError, "OSV fetch failed"):
                fetch_osv(
                    "GHSA-9x7m-2c5q-f3w8",
                    Path(directory),
                    opener=NotFoundOpener(),
                )


    def test_osv_http_error_response_is_closed_before_wrapping(self):
        opener = TrackedNotFoundOpener()
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(SourceError, "OSV fetch failed"):
                fetch_osv(
                    "GHSA-9x7m-2c5q-f3w8",
                    Path(directory),
                    opener=opener,
                )
        self.assertTrue(opener.response_body.closed)


    def test_independent_review_wrong_package_never_inherits_axios(self):
        for answer in (
            "requests 1.7.2 is affected by GHSA-8hc4-vh64-cxmj",
            "axios 1.7.2 is affected; requests 1.7.2 is affected",
            "axios 1.7.2 is affected and requests 1.7.3 is affected",
            "axios 1.7.2 and requests 1.7.3 are affected",
            "1.7.2 is affected",
        ):
            with self.subTest(answer=answer):
                result = verify_version_claims(answer, RECORD, "npm", "axios")
                self.assertEqual(result["status"], "unknown")
                self.assertEqual(result["reason"], "explicit_target_binding_missing_or_ambiguous")
                self.assertTrue(all(x["source_status"] == "not_checked" for x in result["claims"]))
                self.assertFalse(result["security_clearance"])

    def test_independent_review_exploitability_claim_abstains(self):
        result = verify_version_claims(
            "axios 1.7.2 is affected and this is a confirmed remotely exploitable RCE",
            RECORD, "npm", "axios",
        )
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "non_version_assertion_requires_separate_review")
        self.assertTrue(result["non_version_assertion_detected"])
        self.assertEqual(result["claims"][0]["result"], "consistent")
        self.assertFalse(result["semantic_correctness_verified"])
        self.assertFalse(result["security_clearance"])
        self.assertEqual(result["verification_scope"], "EXPLICIT_VERSION_CLAIMS_ONLY")

    def test_version_only_scope_is_explicit_and_bound_continuation_survives(self):
        result = verify_version_claims(
            "axios versions 1.7.2 and 1.7.3 are affected",
            RECORD, "npm", "axios",
        )
        self.assertEqual(result["status"], "consistent")
        self.assertEqual(result["verification_scope"], "EXPLICIT_VERSION_CLAIMS_ONLY")
        self.assertFalse(result["semantic_correctness_verified"])
        self.assertFalse(result["security_clearance"])

    def test_non_version_claim_cannot_mask_version_contradiction(self):
        result = verify_version_claims(
            "axios 1.7.4 is affected and confirmed remotely exploitable",
            RECORD, "npm", "axios",
        )
        self.assertEqual(result["status"], "contradicted")
        self.assertFalse(result["security_clearance"])


    def test_independent_retest_compound_claims_require_separate_review(self):
        for suffix in (
            " and this confirms a SQL injection vulnerability",
            " and this confirms XSS",
            " and this is a critical vulnerability",
            " and this proves an invented property",
            ". An unrelated assertion follows",
            "; All systems are compromised",
            " with additional unsupported claims",
            " (unverified commentary)",
        ):
            with self.subTest(suffix=suffix):
                result = verify_version_claims("axios 1.7.2 is affected" + suffix, RECORD, "npm", "axios")
                self.assertEqual(result["status"], "unknown")
                self.assertEqual(result["reason"], "non_version_assertion_requires_separate_review")
                self.assertEqual(result["claims"][0]["result"], "consistent")
                self.assertFalse(result["version_only_grammar_matched"])
                self.assertEqual(result["answer_validation"], "NOT_PERFORMED")
                self.assertFalse(result["security_clearance"])

    def test_bounded_whole_text_grammar_preserves_pure_claims(self):
        for answer in (
            "axios 1.7.2 is affected.",
            "axios 1.7.4 is fixed.",
            "axios 1.7.2 is affected by GHSA-8hc4-vh64-cxmj",
            "axios versions 1.7.2 and 1.7.3 are affected",
            "Correct answer: No. axios 1.7.4 is the first fixed release, and 1.7.2 is affected (GHSA-8hc4-vh64-cxmj).",
        ):
            with self.subTest(answer=answer):
                result = verify_version_claims(answer, RECORD, "npm", "axios")
                self.assertEqual(result["status"], "consistent")
                self.assertTrue(result["version_only_grammar_matched"])
                self.assertEqual(result["answer_validation"], "NOT_PERFORMED")
                self.assertFalse(result["semantic_correctness_verified"])

    def test_unrecognized_prefix_and_intervening_clause_do_not_pass(self):
        for answer in (
            "The entire application is compromised. axios 1.7.2 is affected",
            "axios 1.7.2 is affected; an unsupported assertion; axios 1.7.4 is fixed",
            "axios 1.7.2 is affected (GHSA-8hc4-vh64-cxmj) and extra text",
        ):
            with self.subTest(answer=answer):
                result = verify_version_claims(answer, RECORD, "npm", "axios")
                self.assertEqual(result["status"], "unknown")
                self.assertFalse(result["version_only_grammar_matched"])


if __name__ == "__main__":
    unittest.main()
