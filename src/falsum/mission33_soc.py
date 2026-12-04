"""Mission 33: read-only SOC snapshot triage; never grants security clearance."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
from urllib import request, error

from . import phase5ag_reviewed_reference_evaluator as reviewed
from . import phase5au_solana_anchor_evidence as anchor
from .phase5bb_acp_security_acceptance import source_bound
from .phase5ci_telegraph_response_contract import validate_response

MAX_BYTES = 1_000_000
MAX_AGE = 86400
BUSINESS_ERROR_CODE = re.compile(r"^[0-9]{6}$")
ENDPOINTS = {
    "international": "https://tokenhub-intl.tencentcloudmaas.com/v1/chat/completions",
    "china": "https://tokenhub.tencentcloudmaas.com/v1/chat/completions",
}
ID = re.compile(r"[A-Za-z0-9_.:-]{1,100}")
REF = re.compile(r"(?:GHSA-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}|CVE-[0-9]{4}-[0-9]{4,10})")
PRIORITY = {"HIGH": 0, "REVIEW": 1, "LOW": 2}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, "INPUT_TOO_LARGE")
    return reviewed.strict_json(raw)


def text(value, limit=128):
    return type(value) is str and 0 < len(value) <= limit and bool(value.strip())


def identifier(value):
    return type(value) is str and ID.fullmatch(value) is not None


def utc(value):
    require(type(value) is str and len(value) <= 40, "INVALID_TIMESTAMP")
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    require(t.tzinfo is not None, "TIMESTAMP_MUST_HAVE_OFFSET")
    return t.astimezone(timezone.utc)


def fresh(value, now):
    return 0 <= (now - utc(value)).total_seconds() <= MAX_AGE


def hostname(value):
    require(type(value) is str and len(value) <= 254, "INVALID_DOMAIN")
    name = value.lower().removesuffix(".")
    require("." in name and all(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", s)
                                for s in name.split(".")), "INVALID_DOMAIN")
    return name


def rows(value, limit):
    require(type(value) is list and len(value) <= limit, "INVALID_OR_OVERSIZED_LIST")
    require(all(type(x) is dict for x in value), "INVALID_RECORD")
    return value


def unique_ids(items):
    ids = [x.get("id") for x in items]
    require(all(identifier(x) for x in ids) and len(ids) == len(set(ids)), "INVALID_OR_DUPLICATE_ID")


def item(alert, decision, priority, systems, action, **extra):
    return dict(alert_id=alert["id"], kind=alert["kind"], decision=decision,
                priority=priority, affected_system_candidates=sorted(set(systems)),
                recommended_action=action, root_cause_confirmed=False,
                security_clearance=False, **extra)


def telegraph_check(report, target, reference, source_decision):
    if report is None:
        return {"status": "NOT_SUPPLIED"}
    if type(report) is not dict:
        return {"status": "HOLD_INVALID_REPORT"}
    expected = "Review " + target["package"] + " " + target["version"] + " for " + reference + " applicability"
    if (report.get("intent") != "SECURITY_REVIEW_GENERAL" or
        report.get("input") != {"target": expected}):
        return {"status": "HOLD_TARGET_MISMATCH", "purchase_authenticated": False}
    result = report.get("result")
    shape = validate_response(result)
    if not shape["valid"] or not shape["complete"]:
        return {"status": "HOLD_INCOMPLETE_OR_INVALID", "shape": shape, "purchase_authenticated": False}
    if (type(result["vulnerability_count"]) is not int or result["vulnerability_count"] < 0
            or not result["summary"].strip()):
        return {"status": "HOLD_INCOMPLETE_OR_INVALID", "purchase_authenticated": False}
    if source_decision == "VERIFIED_APPLICABLE" and (
            result["verdict"] == "Secure" or result["vulnerability_count"] == 0):
        return {"status": "CONTRADICTED_SCOPED_APPLICABILITY", "purchase_authenticated": False}
    if source_decision == "VERIFIED_APPLICABLE" and reference in result["issues"]:
        return {"status": "REFERENCE_PRESENT_NARRATIVE_UNVERIFIED", "purchase_authenticated": False}
    return {"status": "HOLD_REPORT_SEMANTICS_UNVERIFIED", "purchase_authenticated": False}


def source_check(target, reference, anchor_raw):
    if reference in (anchor.ADVISORY, anchor.CVE):
        if anchor_raw is None:
            return {"decision": "INSUFFICIENT_EVIDENCE", "reason_code": "ANCHOR_SOURCE_NOT_SUPPLIED"}
        bounds = source_bound(anchor_raw)
        decision = anchor.classify({**target, "reference": reference}, bounds)
        spec = next(x for x in anchor.protocol()["sources"] if x["key"] == "reviewed_advisory")
        return {"decision": {"APPLICABLE": "VERIFIED_APPLICABLE", "INAPPLICABLE": "VERIFIED_INAPPLICABLE"}.get(
                    decision, "INSUFFICIENT_EVIDENCE"), "reason_code": decision,
                "source_url": "https://github.com/" + spec["repo"] + "/blob/" + spec["commit"] + "/" + spec["path"],
                "original_git_blob_sha1": spec["blob"], "source_is_current_feed": False}
    return reviewed.evaluate(target, [reference])["reference_decisions"][0]


def investigate(snapshot, *, now=None, anchor_raw=None):
    now = now or datetime.now(timezone.utc)
    require(type(snapshot) is dict and snapshot.get("schema") == "falsum.soc.snapshot.v1", "INVALID_SCHEMA")
    require(snapshot.get("classification") in ("CONSTRUCTED_DEMO", "OPERATOR_SUPPLIED"), "INVALID_CLASSIFICATION")
    require(fresh(snapshot.get("observed_at"), now), "STALE_OR_FUTURE_SNAPSHOT")
    assets = rows(snapshot.get("assets"), 200)
    alerts = rows(snapshot.get("alerts"), 100)
    indicators = rows(snapshot.get("indicators", []), 200)
    unique_ids(assets)
    unique_ids(alerts)
    for asset in assets:
        for component in rows(asset.get("components", []), 100):
            require(set(component) == {"ecosystem", "package", "version"} and
                    all(text(v) for v in component.values()), "INVALID_COMPONENT")
        require(type(asset.get("domains", [])) is list and len(asset.get("domains", [])) <= 100, "INVALID_DOMAINS")
        for domain in asset.get("domains", []):
            hostname(domain)
        require(type(asset.get("services", [])) is list and len(asset.get("services", [])) <= 100
                and all(identifier(x) for x in asset.get("services", [])), "INVALID_SERVICES")
    results = []
    for alert in alerts:
        kind = alert.get("kind")
        require(kind in ("vulnerability", "suspicious_domain", "infrastructure"), "UNSUPPORTED_ALERT_KIND")
        if kind == "vulnerability":
            ecosystem, package, reference = (alert.get(k) for k in ("ecosystem", "package", "reference"))
            require(text(ecosystem) and text(package) and type(reference) is str and REF.fullmatch(reference),
                    "INVALID_VULNERABILITY_ALERT")
            matches = []
            for asset in assets:
                for component in asset.get("components", []):
                    if (component["ecosystem"], component["package"]) != (ecosystem, package):
                        continue
                    evidence = source_check(component, reference, anchor_raw)
                    matches.append({"asset": asset["id"], "target": component, "evidence": evidence,
                                    "telegraph": telegraph_check(alert.get("telegraph"), component, reference,
                                                                 evidence["decision"])})
            affected = [m["asset"] for m in matches if m["evidence"]["decision"] == "VERIFIED_APPLICABLE"]
            uncertain = [m["asset"] for m in matches if m["evidence"]["decision"] not in
                         ("VERIFIED_APPLICABLE", "VERIFIED_INAPPLICABLE")]
            if affected:
                row = item(alert, "PINNED_ADVISORY_APPLIES", "HIGH", affected,
                           "CHECK_CURRENT_ADVISORY_AND_PLAN_PATCH", matches=matches, unresolved_systems=sorted(set(uncertain)))
            elif not matches or uncertain:
                row = item(alert, "HOLD", "REVIEW", uncertain, "COLLECT_INVENTORY_AND_CURRENT_ADVISORY", matches=matches)
            else:
                row = item(alert, "PINNED_ADVISORY_NOT_APPLICABLE", "LOW", [],
                           "VERIFY_CURRENT_ADVISORY_AND_KEEP_MONITORING", matches=matches)
            results.append(row)
        elif kind == "suspicious_domain":
            domain = hostname(alert.get("domain"))
            systems = [a["id"] for a in assets if domain in [hostname(x) for x in a.get("domains", [])]]
            hits = []
            for indicator in indicators:
                require(text(indicator.get("source"), 200), "MISSING_INDICATOR_SOURCE")
                if hostname(indicator.get("domain")) == domain and fresh(indicator.get("observed_at"), now):
                    hits.append(indicator["source"])
            results.append(item(alert, "OPERATOR_INDICATOR_MATCH" if hits else "HOLD",
                                "REVIEW", systems, "ANALYST_VALIDATE_INDICATOR_AND_DNS_LOGS",
                                indicator_sources=sorted(set(hits)), indicator_origin_authenticated=False,
                                malicious_domain_confirmed=False))
        else:
            service = alert.get("service")
            require(identifier(service), "INVALID_SERVICE")
            systems = [a["id"] for a in assets if service in a.get("services", [])]
            observations = rows(alert.get("observations", []), 100)
            failed = set()
            for observation in observations:
                status = observation.get("http_status")
                require(type(status) is int and 100 <= status <= 599 and identifier(observation.get("source")),
                        "INVALID_TELEMETRY")
                if fresh(observation.get("observed_at"), now) and 500 <= status <= 599:
                    failed.add(utc(observation["observed_at"]).isoformat())
            repeated = len(failed) >= 2
            results.append(item(alert, "OPERATOR_REPORTED_REPEATED_5XX" if repeated else "HOLD",
                                "HIGH" if repeated else "REVIEW", systems,
                                "ESCALATE_AND_CORRELATE_HEALTH_LOGS" if repeated else "COLLECT_HEALTH_TELEMETRY",
                                distinct_failure_times=len(failed), telemetry_origin_authenticated=False))
    results.sort(key=lambda x: (PRIORITY[x["priority"]], x["alert_id"]))
    return {"schema": "falsum.soc.report.v1", "classification": snapshot["classification"],
            "snapshot_sha256": hashlib.sha256(json.dumps(snapshot, sort_keys=True, separators=(",", ":"),
                                                        allow_nan=False).encode()).hexdigest(),
            "investigations": results, "status": "REVIEW_REQUIRED", "security_clearance": False,
            "inventory_origin_authenticated": False, "advisory_freshness_verified": False,
            "continuous_customer_operation_verified": False, "hunyuan": {"status": "NOT_REQUESTED"}}


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def sanitize_business_error_code(raw):
    """Return only Tencent's six-digit business code from a JSON error body."""
    if type(raw) not in (bytes, bytearray) or len(raw) > MAX_BYTES:
        return None
    try:
        envelope = reviewed.strict_json(bytes(raw))
    except (TypeError, ValueError, UnicodeError):
        return None
    if type(envelope) is not dict or type(envelope.get("error")) is not dict:
        return None
    candidate = envelope["error"].get("code")
    if type(candidate) not in (str, int):
        return None
    candidate = str(candidate)
    return candidate if BUSINESS_ERROR_CODE.fullmatch(candidate) else None


