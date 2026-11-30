"""Capture a new Phase5DI NVD snapshot without executing VulnRank."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import re
import time
from typing import Any
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from falsum.phase5di_nvd_response_envelope_diagnostic import (
    canonical_payload_sha256,
    stable_cve_projection,
)

DEFAULT_PROTOCOL = Path("data/phase5di-nvd-v2-capture-protocol.json")
MAX_RESPONSE_BYTES = 12_000_000
SAFE_HEADERS = ("content-type", "content-length", "content-encoding", "date", "last-modified", "etag")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
GIT_BLOB_RE = re.compile(r"^[0-9a-f]{40}$")


class CaptureError(RuntimeError):
    """Raised when a frozen Phase5DI v2 capture gate fails."""


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def git_blob_sha1(raw: bytes) -> str:
    header = f"blob {len(raw)}\0".encode("ascii")
    return hashlib.sha1(header + raw).hexdigest()


def _unique_object_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CaptureError("JSON object contains a duplicate key")
        result[key] = value
    return result


def _reject_nonstandard_number(value: str) -> None:
    raise CaptureError("JSON contains a non-standard numeric constant")


def json_object(raw: bytes, label: str) -> dict[str, Any]:
    try:
        payload = json.loads(
            raw.decode("utf-8", "strict"),
            object_pairs_hook=_unique_object_pairs,
            parse_constant=_reject_nonstandard_number,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CaptureError(f"{label} is not strict UTF-8 JSON: {type(exc).__name__}") from None
    if not isinstance(payload, dict):
        raise CaptureError(f"{label} JSON root is not an object")
    return payload


def load_protocol(path: Path) -> dict[str, Any]:
    try:
        protocol = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise CaptureError(f"cannot read frozen capture protocol: {type(exc).__name__}") from None
    if not isinstance(protocol, dict) or protocol.get("capture_protocol_version") != 2:
        raise CaptureError("unsupported Phase5DI v2 capture protocol")
    cohort = protocol.get("cohort")
    if not isinstance(cohort, dict) or cohort.get("size") != 15:
        raise CaptureError("v2 capture must pin exactly 15 cohort cases")
    cases = cohort.get("cases")
    if not isinstance(cases, list) or len(cases) != 15:
        raise CaptureError("v2 capture cohort must contain exactly 15 cases")
    ids = []
    for case in cases:
        if not isinstance(case, dict):
            raise CaptureError("v2 capture cohort contains a malformed case")
        cve_id = case.get("cve_id")
        if not isinstance(cve_id, str) or not re.fullmatch(r"CVE-\d{4}-\d{4,19}", cve_id):
            raise CaptureError("v2 capture cohort contains an invalid CVE ID")
        if not isinstance(case.get("cve_path"), str) or not case["cve_path"]:
            raise CaptureError("v2 capture case is missing its immutable CVE path")
        if not isinstance(case.get("cve_blob_sha1"), str) or not GIT_BLOB_RE.fullmatch(case["cve_blob_sha1"]):
            raise CaptureError("v2 capture case has an invalid CVE blob SHA-1")
        if type(case.get("kev_member")) is not bool:
            raise CaptureError("v2 capture case has an invalid KEV membership flag")
        if not isinstance(case.get("legacy_v1_nvd_raw_sha256"), str) or not SHA256_RE.fullmatch(case["legacy_v1_nvd_raw_sha256"]):
            raise CaptureError("v2 capture case has an invalid legacy v1 digest")
        ids.append(cve_id)
    if len(set(ids)) != 15:
        raise CaptureError("v2 capture cohort contains duplicate CVE IDs")
    if sum(case["kev_member"] for case in cases) != cohort.get("expected_kev_cases"):
        raise CaptureError("v2 capture KEV membership count differs from the frozen protocol")
    if sum(not case["kev_member"] for case in cases) != cohort.get("expected_non_kev_controls"):
        raise CaptureError("v2 capture non-KEV control count differs from the frozen protocol")

    nvd = protocol.get("mutable_source_snapshot", {}).get("nvd", {})
    if (
        nvd.get("api") != "https://services.nvd.nist.gov/rest/json/cves/2.0"
        or nvd.get("method") != "GET"
        or nvd.get("query_parameter") != "cveId"
        or nvd.get("accept") != "application/json"
        or nvd.get("user_agent") != "FALSUM-Phase5DI/2.0 (+https://github.com/Iniwura/falsum)"
        or nvd.get("api_key_used") is not False
        or nvd.get("request_count") != 15
        or nvd.get("unauthenticated_pacing_seconds") != 6.2
        or nvd.get("timeout_seconds") != 60
        or nvd.get("max_response_bytes") != MAX_RESPONSE_BYTES
        or nvd.get("attempts_per_cve") != 1
    ):
        raise CaptureError("v2 NVD request policy differs from the frozen protocol")
    if nvd.get("response_identity", {}).get("all_other_fields_included") is not True:
        raise CaptureError("v2 canonical identity must retain every field except the top-level timestamp")
    if protocol.get("snapshot_output", {}).get("path") != "phase5di-nvd-v2-source-snapshot.json":
        raise CaptureError("v2 snapshot output path differs from the frozen protocol")
    parent = protocol.get("parent_protocol", {})
    if not isinstance(parent, dict) or not GIT_BLOB_RE.fullmatch(str(parent.get("git_blob_sha1", ""))):
        raise CaptureError("v2 parent Phase5DI protocol identity is invalid")
    if not isinstance(protocol.get("immutable_sources", {}).get("cve_list"), dict):
        raise CaptureError("v2 immutable CVE List source is missing")
    if not isinstance(protocol.get("immutable_sources", {}).get("cisa_kev"), dict):
        raise CaptureError("v2 immutable CISA KEV source is missing")
    if protocol.get("provider_execution", {}).get("executed_during_capture") is not False:
        raise CaptureError("provider execution must remain disabled during source capture")
    return protocol


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise CaptureError("source redirect rejected")


def validate_source_url(url: str) -> None:
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        raise CaptureError("source URL is malformed") from None
    if (
        parts.scheme != "https"
        or parts.hostname not in {"raw.githubusercontent.com", "services.nvd.nist.gov"}
        or parts.username is not None
        or parts.password is not None
        or port not in (None, 443)
        or parts.fragment
    ):
        raise CaptureError("source URL is outside the HTTPS host allow-list")
    if parts.hostname == "services.nvd.nist.gov":
        query = parse_qsl(parts.query, keep_blank_values=True)
        if (
            parts.path != "/rest/json/cves/2.0"
            or len(query) != 1
            or query[0][0] != "cveId"
            or not re.fullmatch(r"CVE-\d{4}-\d{4,19}", query[0][1])
        ):
            raise CaptureError("NVD URL does not match the frozen single-CVE endpoint")
    else:
        path = unquote(parts.path)
        segments = path.split("/")
        if (
            parts.query
            or len(segments) < 5
            or segments[0] != ""
            or any(segment in {"", ".", ".."} for segment in segments[1:])
            or not GIT_BLOB_RE.fullmatch(segments[3])
        ):
            raise CaptureError("raw GitHub URL is not an immutable commit path")


def safe_headers(headers: Any) -> dict[str, str]:
    result: dict[str, str] = {}
    for name in SAFE_HEADERS:
        value = headers.get(name)
        if value is not None:
            result[name] = str(value)[:300]
    return result


def fetch_bytes(
    url: str,
    *,
    user_agent: str,
    timeout: float,
    opener: Any | None = None,
) -> tuple[bytes, int, dict[str, str]]:
    validate_source_url(url)
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": user_agent},
        method="GET",
    )
    client = opener or build_opener(NoRedirects())
    try:
        with client.open(request, timeout=timeout) as response:
            if response.geturl() != url:
                raise CaptureError("source redirected to a different final URL")
            status = int(response.status)
            headers = safe_headers(response.headers)
            if status != 200:
                raise CaptureError(f"source returned HTTP {status}")
            encoding = headers.get("content-encoding", "identity").strip().lower()
            if encoding not in {"", "identity"}:
                raise CaptureError("compressed source responses are not accepted")
            raw = response.read(MAX_RESPONSE_BYTES + 1)
    except CaptureError:
        raise
    except HTTPError as exc:
        raise CaptureError(f"source GET returned HTTP {exc.code}") from None
    except HTTPException as exc:
        raise CaptureError(f"source GET framing failed: {type(exc).__name__}") from None
    except (URLError, TimeoutError, OSError) as exc:
        raise CaptureError(f"source GET failed: {type(exc).__name__}") from None
    if not raw or len(raw) > MAX_RESPONSE_BYTES:
        raise CaptureError("source response is empty or exceeds the frozen size limit")
    content_length = headers.get("content-length")
    if content_length is not None:
        if not content_length.isdecimal() or int(content_length) != len(raw):
            raise CaptureError("source response length differs from Content-Length")
    return raw, status, headers


def verify_parent_v1(protocol: dict[str, Any], *, user_agent: str, timeout: float) -> dict[str, Any]:
    parent = protocol["parent_protocol"]
    url = (
        f"https://raw.githubusercontent.com/{parent['repository']}/"
        f"{parent['commit']}/{parent['path']}"
    )
    raw, status, _ = fetch_bytes(url, user_agent=user_agent, timeout=timeout)
    blob = git_blob_sha1(raw)
    if blob != parent["git_blob_sha1"]:
        raise CaptureError("Phase5DI v1 parent protocol blob differs from the frozen identity")
    old = json_object(raw, "Phase5DI v1 parent protocol")
    old_sources = old.get("sources") or {}
    new_sources = protocol["immutable_sources"]
    old_cve = old_sources.get("cve_list") or {}
    new_cve = new_sources["cve_list"]
    if (
        old_cve.get("repository") != new_cve.get("repository")
        or old_cve.get("commit") != new_cve.get("commit")
    ):
        raise CaptureError("v2 CVE List source differs from the immutable v1 source")
    old_kev = old_sources.get("cisa_kev") or {}
    new_kev = new_sources["cisa_kev"]
    for field in ("repository", "commit", "path", "git_blob_sha1", "catalog_version", "date_released", "declared_count"):
        if old_kev.get(field) != new_kev.get(field):
            raise CaptureError(f"v2 CISA KEV source differs from immutable v1 field {field}")
    old_nvd = old_sources.get("nvd") or {}
    new_nvd = protocol["mutable_source_snapshot"]["nvd"]
    if old_nvd.get("api") != new_nvd.get("api"):
        raise CaptureError("v2 NVD API endpoint differs from the immutable v1 source")
    old_provider = old.get("external_provider") or {}
    new_provider = protocol.get("provider_execution") or {}
    for field in ("repository", "commit", "intent"):
        if old_provider.get(field) != new_provider.get(field):
            raise CaptureError(f"v2 provider pin differs from immutable v1 field {field}")
    old_cases = old.get("cohort")
    new_cases = protocol["cohort"]["cases"]
    if not isinstance(old_cases, list) or len(old_cases) != 15:
        raise CaptureError("Phase5DI v1 parent cohort is malformed")
    for old_case, new_case in zip(old_cases, new_cases, strict=True):
        expected = (
            old_case.get("cve_id"),
            old_case.get("cve_path"),
            old_case.get("cve_blob"),
            old_case.get("kev"),
            old_case.get("nvd_sha256"),
        )
        actual = (
            new_case["cve_id"],
            new_case["cve_path"],
            new_case["cve_blob_sha1"],
            new_case["kev_member"],
            new_case["legacy_v1_nvd_raw_sha256"],
        )
        if expected != actual:
            raise CaptureError(f"v2 cohort diverges from the immutable v1 case identity: {new_case['cve_id']}")
    return {
        "http_status": status,
        "repository": parent["repository"],
        "commit": parent["commit"],
        "path": parent["path"],
        "git_blob_sha1": blob,
        "cohort_cases_verified": 15,
    }


def verify_cisa_kev(protocol: dict[str, Any], *, user_agent: str, timeout: float) -> tuple[dict[str, Any], set[str]]:
    source = protocol["immutable_sources"]["cisa_kev"]
    url = f"https://raw.githubusercontent.com/{source['repository']}/{source['commit']}/{source['path']}"
    raw, status, _ = fetch_bytes(url, user_agent=user_agent, timeout=timeout)
    blob = git_blob_sha1(raw)
    if blob != source["git_blob_sha1"]:
        raise CaptureError("pinned CISA KEV Git blob mismatch")
    payload = json_object(raw, "CISA KEV snapshot")
    entries = payload.get("vulnerabilities")
    if (
        not isinstance(entries, list)
        or payload.get("catalogVersion") != source["catalog_version"]
        or payload.get("dateReleased") != source["date_released"]
        or payload.get("count") != source["declared_count"]
        or len(entries) != source["declared_count"]
    ):
        raise CaptureError("CISA KEV snapshot metadata differs from the frozen protocol")
    ids: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("cveID"), str):
            raise CaptureError("CISA KEV snapshot contains a malformed entry")
        if entry["cveID"] in ids:
            raise CaptureError("CISA KEV snapshot contains a duplicate CVE ID")
        ids.add(entry["cveID"])
    cohort = protocol["cohort"]["cases"]
    for case in cohort:
        if (case["cve_id"] in ids) != case["kev_member"]:
            raise CaptureError(f"CISA KEV membership differs from the frozen cohort for {case['cve_id']}")
    return (
        {
            "http_status": status,
            "git_blob_sha1": blob,
            "repository": source["repository"],
            "commit": source["commit"],
            "path": source["path"],
            "license": source["license"],
            "catalog_version": payload["catalogVersion"],
            "date_released": payload["dateReleased"],
            "record_count": len(entries),
            "cohort_kev_members": sum(case["kev_member"] for case in cohort),
            "cohort_non_kev_controls": sum(not case["kev_member"] for case in cohort),
        },
        ids,
    )


def verify_cve_record(
    protocol: dict[str, Any],
    case: dict[str, Any],
    *,
    user_agent: str,
    timeout: float,
) -> dict[str, Any]:
    source = protocol["immutable_sources"]["cve_list"]
    url = f"https://raw.githubusercontent.com/{source['repository']}/{source['commit']}/{case['cve_path']}"
    raw, status, _ = fetch_bytes(url, user_agent=user_agent, timeout=timeout)
    blob = git_blob_sha1(raw)
    if blob != case["cve_blob_sha1"]:
        raise CaptureError(f"pinned CVE List Git blob mismatch for {case['cve_id']}")
    record = json_object(raw, f"CVE List record {case['cve_id']}")
    metadata = record.get("cveMetadata")
    if (
        not isinstance(metadata, dict)
        or metadata.get("cveId") != case["cve_id"]
        or metadata.get("state") != "PUBLISHED"
    ):
        raise CaptureError(f"CVE List record identity/state mismatch for {case['cve_id']}")
    if not isinstance(metadata.get("datePublished"), str) or not isinstance(metadata.get("dateUpdated"), str):
        raise CaptureError(f"CVE List record is missing published/updated dates for {case['cve_id']}")
    containers = record.get("containers") or {}
    cna = containers.get("cna") or {}
    cve_metrics = []
    for container_type, container in [("CNA", cna)] + [
        (f"ADP-{index + 1}", item)
        for index, item in enumerate(containers.get("adp") or [])
        if isinstance(item, dict)
    ]:
        provider = (container.get("providerMetadata") or {}).get("shortName")
        for metric in container.get("metrics") or []:
            if not isinstance(metric, dict) or not isinstance(metric.get("cvssV3_1"), dict):
                continue
            cvss = metric["cvssV3_1"]
            cve_metrics.append({
                "source": provider,
                "container_type": container_type,
                "version": cvss.get("version"),
                "base_score": cvss.get("baseScore"),
                "vector": cvss.get("vectorString"),
                "severity": cvss.get("baseSeverity"),
            })
    cve_metrics.sort(key=lambda row: (str(row.get("source")), str(row.get("container_type")), str(row.get("base_score")), str(row.get("vector"))))
    return {
        "http_status": status,
        "git_blob_sha1": blob,
        "cve_id": metadata["cveId"],
        "date_published": metadata["datePublished"],
        "date_updated": metadata["dateUpdated"],
        "assigner_short_name": metadata.get("assignerShortName"),
        "cvss_v31_metrics": cve_metrics,
    }


def fetch_nvd_case(
    protocol: dict[str, Any],
    case: dict[str, Any],
    *,
    ordinal: int,
    user_agent: str,
    timeout: float,
) -> dict[str, Any]:
    source = protocol["mutable_source_snapshot"]["nvd"]
    url = source["api"] + "?" + urlencode({source["query_parameter"]: case["cve_id"]})
    raw, status, headers = fetch_bytes(url, user_agent=user_agent, timeout=timeout)
    payload = json_object(raw, f"NVD response {case['cve_id']}")
    vulnerabilities = payload.get("vulnerabilities")
    if (
        payload.get("totalResults") != 1
        or not isinstance(vulnerabilities, list)
        or len(vulnerabilities) != 1
    ):
        raise CaptureError(f"NVD result cardinality changed for {case['cve_id']}")
    wrapper = vulnerabilities[0]
    if not isinstance(wrapper, dict) or not isinstance(wrapper.get("cve"), dict):
        raise CaptureError(f"NVD response has no CVE object for {case['cve_id']}")
    cve = wrapper["cve"]
    if cve.get("id") != case["cve_id"]:
        raise CaptureError(f"NVD response identity mismatch for {case['cve_id']}")
    if payload.get("version") != "2.0" or not isinstance(payload.get("timestamp"), str) or not payload["timestamp"]:
        raise CaptureError(f"NVD API envelope version/timestamp invalid for {case['cve_id']}")
    for field in ("published", "lastModified", "vulnStatus"):
        if not isinstance(cve.get(field), str) or not cve[field]:
            raise CaptureError(f"NVD response is missing {field} for {case['cve_id']}")
    projection = stable_cve_projection(payload)
    return {
        "ordinal": ordinal,
        "cve_id": case["cve_id"],
        "http_status": status,
        "headers": headers,
        "body_bytes": len(raw),
        "raw_body_sha256_diagnostic_only": sha256_bytes(raw),
        "canonical_full_payload_sha256": canonical_payload_sha256(payload),
        "nvd_timestamp": payload.get("timestamp"),
        "published": projection["published"],
        "last_modified": projection["last_modified"],
        "vuln_status": projection["vuln_status"],
        "primary_count": projection["primary_count"],
        "primary_score": projection["primary_score"],
        "other_cvss_v31": projection["other_cvss_v31"],
        "all_cvss_v31": projection["all_cvss_v31"],
        "raw_response_body_persisted": False,
        "raw_cve_description_persisted": False,
    }


def run_capture(protocol: dict[str, Any]) -> dict[str, Any]:
    source = protocol["mutable_source_snapshot"]["nvd"]
    timeout = float(source["timeout_seconds"])
    user_agent = source["user_agent"]
    parent = None
    cisa = None
    cve_records: list[dict[str, Any]] = []
    observations: list[dict[str, Any]] = []
    try:
        parent = verify_parent_v1(protocol, user_agent=user_agent, timeout=timeout)
        cisa, kev_ids = verify_cisa_kev(protocol, user_agent=user_agent, timeout=timeout)
        for case in protocol["cohort"]["cases"]:
            cve_records.append(
                verify_cve_record(protocol, case, user_agent=user_agent, timeout=timeout)
            )
            if (case["cve_id"] in kev_ids) != case["kev_member"]:
                raise CaptureError(f"verified CISA KEV membership changed for {case['cve_id']}")

        last_nvd_request: float | None = None
        for ordinal, case in enumerate(protocol["cohort"]["cases"], start=1):
            if last_nvd_request is not None:
                elapsed = time.monotonic() - last_nvd_request
                if elapsed < float(source["unauthenticated_pacing_seconds"]):
                    time.sleep(float(source["unauthenticated_pacing_seconds"]) - elapsed)
            observation = fetch_nvd_case(
                protocol,
                case,
                ordinal=ordinal,
                user_agent=user_agent,
                timeout=timeout,
            )
            observations.append(observation)
            last_nvd_request = time.monotonic()

        if len(observations) != 15 or len(cve_records) != 15:
            raise CaptureError("incomplete v2 source snapshot")
        return {
            "schema_version": 1,
            "protocol": protocol["protocol"],
            "status": "SOURCE_SNAPSHOT_COMPLETE",
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "parent_v1_protocol": parent,
            "immutable_sources": {
                "cisa_kev": cisa,
                "cve_list": {
                    "repository": protocol["immutable_sources"]["cve_list"]["repository"],
                    "commit": protocol["immutable_sources"]["cve_list"]["commit"],
                    "verified_record_count": len(cve_records),
                    "records": cve_records,
                },
            },
            "cohort": {
                "size": 15,
                "kev_members": sum(case["kev_member"] for case in protocol["cohort"]["cases"]),
                "non_kev_controls": sum(not case["kev_member"] for case in protocol["cohort"]["cases"]),
            },
            "nvd": {
                "api": source["api"],
                "api_version": source["api_version"],
                "method": source["method"],
                "query_parameter": source["query_parameter"],
                "user_agent": source["user_agent"],
                "unauthenticated_pacing_seconds": source["unauthenticated_pacing_seconds"],
                "timeout_seconds": source["timeout_seconds"],
                "api_key_used": False,
                "canonicalization": source["response_identity"]["primary"],
                "verified_response_count": len(observations),
                "raw_body_hash_is_diagnostic_only": True,
                "responses": observations,
            },
            "safety": {
                "raw_nvd_responses_persisted": False,
                "raw_cve_descriptions_persisted": False,
                "raw_kev_feed_persisted": False,
                "vulnrank_executed": False,
                "provider_endpoint_called": False,
                "telegraph_ask_called": False,
                "paid_call_made": False,
                "api_key_used": False,
                "wallet_or_signature_action": False,
                "external_write": False,
            },
            "next_gate": "Freeze a separate Phase5DI v2 replay protocol from this complete snapshot before executing any VulnRank code.",
        }
    except (CaptureError, OSError, ValueError, TypeError, KeyError, TimeoutError) as exc:
        return {
            "schema_version": 1,
            "protocol": protocol["protocol"],
            "status": "SOURCE_SNAPSHOT_INCOMPLETE",
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(exc).__name__,
            "error": str(exc)[:320],
            "parent_v1_protocol": parent,
            "immutable_sources": {
                "cisa_kev": cisa,
                "cve_list_records_verified": len(cve_records),
                "cve_list_records": cve_records,
            },
            "nvd_responses_completed": len(observations),
            "partial_nvd_responses": observations,
            "raw_nvd_responses_persisted": False,
            "vulnrank_executed": False,
            "provider_endpoint_called": False,
            "telegraph_ask_called": False,
            "paid_call_made": False,
            "wallet_or_signature_action": False,
            "external_write": False,
        }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.is_symlink() or args.output.exists():
        parser.error("output exists; refusing to overwrite previous evidence")
    protocol_file_sha256 = None
    protocol_file_git_blob_sha1 = None
    try:
        protocol_raw = args.protocol.read_bytes()
        protocol_file_sha256 = sha256_bytes(protocol_raw)
        protocol_file_git_blob_sha1 = git_blob_sha1(protocol_raw)
        protocol = load_protocol(args.protocol)
        report = run_capture(protocol)
    except (CaptureError, OSError, ValueError, TypeError, KeyError) as exc:
        report = {
            "schema_version": 1,
            "protocol": "FALSUM Phase5DI v2 canonical NVD source snapshot capture",
            "status": "SOURCE_SNAPSHOT_FAILED_CLOSED",
            "error_type": type(exc).__name__,
            "error": str(exc)[:320],
            "raw_nvd_responses_persisted": False,
            "vulnrank_executed": False,
            "provider_endpoint_called": False,
            "telegraph_ask_called": False,
            "paid_call_made": False,
            "wallet_or_signature_action": False,
            "external_write": False,
        }
    report["capture_protocol_identity"] = {
        "path": str(args.protocol),
        "sha256": protocol_file_sha256,
        "git_blob_sha1": protocol_file_git_blob_sha1,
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
                "cohort": report.get("cohort"),
                "nvd": report.get("nvd"),
                "nvd_responses_completed": report.get("nvd_responses_completed"),
                "cve_records_verified": report.get("cve_records_verified"),
                "error_type": report.get("error_type"),
                "raw_nvd_responses_persisted": False,
                "vulnrank_executed": False,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0 if report["status"] == "SOURCE_SNAPSHOT_COMPLETE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
