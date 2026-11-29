from __future__ import annotations

import re
import unittest

from falsum.phase5do_vulntriage_source_ingest import (
    DEFAULT_PROTOCOL,
    _load_protocol,
)


class Phase5DOVulnerabilityTriageSourceTests(unittest.TestCase):
    def test_frozen_cohort_is_new_and_cve_id_disjoint(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        cases = protocol["cohort"]
        prior = set(protocol["prior_used_cve_ids"])
        current = {case["cve_id"] for case in cases}

        self.assertEqual(len(cases), 15)
        self.assertEqual(len(current), 15)
        self.assertFalse(current & prior)
        for cve_id in current:
            self.assertRegex(cve_id, r"^CVE-\d{4}-\d{4,19}$")

    def test_each_case_pins_cisa_and_cve_program_evidence(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        self.assertEqual(protocol["sources"]["cisa_kev"]["catalog_version"], "2026.11.27")
        self.assertEqual(protocol["sources"]["cisa_kev"]["license"], "CC0-1.0")
        self.assertEqual(
            protocol["sources"]["cve_list"]["commit"],
            "1ce249afb15c70b9c583c447e65a4d371b5fbdec",
        )
        for case in protocol["cohort"]:
            self.assertRegex(case["cve_blob_sha1"], re.compile(r"^[0-9a-f]{40}$"))
            self.assertTrue(case["cve_path"].endswith(case["cve_id"] + ".json"))
            self.assertTrue(case["cvss_v3_1_vector"].startswith("CVSS:3.1/"))
            self.assertIn(case["metric_container"], {"cna", "adp:0"})

    def test_epss_is_dated_and_missing_values_are_not_zero(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        epss = protocol["sources"]["first_epss"]
        self.assertEqual(epss["score_date"], "2026-11-29")
        self.assertFalse(epss["api_key_used"])
        self.assertIn("not severity", epss["use_boundary"].lower())
        self.assertIn("never converted to zero", " ".join(protocol["cohort_policy"]["inclusion"] + protocol["non_claims"]).lower())

    def test_published_intent_schema_gap_is_explicit(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        contract = protocol["intent_contract"]
        self.assertEqual(contract["kind"], "judgment")
        self.assertEqual(contract["family"], "VULNERABILITY_TRIAGE")
        self.assertEqual(contract["official_request_params"], ["cve_id"])
        self.assertEqual(contract["official_response_fields"], ["cvss_base_score"])
        self.assertIn("asset_criticality", contract["stated_task_dimensions"])
        self.assertIn("KEV membership", contract["contract_gap"])
        self.assertIn("ordered triage result", contract["contract_gap"])


    def test_precommit_freeze_is_anchored_to_immutable_git_blob(self):
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        self.assertEqual(protocol["frozen_at_utc"], "2026-11-29T17:07:52Z")
        self.assertEqual(
            protocol["frozen_commit_sha"],
            "a921a37cf17bf3131893550778cdb8722efe1239",
        )
        self.assertEqual(
            protocol["frozen_protocol_blob_sha1"],
            "660cdee431d8382bbba41c52d3c89a5bbbfb859d",
        )


if __name__ == "__main__":
    unittest.main()