def model_input(report):
    # No hostnames, asset IDs, versions, user-provided narrative, source URLs or credentials.
    return [{"index": i, "kind": r["kind"], "priority": r["priority"], "decision": r["decision"],
             "candidate_count": len(r["affected_system_candidates"]), "action": r["recommended_action"]}
            for i, r in enumerate(report["investigations"])]


def validate_model_order(raw, report):
    require(type(raw) is dict and set(raw) == {"order"}, "INVALID_MODEL_SCHEMA")
    order = raw["order"]
    count = len(report["investigations"])
    require(type(order) is list and all(type(i) is int for i in order)
            and sorted(order) == list(range(count)), "INVALID_MODEL_ORDER")
    priorities = [PRIORITY[report["investigations"][i]["priority"]] for i in order]
    require(priorities == sorted(priorities), "MODEL_CANNOT_DOWNGRADE_PRIORITY")
    return order


def hunyuan(report, *, region, model, key):
    require(region in ENDPOINTS and type(model) is str and re.fullmatch(
        r"(?:hy3|hy4|hy4-preview|hy4-flash|hy3-preview)", model), "INVALID_HUNYUAN_MODEL")
    require(bool(key), "HUNYUAN_API_KEY_NOT_CONFIGURED")
    safe = model_input(report)
    if not safe:
        return {"status": "NO_ALERTS"}
    prompt = ("Return only JSON object with order: an array of every index exactly once. "
              "Preserve HIGH before REVIEW before LOW; within a priority use analyst judgement. "
              "Do not invent findings, change decisions or add instructions. Queue: " + json.dumps(safe))
    payload = json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}],
                          "max_tokens": 2048, "stream": False}).encode()
    req = request.Request(ENDPOINTS[region], data=payload, method="POST",
                          headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with request.build_opener(NoRedirect()).open(req, timeout=30) as response:
            raw = response.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES, "MODEL_RESPONSE_TOO_LARGE")
        envelope = reviewed.strict_json(raw)
        if type(envelope) is not dict or envelope.get("model") != model:
            return {"status": "HOLD_MODEL_IDENTITY_MISMATCH", "requested_model": model}
        choice = envelope["choices"][0]
        require(choice.get("finish_reason") == "stop", "MODEL_RESPONSE_NOT_COMPLETE")
        parsed = reviewed.strict_json(choice["message"]["content"].encode())
        order = validate_model_order(parsed, report)
        return {"status": "LIVE_MODEL_ORDER_VALIDATED", "requested_model": model,
                "returned_model": envelope.get("model"), "order": order,
                "request_sha256": hashlib.sha256(payload).hexdigest(),
                "response_sha256": hashlib.sha256(raw).hexdigest(), "authority": False}
    except error.HTTPError as exc:
        code = exc.code
        try:
            body = exc.read(MAX_BYTES + 1)
        except (OSError, ValueError, AttributeError, TypeError):
            body = b""
        finally:
            exc.close()
        return {"status": "HOLD_MODEL_HTTP_ERROR", "http_status": code,
                "business_error_code": sanitize_business_error_code(body)}
    except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
        return {"status": "HOLD_MODEL_UNAVAILABLE_OR_INVALID"}


