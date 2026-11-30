from __future__ import annotations

import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import phase5du_touchstone_provenance_audit as audit


class TouchstoneProvenanceTests(unittest.TestCase):
    def test_git_blob_hash_uses_git_header(self) -> None:
        payload = b"Touchstone\n"
        self.assertEqual(
            audit.git_blob_sha1(payload),
            hashlib.sha1(b"blob 11\0" + payload).hexdigest(),
        )

    def test_authority_split_distinguishes_primary_and_secondary(self) -> None:
        split = audit.authority_scores({
            "cvssMetricV31": [
                {"source": "nvd@nist.gov", "type": "Primary", "cvssData": {"baseScore": 7.5}},
                {"source": "vendor@example.com", "type": "Secondary", "cvssData": {"baseScore": 9.4}},
            ],
            "cvssMetricV30": [
                {"source": "nvd@nist.gov", "type": "Secondary", "cvssData": {"baseScore": 8.0}},
            ],
        })
        self.assertEqual(split, {"nvd_primary": [7.5], "secondary": [8.0, 9.4]})

    def test_protocol_freezes_touchstone_and_intent_boundary(self) -> None:
        protocol_path = Path(__file__).resolve().parents[1] / "data" / "phase5du-touchstone-provenance-protocol.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
        self.assertEqual(protocol["external_source"]["commit"], "94dbc979fdaedf7ad44d651fa52881832840166a")
        self.assertEqual(protocol["published_corpus"]["label_records"], 238)
        self.assertEqual(protocol["published_corpus"]["vulnerability_triage_records"], 30)
        self.assertEqual(protocol["published_corpus"]["vulnerability_triage_parameter_groups"], 11)
        self.assertFalse(protocol["vulnerability_triage_boundary"]["may_be_used_as_security_review_general_corpus"])
        self.assertEqual(protocol["data_use_and_authenticity"]["raw_answers_reuse"], "BLOCKED_PENDING_PERMISSION")

    def test_protocol_requires_authority_split(self) -> None:
        protocol_path = Path(__file__).resolve().parents[1] / "data" / "phase5du-touchstone-provenance-protocol.json"
        protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
        policy = protocol["cvss_authority_policy"]
        self.assertTrue(policy["authority_split_required_before_scoring"])
        self.assertEqual(policy["cases_without_nvd_primary_v31"], ["CVE-2020-1472", "CVE-2021-26855"])
        self.assertIn("CVE-2023-4966", policy["cases_with_authority_score_disagreement"])


if __name__ == "__main__":
    unittest.main()
