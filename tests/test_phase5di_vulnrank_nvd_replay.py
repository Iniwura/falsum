from __future__ import annotations

import json
import re
import unittest

from falsum.phase5di_vulnrank_nvd_replay import DEFAULT_PROTOCOL, _load_protocol


class Phase5DIVulnRankNvdReplayTests(unittest.TestCase):
    def test_frozen_source_cohort_is_exactly_fifteen(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        cases = protocol["cohort"]
        self.assertEqual(len(cases), 15)
        self.assertEqual(len({case["cve_id"] for case in cases}), 15)
        self.assertEqual(sum(case["kev"] for case in cases), 11)
        self.assertEqual(sum(not case["kev"] for case in cases), 4)
        self.assertEqual(sum(case["primary_count"] == 1 for case in cases), 5)
        self.assertEqual(sum(case["primary_count"] == 0 for case in cases), 10)
        for case in cases:
            self.assertRegex(case["nvd_sha256"], re.compile(r"^[0-9a-f]{64}$"))
            self.assertRegex(case["cve_blob"], re.compile(r"^[0-9a-f]{40}$"))

    def test_strict_primary_projection_never_uses_secondary_fallback(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        cases = protocol["cohort"]
        projections = [
            float(case["primary_score"]) if case["primary_count"] == 1 else None
            for case in cases
        ]
        self.assertEqual(sum(value is not None for value in projections), 5)
        self.assertEqual(sum(value is None for value in projections), 10)
        for case, value in zip(cases, projections):
            if case["primary_count"] == 0:
                self.assertIsNone(value)
                self.assertTrue(case["other"])

    def test_protocol_pins_external_implementation_and_declared_field(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        provider = protocol["external_provider"]
        self.assertEqual(provider["repository"], "Sujal-das-00/vulnrank")
        self.assertEqual(provider["commit"], "eca43a1e4e260cd4a4bbb985b7606caaf97f6848")
        self.assertEqual(provider["declared_scored_field"], "cvss_base_score")
        self.assertIn("NVD primary CVSS v3.1", provider["declared_field_semantics"])
        self.assertEqual(len(provider["source_files"]), 3)

    def test_non_claims_preserve_the_provider_and_blind_holdout_boundary(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        claims = "\n".join(protocol["non_claims"]).lower()
        self.assertIn("not a provider http response", claims)
        self.assertIn("not a new blind holdout", claims)
        self.assertIn("no accuracy", claims)
        self.assertIn("no independent developer reproduction", claims)
        rendered = json.dumps(protocol).lower()
        self.assertNotIn('"raw_nvd_response":', rendered)
        self.assertNotIn('"response_body":', rendered)


if __name__ == "__main__":
    unittest.main()
