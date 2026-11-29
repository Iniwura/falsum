from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from falsum.phase5dg_cve_triage_source_audit import (
    AuditError,
    DEFAULT_PROTOCOL,
    _case_result,
    _fetch_cisa_snapshot,
    _git_blob_sha1,
    _load_protocol,
    _parse_nvd_response,
)


class Phase5DGCveTriageSourceAuditTests(unittest.TestCase):
    def test_frozen_protocol_contains_15_unique_source_disjoint_ids(self) -> None:
        protocol = _load_protocol(DEFAULT_PROTOCOL)
        cohort = protocol["cohort"]
        self.assertEqual(len(cohort), 15)
        self.assertEqual(len({item["cve_id"] for item in cohort}), 15)
        self.assertEqual(sum(bool(item["kev_member"]) for item in cohort), 11)
        self.assertEqual(len(protocol["preselected_exclusions"]), 2)

    def test_git_blob_sha1_uses_git_object_header(self) -> None:
        self.assertEqual(
            _git_blob_sha1(b"test\n"),
            "9daeafb9864cf43055ae93beb0afd6c7d144bfa4",
        )

    def test_nvd_primary_is_selected_by_source_type_and_version(self) -> None:
        body = {
            "totalResults": 1,
            "vulnerabilities": [
                {
                    "cve": {
                        "id": "CVE-2026-28389",
                        "published": "2026-04-07T22:00:53.364",
                        "lastModified": "2026-10-15T01:15:34.490",
                        "vulnStatus": "Analyzed",
                        "metrics": {
                            "cvssMetricV31": [
                                {
                                    "source": "nvd@nist.gov",
                                    "type": "Primary",
                                    "cvssData": {
                                        "version": "3.1",
                                        "baseScore": 7.5,
                                        "vectorString": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H",
                                    },
                                },
                                {
                                    "source": "openssl",
                                    "type": "Secondary",
                                    "cvssData": {
                                        "version": "3.1",
                                        "baseScore": 3.7,
                                        "vectorString": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:N/A:L",
                                    },
                                },
                                {
                                    "source": "nvd@nist.gov",
                                    "type": "Primary",
                                    "cvssData": {
                                        "version": "4.0",
                                        "baseScore": 8.2,
                                        "vectorString": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H",
                                    },
                                },
                            ]
                        },
                    }
                }
            ],
        }
        result = _parse_nvd_response(json.dumps(body).encode(), "CVE-2026-28389")
        self.assertEqual(result["state"], "NVD_PRIMARY_AVAILABLE")
        self.assertEqual(result["nvd_primary_score"], 7.5)
        self.assertEqual(result["nvd_primary_count"], 1)
        self.assertEqual(len(result["other_cvss_v31"]), 1)
        self.assertEqual(result["other_cvss_v31"][0]["source"], "openssl")
        self.assertEqual(result["other_cvss_v31"][0]["base_score"], 3.7)

    def test_cna_only_score_does_not_fall_back_to_nvd_primary(self) -> None:
        body = {
            "totalResults": 1,
            "vulnerabilities": [
                {
                    "cve": {
                        "id": "CVE-2026-123158",
                        "metrics": {
                            "cvssMetricV31": [
                                {
                                    "source": "mitre",
                                    "type": "Primary",
                                    "cvssData": {
                                        "version": "3.1",
                                        "baseScore": 8.1,
                                        "vectorString": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H",
                                    },
                                }
                            ]
                        },
                    }
                }
            ],
        }
        result = _parse_nvd_response(json.dumps(body).encode(), "CVE-2026-123158")
        self.assertEqual(result["state"], "NVD_PRIMARY_NOT_PROVIDED")
        self.assertIsNone(result["nvd_primary_score"])
        self.assertEqual(result["other_cvss_v31"][0]["base_score"], 8.1)

    def test_multiple_nvd_primary_v31_scores_are_ambiguous(self) -> None:
        entry = {
            "source": "nvd@nist.gov",
            "type": "Primary",
            "cvssData": {"version": "3.1", "baseScore": 7.5, "vectorString": "v"},
        }
        body = {
            "totalResults": 1,
            "vulnerabilities": [
                {
                    "cve": {
                        "id": "CVE-2026-28389",
                        "metrics": {"cvssMetricV31": [entry, entry]},
                    }
                }
            ],
        }
        result = _parse_nvd_response(json.dumps(body).encode(), "CVE-2026-28389")
        self.assertEqual(result["state"], "NVD_PRIMARY_AMBIGUOUS")
        self.assertIsNone(result["nvd_primary_score"])
        self.assertEqual(result["nvd_primary_count"], 2)

    def test_nvd_zero_results_is_explicit_not_provided(self) -> None:
        result = _parse_nvd_response(
            b'{"totalResults":0,"vulnerabilities":[]}',
            "CVE-2026-123158",
        )
        self.assertEqual(result["state"], "NVD_RECORD_NOT_FOUND")
        self.assertIsNone(result["nvd_primary_score"])

    def test_cisa_snapshot_is_bound_to_exact_git_blob_and_roster(self) -> None:
        payload = {
            "catalogVersion": "2026.11.27",
            "dateReleased": "2026-11-27T18:03:12.5733Z",
            "count": 1,
            "vulnerabilities": [
                {
                    "cveID": "CVE-2026-136716",
                    "vendorProject": "Drupal",
                    "product": "Core",
                    "dateAdded": "2026-11-27",
                    "dueDate": "2026-11-30",
                    "requiredAction": "Apply vendor mitigations.",
                }
            ],
        }
        body = json.dumps(payload).encode()
        protocol = {
            "frozen_sources": {
                "cisa_kev": {
                    "commit": "2e72167134c741e68926dacbbb632ab543b28f13",
                    "path": "known_exploited_vulnerabilities.json",
                    "git_blob_sha1": _git_blob_sha1(body),
                    "catalog_version": "2026.11.27",
                    "date_released": "2026-11-27T18:03:12.5733Z",
                    "declared_count": 1,
                }
            }
        }
        with patch(
            "falsum.phase5dg_cve_triage_source_audit._fetch_bytes",
            return_value=(body, 200, {}),
        ):
            by_id, summary = _fetch_cisa_snapshot(protocol, 2.0)
        self.assertIn("CVE-2026-136716", by_id)
        self.assertEqual(summary["actual_count"], 1)
        self.assertEqual(summary["git_blob_sha1"], _git_blob_sha1(body))

    def test_cisa_duplicate_ids_are_rejected(self) -> None:
        entry = {
            "cveID": "CVE-2026-136716",
            "vendorProject": "Drupal",
            "product": "Core",
            "dateAdded": "2026-11-27",
            "dueDate": "2026-11-30",
            "requiredAction": "Apply vendor mitigations.",
        }
        payload = {
            "catalogVersion": "2026.11.27",
            "dateReleased": "2026-11-27T18:03:12.5733Z",
            "count": 2,
            "vulnerabilities": [entry, entry],
        }
        body = json.dumps(payload).encode()
        protocol = {
            "frozen_sources": {
                "cisa_kev": {
                    "commit": "2e72167134c741e68926dacbbb632ab543b28f13",
                    "path": "known_exploited_vulnerabilities.json",
                    "git_blob_sha1": _git_blob_sha1(body),
                    "catalog_version": "2026.11.27",
                    "date_released": "2026-11-27T18:03:12.5733Z",
                    "declared_count": 2,
                }
            }
        }
        with patch(
            "falsum.phase5dg_cve_triage_source_audit._fetch_bytes",
            return_value=(body, 200, {}),
        ):
            with self.assertRaises(AuditError):
                _fetch_cisa_snapshot(protocol, 2.0)

    def test_missing_nvd_primary_never_creates_telegraph_score_reference(self) -> None:
        protocol_item = {
            "cve_id": "CVE-2026-123158",
            "kev_member": True,
            "observed_nvd_cvss_v31_primary": None,
        }
        cve_record = {
            "containers": {
                "cna": {
                    "providerMetadata": {"shortName": "mitre"},
                    "metrics": [
                        {
                            "cvssV3_1": {
                                "version": "3.1",
                                "baseScore": 8.1,
                                "vectorString": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H",
                            }
                        }
                    ],
                }
            }
        }
        cve_summary = {
            "url": "https://example.invalid/CVE-2026-123158.json",
            "git_blob_sha1": "a" * 40,
            "sha256": "b" * 64,
            "date_published": "2026-11-05T15:46:26.488Z",
            "date_updated": "2026-11-10T04:55:54.758Z",
            "assigner": "mitre",
        }
        nvd_result = {
            "state": "NVD_PRIMARY_NOT_PROVIDED",
            "nvd_primary_score": None,
            "nvd_primary_vector": None,
            "other_cvss_v31": [
                {"source": "mitre", "type": "Primary", "base_score": 8.1, "vector": "v"}
            ],
            "nvd_primary_count": 0,
        }
        result = _case_result(
            protocol_item,
            {"dateAdded": "2026-11-09"},
            cve_record,
            cve_summary,
            nvd_result,
            "c" * 64,
        )
        self.assertIsNone(result["telegraph_reference_projection"])
        self.assertEqual(result["cve_record_cvss_v31_sources"][0]["base_score"], 8.1)

    def test_nvd_primary_projection_is_explicitly_not_a_provider_response(self) -> None:
        protocol_item = {
            "cve_id": "CVE-2026-28389",
            "kev_member": False,
            "observed_nvd_cvss_v31_primary": 7.5,
        }
        cve_summary = {
            "url": "https://example.invalid/CVE-2026-28389.json",
            "git_blob_sha1": "a" * 40,
            "sha256": "b" * 64,
            "date_published": "2026-04-07T22:00:53.364Z",
            "date_updated": "2026-10-15T01:15:34.490Z",
            "assigner": "openssl",
        }
        result = _case_result(
            protocol_item,
            None,
            {"containers": {}},
            cve_summary,
            {
                "state": "NVD_PRIMARY_AVAILABLE",
                "nvd_primary_score": 7.5,
                "nvd_primary_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H",
                "other_cvss_v31": [],
                "nvd_primary_count": 1,
            },
            "d" * 64,
        )
        projection = result["telegraph_reference_projection"]
        self.assertEqual(projection["intent_name"], "VULNERABILITY_TRIAGE_GENERAL")
        self.assertEqual(projection["request"]["cve_id"], "CVE-2026-28389")
        self.assertEqual(projection["reference"]["cvss_base_score"], 7.5)
        self.assertFalse(projection["is_provider_response"])


    def test_source_disagreement_deduplicates_same_cna_score_across_feeds(self) -> None:
        protocol_item = {
            "cve_id": "CVE-2026-43964",
            "kev_member": False,
            "observed_nvd_cvss_v31_primary": 7.5,
        }
        cve_record = {
            "containers": {
                "cna": {
                    "providerMetadata": {"shortName": "mitre"},
                    "metrics": [
                        {
                            "cvssV3_1": {
                                "version": "3.1",
                                "baseScore": 3.7,
                                "vectorString": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:N/A:L",
                            }
                        }
                    ],
                }
            }
        }
        cve_summary = {
            "url": "https://example.invalid/CVE-2026-43964.json",
            "git_blob_sha1": "a" * 40,
            "sha256": "b" * 64,
            "date_published": "2026-05-04T18:10:10.509Z",
            "date_updated": "2026-08-20T12:31:52.721Z",
            "assigner": "mitre",
        }
        nvd_result = {
            "state": "NVD_PRIMARY_AVAILABLE",
            "nvd_primary_score": 7.5,
            "nvd_primary_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
            "nvd_primary_count": 1,
            "other_cvss_v31": [
                {
                    "source": "cve@mitre.org",
                    "type": "Secondary",
                    "base_score": 3.7,
                    "vector": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:N/A:L",
                },
                {
                    "source": "redhat-SADP",
                    "type": "Secondary",
                    "base_score": 7.5,
                    "vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
                },
            ],
        }
        result = _case_result(
            protocol_item,
            None,
            cve_record,
            cve_summary,
            nvd_result,
            "c" * 64,
        )
        self.assertEqual(result["cve_record_cvss_v31_sources"][0]["source"], "mitre")
        self.assertEqual(result["nvd"]["source_disagreement_count"], 1)
        self.assertEqual(
            result["nvd"]["source_disagreements"],
            [
                {
                    "base_score": 3.7,
                    "vector": "CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:N/I:N/A:L",
                    "sources": ["cve@mitre.org", "mitre"],
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