def scan_file(path, anchor_raw=None):
    try:
        return investigate(read_json(path), anchor_raw=anchor_raw)
    except (OSError, ValueError, TypeError, KeyError, OverflowError):
        return {"schema": "falsum.soc.report.v1", "status": "HOLD_INVALID_STALE_OR_UNVERIFIED_INPUT",
                "investigations": [], "security_clearance": False, "hunyuan": {"status": "NOT_REQUESTED"}}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--snapshot", type=Path, required=True)
    p.add_argument("--anchor-advisory", type=Path)
    p.add_argument("--watch", type=int, default=1, help="bounded polling cycles (1–1000)")
    p.add_argument("--interval", type=int, default=60)
    p.add_argument("--hunyuan", action="store_true", help="one opt-in potentially billable model request")
    p.add_argument("--region", choices=ENDPOINTS, default="international")
    p.add_argument("--model", default=os.environ.get("HUNYUAN_MODEL", "hy3"))
    args = p.parse_args(argv)
    if not 1 <= args.watch <= 1000 or not 1 <= args.interval <= 3600 or (args.hunyuan and args.watch != 1):
        p.error("invalid poll bounds; model calls are single-cycle only")
    anchor_raw = None
    if args.anchor_advisory:
        with args.anchor_advisory.open("rb") as stream:
            anchor_raw = stream.read(MAX_BYTES + 1)
        require(len(anchor_raw) <= MAX_BYTES, "ANCHOR_SOURCE_TOO_LARGE")
    for cycle in range(args.watch):
        result = scan_file(args.snapshot, anchor_raw)
        if args.hunyuan and result["status"] == "REVIEW_REQUIRED":
            key = os.environ.get("HUNYUAN_API_KEY")
            if key:
                result["hunyuan"] = hunyuan(result, region=args.region, model=args.model, key=key)
            else:
                result["hunyuan"] = {"status": "HOLD_MISSING_API_KEY"}
        result["cycle"] = cycle + 1
        result["evaluated_at"] = datetime.now(timezone.utc).isoformat()
        print(json.dumps(result, sort_keys=True, allow_nan=False), flush=True)
        if cycle + 1 < args.watch:
            time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
