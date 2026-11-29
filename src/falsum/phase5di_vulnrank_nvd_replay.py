"""Exact-source replay of VulnRank's CVSS-to-Telegraph field mapping.

The script re-fetches NVD response bodies whose hashes were frozen by Phase5DG,
verifies the pinned CVE/KEV sources and executes only selected functions from a
pinned public VulnRank commit. It never calls VulnRank's endpoint or Telegraph.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
from types import SimpleNamespace
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DEFAULT_PROTOCOL = Path("data/phase5di-vulnrank-nvd-response-protocol.json")
NVD_TIMEOUT = 30.0
SOURCE_TIMEOUT = 30.0
MAX_RESPONSE_BYTES = 12_000_000
RETRYABLE_HTTP = {403, 429, 500, 502, 503, 504}
USER_AGENT = "FALSUM-Phase5DI/1.0 (+https://github.com/Iniwura/falsum)"


class ReplayError(RuntimeError):
    """Raised when a frozen source or pinned implementation cannot be verified."""


def _sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _git_blob_sha1(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def _json_object(raw: bytes, label: str) -> dict[str, Any]:
    try:
        value = json.loads(raw.decode("utf-8", "strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ReplayError(f"{label} is not strict UTF-8 JSON: {type(exc).__name__}") from exc
    if not isinstance(value, dict):
        raise ReplayError(f"{label} root is not an object")
    return value


def _retry_delay(value: str | None, attempt: int, status: int) -> float:
    if value:
        try:
            return max(0.0, float(value))
        except ValueError:
            try:
                when = parsedate_to_datetime(value)
                if when.tzinfo is None:
                    when = when.replace(tzinfo=timezone.utc)
                return max(0.0, (when - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass
    if status in {403, 429}:
        return 30.0
    return min(60.0, 2.0 ** (attempt + 1))


def _fetch_bytes(url: str, *, timeout: float) -> tuple[bytes, int]:
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    for attempt in range(5):
        try:
            with urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise ReplayError(f"unexpected HTTP status {response.status}")
                raw = response.read(MAX_RESPONSE_BYTES + 1)
                if not raw or len(raw) > MAX_RESPONSE_BYTES:
                    raise ReplayError("empty or oversized source response")
                return raw, int(response.status)
        except HTTPError as exc:
            if exc.code not in RETRYABLE_HTTP or attempt == 4:
                raise ReplayError(f"source GET returned HTTP {exc.code}") from None
            time.sleep(_retry_delay(exc.headers.get("Retry-After"), attempt, exc.code))
        except (URLError, TimeoutError, OSError) as exc:
            if attempt == 4:
                raise ReplayError(f"source GET failed: {type(exc).__name__}") from None
            time.sleep(min(30.0, 2.0 ** attempt))
    raise ReplayError("source GET exhausted retries")


def _load_protocol(path: Path) -> dict[str, Any]:
    protocol = _json_object(path.read_bytes(), str(path))
    if protocol.get("protocol_version") != 1:
        raise ReplayError("unsupported Phase5DI protocol version")
    cases = protocol.get("cohort")
    if not isinstance(cases, list) or len(cases) != 15:
        raise ReplayError("the frozen cohort must contain exactly 15 cases")
    ids = [case.get("cve_id") for case in cases if isinstance(case, dict)]
    if len(ids) != 15 or len(set(ids)) != 15:
        raise ReplayError("the frozen cohort must contain 15 unique CVE IDs")
    for case in cases:
        if not re.fullmatch(r"CVE-\d{4}-\d{4,19}", case.get("cve_id", "")):
            raise ReplayError("the frozen cohort contains an invalid CVE ID")
        if not re.fullmatch(r"[0-9a-f]{64}", case["nvd_sha256"]):
            raise ReplayError("the frozen cohort contains an invalid NVD digest")
        if not re.fullmatch(r"[0-9a-f]{40}", case["cve_blob"]):
            raise ReplayError("the frozen cohort contains an invalid CVE blob identity")
        if type(case.get("primary_count")) is not int or case["primary_count"] not in (0, 1):
            raise ReplayError("the frozen cohort contains an unsupported primary count")
    if sum(case["primary_count"] == 1 for case in cases) != 5:
        raise ReplayError("the frozen source cohort no longer has five primary controls")
    if sum(case["primary_count"] == 0 for case in cases) != 10:
        raise ReplayError("the frozen source cohort no longer has ten no-primary cases")
    return protocol


def _verify_cisa(protocol: dict[str, Any]) -> dict[str, Any]:
    source = protocol["sources"]["cisa_kev"]
    url = (
        "https://raw.githubusercontent.com/CISAGov/kev-data/"
        f"{source['commit']}/{source['path']}"
    )
    raw, status = _fetch_bytes(url, timeout=SOURCE_TIMEOUT)
    blob = _git_blob_sha1(raw)
    if blob != source["git_blob_sha1"]:
        raise ReplayError(f"CISA KEV blob mismatch: expected {source['git_blob_sha1']}, got {blob}")
    payload = _json_object(raw, "CISA KEV snapshot")
    entries = payload.get("vulnerabilities")
    if (
        not isinstance(entries, list)
        or payload.get("catalogVersion") != source["catalog_version"]
        or payload.get("dateReleased") != source["date_released"]
        or payload.get("count") != source["declared_count"]
        or len(entries) != source["declared_count"]
    ):
        raise ReplayError("CISA KEV snapshot metadata differs from the frozen protocol")
    by_id: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("cveID"), str):
            raise ReplayError("CISA KEV snapshot contains a malformed entry")
        if entry["cveID"] in by_id:
            raise ReplayError("CISA KEV snapshot contains a duplicate CVE ID")
        by_id[entry["cveID"]] = entry
    for case in protocol["cohort"]:
        entry = by_id.get(case["cve_id"])
        if (entry is not None) != case["kev"]:
            raise ReplayError(f"CISA KEV membership changed for {case['cve_id']}")
    return {
        "http_status": status,
        "git_blob_sha1": blob,
        "catalog_version": payload["catalogVersion"],
        "date_released": payload["dateReleased"],
        "record_count": len(entries),
        "cohort_kev_members": sum(case["kev"] for case in protocol["cohort"]),
        "cohort_non_kev_controls": sum(not case["kev"] for case in protocol["cohort"]),
    }


def _verify_cve_record(protocol: dict[str, Any], case: dict[str, Any]) -> dict[str, Any]:
    source = protocol["sources"]["cve_list"]
    url = (
        "https://raw.githubusercontent.com/CVEProject/cvelistV5/"
        f"{source['commit']}/{case['cve_path']}"
    )
    raw, status = _fetch_bytes(url, timeout=SOURCE_TIMEOUT)
    blob = _git_blob_sha1(raw)
    if blob != case["cve_blob"]:
        raise ReplayError(f"CVE List blob mismatch for {case['cve_id']}")
    record = _json_object(raw, f"CVE List record {case['cve_id']}")
    metadata = record.get("cveMetadata")
    if (
        not isinstance(metadata, dict)
        or metadata.get("cveId") != case["cve_id"]
        or metadata.get("state") != "PUBLISHED"
    ):
        raise ReplayError(f"CVE List record identity/state mismatch for {case['cve_id']}")
    return {"http_status": status, "git_blob_sha1": blob}


def _raw_nvd_metrics(cve: dict[str, Any], case: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    entries = ((cve.get("metrics") or {}).get("cvssMetricV31") or [])
    if not isinstance(entries, list):
        raise ReplayError(f"NVD v3.1 metrics malformed for {case['cve_id']}")
    primary: list[dict[str, Any]] = []
    other: list[dict[str, Any]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ReplayError(f"NVD metric entry malformed for {case['cve_id']}")
        cvss = entry.get("cvssData")
        if not isinstance(cvss, dict) or cvss.get("version") != "3.1":
            raise ReplayError(f"NVD metric data malformed for {case['cve_id']}")
        score = cvss.get("baseScore")
        if not isinstance(score, (int, float)) or not 0 <= score <= 10:
            raise ReplayError(f"NVD metric score malformed for {case['cve_id']}")
        metric = {
            "score": float(score),
            "source": entry.get("source"),
            "type": entry.get("type"),
        }
        if metric["source"] == "nvd@nist.gov" and metric["type"] == "Primary":
            primary.append(metric)
        else:
            other.append(metric)
    expected_other = sorted(
        ({"score": float(item["score"]), "source": item["source"], "type": item["type"]} for item in case["other"]),
        key=lambda item: (item["source"], item["type"], item["score"]),
    )
    observed_other = sorted(other, key=lambda item: (item["source"], item["type"], item["score"]))
    if len(primary) != case["primary_count"]:
        raise ReplayError(f"NVD primary count mismatch for {case['cve_id']}")
    if len(primary) == 1 and primary[0]["score"] != float(case["primary_score"]):
        raise ReplayError(f"NVD primary score mismatch for {case['cve_id']}")
    if observed_other != expected_other:
        raise ReplayError(f"NVD secondary/CNA metric roster mismatch for {case['cve_id']}")
    return primary, other


def _extract_functions(
    source_path: Path,
    names: set[str],
    extra_globals: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tree = ast.parse(source_path.read_text(encoding="utf-8"), filename=str(source_path))
    selected = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names
    ]
    found = {node.name for node in selected}
    missing = names - found
    if missing:
        raise ReplayError(f"pinned source is missing functions: {sorted(missing)}")
    module = ast.Module(
        body=[
            ast.ImportFrom(module="__future__", names=[ast.alias(name="annotations")], level=0),
            *selected,
        ],
        type_ignores=[],
    )
    ast.fix_missing_locations(module)
    namespace: dict[str, Any] = {"Any": Any}
    if extra_globals:
        namespace.update(extra_globals)
    exec(compile(module, str(source_path), "exec"), namespace)
    return namespace


def _verify_provider(repository: Path, protocol: dict[str, Any]) -> dict[str, Any]:
    provider = protocol["external_provider"]
    commit = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repository,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if commit != provider["commit"]:
        raise ReplayError(f"VulnRank commit mismatch: expected {provider['commit']}, got {commit}")
    expected = {
        "README.md": provider["readme_blob_sha1"],
        provider["manifest_path"]: provider["manifest_blob_sha1"],
        **provider["source_files"],
    }
    for relative, wanted in expected.items():
        actual = _git_blob_sha1((repository / relative).read_bytes())
        if actual != wanted:
            raise ReplayError(f"VulnRank source blob mismatch for {relative}")
    manifest = (repository / provider["manifest_path"]).read_text(encoding="utf-8")
    marker = "intent_mapping:\n  VULNERABILITY_TRIAGE_GENERAL:"
    if marker not in manifest:
        raise ReplayError("pinned VulnRank manifest no longer has the frozen Intent mapping")
    mapping_tail = manifest.split(marker, 1)[1]
    next_intent = re.search(r"\n  [A-Z][A-Z0-9_]+:\n", mapping_tail)
    mapping = mapping_tail[: next_intent.start()] if next_intent else mapping_tail
    if "cvss_base_score" not in mapping or "cvss_is_nvd_primary" in mapping:
        raise ReplayError("pinned VulnRank manifest mapping changed")
    triage = (repository / "app" / "triage.py").read_text(encoding="utf-8")
    required = (
        'cvss_val, cvss_ver, cvss_vec = sel["score"], sel["version"], sel["vector"]',
        'authoritative = sel["authoritative"]',
        '"score": cvss_val',
        '"authoritative": authoritative',
    )
    if any(fragment not in triage for fragment in required):
        raise ReplayError("pinned VulnRank assessment path changed")
    return {"commit": commit, "verified_blob_count": len(expected)}


def _adapter_answer(
    adapter_functions: dict[str, Any],
    case: dict[str, Any],
    selected: dict[str, Any],
) -> dict[str, Any]:
    source_label = "NVD (primary)" if selected["authoritative"] else "NVD (secondary/CNA)"
    signals = {
        "cvss": {
            "score": selected["score"],
            "version": selected["version"],
            "severity": selected["severity"],
            "vector": selected["vector"],
            "source": source_label,
            "authoritative": selected["authoritative"],
        },
        "kev": {
            "listed": case["kev"],
            "date_added": None,
            "due_date": None,
            "known_ransomware_use": False,
        },
        "epss": {"probability": None, "percentile": None},
        "asset_context": {
            "supplied": False,
            "criticality": None,
            "exposure": None,
            "environment": None,
        },
    }
    priority = SimpleNamespace(
        rank=1,
        cve_id=case["cve_id"],
        asset_id=None,
        priority="high",
        risk_score=50.0,
        signals=signals,
        confidence_label="medium",
        evidence_coverage=0.5,
        why_ranked_here="Pinned source-code compatibility replay.",
        recommended_action="Review CVSS source provenance.",
        uncertainty=[],
        evidence=[],
    )
    response = SimpleNamespace(
        priorities=[priority],
        limitations=[],
        generated_at="2026-11-29T00:00:00Z",
        engine_version="pinned-source-reproduction",
        score_version="pinned-source-reproduction",
        source_status={},
        errors=[],
    )
    return adapter_functions["to_telegraph_answer"](response)


def _strict_primary_projection(primary: list[dict[str, Any]]) -> float | None:
    if len(primary) != 1:
        return None
    return float(primary[0]["score"])


def reproduce(repository: Path, protocol_path: Path = DEFAULT_PROTOCOL) -> dict[str, Any]:
    protocol = _load_protocol(protocol_path)
    provider_verification = _verify_provider(repository, protocol)
    nvd_functions = _extract_functions(
        repository / "app" / "sources" / "nvd.py",
        {"severity_from_score", "parse_nvd", "select_cvss"},
    )
    adapter_functions = _extract_functions(
        repository / "app" / "protocol" / "adapter.py",
        {"_asset_phrase", "_compact", "to_telegraph_answer"},
        extra_globals={
            "_CONF": {"high": 0.9, "medium": 0.65, "low": 0.35},
            "explain": SimpleNamespace(
                summary_text=lambda *args, **kwargs: "Pinned source-code compatibility replay."
            ),
        },
    )
    cisa_summary = _verify_cisa(protocol)
    cve_verified = 0
    nvd_verified = 0
    primary_cases = 0
    secondary_cases = 0
    field_mismatches = 0
    strict_coverage = 0
    case_results: list[dict[str, Any]] = []
    last_nvd_request: float | None = None
    pace = float(protocol["sources"]["nvd"]["unauthenticated_pacing_seconds"])

    for case in protocol["cohort"]:
        cve_summary = _verify_cve_record(protocol, case)
        cve_verified += 1
        if cve_summary["git_blob_sha1"] != case["cve_blob"]:
            raise ReplayError(f"CVE source identity changed for {case['cve_id']}")

        if last_nvd_request is not None:
            elapsed = time.monotonic() - last_nvd_request
            if elapsed < pace:
                time.sleep(pace - elapsed)
        query = urlencode({"cveId": case["cve_id"]})
        url = protocol["sources"]["nvd"]["api"] + "?" + query
        raw, status = _fetch_bytes(url, timeout=NVD_TIMEOUT)
        last_nvd_request = time.monotonic()
        digest = _sha256(raw)
        if digest != case["nvd_sha256"]:
            raise ReplayError(
                f"NVD response digest drift for {case['cve_id']}: "
                f"expected {case['nvd_sha256']}, got {digest}"
            )
        nvd_verified += 1
        payload = _json_object(raw, f"NVD response {case['cve_id']}")
        vulnerabilities = payload.get("vulnerabilities")
        if payload.get("totalResults") != 1 or not isinstance(vulnerabilities, list) or len(vulnerabilities) != 1:
            raise ReplayError(f"NVD result cardinality changed for {case['cve_id']}")
        cve = vulnerabilities[0].get("cve")
        if not isinstance(cve, dict) or cve.get("id") != case["cve_id"]:
            raise ReplayError(f"NVD response identity mismatch for {case['cve_id']}")
        for field, expected in (
            ("published", case["published"]),
            ("lastModified", case["last_modified"]),
            ("vulnStatus", case["vuln_status"]),
        ):
            if cve.get(field) != expected:
                raise ReplayError(f"NVD {field} changed for {case['cve_id']}")
        primary, other = _raw_nvd_metrics(cve, case)

        parsed = nvd_functions["parse_nvd"](payload, case["cve_id"])
        if parsed is None:
            raise ReplayError(f"pinned VulnRank parse_nvd rejected {case['cve_id']}")
        selected = nvd_functions["select_cvss"](parsed)
        if selected is None:
            raise ReplayError(f"pinned VulnRank select_cvss returned no score for {case['cve_id']}")
        if selected.get("version") != "3.1":
            raise ReplayError(f"pinned VulnRank selected an unexpected CVSS version for {case['cve_id']}")

        if case["primary_count"] == 1:
            if not selected.get("authoritative") or selected.get("source") != "nvd@nist.gov" or selected.get("type") != "Primary":
                raise ReplayError(f"pinned VulnRank failed to select the NVD primary for {case['cve_id']}")
            primary_cases += 1
        else:
            if selected.get("authoritative") or selected.get("type") != "Secondary":
                raise ReplayError(f"pinned VulnRank did not select a provisional metric for {case['cve_id']}")
            chosen = {
                "score": float(selected["score"]),
                "source": selected["source"],
                "type": selected["type"],
            }
            if chosen not in other:
                raise ReplayError(f"pinned VulnRank selected an unpinned metric for {case['cve_id']}")
            secondary_cases += 1

        answer = _adapter_answer(adapter_functions, case, selected)
        strict_score = _strict_primary_projection(primary)
        provider_score = answer.get("cvss_base_score")
        conforms = (
            selected.get("version") == "3.1"
            and selected.get("source") == "nvd@nist.gov"
            and selected.get("type") == "Primary"
            and selected.get("authoritative") is True
            and provider_score == strict_score
        )
        if strict_score is not None:
            strict_coverage += 1
        if not conforms:
            field_mismatches += 1
        case_results.append({
            "cve_id": case["cve_id"],
            "kev_member": case["kev"],
            "nvd_response_sha256": digest,
            "cve_record_blob_sha1": cve_summary["git_blob_sha1"],
            "nvd_primary_v31_score": strict_score,
            "nvd_secondary_v31_metric_count": len(other),
            "selected_score": float(selected["score"]),
            "selected_version": selected["version"],
            "selected_source": selected["source"],
            "selected_type": selected["type"],
            "selected_authoritative": bool(selected["authoritative"]),
            "telegraph_cvss_base_score": provider_score,
            "telegraph_cvss_is_nvd_primary": answer.get("cvss_is_nvd_primary"),
            "strict_nvd_primary_projection": strict_score,
            "declared_field_conformant": conforms,
        })

    if cve_verified != 15 or nvd_verified != 15:
        raise ReplayError("incomplete source replay")
    decision = (
        "SOURCE_BOUND_REPLAY_COMPLETE_DECLARED_FIELD_MISMATCHES_OBSERVED"
        if field_mismatches
        else "SOURCE_BOUND_REPLAY_COMPLETE_NO_DECLARED_FIELD_MISMATCH"
    )
    return {
        "schema_version": 1,
        "protocol": protocol["protocol"],
        "status": "REPLAY_COMPLETE",
        "decision": decision,
        "observed_utc": datetime.now(timezone.utc).isoformat(),
        "source_audit": protocol["upstream_source_audit"],
        "sources": {
            "cisa_kev": cisa_summary,
            "cve_list": {
                "repository": protocol["sources"]["cve_list"]["repository"],
                "commit": protocol["sources"]["cve_list"]["commit"],
                "verified_record_count": cve_verified,
            },
            "nvd": {
                "api": protocol["sources"]["nvd"]["api"],
                "api_key_used": False,
                "exact_response_digest_matches": nvd_verified,
                "response_bodies_persisted": False,
            },
            "vulnrank": {
                "repository": protocol["external_provider"]["repository"],
                "intent": protocol["external_provider"]["intent"],
                **provider_verification,
            },
        },
        "summary": {
            "cohort_size": 15,
            "nvd_primary_v31_cases": primary_cases,
            "no_nvd_primary_v31_cases": secondary_cases,
            "strict_nvd_primary_projection_coverage": strict_coverage,
            "vulnrank_non_primary_scores_emitted_in_declared_primary_field": field_mismatches,
            "vulnrank_declared_field_conformance": 15 - field_mismatches,
        },
        "cases": case_results,
        "interpretation": (
            "A non-primary/CNA score in cvss_base_score is a declared-field provenance mismatch "
            "because the pinned README and manifest describe that field as NVD primary CVSS v3.1. "
            "It is not evidence that the CNA score itself is incorrect or unsafe."
        ),
        "safety": {
            "raw_nvd_responses_persisted": False,
            "raw_cve_descriptions_persisted": False,
            "raw_kev_feed_persisted": False,
            "provider_endpoint_called": False,
            "telegraph_ask_called": False,
            "paid_call_made": False,
            "api_key_used": False,
            "wallet_or_signature_action": False,
            "external_write": False,
        },
        "limitations": protocol["non_claims"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    parser.add_argument("--repository", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.output.is_symlink() or args.output.exists():
        parser.error("output exists; refusing to overwrite previous evidence")
    try:
        report = reproduce(args.repository, args.protocol)
    except (ReplayError, OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as exc:
        report = {
            "schema_version": 1,
            "protocol": "FALSUM Phase5DI exact NVD response replay against pinned VulnRank adapter",
            "status": "SOURCE_DRIFT_OR_REPLAY_UNAVAILABLE",
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "error_type": type(exc).__name__,
            "error": str(exc)[:320],
            "raw_nvd_responses_persisted": False,
            "provider_endpoint_called": False,
            "telegraph_ask_called": False,
            "paid_call_made": False,
            "wallet_or_signature_action": False,
            "external_write": False,
        }
        exit_code = 1
    else:
        exit_code = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, sort_keys=True, allow_nan=False)
        handle.write("\n")
    summary = {
        "status": report["status"],
        "decision": report.get("decision"),
        "summary": report.get("summary"),
        "error_type": report.get("error_type"),
        "error": report.get("error"),
        "raw_nvd_responses_persisted": False,
        "provider_endpoint_called": False,
        "telegraph_ask_called": False,
        "paid_call_made": False,
        "report_file_written": str(args.output),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
