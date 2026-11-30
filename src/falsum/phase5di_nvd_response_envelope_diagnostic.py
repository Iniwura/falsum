"""Read-only diagnostic for Phase5DI's NVD raw-response digest mismatch.

Fetches one NVD CVE response four times using the original Phase5DG and
Phase5DI User-Agent profiles. Only hashes, response metadata and a narrow CVSS
projection are retained; raw response bytes and CVE descriptions are not.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DEFAULT_PROTOCOL = Path("data/phase5di-nvd-response-envelope-diagnostic-protocol.json")
MAX_RESPONSE_BYTES = 12_000_000
TIMEOUT_SECONDS = 30.0
HEADER_NAMES = (
    "content-type",
    "content-length",
    "content-encoding",
    "date",
    "last-modified",
    "etag",
    "cache-control",
    "age",
)


class DiagnosticError(RuntimeError):
    """Raised when the frozen diagnostic protocol is invalid."""


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def load_protocol(path: Path) -> dict[str, Any]:
    try:
        protocol = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DiagnosticError(f"cannot read diagnostic protocol: {type(exc).__name__}") from None
    if not isinstance(protocol, dict) or protocol.get("protocol_version") != 1:
        raise DiagnosticError("unsupported NVD envelope diagnostic protocol")
    case = protocol.get("case")
    requests = protocol.get("requests")
    if not isinstance(case, dict) or case.get("cve_id") != "CVE-2026-136716":
        raise DiagnosticError("protocol must pin the frozen first Phase5DI CVE")
    if case.get("nvd_api") != "https://services.nvd.nist.gov/rest/json/cves/2.0":
        raise DiagnosticError("protocol NVD endpoint is not the pinned public API")
    if case.get("query_parameter") != "cveId":
        raise DiagnosticError("protocol NVD query parameter is invalid")
    expected_digest = case.get("expected_raw_response_sha256_from_phase5dg")
    if not isinstance(expected_digest, str) or not re.fullmatch(r"[0-9a-f]{64}", expected_digest):
        raise DiagnosticError("protocol Phase5DG raw-response digest is invalid")
    if not isinstance(requests, dict) or requests.get("request_count") != 4:
        raise DiagnosticError("protocol must specify exactly four diagnostic requests")
    if requests.get("method") != "GET" or requests.get("accept") != "application/json":
        raise DiagnosticError("protocol request method or Accept header changed")
    if requests.get("api_key_used") is not False:
        raise DiagnosticError("diagnostic protocol must remain unauthenticated")
    profiles = requests.get("user_agents")
    if not isinstance(profiles, dict) or set(profiles) != {"phase5dg", "phase5di"}:
        raise DiagnosticError("protocol must pin both historical User-Agent profiles")
    if requests.get("minimum_interval_seconds") != 6.2:
        raise DiagnosticError("protocol must retain the frozen NVD pacing interval")
    expected_order = ["Phase5DG user-agent", "Phase5DI user-agent", "Phase5DG user-agent", "Phase5DI user-agent"]
    if requests.get("order") != expected_order:
        raise DiagnosticError("protocol request order changed")
    if protocol.get("analysis", {}).get("no_raw_body_persistence") is not True:
        raise DiagnosticError("protocol must prohibit raw NVD response persistence")
    return protocol


def canonical_payload_sha256(payload: dict[str, Any]) -> str:
    """Hash the parsed JSON object after removing only its top-level timestamp."""
    canonical_payload = dict(payload)
    canonical_payload.pop("timestamp", None)
    canonical = json.dumps(
        canonical_payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return sha256_bytes(canonical)


def _metric_rows(cve: dict[str, Any]) -> list[dict[str, Any]]:
    metrics = cve.get("metrics")
    if not isinstance(metrics, dict):
        return []
    entries = metrics.get("cvssMetricV31")
    if not isinstance(entries, list):
        return []
    rows: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        cvss = entry.get("cvssData")
        if not isinstance(cvss, dict):
            continue
        rows.append(
            {
                "source": entry.get("source"),
                "type": entry.get("type"),
                "version": cvss.get("version"),
                "base_score": cvss.get("baseScore"),
                "vector": cvss.get("vectorString"),
                "severity": cvss.get("baseSeverity"),
            }
        )
    return sorted(
        rows,
        key=lambda row: (
            str(row.get("source")),
            str(row.get("type")),
            str(row.get("version")),
            str(row.get("base_score")),
            str(row.get("vector")),
        ),
    )


def stable_cve_projection(
    payload: dict[str, Any], *, expected_cve_id: str | None = None
) -> dict[str, Any]:
    vulnerabilities = payload.get("vulnerabilities")
    if not isinstance(vulnerabilities, list) or len(vulnerabilities) != 1:
        raise DiagnosticError("NVD response must contain exactly one vulnerability")
    wrapper = vulnerabilities[0]
    if not isinstance(wrapper, dict) or not isinstance(wrapper.get("cve"), dict):
        raise DiagnosticError("NVD vulnerability has no CVE object")
    cve = wrapper["cve"]
    if expected_cve_id is not None and cve.get("id") != expected_cve_id:
        raise DiagnosticError("NVD response CVE ID does not match frozen query")
    metrics = _metric_rows(cve)
    primary = [
        row
        for row in metrics
        if row.get("version") == "3.1"
        and row.get("source") == "nvd@nist.gov"
        and row.get("type") == "Primary"
    ]
    other = [row for row in metrics if row not in primary]
    primary_score = primary[0]["base_score"] if len(primary) == 1 else None
    return {
        "cve_id": cve.get("id"),
        "published": cve.get("published"),
        "last_modified": cve.get("lastModified"),
        "vuln_status": cve.get("vulnStatus"),
        "primary_count": len(primary),
        "primary_score": primary_score,
        "other_cvss_v31": other,
        "all_cvss_v31": metrics,
    }


def compare_phase5dg_metadata(
    projection: dict[str, Any], expected: dict[str, Any]
) -> dict[str, bool]:
    expected_other = sorted(
        expected.get("other_cvss_v31", []),
        key=lambda row: (
            str(row.get("source")),
            str(row.get("type")),
            str(row.get("base_score")),
            str(row.get("vector")),
        ),
    )
    actual_other = sorted(
        projection.get("other_cvss_v31", []),
        key=lambda row: (
            str(row.get("source")),
            str(row.get("type")),
            str(row.get("base_score")),
            str(row.get("vector")),
        ),
    )
    expected_other_normalized = [
        {
            "base_score": row.get("base_score"),
            "severity": row.get("severity"),
            "source": row.get("source"),
            "type": row.get("type"),
            "vector": row.get("vector"),
        }
        for row in expected_other
    ]
    actual_other_normalized = [
        {
            "base_score": row.get("base_score"),
            "severity": row.get("severity"),
            "source": row.get("source"),
            "type": row.get("type"),
            "vector": row.get("vector"),
        }
        for row in actual_other
    ]
    return {
        "cve_id": projection.get("cve_id") == expected.get("cve_id"),
        "published": projection.get("published") == expected.get("published"),
        "last_modified": projection.get("last_modified") == expected.get("last_modified"),
        "vuln_status": projection.get("vuln_status") == expected.get("vuln_status"),
        "primary_count": projection.get("primary_count") == expected.get("primary_count"),
        "primary_score": projection.get("primary_score") == expected.get("primary_score"),
        "other_cvss_v31": actual_other_normalized == expected_other_normalized,
    }


def _safe_headers(headers: Any) -> dict[str, str]:
    output: dict[str, str] = {}
    for name in HEADER_NAMES:
        value = headers.get(name)
        if value is not None:
            output[name] = str(value)[:300]
    return output


def _fetch_one(
    url: str,
    *,
    user_agent: str,
    ordinal: int,
    profile: str,
    expected: dict[str, Any],
) -> dict[str, Any]:
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": user_agent},
        method="GET",
    )
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            status = int(response.status)
            headers = _safe_headers(response.headers)
            body = response.read(MAX_RESPONSE_BYTES + 1)
    except HTTPError as exc:
        return {
            "ordinal": ordinal,
            "profile": profile,
            "http_status": int(exc.code),
            "headers": _safe_headers(exc.headers),
            "error_type": "HTTPError",
            "raw_response_body_persisted": False,
        }
    except (URLError, TimeoutError, OSError) as exc:
        return {
            "ordinal": ordinal,
            "profile": profile,
            "http_status": None,
            "headers": {},
            "error_type": type(exc).__name__,
            "raw_response_body_persisted": False,
        }

    record: dict[str, Any] = {
        "ordinal": ordinal,
        "profile": profile,
        "http_status": status,
        "headers": headers,
        "body_bytes": len(body),
        "raw_response_body_persisted": False,
    }
    if status != 200:
        record["error_type"] = "UnexpectedHTTPStatus"
        return record
    if not body or len(body) > MAX_RESPONSE_BYTES:
        record["error_type"] = "EmptyOrOversizedResponse"
        return record
    raw_digest = sha256_bytes(body)
    record["raw_body_sha256"] = raw_digest
    record["raw_digest_matches_phase5dg"] = (
        raw_digest == expected["expected_raw_response_sha256_from_phase5dg"]
    )

    try:
        payload = json.loads(body.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        record["error_type"] = f"InvalidJSON:{type(exc).__name__}"
        return record
    if not isinstance(payload, dict):
        record["error_type"] = "JSONRootNotObject"
        return record

    try:
        projection = stable_cve_projection(payload, expected_cve_id=expected["cve_id"])
    except DiagnosticError as exc:
        record["error_type"] = "InvalidNVDProjection"
        record["error"] = str(exc)[:200]
        return record

    record.update(
        {
            "nvd_timestamp": payload.get("timestamp"),
            "format": payload.get("format"),
            "version": payload.get("version"),
            "results_per_page": payload.get("resultsPerPage"),
            "start_index": payload.get("startIndex"),
            "total_results": payload.get("totalResults"),
            "canonical_payload_sha256_without_top_level_timestamp": canonical_payload_sha256(payload),
            "stable_cve_projection": projection,
            "stable_projection_matches_phase5dg": compare_phase5dg_metadata(
                projection, expected["phase5dg_observed_metadata"]
            ),
        }
    )
    return record


def classify_observations(records: list[dict[str, Any]]) -> str:
    if len(records) != 4 or any(
        record.get("http_status") != 200 or record.get("error_type")
        for record in records
    ):
        return "INCOMPLETE_SOURCE_OBSERVATION"
    raw_hashes = {record.get("raw_body_sha256") for record in records}
    canonical_hashes = {
        record.get("canonical_payload_sha256_without_top_level_timestamp")
        for record in records
    }
    timestamps = {record.get("nvd_timestamp") for record in records}
    all_prior_matches = all(
        all(record.get("stable_projection_matches_phase5dg", {}).values())
        for record in records
    )
    if len(canonical_hashes) == 1 and len(raw_hashes) > 1:
        return "PARSED_PAYLOAD_IDENTICAL_AFTER_REMOVING_TOP_LEVEL_TIMESTAMP"
    if len(canonical_hashes) == 1 and len(raw_hashes) == 1:
        return "RAW_AND_CANONICAL_PAYLOAD_IDENTICAL"
    if all_prior_matches:
        return "OTHER_RESPONSE_CONTENT_DIFFERS_BUT_RETAINED_CVE_FIELDS_MATCH_PHASE5DG"
    return "STABLE_CVE_CONTENT_DIFFERS_FROM_PHASE5DG"


def run_diagnostic(protocol: dict[str, Any]) -> dict[str, Any]:
    case = protocol["case"]
    request_spec = protocol["requests"]
    if request_spec["method"] != "GET":
        raise DiagnosticError("only the frozen GET request is supported")
    url = case["nvd_api"] + "?" + urlencode({case["query_parameter"]: case["cve_id"]})
    expected = {
        "cve_id": case["cve_id"],
        "expected_raw_response_sha256_from_phase5dg": case[
            "expected_raw_response_sha256_from_phase5dg"
        ],
        "phase5dg_observed_metadata": case["phase5dg_observed_metadata"],
    }
    sequence = [
        ("phase5dg", request_spec["user_agents"]["phase5dg"]),
        ("phase5di", request_spec["user_agents"]["phase5di"]),
        ("phase5dg", request_spec["user_agents"]["phase5dg"]),
        ("phase5di", request_spec["user_agents"]["phase5di"]),
    ]
    records: list[dict[str, Any]] = []
    last_request_at: float | None = None
    for ordinal, (profile, user_agent) in enumerate(sequence, start=1):
        if last_request_at is not None:
            elapsed = time.monotonic() - last_request_at
            required = float(request_spec["minimum_interval_seconds"])
            if elapsed < required:
                time.sleep(required - elapsed)
        record = _fetch_one(
            url,
            user_agent=user_agent,
            ordinal=ordinal,
            profile=profile,
            expected=expected,
        )
        records.append(record)
        last_request_at = time.monotonic()
        if record.get("http_status") != 200 or record.get("error_type"):
            break

    classification = classify_observations(records)
    return {
        "schema_version": 1,
        "protocol": protocol["protocol"],
        "status": "DIAGNOSTIC_COMPLETE" if len(records) == 4 and classification != "INCOMPLETE_SOURCE_OBSERVATION" else "DIAGNOSTIC_INCOMPLETE",
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "case": {"cve_id": case["cve_id"]},
        "prior_evidence": protocol["prior_evidence"],
        "summary": {
            "request_count_planned": 4,
            "request_count_completed": len(records),
            "raw_digest_matches_phase5dg": sum(bool(r.get("raw_digest_matches_phase5dg")) for r in records),
            "unique_raw_body_hashes": len({r.get("raw_body_sha256") for r in records if r.get("raw_body_sha256")}),
            "unique_canonical_hashes_excluding_timestamp": len({
                r.get("canonical_payload_sha256_without_top_level_timestamp")
                for r in records
                if r.get("canonical_payload_sha256_without_top_level_timestamp")
            }),
            "unique_nvd_timestamps": len({r.get("nvd_timestamp") for r in records if r.get("nvd_timestamp")}),
            "all_stable_cve_projections_match_phase5dg": bool(records)
            and all(
                bool(r.get("stable_projection_matches_phase5dg"))
                and all(r["stable_projection_matches_phase5dg"].values())
                for r in records
            ),
            "classification": classification,
        },
        "observations": records,
        "interpretation_limits": protocol["non_claims"],
        "safety": {
            "raw_nvd_response_bodies_persisted": False,
            "raw_cve_descriptions_persisted": False,
            "phase5di_vulnrank_executed": False,
            "provider_endpoint_called": False,
            "telegraph_ask_called": False,
            "paid_call_made": False,
            "api_key_used": False,
            "wallet_or_signature_action": False,
            "external_write": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.is_symlink() or args.output.exists():
        parser.error("output exists; refusing to overwrite previous evidence")
    try:
        protocol = load_protocol(args.protocol)
        report = run_diagnostic(protocol)
    except (DiagnosticError, OSError, ValueError, TypeError, KeyError) as exc:
        report = {
            "schema_version": 1,
            "protocol": "FALSUM Phase5DI NVD raw-response envelope diagnostic",
            "status": "DIAGNOSTIC_FAILED_CLOSED",
            "error_type": type(exc).__name__,
            "error": str(exc)[:240],
            "raw_nvd_response_bodies_persisted": False,
            "phase5di_vulnrank_executed": False,
            "provider_endpoint_called": False,
            "telegraph_ask_called": False,
            "paid_call_made": False,
            "wallet_or_signature_action": False,
            "external_write": False,
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "status": report["status"],
                "summary": report.get("summary"),
                "raw_nvd_response_bodies_persisted": False,
                "phase5di_vulnrank_executed": False,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if report["status"] == "DIAGNOSTIC_COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
