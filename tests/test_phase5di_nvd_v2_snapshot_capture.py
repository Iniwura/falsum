from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import tempfile
from urllib.request import Request

from falsum.phase5di_nvd_v2_snapshot_capture import (
    CaptureError,
    NoRedirects,
    fetch_bytes,
    fetch_nvd_case,
    git_blob_sha1,
    json_object,
    load_protocol,
    run_capture,
    verify_cisa_kev,
    verify_cve_record,
    verify_parent_v1,
)


def sample_nvd(cve_id="CVE-2026-136716", timestamp="2026-11-30T14:00:00.000Z"):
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
                    "id": cve_id,
                    "published": "2026-11-26T01:17:10.517",
                    "lastModified": "2026-11-30T13:13:17.500",
                    "vulnStatus": "Analyzed",
                    "metrics": {
                        "cvssMetricV31": [
                            {
                                "source": "134c704f-9b21-4f2e-91b3-4a467353bcc0",
                                "type": "Secondary",
                                "cvssData": {
                                    "version": "3.1",
                                    "baseScore": 9.8,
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


class FakeResponse:
    def __init__(self, raw, url, headers=None, status=200):
        self.raw = raw
        self.url = url
        self.headers = headers or {}
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return None

    def geturl(self):
        return self.url

    def read(self, limit):
        return self.raw[:limit]


class FakeOpener:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def open(self, request, timeout):
        self.calls.append((request.full_url, timeout))
        return self.response


class Phase5DIV2CaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = load_protocol(
            Path("data/phase5di-nvd-v2-capture-protocol.json")
        )

    def test_json_object_rejects_duplicate_keys_and_nonstandard_numbers(self):
        with self.assertRaisesRegex(CaptureError, "duplicate key"):
            json_object(b'{"cve":{"id":"CVE-2026-1","id":"CVE-2026-2"}}', "fixture")
        with self.assertRaisesRegex(CaptureError, "non-standard numeric"):
            json_object(b'{"score":NaN}', "fixture")

    def test_fetch_bytes_rejects_unapproved_hosts_and_http(self):
        for url in (
            "http://raw.githubusercontent.com/CVEProject/cvelistV5/" + "1" * 40 + "/record.json",
            "https://evil.example/CVEProject/cvelistV5/" + "1" * 40 + "/record.json",
        ):
            with self.subTest(url=url):
                with self.assertRaisesRegex(CaptureError, "HTTPS host allow-list"):
                    fetch_bytes(url, user_agent="test", timeout=1, opener=FakeOpener(FakeResponse(b"{}", url)))

    def test_fetch_bytes_rejects_redirected_final_url(self):
        url = "https://raw.githubusercontent.com/CVEProject/cvelistV5/" + "1" * 40 + "/record.json"
        response = FakeResponse(b"{}", "https://evil.example/record.json", {"content-length": "2"})
        with self.assertRaisesRegex(CaptureError, "redirected"):
            fetch_bytes(url, user_agent="test", timeout=1, opener=FakeOpener(response))

    def test_redirect_handler_refuses_redirects(self):
        url = "https://raw.githubusercontent.com/CVEProject/cvelistV5/" + "1" * 40 + "/record.json"
        handler = NoRedirects()
        with self.assertRaisesRegex(CaptureError, "redirect rejected"):
            handler.redirect_request(
                Request(url), None, 302, "Found", {}, "https://evil.example/record.json"
            )

    def test_fetch_bytes_requires_complete_identity_encoded_body(self):
        url = "https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2026-136716"
        short = FakeResponse(b"{}", url, {"content-length": "3"})
        with self.assertRaisesRegex(CaptureError, "Content-Length"):
            fetch_bytes(url, user_agent="test", timeout=1, opener=FakeOpener(short))
        compressed = FakeResponse(b"{}", url, {"content-encoding": "gzip"})
        with self.assertRaisesRegex(CaptureError, "compressed"):
            fetch_bytes(url, user_agent="test", timeout=1, opener=FakeOpener(compressed))

    def test_frozen_protocol_has_exact_15_case_cohort(self):
        self.assertEqual(len(self.protocol["cohort"]["cases"]), 15)
        self.assertEqual(
            sum(case["kev_member"] for case in self.protocol["cohort"]["cases"]),
            11,
        )
        self.assertEqual(
            sum(not case["kev_member"] for case in self.protocol["cohort"]["cases"]),
            4,
        )

    def test_git_blob_sha1_uses_git_blob_header(self):
        raw = b"hello\n"
        expected = hashlib.sha1(b"blob 6\0" + raw).hexdigest()
        self.assertEqual(git_blob_sha1(raw), expected)

    def test_v2_protocol_rejects_changed_query_parameter(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "protocol.json"
            protocol = copy.deepcopy(self.protocol)
            protocol["mutable_source_snapshot"]["nvd"]["query_parameter"] = "cveIds"
            path.write_text(json.dumps(protocol), encoding="utf-8")
            with self.assertRaisesRegex(CaptureError, "request policy"):
                load_protocol(path)

    def test_parent_v1_external_provider_protocol_and_cohort_are_verified(self):
        protocol = copy.deepcopy(self.protocol)
        old = {
            "sources": {
                "cve_list": {
                    "repository": protocol["immutable_sources"]["cve_list"]["repository"],
                    "commit": protocol["immutable_sources"]["cve_list"]["commit"],
                },
                "cisa_kev": protocol["immutable_sources"]["cisa_kev"],
                "nvd": {"api": protocol["mutable_source_snapshot"]["nvd"]["api"]},
            },
            "external_provider": protocol["provider_execution"],
            "cohort": [
                {
                    "cve_id": case["cve_id"],
                    "cve_path": case["cve_path"],
                    "cve_blob": case["cve_blob_sha1"],
                    "kev": case["kev_member"],
                    "nvd_sha256": case["legacy_v1_nvd_raw_sha256"],
                }
                for case in protocol["cohort"]["cases"]
            ],
        }
        raw = json.dumps(old, sort_keys=True).encode("utf-8")
        protocol["parent_protocol"]["git_blob_sha1"] = git_blob_sha1(raw)
        with patch(
            "falsum.phase5di_nvd_v2_snapshot_capture.fetch_bytes",
            return_value=(raw, 200, {}),
        ):
            result = verify_parent_v1(
                protocol, user_agent="test-agent", timeout=1
            )
        self.assertEqual(result["cohort_cases_verified"], 15)
        self.assertEqual(result["git_blob_sha1"], git_blob_sha1(raw))

    def test_cve_record_verifies_blob_and_extracts_only_safe_metadata(self):
        record = {
            "cveMetadata": {
                "cveId": "CVE-2026-136716",
                "state": "PUBLISHED",
                "datePublished": "2026-11-26T00:44:43.920Z",
                "dateUpdated": "2026-11-28T04:55:26.492Z",
                "assignerShortName": "drupal",
            },
            "containers": {
                "cna": {
                    "descriptions": [{"lang": "en", "value": "DO NOT RETAIN THIS DESCRIPTION"}],
                    "metrics": [],
                },
                "adp": [
                    {
                        "providerMetadata": {"shortName": "CISA-ADP"},
                        "metrics": [
                            {
                                "cvssV3_1": {
                                    "version": "3.1",
                                    "baseScore": 9.8,
                                    "vectorString": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
                                    "baseSeverity": "CRITICAL",
                                }
                            }
                        ],
                    }
                ],
            },
        }
        raw = json.dumps(record).encode("utf-8")
        protocol = {
            "immutable_sources": {
                "cve_list": {
                    "repository": "CVEProject/cvelistV5",
                    "commit": "1" * 40,
                }
            }
        }
        case = {
            "cve_id": "CVE-2026-136716",
            "cve_path": "cves/2026/136xxx/CVE-2026-136716.json",
            "cve_blob_sha1": git_blob_sha1(raw),
        }
        with patch(
            "falsum.phase5di_nvd_v2_snapshot_capture.fetch_bytes",
            return_value=(raw, 200, {"content-type": "application/json"}),
        ):
            result = verify_cve_record(
                protocol, case, user_agent="test-agent", timeout=1
            )
        self.assertEqual(result["assigner_short_name"], "drupal")
        self.assertEqual(result["cvss_v31_metrics"][0]["source"], "CISA-ADP")
        self.assertEqual(result["cvss_v31_metrics"][0]["base_score"], 9.8)
        self.assertNotIn("descriptions", result)

    def test_cve_record_blob_mismatch_fails_closed(self):
        raw = json.dumps(
            {
                "cveMetadata": {
                    "cveId": "CVE-2026-136716",
                    "state": "PUBLISHED",
                    "datePublished": "2026-11-26T00:44:43.920Z",
                    "dateUpdated": "2026-11-28T04:55:26.492Z",
                }
            }
        ).encode("utf-8")
        protocol = {"immutable_sources": {"cve_list": {"repository": "CVEProject/cvelistV5", "commit": "1" * 40}}}
        case = {"cve_id": "CVE-2026-136716", "cve_path": "x.json", "cve_blob_sha1": "0" * 40}
        with patch(
            "falsum.phase5di_nvd_v2_snapshot_capture.fetch_bytes",
            return_value=(raw, 200, {}),
        ):
            with self.assertRaisesRegex(CaptureError, "Git blob mismatch"):
                verify_cve_record(protocol, case, user_agent="test", timeout=1)

    def test_nvd_case_records_canonical_and_raw_hashes_without_raw_body(self):
        payload = sample_nvd()
        raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        protocol = {
            "mutable_source_snapshot": {
                "nvd": {
                    "api": "https://services.nvd.nist.gov/rest/json/cves/2.0",
                    "query_parameter": "cveId",
                }
            }
        }
        case = {"cve_id": "CVE-2026-136716"}
        with patch(
            "falsum.phase5di_nvd_v2_snapshot_capture.fetch_bytes",
            return_value=(raw, 200, {"content-type": "application/json"}),
        ):
            result = fetch_nvd_case(
                protocol, case, ordinal=1, user_agent="test-agent", timeout=1
            )
        self.assertEqual(result["http_status"], 200)
        self.assertEqual(result["canonical_full_payload_sha256"], hashlib.sha256(
            json.dumps(
                {k: v for k, v in payload.items() if k != "timestamp"},
                ensure_ascii=False,
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            ).encode("utf-8")
        ).hexdigest())
        self.assertEqual(result["primary_count"], 0)
        self.assertEqual(result["other_cvss_v31"][0]["base_score"], 9.8)
        self.assertFalse(result["raw_response_body_persisted"])
        self.assertNotIn("raw_body", result)

    def test_nvd_wrong_cve_id_fails_closed(self):
        raw = json.dumps(sample_nvd(cve_id="CVE-2026-999999")).encode("utf-8")
        protocol = {
            "mutable_source_snapshot": {
                "nvd": {
                    "api": "https://services.nvd.nist.gov/rest/json/cves/2.0",
                    "query_parameter": "cveId",
                }
            }
        }
        with patch(
            "falsum.phase5di_nvd_v2_snapshot_capture.fetch_bytes",
            return_value=(raw, 200, {}),
        ):
            with self.assertRaisesRegex(CaptureError, "identity mismatch"):
                fetch_nvd_case(
                    protocol,
                    {"cve_id": "CVE-2026-136716"},
                    ordinal=1,
                    user_agent="test",
                    timeout=1,
                )

    def test_cisa_kev_membership_and_git_blob_are_verified(self):
        cohort = [
            {"cve_id": "CVE-2026-100001", "kev_member": True},
            {"cve_id": "CVE-2026-100002", "kev_member": False},
        ]
        entries = [{"cveID": "CVE-2026-100001"}] + [
            {"cveID": f"CVE-2026-{i:06d}"} for i in range(100003, 101810)
        ]
        payload = {
            "catalogVersion": "2026.11.27",
            "dateReleased": "2026-11-27T18:03:12.5733Z",
            "count": 1808,
            "vulnerabilities": entries,
        }
        raw = json.dumps(payload).encode("utf-8")
        protocol = {
            "immutable_sources": {
                "cisa_kev": {
                    "repository": "CISAGov/kev-data",
                    "commit": "2" * 40,
                    "path": "known_exploited_vulnerabilities.json",
                    "git_blob_sha1": git_blob_sha1(raw),
                    "license": "CC0-1.0",
                    "catalog_version": "2026.11.27",
                    "date_released": "2026-11-27T18:03:12.5733Z",
                    "declared_count": 1808,
                }
            },
            "cohort": {"cases": cohort},
        }
        with patch(
            "falsum.phase5di_nvd_v2_snapshot_capture.fetch_bytes",
            return_value=(raw, 200, {}),
        ):
            report, ids = verify_cisa_kev(
                protocol, user_agent="test", timeout=1
            )
        self.assertEqual(report["record_count"], 1808)
        self.assertIn("CVE-2026-100001", ids)
        self.assertNotIn("CVE-2026-100002", ids)

    def test_complete_capture_requires_all_15_nvd_responses(self):
        protocol = copy.deepcopy(self.protocol)
        cases = protocol["cohort"]["cases"]
        safe_row = {
            "http_status": 200,
            "cve_id": cases[0]["cve_id"],
            "canonical_full_payload_sha256": "a" * 64,
            "raw_body_sha256_diagnostic_only": "b" * 64,
            "raw_response_body_persisted": False,
        }
        with (
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.verify_parent_v1",
                return_value={"cohort_cases_verified": 15},
            ),
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.verify_cisa_kev",
                return_value=({"record_count": 1808}, {c["cve_id"] for c in cases if c["kev_member"]}),
            ),
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.verify_cve_record",
                side_effect=[{"cve_id": c["cve_id"]} for c in cases],
            ),
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.fetch_nvd_case",
                side_effect=[
                    {**safe_row, "cve_id": c["cve_id"], "ordinal": i}
                    for i, c in enumerate(cases, start=1)
                ],
            ),
            patch("falsum.phase5di_nvd_v2_snapshot_capture.time.sleep"),
        ):
            report = run_capture(protocol)
        self.assertEqual(report["status"], "SOURCE_SNAPSHOT_COMPLETE")
        self.assertEqual(report["nvd"]["verified_response_count"], 15)
        self.assertFalse(report["safety"]["raw_nvd_responses_persisted"])
        self.assertFalse(report["safety"]["vulnrank_executed"])

    def test_incomplete_capture_preserves_only_partial_aggregate(self):
        protocol = copy.deepcopy(self.protocol)
        cases = protocol["cohort"]["cases"]
        safe_row = {
            "http_status": 200,
            "canonical_full_payload_sha256": "a" * 64,
            "raw_body_sha256_diagnostic_only": "b" * 64,
            "raw_response_body_persisted": False,
        }
        with (
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.verify_parent_v1",
                return_value={"cohort_cases_verified": 15},
            ),
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.verify_cisa_kev",
                return_value=({"record_count": 1808}, {c["cve_id"] for c in cases if c["kev_member"]}),
            ),
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.verify_cve_record",
                side_effect=[{"cve_id": c["cve_id"]} for c in cases],
            ),
            patch(
                "falsum.phase5di_nvd_v2_snapshot_capture.fetch_nvd_case",
                side_effect=[{**safe_row, "cve_id": cases[0]["cve_id"]}, CaptureError("simulated timeout")],
            ),
            patch("falsum.phase5di_nvd_v2_snapshot_capture.time.sleep"),
        ):
            report = run_capture(protocol)
        self.assertEqual(report["status"], "SOURCE_SNAPSHOT_INCOMPLETE")
        self.assertEqual(report["nvd_responses_completed"], 1)
        self.assertEqual(len(report["partial_nvd_responses"]), 1)
        self.assertFalse(report["raw_nvd_responses_persisted"])
        self.assertFalse(report["vulnrank_executed"])


if __name__ == "__main__":
    unittest.main()
