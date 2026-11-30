from __future__ import annotations

import copy
import json
from pathlib import Path
import tempfile
import unittest

from falsum.phase5di_nvd_response_envelope_diagnostic import (
    DiagnosticError,
    canonical_payload_sha256,
    classify_observations,
    compare_phase5dg_metadata,
    load_protocol,
    stable_cve_projection,
)


def payload(timestamp: str = "2026-11-30T13:00:00.000Z", score: float = 9.8):
    return {
        "format": "NVD_CVE",
        "version": "2.0",
        "timestamp": timestamp,
        "resultsPerPage": 1,
        "startIndex": 0,
        "totalResults": 1,
        "vulnerabilities": [
            {
                "cve": {
                    "id": "CVE-2026-136716",
                    "published": "2026-11-26T01:17:10.517",
                    "lastModified": "2026-11-28T05:17:40.107",
                    "vulnStatus": "Modified",
                    "metrics": {
                        "cvssMetricV31": [
                            {
                                "source": "134c704f-9b21-4f2e-91b3-4a467353bcc0",
                                "type": "Secondary",
                                "cvssData": {
                                    "version": "3.1",
                                    "baseScore": score,
                                    "vectorString": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
                                    "baseSeverity": "CRITICAL",
                                },
                            }
                        ]
                    },
                }
            }
        ],
    }


class Phase5DINvdEnvelopeDiagnosticTests(unittest.TestCase):
    def test_canonical_hash_ignores_only_top_level_timestamp(self):
        first = payload("2026-11-30T13:00:00.000Z")
        second = payload("2026-11-30T13:01:00.000Z")
        self.assertEqual(
            canonical_payload_sha256(first),
            canonical_payload_sha256(second),
        )
        second["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"][0]["cvssData"]["timestamp"] = "nested-change"
        self.assertNotEqual(
            canonical_payload_sha256(first),
            canonical_payload_sha256(second),
        )

    def test_canonical_hash_is_independent_of_object_key_order(self):
        first = payload()
        second = json.loads(json.dumps(first))
        second["vulnerabilities"][0]["cve"] = dict(
            reversed(list(second["vulnerabilities"][0]["cve"].items()))
        )
        self.assertEqual(
            canonical_payload_sha256(first),
            canonical_payload_sha256(second),
        )

    def test_projection_separates_primary_and_secondary_metrics(self):
        current = payload()
        current["vulnerabilities"][0]["cve"]["metrics"]["cvssMetricV31"].append(
            {
                "source": "nvd@nist.gov",
                "type": "Primary",
                "cvssData": {
                    "version": "3.1",
                    "baseScore": 8.8,
                    "vectorString": "CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H",
                    "baseSeverity": "HIGH",
                },
            }
        )
        projection = stable_cve_projection(current)
        self.assertEqual(projection["cve_id"], "CVE-2026-136716")
        self.assertEqual(projection["primary_count"], 1)
        self.assertEqual(projection["primary_score"], 8.8)
        self.assertEqual(len(projection["other_cvss_v31"]), 1)
        self.assertEqual(len(projection["all_cvss_v31"]), 2)

    def test_projection_rejects_a_different_cve_than_the_frozen_query(self):
        current = payload()
        current["vulnerabilities"][0]["cve"]["id"] = "CVE-2099-0001"
        with self.assertRaisesRegex(DiagnosticError, "does not match frozen query"):
            stable_cve_projection(current, expected_cve_id="CVE-2026-136716")

    def test_projection_rejects_wrong_cardinality(self):
        current = payload()
        current["vulnerabilities"].append(copy.deepcopy(current["vulnerabilities"][0]))
        with self.assertRaisesRegex(DiagnosticError, "exactly one vulnerability"):
            stable_cve_projection(current)

    def test_phase5dg_metadata_comparison_matches_saved_first_case(self):
        projection = stable_cve_projection(payload())
        expected = {
            "cve_id": "CVE-2026-136716",
            "published": "2026-11-26T01:17:10.517",
            "last_modified": "2026-11-28T05:17:40.107",
            "vuln_status": "Modified",
            "primary_count": 0,
            "primary_score": None,
            "other_cvss_v31": [
                {
                    "base_score": 9.8,
                    "severity": "CRITICAL",
                    "source": "134c704f-9b21-4f2e-91b3-4a467353bcc0",
                    "type": "Secondary",
                    "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
                }
            ],
        }
        result = compare_phase5dg_metadata(projection, expected)
        self.assertTrue(all(result.values()))

    def test_phase5dg_metadata_comparison_detects_metric_drift(self):
        projection = stable_cve_projection(payload(score=7.5))
        expected = {
            "cve_id": "CVE-2026-136716",
            "published": "2026-11-26T01:17:10.517",
            "last_modified": "2026-11-28T05:17:40.107",
            "vuln_status": "Modified",
            "primary_count": 0,
            "primary_score": None,
            "other_cvss_v31": [
                {
                    "base_score": 9.8,
                    "severity": "CRITICAL",
                    "source": "134c704f-9b21-4f2e-91b3-4a467353bcc0",
                    "type": "Secondary",
                    "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
                }
            ],
        }
        result = compare_phase5dg_metadata(projection, expected)
        self.assertFalse(result["other_cvss_v31"])

    def test_raw_digest_variation_with_identical_canonical_payload_is_classified(self):
        base = {
            "http_status": 200,
            "error_type": None,
            "canonical_payload_sha256_without_top_level_timestamp": "a" * 64,
            "raw_body_sha256": "b" * 64,
            "nvd_timestamp": "t1",
            "stable_projection_matches_phase5dg": {"published": True, "metric": True},
        }
        records = []
        for index in range(4):
            row = dict(base)
            row["ordinal"] = index + 1
            row["raw_body_sha256"] = chr(ord("b") + index) * 64
            row["nvd_timestamp"] = f"t{index}"
            records.append(row)
        self.assertEqual(
            classify_observations(records),
            "PARSED_PAYLOAD_IDENTICAL_AFTER_REMOVING_TOP_LEVEL_TIMESTAMP",
        )

    def test_stable_content_mismatch_is_not_misclassified_as_envelope_only(self):
        records = []
        for index in range(4):
            records.append(
                {
                    "http_status": 200,
                    "canonical_payload_sha256_without_top_level_timestamp": str(index) * 64,
                    "raw_body_sha256": str(index + 1) * 64,
                    "stable_projection_matches_phase5dg": {"published": True, "metric": index == 0},
                }
            )
        self.assertEqual(
            classify_observations(records),
            "STABLE_CVE_CONTENT_DIFFERS_FROM_PHASE5DG",
        )

    def test_incomplete_observations_fail_closed(self):
        self.assertEqual(classify_observations([]), "INCOMPLETE_SOURCE_OBSERVATION")
        self.assertEqual(
            classify_observations([{"http_status": 429, "error_type": "HTTPError"}]),
            "INCOMPLETE_SOURCE_OBSERVATION",
        )

    def test_protocol_requires_exact_four_request_profiles_and_no_body_retention(self):
        source = Path("data/phase5di-nvd-response-envelope-diagnostic-protocol.json")
        protocol = load_protocol(source)
        self.assertEqual(protocol["requests"]["request_count"], 4)
        self.assertIs(protocol["analysis"]["no_raw_body_persistence"], True)
        self.assertEqual(protocol["case"]["cve_id"], "CVE-2026-136716")


if __name__ == "__main__":
    unittest.main()
