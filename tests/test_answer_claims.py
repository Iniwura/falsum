from __future__ import annotations

import tempfile
import unittest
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
            "axios 1.7.2 is affected and 1.7.4 is fixed, but versions below 1.7.4 are affected",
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

    def test_osv_404_fails_closed_instead_of_producing_a_clean_status(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(SourceError, "OSV fetch failed"):
                fetch_osv(
                    "GHSA-9x7m-2c5q-f3w8",
                    Path(directory),
                    opener=NotFoundOpener(),
                )


if __name__ == "__main__":
    unittest.main()
