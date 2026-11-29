from __future__ import annotations

import json
import os
import unittest
from pathlib import Path

from falsum.phase5dh_vulnrank_compatibility import DEFAULT_PROTOCOL, reproduce


class Phase5DHVulnRankCompatibilityTests(unittest.TestCase):
    def test_frozen_case_is_explicitly_not_a_provider_response(self):
        protocol = json.loads(DEFAULT_PROTOCOL.read_text(encoding="utf-8"))
        self.assertEqual(protocol["source_case"]["cve_id"], "CVE-2026-123158")
        self.assertEqual(protocol["source_case"]["nvd_primary_count"], 0)
        self.assertEqual(protocol["fixture"]["kind"], "minimal reconstructed NVD API response")
        self.assertIn("raw NVD response was deliberately not retained", protocol["fixture"]["derived_from"])
        self.assertTrue(any("independent reproduction" in item for item in protocol["limitations"]))
        self.assertTrue(any("not a provider HTTP response" in item for item in protocol["limitations"]))

    @unittest.skipUnless(os.environ.get("VULNRANK_REPO"), "scoped workflow supplies the pinned public VulnRank checkout")
    def test_pinned_upstream_code_projects_secondary_score_into_scored_field(self):
        report = reproduce(Path(os.environ["VULNRANK_REPO"]))
        self.assertEqual(report["status"], "REPRODUCED")
        self.assertEqual(report["verified_source_blob_count"], 5)
        self.assertEqual(report["selected_metric"]["score"], 8.1)
        self.assertEqual(report["selected_metric"]["type"], "Secondary")
        self.assertFalse(report["selected_metric"]["authoritative"])
        self.assertEqual(report["telegraph_projection"]["cvss_base_score"], 8.1)
        self.assertFalse(report["telegraph_projection"]["cvss_is_nvd_primary"])
        self.assertFalse(report["provider_endpoint_called"])
        self.assertFalse(report["telegraph_ask_called"])
        self.assertFalse(report["paid_call_made"])


if __name__ == "__main__":
    unittest.main()
