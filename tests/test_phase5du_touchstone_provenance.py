from __future__ import annotations

import hashlib
import json
import sys
import tempfile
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
                {"source": "nvd@nist.gov", "type": "Primary", "cvssData": {"version": "3.1", "baseScore": 7.5}},
                {"source": "vendor@example.com", "type": "Secondary", "cvssData": {"version": "3.1", "baseScore": 9.4}},
            ],
            "cvssMetricV30": [
                {"source": "nvd@nist.gov", "type": "Secondary", "cvssData": {"version": "3.0", "baseScore": 8.0}},
            ],
        })
        self.assertEqual(split["nvd_primary"], [7.5])
        self.assertEqual(split["secondary"], [8.0, 9.4])
        self.assertEqual(split["other"], [])
        self.assertEqual(len(split["metrics"]), 3)

    def test_primary_v30_and_non_nvd_primary_are_not_v31_or_secondary(self) -> None:
        split = audit.authority_scores({
            "cvssMetricV30": [{"source": "nvd@nist.gov", "type": "Primary", "cvssData": {"version": "3.0", "baseScore": 8.0}}],
            "cvssMetricV31": [{"source": "vendor@example.com", "type": "Primary", "cvssData": {"version": "3.1", "baseScore": 9.0}}],
        })
        self.assertEqual(split["nvd_primary"], [])
        self.assertEqual(split["secondary"], [])
        self.assertEqual(split["other"], [8.0, 9.0])
        self.assertEqual({row["version"] for row in split["metrics"]}, {"3.0", "3.1"})

    def test_reject_version_mismatch(self) -> None:
        with self.assertRaises(audit.AuditError):
            audit.authority_scores({"cvssMetricV31": [{"source": "nvd@nist.gov", "type": "Primary", "cvssData": {"version": "3.0", "baseScore": 7.5}}]})

    def test_reject_malformed_scores_and_types(self) -> None:
        for score in (True, -1, 11, float("nan"), float("inf"), "7.5"):
            with self.subTest(score=score), self.assertRaises(audit.AuditError):
                audit.authority_scores({"cvssMetricV31": [{"source": "nvd@nist.gov", "type": "Primary", "cvssData": {"version": "3.1", "baseScore": score}}]})
        with self.assertRaises(audit.AuditError):
            audit.authority_scores({"cvssMetricV31": [{"source": "nvd@nist.gov", "type": "Unknown", "cvssData": {"version": "3.1", "baseScore": 7.5}}]})

    def test_record_identity_must_match(self) -> None:
        with self.assertRaises(audit.AuditError):
            audit.record_metrics({"vulnerabilities": [{"cve": {"id": "CVE-2024-3094", "metrics": {}}}]}, "CVE-2023-4966")

    def test_pinned_license_bytes_reject_tampering(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            license_path = repo / "LICENSE"
            license_path.write_bytes(b"MIT License\n")
            spec = {"path": "LICENSE", "git_blob_sha1": audit.git_blob_sha1(license_path.read_bytes())}
            self.assertEqual(audit.read_pinned(repo, spec), b"MIT License\n")
            license_path.write_bytes(b"changed")
            with self.assertRaises(audit.AuditError):
                audit.read_pinned(repo, spec)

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
