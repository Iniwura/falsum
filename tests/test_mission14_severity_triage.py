import unittest

from falsum.mission14_severity_triage import evaluate_response, load_reference, resolve_authority


LIVE_DESCRIPTION = (
    "CVSS v3.1 base score (0.0 to 10.0) of vulnerability {key}, "
    "the NVD primary score (not an EPSS probability or percentile)"
)


class Mission14SeverityTriageTests(unittest.TestCase):
    def setUp(self):
        self.reference = load_reference()

    def test_live_description_selects_nvd_primary(self):
        self.assertEqual(resolve_authority(LIVE_DESCRIPTION), "NVD_PRIMARY")

    def test_correct_nvd_score_yields_useful_kev_action(self):
        result = evaluate_response({"cvss_base_score": 8.8}, authority="NVD_PRIMARY", reference=self.reference)
        self.assertEqual(result["status"], "VERIFIED_AUTHORITY_SCORE")
        self.assertEqual(result["severity"], "HIGH")
        self.assertEqual(result["decision"], "PRIORITIZE_IMMEDIATE_REVIEW")
        self.assertEqual(result["triage_action"], "IMMEDIATE_REVIEW_DUE_TO_KEV")
        self.assertTrue(result["score_verified"])
        self.assertFalse(result["security_clearance"])

    def test_incorrect_score_holds_for_manual_review(self):
        result = evaluate_response({"cvss_base_score": 7.5}, authority="NVD_PRIMARY", reference=self.reference)
        self.assertEqual(result["status"], "AUTHORITY_SCORE_MISMATCH")
        self.assertEqual(result["decision"], "HOLD_SCORE_MISMATCH_MANUAL_REVIEW")
        self.assertFalse(result["score_verified"])
        self.assertFalse(result["security_clearance"])

    def test_divd_score_is_not_rejected_when_authority_is_unspecified(self):
        result = evaluate_response({"cvss_base_score": 9.9}, authority=None, reference=self.reference)
        self.assertEqual(result["status"], "AUTHORITY_UNSPECIFIED_AMBIGUOUS")
        self.assertEqual(result["decision"], "HOLD_AUTHORITY_AMBIGUITY")
        self.assertEqual(result["matched_authorities"], ["divd_cna"])
        self.assertIsNone(result["score_verified"])
        self.assertEqual(result["triage_action"], "IMMEDIATE_REVIEW_DUE_TO_KEV")

    def test_nvd_score_is_also_preserved_when_authority_is_unspecified(self):
        result = evaluate_response({"cvss_base_score": 8.8}, authority=None, reference=self.reference)
        self.assertEqual(result["decision"], "HOLD_AUTHORITY_AMBIGUITY")
        self.assertEqual(result["matched_authorities"], ["nvd_primary"])
        self.assertIsNone(result["score_verified"])

    def test_missing_response_holds_without_inventing_zero(self):
        result = evaluate_response({}, authority="NVD_PRIMARY", reference=self.reference)
        self.assertEqual(result["status"], "MISSING_SCORE_RESPONSE")
        self.assertEqual(result["decision"], "HOLD_MISSING_SCORE")
        self.assertIsNone(result["score"])
        self.assertEqual(result["triage_action"], "IMMEDIATE_REVIEW_DUE_TO_KEV")

    def test_invalid_response_is_not_a_score(self):
        for response in ({"cvss_base_score": True}, {"cvss_base_score": "8.8"}, {"cvss_base_score": 11}):
            with self.subTest(response=response):
                result = evaluate_response(response, authority="NVD_PRIMARY", reference=self.reference)
                self.assertEqual(result["status"], "INVALID_SCORE_RESPONSE")
                self.assertEqual(result["decision"], "HOLD_INVALID_SCORE")

    def test_unknown_live_description_preserves_ambiguity(self):
        self.assertIsNone(resolve_authority("CVSS v3.1 base score"))


if __name__ == "__main__":
    unittest.main()
