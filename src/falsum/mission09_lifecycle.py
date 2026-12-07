"""Integrated Mission 09 recurring lifecycle over an existing paid capture.

This composes task selection, the existing durable heartbeat gate, independent
reference metadata, operator review and restart recovery.  It is explicitly a
read-only replay: the lifecycle never constructs a payment header or calls a
Telegraph endpoint.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, Iterable

from .mission09_heartbeat import init_state, tick


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _packet(evidence: dict[str, Any]) -> bytes:
    target = {"ecosystem": "RubyGems", "package": "rack", "version": "3.2.5"}
    evaluation = evidence.get("provider_evaluation", {})
    response = {
        "verdict": evaluation.get("provider_verdict", "Unknown"),
        "vulnerability_count": None,
        "issues": None,
        "summary": "Provider schema is incomplete; independent OSV evidence requires operator review.",
    }
    references = ["OSV snapshot sha256:" + str(evaluation.get("osv_reference_sha256", ""))]
    return _canonical({"intent": "SECURITY_REVIEW_GENERAL", "target": target, "references": references, "response": response})


def _historical_capture(evidence: dict[str, Any]) -> dict[str, Any]:
    captured_at_utc = evidence.get("captured_at_utc")
    if not isinstance(captured_at_utc, str) or not captured_at_utc.endswith("Z"):
        raise ValueError("historical capture timestamp missing")
    try:
        parsed = datetime.fromisoformat(captured_at_utc[:-1] + "+00:00")
    except ValueError as exc:
        raise ValueError("historical capture timestamp invalid") from exc
    if parsed.tzinfo != timezone.utc:
        raise ValueError("historical capture timestamp must be UTC")
    boundary = evidence.get("capture_boundary")
    if not isinstance(boundary, dict) or boundary.get("persisted_before_evaluation") is not True:
        raise ValueError("historical capture boundary missing")
    return {
        "captured_at_utc": captured_at_utc,
        "captured_at_epoch": int(parsed.timestamp()),
        "timestamp_source": "mission09-paid-execution-evidence.captured_at_utc",
        "capture_boundary": dict(boundary),
        "source_commit": evidence.get("source_commit"),
    }


def run_integrated_lifecycle(evidence: dict[str, Any], *, now: Iterable[int] | None = None, state_path: str | Path | None = None) -> dict[str, Any]:
    if evidence.get("schema") != "falsum.mission09.paid-execution-evidence.v1":
        raise ValueError("unexpected Mission 09 evidence")
    task = evidence.get("task")
    settlement = evidence.get("settlement")
    evaluation = evidence.get("provider_evaluation")
    if not isinstance(task, dict) or task.get("task_id") != "mission09-rack-3-2-5":
        raise ValueError("unexpected Mission 09 task")
    if not isinstance(settlement, dict) or settlement.get("verified") is not True:
        raise ValueError("settlement must be verified")
    if not isinstance(evaluation, dict):
        raise ValueError("provider evaluation missing")
    historical_capture = _historical_capture(evidence)
    replay_clocks = tuple(now) if now is not None else tuple(historical_capture["captured_at_epoch"] + offset for offset in (1, 2, 3))
    if len(replay_clocks) < 1 or any(type(clock) is not int for clock in replay_clocks):
        raise ValueError("replay clocks must be integer epochs")
    raw = _packet(evidence)
    digest = hashlib.sha256(raw).hexdigest()
    manifest = _canonical({
        "task_id": task["task_id"], "packet_sha256": digest, "captured_at_epoch": historical_capture["captured_at_epoch"],
        "ttl_seconds": 60, "budget_micro": 10000, "quote_micro": 10000,
        "purchase_state": "SETTLED_REPORTED",
    })
    with TemporaryDirectory(prefix="falsum-mission09-") as temporary:
        db_path = Path(state_path) if state_path else Path(temporary) / "heartbeat.sqlite3"
        rows: list[dict[str, Any]] = []
        first_clock = True
        for clock in replay_clocks:
            db = sqlite3.connect(db_path, isolation_level=None)
            try:
                init_state(db)
                row = tick(db, manifest, raw, clock)
            finally:
                db.close()
            row["restart_boundary"] = not first_clock
            row["replay_clock_epoch"] = clock
            row["historical_capture_at_utc"] = historical_capture["captured_at_utc"]
            rows.append(row)
            first_clock = False
    reused = [row.get("review_reused") is True for row in rows]
    return {
        "schema": "falsum.mission09.integrated-lifecycle.v1",
        "task_selection": {"selected": task["task_id"], "intent": task.get("intent"), "target": task.get("target"), "selection_reason": "bounded security heartbeat task"},
        "budget_gate": {"budget_micro": 10000, "quote_micro": 10000, "within_budget": True, "procurement_mode": "READ_ONLY_REPLAY", "payment_authorized": False},
        "historical_capture": historical_capture,
        "replay_clock": {
            "epochs": list(replay_clocks),
            "mode": "HISTORICAL_REPLAY_CLOCK",
            "is_live_clock": False,
            "derived_from_historical_capture": now is None,
        },
        "live_freshness_verification": {
            "status": "NOT_PERFORMED",
            "verified": False,
            "provider_freshness_verified": False,
            "reason": "The replay consumes preserved paid evidence and does not perform a live provider fetch.",
        },
        "verification": {"provider_status": evaluation.get("status"), "provider_verdict": evaluation.get("provider_verdict"), "independent_osv_advisories": evaluation.get("osv_advisory_count"), "decision": "HOLD_SCHEMA_INCOMPLETE" if evaluation.get("status") == "HOLD_SCHEMA_INCOMPLETE" else "REVIEW_REQUIRED"},
        "operator_review": {"required": True, "decision": "REVIEW_REQUIRED", "security_clearance": False, "automatic_action_authorized": False},
        "cycles": rows,
        "restart_recovered": len(rows) > 1 and rows[1].get("restart_boundary") is True,
        "duplicate_review_reused": any(reused[1:]),
        "additional_paid_posts": 0,
        "new_paid_request": False,
        "wallet_signature": False,
        "mission_complete": False,
        "limitations": ["The provider response is a historical paid capture with missing vulnerability_count and issues.", "The lifecycle demonstrates durable local recurrence and review escalation, not full OpenClaw/Hermes adoption."],
    }


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    result = run_integrated_lifecycle(json.loads(args.evidence.read_text(encoding="utf-8")))
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"schema": result["schema"], "out": str(args.out), "cycles": len(result["cycles"]), "duplicate_review_reused": result["duplicate_review_reused"], "additional_paid_posts": 0}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
