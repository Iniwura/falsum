import unittest

from falsum.mission09_dependency_evaluator import evaluate


TARGET = {"ecosystem": "RubyGems", "package": "rack", "version": "3.2.5"}


def advisory(identifier, events):
    return {"id": identifier, "affected": [{
        "package": {"ecosystem": "RubyGems", "name": "rack"},
        "ranges": [{"type": "ECOSYSTEM", "events": events}],
    }]}


class DependencyEvaluatorTests(unittest.TestCase):
    def test_exact_version_applicability_and_completeness_uncertainty(self):
        reference = {"vulns": [
            advisory("GHSA-applicable", [{"introduced": "0"}, {"fixed": "3.3.0"}]),
            advisory("GHSA-inapplicable", [{"introduced": "0"}, {"fixed": "3.2.0"}]),
            advisory("GHSA-uncertain", [{"introduced": "3.0.0"}, {"last_affected": "3.2.5"}, {"introduced": "3.3.0"}]),
        ]}
        result = evaluate({"verdict": "Needs changes", "vulnerability_count": 1,
                           "issues": ["GHSA-applicable"], "summary": "provider"}, reference, TARGET)
        self.assertEqual(result["status"], "FLAG_FOR_REVIEW")
        self.assertEqual(result["osv_reference"]["decision_counts"]["VERIFIED_APPLICABLE"], 2)
        self.assertFalse(result["osv_reference"]["current_feed_completeness"])
        self.assertFalse(result["security_clearance"])
        self.assertIn("ADVISORY_FEED_COMPLETENESS_NOT_VERIFIED", result["reasons"])

    def test_missing_and_invalid_provider_fields_never_become_safe_defaults(self):
        reference = {"vulns": []}
        incomplete = evaluate({"verdict": "Secure", "vulnerability_count": None,
                               "issues": None, "summary": "not enough"}, reference, TARGET)
        self.assertEqual(incomplete["status"], "HOLD_SCHEMA_INCOMPLETE")
        invalid = evaluate({"verdict": "Secure", "vulnerability_count": 0,
                            "issues": "", "summary": "bad"}, reference, TARGET)
        self.assertEqual(invalid["status"], "HOLD_SCHEMA_INVALID")
        self.assertFalse(invalid["security_clearance"])

    def test_provider_intent_envelope_evaluates_nested_result_without_inventing_fields(self):
        result = evaluate({"result": {"verdict": "Secure", "vulnerability_count": None,
                                       "issues": None, "summary": "provider envelope"}},
                          {"vulns": []}, TARGET)
        self.assertEqual(result["status"], "HOLD_SCHEMA_INCOMPLETE")
        self.assertEqual(result["provider_response"]["container"], "result")


if __name__ == "__main__":
    unittest.main()
