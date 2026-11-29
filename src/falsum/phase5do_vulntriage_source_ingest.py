"""Source-authenticated VULNERABILITY_TRIAGE evidence ingestion.

This module verifies pinned public CISA KEV and CVE Program records, then
retrieves a dated FIRST EPSS snapshot. It does not call a Provider or Telegraph,
does not create gold labels, and never turns a missing EPSS score into zero.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DEFAULT_PROTOCOL = Path("data/phase5do-vulntriage-source-protocol.json")
USER_AGENT = "FALSUM-Phase5DO/1.0 (+https://github.com/Iniwura/falsum)"
MAX_CISA_BYTES = 6_000_000
MAX_CVE_BYTES = 2_000_000
MAX_EPSS_BYTES = 1_000_000
RETRYABLE_HTTP = {403, 429, 500, 502, 503, 504}


class IngestError(RuntimeError):
    """Raised when a pinned source or schema contract cannot be verified."""


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _git_blob_sha1(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def _json_object(raw: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IngestError(f"{label} is not strict UTF-8 JSON: {type(exc).__name__}") from exc
    if not isinstance(value, dict):
        raise IngestError(f"{label} root is not an object")
    return value


def _fetch_bytes(url: str, *, max_bytes: int, timeout: float = 30.0) -> bytes:
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    for attempt in range(5):
        try:
            with urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise IngestError(f"source GET returned HTTP {response.status}")
                raw = response.read(max_bytes + 1)
                if not raw or len(raw) > max_bytes:
                    raise IngestError("source response is empty or exceeds the frozen byte limit")
                return raw
        except HTTPError as exc:
            if exc.code not in RETRYABLE_HTTP or attempt == 4:
                raise IngestError(f"source GET returned HTTP {exc.code}") from None
            retry_after = exc.headers.get("Retry-After", "")
            try:
                delay = max(1.0, min(60.0, float(retry_after)))
            except ValueError:
                delay = 10.0 if exc.code in {403, 429} else min(30.0, 2.0 ** (attempt + 1))
            time.sleep(delay)
        except (URLError, TimeoutError, OSError) as exc:
            if attempt == 4:
                raise IngestError(f"source GET failed: {type(exc).__name__}") from None
            time.sleep(min(20.0, 2.0 ** attempt))
    raise IngestError("source GET exhausted retries")


def _load_protocol(path: Path) -> dict[str, Any]:
    protocol = _json_object(path.read_bytes(), str(path))
    if protocol.get("protocol_version") != 1:
        raise IngestError("unsupported Phase5DO protocol version")
    cases = protocol.get("cohort")
    if not isinstance(cases, list) or len(cases) != 15:
        raise IngestError("the frozen cohort must contain exactly 15 CVEs")
    ids = [case.get("cve_id") for case in cases if isinstance(case, dict)]
    if len(ids) != 15 or len(set(ids)) != 15:
        raise IngestError("the frozen cohort must contain 15 unique CVE IDs")
    prior = protocol.get("prior_used_cve_ids")
    if not isinstance(prior, list) or len(prior) != 15 or len(set(prior)) != 15:
        raise IngestError("the prior cohort exclusion list must contain 15 unique CVE IDs")
    if set(ids) & set(prior):
        raise IngestError("the new cohort overlaps the frozen Phase5DG/Phase5DI cohort")
    for case in cases:
        if not re.fullmatch(r"CVE-\d{4}-\d{4,19}", case.get("cve_id", "")):
            raise IngestError("invalid CVE ID in frozen cohort")
        if not re.fullmatch(r"[0-9a-f]{40}", case.get("cve_blob_sha1", "")):
            raise IngestError("invalid CVE Git blob SHA-1")
        if case.get("metric_container") not in {"cna", "adp:0"}:
            raise IngestError("unsupported frozen CVSS metric container")
        score = case.get("cvss_v3_1_base_score")
        if type(score) not in (int, float) or not 0 <= float(score) <= 10:
            raise IngestError("invalid frozen CVSS v3.1 base score")
        if case.get("known_ransomware_campaign_use") not in {"Known", "Unknown", "No"}:
            raise IngestError("invalid CISA ransomware-use category")
    sources = protocol.get("sources", {})
    for name in ("cisa_kev", "cve_list", "first_epss", "official_intent_catalogue"):
        if not isinstance(sources.get(name), dict):
            raise IngestError(f"missing pinned source identity: {name}")
    return protocol


def _metric_container(record: dict[str, Any], selector: str) -> list[dict[str, Any]]:
    containers = record.get("containers")
    if not isinstance(containers, dict):
        raise IngestError("CVE record has no containers object")
    if selector == "cna":
        cna = containers.get("cna")
        if not isinstance(cna, dict):
            raise IngestError("CVE record has no CNA container")
        metrics = cna.get("metrics", [])
    elif selector == "adp:0":
        adp = containers.get("adp")
        if not isinstance(adp, list) or not adp or not isinstance(adp[0], dict):
            raise IngestError("CVE record has no first ADP container")
        metrics = adp[0].get("metrics", [])
    else:
        raise IngestError("unsupported CVSS metric container")
    if not isinstance(metrics, list):
        raise IngestError("CVE metrics is not an array")
    return metrics


def _verify_cvss_record(case: dict[str, Any], raw: bytes) -> dict[str, Any]:
    record = _json_object(raw, case["cve_id"])
    metadata = record.get("cveMetadata")
    if not isinstance(metadata, dict) or metadata.get("cveId") != case["cve_id"]:
        raise IngestError(f"{case['cve_id']} record identity mismatch")
    metrics = _metric_container(record, case["metric_container"])
    matches = [
        item["cvssV3_1"]
        for item in metrics
        if isinstance(item, dict) and isinstance(item.get("cvssV3_1"), dict)
    ]
    if len(matches) != 1:
        raise IngestError(f"{case['cve_id']} expected exactly one CVSS v3.1 metric in {case['metric_container']}")
    metric = matches[0]
    observed = {
        "base_score": metric.get("baseScore"),
        "severity": metric.get("baseSeverity"),
        "vector": metric.get("vectorString"),
    }
    expected = {
        "base_score": case["cvss_v3_1_base_score"],
        "severity": case["cvss_v3_1_severity"],
        "vector": case["cvss_v3_1_vector"],
    }
    if observed != expected:
        raise IngestError(f"{case['cve_id']} CVSS v3.1 projection differs from the frozen protocol")
    return observed


def _parse_epss(raw: bytes, expected_ids: set[str], score_date: str) -> dict[str, dict[str, Any]]:
    response = _json_object(raw, "FIRST EPSS response")
    if response.get("status") != "OK" or response.get("status-code") != 200:
        raise IngestError("FIRST EPSS did not return status OK / 200")
    rows = response.get("data")
    if not isinstance(rows, list):
        raise IngestError("FIRST EPSS data is not an array")
    parsed: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise IngestError("FIRST EPSS row is not an object")
        cve = row.get("cve")
        if cve not in expected_ids:
            raise IngestError("FIRST EPSS returned an unexpected CVE ID")
        if cve in parsed:
            raise IngestError("FIRST EPSS returned a duplicate CVE ID")
        if row.get("date") != score_date:
            raise IngestError("FIRST EPSS score date differs from the frozen protocol")
        try:
            epss = float(row["epss"])
            percentile = float(row["percentile"])
        except (KeyError, TypeError, ValueError) as exc:
            raise IngestError("FIRST EPSS score is missing or not numeric") from exc
        if not (0.0 <= epss <= 1.0 and 0.0 <= percentile <= 1.0):
            raise IngestError("FIRST EPSS score or percentile is outside [0, 1]")
        parsed[cve] = {"epss": epss, "percentile": percentile, "date": score_date}
    return parsed


def run_ingest(protocol_path: Path) -> dict[str, Any]:
    protocol = _load_protocol(protocol_path)
    sources = protocol["sources"]
    cohort = protocol["cohort"]
    ids = [case["cve_id"] for case in cohort]
    expected_ids = set(ids)

    kev_source = sources["cisa_kev"]
    kev_url = (
        "https://raw.githubusercontent.com/"
        f"{kev_source['repository']}/{kev_source['commit']}/{kev_source['path']}"
    )
    kev_raw = _fetch_bytes(kev_url, max_bytes=MAX_CISA_BYTES)
    if _git_blob_sha1(kev_raw) != kev_source["git_blob_sha1"]:
        raise IngestError("CISA KEV Git blob SHA-1 mismatch")
    kev = _json_object(kev_raw, "CISA KEV catalog")
    if (
        kev.get("catalogVersion") != kev_source["catalog_version"]
        or kev.get("dateReleased") != kev_source["date_released"]
        or kev.get("count") != kev_source["declared_count"]
    ):
        raise IngestError("CISA KEV catalog metadata differs from the frozen protocol")
    vulnerabilities = kev.get("vulnerabilities")
    if not isinstance(vulnerabilities, list) or len(vulnerabilities) != kev_source["declared_count"]:
        raise IngestError("CISA KEV vulnerability roster count mismatch")
    kev_by_id = {
        row.get("cveID"): row for row in vulnerabilities
        if isinstance(row, dict) and isinstance(row.get("cveID"), str)
    }

    cve_source = sources["cve_list"]
    verified_records: dict[str, dict[str, Any]] = {}
    for case in cohort:
        kev_row = kev_by_id.get(case["cve_id"])
        if not isinstance(kev_row, dict):
            raise IngestError(f"{case['cve_id']} is absent from the pinned CISA KEV catalog")
        if (
            kev_row.get("dateAdded") != case["cisa_date_added"]
            or kev_row.get("knownRansomwareCampaignUse") != case["known_ransomware_campaign_use"]
        ):
            raise IngestError(f"{case['cve_id']} CISA KEV fields differ from the frozen protocol")
        cve_url = (
            "https://raw.githubusercontent.com/"
            f"{cve_source['repository']}/{cve_source['commit']}/{case['cve_path']}"
        )
        cve_raw = _fetch_bytes(cve_url, max_bytes=MAX_CVE_BYTES)
        if _git_blob_sha1(cve_raw) != case["cve_blob_sha1"]:
            raise IngestError(f"{case['cve_id']} CVE Program Git blob SHA-1 mismatch")
        cvss = _verify_cvss_record(case, cve_raw)
        verified_records[case["cve_id"]] = {
            "kev": kev_row,
            "cvss": cvss,
            "cve_blob_sha1": case["cve_blob_sha1"],
        }

    epss_source = sources["first_epss"]
    epss_query = urlencode({"cve": ",".join(ids), "date": epss_source["score_date"]})
    epss_url = f"{epss_source['api']}?{epss_query}"
    epss_raw = _fetch_bytes(epss_url, max_bytes=MAX_EPSS_BYTES)
    epss = _parse_epss(epss_raw, expected_ids, epss_source["score_date"])

    cases_out = []
    ransomware_counts = {"Known": 0, "Unknown": 0, "No": 0}
    for case in cohort:
        verified = verified_records[case["cve_id"]]
        ransomware = case["known_ransomware_campaign_use"]
        ransomware_counts[ransomware] = ransomware_counts.get(ransomware, 0) + 1
        cases_out.append({
            "cve_id": case["cve_id"],
            "cisa_date_added": case["cisa_date_added"],
            "known_ransomware_campaign_use": ransomware,
            "cvss_v3_1": {
                **verified["cvss"],
                "metric_container": case["metric_container"],
                "cve_record_blob_sha1": verified["cve_blob_sha1"],
            },
            "epss": epss.get(case["cve_id"]),
        })

    epss_missing = len(ids) - len(epss)
    return {
        "protocol": protocol["protocol"],
        "protocol_version": protocol["protocol_version"],
        "status": "SOURCE_INGEST_COMPLETE",
        "decision": "NO_PROVIDER_BENCHMARK",
        "summary": {
            "cohort_size": len(cohort),
            "cisa_kev_verified": len(verified_records),
            "cve_program_records_verified": len(verified_records),
            "cvss_v3_1_verified": len(verified_records),
            "epss_available": len(epss),
            "epss_missing": epss_missing,
            "known_ransomware_campaign_use": ransomware_counts,
        },
        "source_identities": {
            "cisa_kev": {
                "repository": kev_source["repository"],
                "commit": kev_source["commit"],
                "git_blob_sha1": kev_source["git_blob_sha1"],
                "response_sha256": _sha256(kev_raw),
                "catalog_version": kev_source["catalog_version"],
                "date_released": kev_source["date_released"],
            },
            "cve_list": {
                "repository": cve_source["repository"],
                "commit": cve_source["commit"],
                "verified_record_count": len(verified_records),
            },
            "first_epss": {
                "api": epss_source["api"],
                "score_date": epss_source["score_date"],
                "response_sha256": _sha256(epss_raw),
                "returned_count": len(epss),
            },
        },
        "intent_contract": protocol["intent_contract"],
        "cases": cases_out,
        "limitations": protocol["non_claims"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run_ingest(args.protocol)
        exit_code = 0
    except (IngestError, OSError, ValueError, KeyError, TypeError) as exc:
        report = {
            "protocol": "FALSUM Phase5DO source-authenticated VULNERABILITY_TRIAGE evidence ingestion",
            "status": "SOURCE_INGEST_FAILED",
            "decision": "NO_BENCHMARK",
            "error_type": type(exc).__name__,
            "error": str(exc),
        }
        exit_code = 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Phase5DO:", report.get("status"))
    print("Decision:", report.get("decision"))
    if "summary" in report:
        print("Summary:", json.dumps(report["summary"], sort_keys=True))
    if report.get("error"):
        print("Source limitation:", report["error_type"], report["error"])
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
