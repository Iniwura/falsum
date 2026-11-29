"""Read-only Phase 5DG source audit for Telegraph's live CVE triage Intent.

This module authenticates a pre-frozen CISA KEV snapshot and CVE List records,
then queries the public NVD CVE API for source-attributed CVSS v3.1 metrics.
It does not call Telegraph /ask, evaluate a provider, or create gold labels.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Any

DEFAULT_PROTOCOL = Path("data/phase5dg-cve-triage-source-audit-protocol.json")
DEFAULT_TIMEOUT = 30.0
RETRYABLE_HTTP = {403, 429, 500, 502, 503, 504}


class AuditError(RuntimeError):
    """Raised when a frozen source or contract cannot be authenticated."""


def _json_bytes(data: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuditError(f"{label} is not valid UTF-8 JSON: {exc}") from exc
    if not isinstance(value, dict):
        raise AuditError(f"{label} root must be an object")
    return value


def _git_blob_sha1(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _fetch_bytes(
    url: str,
    *,
    timeout: float = DEFAULT_TIMEOUT,
    user_agent: str = "FALSUM-Phase5DG/1.0 (+https://github.com/Iniwura/falsum)",
    retries: int = 4,
) -> tuple[bytes, int, dict[str, str]]:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": user_agent,
        },
    )
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read()
                headers = {key.lower(): value for key, value in response.headers.items()}
                return body, int(response.status), headers
        except urllib.error.HTTPError as exc:
            status = int(exc.code)
            body = exc.read()
            if status not in RETRYABLE_HTTP or attempt >= retries:
                raise AuditError(
                    f"HTTP {status} fetching {url}; response_sha256={_sha256(body)}"
                ) from exc
            retry_after = exc.headers.get("Retry-After")
            delay = _retry_delay(retry_after, attempt, status)
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt >= retries:
                raise AuditError(f"network failure fetching {url}: {exc}") from exc
            time.sleep(min(30.0, 2.0 ** attempt))
    raise AuditError(f"exhausted retries fetching {url}")


def _retry_delay(retry_after: str | None, attempt: int, status: int) -> float:
    if retry_after:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            try:
                when = parsedate_to_datetime(retry_after)
                if when.tzinfo is None:
                    when = when.replace(tzinfo=timezone.utc)
                return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass
    if status in {403, 429}:
        return 30.0
    return min(60.0, 2.0 ** (attempt + 1))


def _load_protocol(path: Path) -> dict[str, Any]:
    protocol = _json_bytes(path.read_bytes(), str(path))
    if protocol.get("protocol_version") != 1:
        raise AuditError("unsupported Phase5DG protocol version")
    cohort = protocol.get("cohort")
    if not isinstance(cohort, list) or len(cohort) != 15:
        raise AuditError("frozen cohort must contain exactly 15 records")
    ids = [item.get("cve_id") for item in cohort if isinstance(item, dict)]
    if len(ids) != 15 or len(set(ids)) != 15:
        raise AuditError("frozen cohort must contain 15 unique CVE IDs")
    return protocol


def _check_base_corpus(protocol: dict[str, Any]) -> dict[str, Any]:
    base_commit = protocol["base_commit"]
    matches: list[dict[str, str]] = []
    for item in protocol["cohort"]:
        cve_id = item["cve_id"]
        result = subprocess.run(
            ["git", "grep", "-n", "-F", cve_id, base_commit, "--"],
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode == 0:
            matches.append({"cve_id": cve_id, "match": result.stdout.strip()[:2000]})
        elif result.returncode != 1:
            raise AuditError(
                f"git grep failed for {cve_id} at base {base_commit}: "
                f"{result.stderr.strip()}"
            )
    if matches:
        raise AuditError(
            "frozen CVE IDs are not exact-ID disjoint from tracked base files: "
            + json.dumps(matches, sort_keys=True)
        )
    return {
        "base_commit": base_commit,
        "cohort_ids_checked": len(protocol["cohort"]),
        "exact_id_matches": 0,
        "method": "git grep against the immutable base commit's tracked text files",
        "scope_limit": "This is repository-file exact-ID disjointness, not a blind source-family holdout and not a check of private Anjoman or model-pretraining data.",
    }


def _fetch_cisa_snapshot(protocol: dict[str, Any], timeout: float) -> tuple[dict[str, Any], dict[str, Any]]:
    source = protocol["frozen_sources"]["cisa_kev"]
    url = (
        "https://raw.githubusercontent.com/CISAGov/kev-data/"
        f"{source['commit']}/{source['path']}"
    )
    body, status, _headers = _fetch_bytes(url, timeout=timeout)
    actual_blob = _git_blob_sha1(body)
    if actual_blob != source["git_blob_sha1"]:
        raise AuditError(
            f"CISA KEV blob mismatch: expected {source['git_blob_sha1']}, got {actual_blob}"
        )
    data = _json_bytes(body, "CISA KEV snapshot")
    vulnerabilities = data.get("vulnerabilities")
    if not isinstance(vulnerabilities, list):
        raise AuditError("CISA KEV vulnerabilities must be an array")
    if data.get("catalogVersion") != source["catalog_version"]:
        raise AuditError("CISA KEV catalogVersion differs from the frozen protocol")
    if data.get("dateReleased") != source["date_released"]:
        raise AuditError("CISA KEV dateReleased differs from the frozen protocol")
    if data.get("count") != source["declared_count"] or len(vulnerabilities) != source["declared_count"]:
        raise AuditError("CISA KEV declared count does not match the frozen source roster")
    by_id: dict[str, dict[str, Any]] = {}
    for entry in vulnerabilities:
        if not isinstance(entry, dict):
            raise AuditError("CISA KEV entry must be an object")
        cve_id = entry.get("cveID")
        if not isinstance(cve_id, str) or not cve_id:
            raise AuditError("CISA KEV entry has no cveID")
        if cve_id in by_id:
            raise AuditError(f"duplicate CISA KEV CVE ID: {cve_id}")
        for required in ("vendorProject", "product", "dateAdded", "dueDate", "requiredAction"):
            if not isinstance(entry.get(required), str) or not entry[required]:
                raise AuditError(f"CISA KEV {cve_id} missing required field {required}")
        by_id[cve_id] = entry
    source_summary = {
        "url": url,
        "http_status": status,
        "git_blob_sha1": actual_blob,
        "sha256": _sha256(body),
        "catalog_version": data["catalogVersion"],
        "date_released": data["dateReleased"],
        "declared_count": data["count"],
        "actual_count": len(vulnerabilities),
        "unique_cve_ids": len(by_id),
    }
    return by_id, source_summary


def _cve_record_url(source: dict[str, Any], path: str) -> str:
    return f"https://raw.githubusercontent.com/CVEProject/cvelistV5/{source['commit']}/{path}"


def _verify_cve_records(protocol: dict[str, Any], timeout: float) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]]]:
    source = protocol["frozen_sources"]["cve_list"]
    records: dict[str, dict[str, Any]] = {}
    summaries: list[dict[str, Any]] = []
    for item in protocol["cohort"]:
        cve_id = item["cve_id"]
        url = _cve_record_url(source, item["cve_record_path"])
        body, status, _headers = _fetch_bytes(url, timeout=timeout)
        actual_blob = _git_blob_sha1(body)
        if actual_blob != item["cve_record_blob_sha1"]:
            raise AuditError(
                f"CVE record blob mismatch for {cve_id}: "
                f"expected {item['cve_record_blob_sha1']}, got {actual_blob}"
            )
        record = _json_bytes(body, f"CVE record {cve_id}")
        metadata = record.get("cveMetadata")
        if not isinstance(metadata, dict) or metadata.get("cveId") != cve_id:
            raise AuditError(f"CVE record identity mismatch for {cve_id}")
        if metadata.get("state") != "PUBLISHED":
            raise AuditError(f"CVE record {cve_id} is not PUBLISHED")
        if metadata.get("datePublished") != item["cve_published"]:
            raise AuditError(f"CVE record published date changed for {cve_id}")
        assigner = metadata.get("assignerShortName")
        if assigner != item["cve_assigner"]:
            raise AuditError(f"CVE record assigner changed for {cve_id}")
        records[cve_id] = record
        summaries.append(
            {
                "cve_id": cve_id,
                "url": url,
                "http_status": status,
                "git_blob_sha1": actual_blob,
                "sha256": _sha256(body),
                "date_published": metadata.get("datePublished"),
                "date_updated": metadata.get("dateUpdated"),
                "assigner": assigner,
                "state": metadata.get("state"),
            }
        )
    return records, summaries


def _extract_cve_record_metrics(record: dict[str, Any]) -> list[dict[str, Any]]:
    containers = record.get("containers") or {}
    metrics: list[dict[str, Any]] = []
    cna = containers.get("cna")
    if isinstance(cna, dict):
        provider = (cna.get("providerMetadata") or {}).get("shortName")
        metrics.extend(_metrics_from_container(cna, provider or "CNA"))
    adp = containers.get("adp")
    if isinstance(adp, list):
        for index, container in enumerate(adp):
            if isinstance(container, dict):
                provider = (container.get("providerMetadata") or {}).get("shortName")
                metrics.extend(_metrics_from_container(container, provider or f"ADP-{index}"))
    return metrics


def _metrics_from_container(container: dict[str, Any], source: str) -> list[dict[str, Any]]:
    raw_metrics = container.get("metrics")
    if not isinstance(raw_metrics, list):
        return []
    found: list[dict[str, Any]] = []
    for metric in raw_metrics:
        if not isinstance(metric, dict):
            continue
        for key, value in metric.items():
            if key not in {"cvssV3_1", "cvssV31"} or not isinstance(value, dict):
                continue
            score = value.get("baseScore")
            version = value.get("version", "3.1")
            if version == "3.1" and isinstance(score, (int, float)) and 0 <= score <= 10:
                found.append(
                    {
                        "source": source,
                        "base_score": float(score),
                        "vector": value.get("vectorString"),
                        "severity": value.get("baseSeverity"),
                        "record_location": key,
                    }
                )
    return found


def _parse_nvd_response(body: bytes, requested_cve_id: str) -> dict[str, Any]:
    data = _json_bytes(body, f"NVD response {requested_cve_id}")
    vulnerabilities = data.get("vulnerabilities")
    if not isinstance(vulnerabilities, list):
        raise AuditError(f"NVD response for {requested_cve_id} has no vulnerabilities array")
    total = data.get("totalResults")
    if total == 0 or not vulnerabilities:
        return {
            "state": "NVD_RECORD_NOT_FOUND",
            "requested_cve_id": requested_cve_id,
            "nvd_primary_score": None,
            "nvd_primary_vector": None,
            "other_cvss_v31": [],
            "nvd_primary_count": 0,
        }
    if total != 1 or len(vulnerabilities) != 1:
        raise AuditError(f"NVD returned {total!r} results for single CVE {requested_cve_id}")
    cve = vulnerabilities[0].get("cve")
    if not isinstance(cve, dict) or cve.get("id") != requested_cve_id:
        raise AuditError(f"NVD response CVE identity mismatch for {requested_cve_id}")

    metric_entries = ((cve.get("metrics") or {}).get("cvssMetricV31") or [])
    if not isinstance(metric_entries, list):
        raise AuditError(f"NVD cvssMetricV31 is not an array for {requested_cve_id}")
    nvd_primary: list[dict[str, Any]] = []
    other: list[dict[str, Any]] = []
    for entry in metric_entries:
        if not isinstance(entry, dict):
            continue
        cvss = entry.get("cvssData")
        if not isinstance(cvss, dict) or cvss.get("version") != "3.1":
            continue
        score = cvss.get("baseScore")
        if not isinstance(score, (int, float)) or not 0 <= score <= 10:
            continue
        item = {
            "source": entry.get("source", "UNKNOWN"),
            "type": entry.get("type", "UNKNOWN"),
            "base_score": float(score),
            "vector": cvss.get("vectorString"),
            "severity": cvss.get("baseSeverity"),
        }
        if item["source"] == "nvd@nist.gov" and item["type"] == "Primary":
            nvd_primary.append(item)
        else:
            other.append(item)

    if len(nvd_primary) == 1:
        primary = nvd_primary[0]
        state = "NVD_PRIMARY_AVAILABLE"
        score = primary["base_score"]
        vector = primary["vector"]
    elif not nvd_primary:
        state = "NVD_PRIMARY_NOT_PROVIDED"
        score = None
        vector = None
    else:
        state = "NVD_PRIMARY_AMBIGUOUS"
        score = None
        vector = None

    return {
        "state": state,
        "requested_cve_id": requested_cve_id,
        "nvd_cve_id": cve["id"],
        "published": cve.get("published"),
        "last_modified": cve.get("lastModified"),
        "vuln_status": cve.get("vulnStatus"),
        "nvd_primary_score": score,
        "nvd_primary_vector": vector,
        "nvd_primary_count": len(nvd_primary),
        "other_cvss_v31": sorted(
            other,
            key=lambda item: (str(item["source"]), str(item["type"]), item["base_score"]),
        ),
    }


def _fetch_nvd_case(
    cve_id: str,
    *,
    timeout: float,
    delay_seconds: float,
    last_request_at: float | None,
) -> tuple[dict[str, Any], float, str]:
    if last_request_at is not None:
        elapsed = time.monotonic() - last_request_at
        if elapsed < delay_seconds:
            time.sleep(delay_seconds - elapsed)
    query = urllib.parse.urlencode({"cveId": cve_id})
    url = f"https://services.nvd.nist.gov/rest/json/cves/2.0?{query}"
    body, status, _headers = _fetch_bytes(url, timeout=timeout)
    parsed = _parse_nvd_response(body, cve_id)
    return parsed, time.monotonic(), _sha256(body)


def _case_result(
    protocol_item: dict[str, Any],
    kev_entry: dict[str, Any] | None,
    cve_record: dict[str, Any],
    cve_record_summary: dict[str, Any],
    nvd_result: dict[str, Any],
    nvd_response_sha256: str,
) -> dict[str, Any]:
    cve_id = protocol_item["cve_id"]
    record_metrics = _extract_cve_record_metrics(cve_record)
    nvd_score = nvd_result.get("nvd_primary_score")
    other_scores = list(nvd_result.get("other_cvss_v31") or [])
    all_source_scores = other_scores + [
        {
            "source": metric["source"],
            "type": "CVE_RECORD_CNA_OR_ADP",
            "base_score": metric["base_score"],
            "vector": metric.get("vector"),
            "severity": metric.get("severity"),
        }
        for metric in record_metrics
    ]
    disagreement_groups: dict[tuple[float, str | None], set[str]] = {}
    if nvd_score is not None:
        for metric in all_source_scores:
            score = round(float(metric["base_score"]), 1)
            if score != round(float(nvd_score), 1):
                key = (score, metric.get("vector"))
                disagreement_groups.setdefault(key, set()).add(str(metric["source"]))
    disagreements = [
        {
            "base_score": score,
            "vector": vector,
            "sources": sorted(sources),
        }
        for (score, vector), sources in sorted(disagreement_groups.items(), key=lambda item: str(item[0]))
    ]
    kev_summary = None
    if kev_entry is not None:
        kev_summary = {
            "member": True,
            "date_added": kev_entry.get("dateAdded"),
            "due_date": kev_entry.get("dueDate"),
            "known_ransomware_campaign_use": kev_entry.get("knownRansomwareCampaignUse"),
            "forensic_triage": kev_entry.get("forensicTriage"),
            "vendor_project": kev_entry.get("vendorProject"),
            "product": kev_entry.get("product"),
        }
    expected_score = protocol_item.get("observed_nvd_cvss_v31_primary")
    expected_match = None if expected_score is None or nvd_score is None else round(float(expected_score), 1) == round(float(nvd_score), 1)
    return {
        "cve_id": cve_id,
        "expected_kev_member": protocol_item["kev_member"],
        "cisa_kev": kev_summary or {"member": False},
        "cve_record": {
            "url": cve_record_summary["url"],
            "git_blob_sha1": cve_record_summary["git_blob_sha1"],
            "sha256": cve_record_summary["sha256"],
            "date_published": cve_record_summary["date_published"],
            "date_updated": cve_record_summary["date_updated"],
            "assigner": cve_record_summary["assigner"],
        },
        "nvd": {
            **nvd_result,
            "response_sha256": nvd_response_sha256,
            "observed_control_score": expected_score,
            "observed_control_score_matches": expected_match,
            "source_disagreements": disagreements,
            "source_disagreement_count": len(disagreements),
        },
        "cve_record_cvss_v31_sources": record_metrics,
        "telegraph_reference_projection": (
            {
                "intent_name": "VULNERABILITY_TRIAGE_GENERAL",
                "request": {"cve_id": cve_id},
                "reference": {"cvss_base_score": nvd_score},
                "reference_source": "NVD primary CVSS v3.1",
                "is_provider_response": False,
            }
            if nvd_score is not None
            else None
        ),
    }


def run_audit(
    protocol: dict[str, Any],
    *,
    timeout: float = DEFAULT_TIMEOUT,
    delay_seconds: float | None = None,
) -> dict[str, Any]:
    if timeout <= 0:
        raise AuditError("timeout must be positive")
    nvd_config = protocol["frozen_sources"]["nvd"]
    delay = float(nvd_config["unauthenticated_pacing_seconds"] if delay_seconds is None else delay_seconds)
    if delay < 6.0:
        raise AuditError("NVD unauthenticated pacing must be at least 6 seconds")

    disjointness = _check_base_corpus(protocol)
    kev_by_id, kev_source = _fetch_cisa_snapshot(protocol, timeout)
    cve_records, cve_record_summaries = _verify_cve_records(protocol, timeout)
    cve_summaries = {item["cve_id"]: item for item in cve_record_summaries}

    cases: list[dict[str, Any]] = []
    last_request_at: float | None = None
    for item in protocol["cohort"]:
        cve_id = item["cve_id"]
        kev_entry = kev_by_id.get(cve_id)
        expected_kev = bool(item["kev_member"])
        if (kev_entry is not None) != expected_kev:
            raise AuditError(f"CISA KEV membership mismatch for {cve_id}")
        if expected_kev and kev_entry.get("dateAdded") != item["kev_date_added"]:
            raise AuditError(f"CISA KEV dateAdded mismatch for {cve_id}")

        nvd_result, last_request_at, nvd_hash = _fetch_nvd_case(
            cve_id,
            timeout=timeout,
            delay_seconds=delay,
            last_request_at=last_request_at,
        )
        cases.append(
            _case_result(
                item,
                kev_entry,
                cve_records[cve_id],
                cve_summaries[cve_id],
                nvd_result,
                nvd_hash,
            )
        )

    nvd_available = sum(case["nvd"]["state"] == "NVD_PRIMARY_AVAILABLE" for case in cases)
    nvd_missing = sum(case["nvd"]["state"] == "NVD_PRIMARY_NOT_PROVIDED" for case in cases)
    nvd_ambiguous = sum(case["nvd"]["state"] == "NVD_PRIMARY_AMBIGUOUS" for case in cases)
    nvd_not_found = sum(case["nvd"]["state"] == "NVD_RECORD_NOT_FOUND" for case in cases)
    disagreement_cases = sum(case["nvd"]["source_disagreement_count"] > 0 for case in cases)
    controls = [case for case in cases if case["nvd"]["observed_control_score"] is not None]
    control_matches = sum(case["nvd"]["observed_control_score_matches"] is True for case in controls)
    control_mismatches = sum(case["nvd"]["observed_control_score_matches"] is False for case in controls)
    kev_count = sum(case["cisa_kev"]["member"] for case in cases)
    kev_cases = [case for case in cases if case["cisa_kev"]["member"]]
    non_kev_cases = [case for case in cases if not case["cisa_kev"]["member"]]
    kev_nvd_available = sum(case["nvd"]["state"] == "NVD_PRIMARY_AVAILABLE" for case in kev_cases)
    non_kev_nvd_available = sum(case["nvd"]["state"] == "NVD_PRIMARY_AVAILABLE" for case in non_kev_cases)
    non_nvd_only_cases = sum(
        case["nvd"]["state"] == "NVD_PRIMARY_NOT_PROVIDED"
        and bool(case["nvd"]["other_cvss_v31"] or case["cve_record_cvss_v31_sources"])
        for case in cases
    )
    summary = {
        "cohort_size": len(cases),
        "kev_members": kev_count,
        "non_kev_controls": len(cases) - kev_count,
        "cveproject_records_authenticated": len(cve_record_summaries),
        "nvd_records_returned": len(cases) - nvd_not_found,
        "nvd_primary_cvss_v31_available": nvd_available,
        "nvd_primary_cvss_v31_not_provided": nvd_missing,
        "nvd_primary_cvss_v31_ambiguous": nvd_ambiguous,
        "nvd_record_not_found": nvd_not_found,
        "kev_nvd_primary_available": kev_nvd_available,
        "kev_nvd_primary_coverage_fraction": kev_nvd_available / len(kev_cases),
        "non_kev_nvd_primary_available": non_kev_nvd_available,
        "non_kev_nvd_primary_coverage_fraction": non_kev_nvd_available / len(non_kev_cases),
        "cases_with_alternative_cvss_but_no_nvd_primary": non_nvd_only_cases,
        "cases_with_nvd_vs_other_source_score_disagreement": disagreement_cases,
        "preobserved_nvd_control_scores": len(controls),
        "preobserved_nvd_control_scores_matching": control_matches,
        "preobserved_nvd_control_scores_mismatching": control_mismatches,
        "telegraph_reference_projection_coverage": nvd_available,
        "telegraph_reference_projection_coverage_fraction": nvd_available / len(cases),
    }
    return {
        "status": "PHASE5DG_SOURCE_AUDIT_COMPLETED",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "protocol": protocol["protocol"],
        "protocol_version": protocol["protocol_version"],
        "base_commit": protocol["base_commit"],
        "source_disjointness": disjointness,
        "sources": {
            "cisa_kev": kev_source,
            "cve_list": {
                "repository": protocol["frozen_sources"]["cve_list"]["repository"],
                "commit": protocol["frozen_sources"]["cve_list"]["commit"],
                "records": cve_record_summaries,
            },
            "nvd": {
                "api": nvd_config["api"],
                "api_version": nvd_config["api_version"],
                "unauthenticated_pacing_seconds": delay,
                "api_key_used": False,
                "metric_selection": nvd_config["metric_selection"],
            },
        },
        "summary": summary,
        "cases": cases,
        "decision": "SOURCE_AUDIT_COMPLETE_PROVIDER_BENCHMARK_BLOCKED",
        "reasons": [
            "No authentic same-input Telegraph provider responses were collected; the /ask endpoint was not called.",
            "This cohort can establish source availability, source attribution, CISA KEV membership and live Intent projection coverage only.",
            "No false-acceptance, false-rejection, provider-accuracy or model-improvement metric is estimable from this source-only replay.",
            "The live Intent response schema does not carry score-source provenance, KEV status or asset criticality.",
        ],
        "safety": {
            "telegraph_ask_called": False,
            "payment_or_purchase": False,
            "wallet_or_signature": False,
            "external_write": False,
            "raw_cve_descriptions_committed": False,
            "raw_nvd_responses_committed": False,
            "raw_kev_feed_uploaded": False,
            "candidate_inference": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument("--nvd-delay", type=float, default=None)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        protocol = _load_protocol(args.protocol)
        report = run_audit(
            protocol,
            timeout=args.timeout,
            delay_seconds=args.nvd_delay,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (AuditError, OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Phase5DG failed closed: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({"status": report["status"], "summary": report["summary"], "decision": report["decision"]}, indent=2, sort_keys=True))
    print(f"Report: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
