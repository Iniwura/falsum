"""Plan a FALSUM provider response from caller-supplied ACP event envelopes.

This module is deliberately prepare-only. It consumes the JSON envelopes
produced by ``acp events drain`` (or equivalent SDK event envelopes), binds
the buyer requirement to the provider job, and delegates funded-job
preparation to :mod:`phase5bd_acp_provider_prepare`.

It never authenticates the event stream or calls an ACP mutation. The caller
must independently authenticate and retain the source events, job history,
and Telegraph purchase custody before treating a plan as operational evidence.
Returned budget and submission commands are proposals for a separately
authorized operator, not instructions that this module executes.
"""
from __future__ import annotations

import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re
from typing import Any

from . import phase5au_solana_anchor_evidence as anchor
from . import phase5bd_acp_provider_prepare as provider
from . import phase5bb_acp_security_acceptance as gate
from . import phase5bg_telegraph_acp_binding as binding
from .phase5aj_cross_app_evidence import git_blob, parse, require, source_bytes

ROOT = Path(__file__).resolve().parents[2]
LOCK_PATH = ROOT / "data/phase5be-acp-provider-events-protocol.json"
LOCK = "2ebfea2c2d47210a38141a1e13159e26097fc979"
ADDRESS = re.compile(r"0x[0-9a-fA-F]{40}")
JOB_ID = re.compile(r"[1-9][0-9]{0,77}")
EVENT_TYPES = {
    "job.created", "budget.set", "job.funded", "job.submitted",
    "job.completed", "job.rejected", "job.expired",
}
TERMINAL = {"job.completed", "job.rejected", "job.expired"}
SESSION_STATUS_BY_EVENT = {
    "job.created": "open",
    "budget.set": "budget_set",
    "job.funded": "funded",
    "job.submitted": "submitted",
    "job.completed": "completed",
    "job.rejected": "rejected",
    "job.expired": "expired",
}
# Matches the currently registered verifySecurityReport price and the
# proposed first-job ceiling in PHASE5BF. This is a local safety cap, not
# authorization to create, fund, submit, or complete an ACP job.
PROPOSED_BUDGET_CAP_USDC = Decimal("0.01")


def protocol() -> dict[str, Any]:
    raw = LOCK_PATH.read_bytes()
    require(git_blob(raw) == LOCK, "provider event protocol changed")
    return parse(raw)


def _as_events(raw: Any) -> list[dict[str, Any]]:
    if isinstance(raw, dict) and set(raw) == {"events"}:
        raw = raw["events"]
    require(isinstance(raw, list), "event input must be a list or {events: [...]}")
    require(len(raw) <= 1000, "too many events")
    require(all(isinstance(item, dict) for item in raw), "invalid event envelope")
    return raw


def _identity(value: Any, field: str) -> str:
    require(isinstance(value, str), f"{field} must be a string")
    require(ADDRESS.fullmatch(value) is not None, f"{field} must be an EVM address")
    require(value.lower() != "0x" + "0" * 40, f"{field} must not be the zero address")
    return value


def normalize(raw: dict[str, Any]) -> dict[str, Any]:
    """Normalize an ACP CLI/SDK event envelope without trusting local state."""
    entry = raw.get("entry", raw)
    require(isinstance(entry, dict), "event entry must be an object")
    kind = entry.get("kind")
    require(kind in ("system", "message"), "unknown ACP entry kind")
    chain_id = raw.get("chainId", entry.get("chainId"))
    job_id = raw.get("jobId", entry.get("onChainJobId"))
    require(type(chain_id) is int and chain_id > 0, "invalid event chain id")
    require(isinstance(job_id, str) and JOB_ID.fullmatch(job_id), "invalid event job id")
    # The CLI wraps the original SDK entry in a session envelope. Bind both
    # identity layers so a mismatched nested entry cannot be replayed under a
    # different job or chain.
    entry_chain_id = entry.get("chainId")
    require(type(entry_chain_id) is int and entry_chain_id == chain_id,
            "entry chain id mismatch")
    entry_job_id = entry.get("onChainJobId")
    require(isinstance(entry_job_id, str) and entry_job_id == job_id,
            "entry job id mismatch")
    require(raw.get("legacy") is not True, "legacy event envelopes are unsupported")
    session_status = raw.get("status")
    require(isinstance(session_status, str), "missing ACP session status")
    if kind == "message" and entry.get("contentType") == "requirement":
        require(session_status == "open", "requirement message outside open job status")
    roles = raw.get("roles", [])
    tools = raw.get("availableTools", [])
    require(isinstance(roles, list) and all(isinstance(x, str) for x in roles), "invalid roles")
    require(isinstance(tools, list) and all(isinstance(x, str) for x in tools), "invalid available tools")

    out: dict[str, Any] = {
        "chain_id": chain_id,
        "job_id": job_id,
        "kind": kind,
        "roles": roles,
        "available_tools": tools,
        "entry": entry,
    }
    if kind == "system":
        event = entry.get("event")
        require(isinstance(event, dict), "system event must be an object")
        event_type = event.get("type")
        require(event_type in EVENT_TYPES, "unknown ACP system event")
        reported_job_id = event.get("jobId")
        require(isinstance(reported_job_id, str) and reported_job_id == job_id,
                "event job id mismatch")
        require(session_status == SESSION_STATUS_BY_EVENT[event_type],
                f"session status mismatch for {event_type}")
        out["event_type"] = event_type
        out["status"] = session_status
        out["event"] = event
    else:
        content_type = entry.get("contentType")
        require(content_type in ("text", "proposal", "deliverable", "structured", "requirement"),
                "unknown ACP message content type")
        sender = entry.get("from")
        out["content_type"] = content_type
        out["sender"] = sender
        out["content"] = entry.get("content")
    return out


def _plan(base: dict[str, Any], action: str, reason: str, **extra: Any) -> dict[str, Any]:
    return {
        "schema": "falsum.acp.provider.event-plan.v1",
        "chain_id": base["chain_id"],
        "job_id": base["job_id"],
        "event_type": base.get("event_type"),
        "action": action,
        "reason": reason,
        "mutation_executed": False,
        "requires_authorized_operator": action in {"READY_FOR_BUDGET", "READY_TO_SUBMIT"},
        **extra,
    }


def _refuse(base: dict[str, Any], reason: str) -> dict[str, Any]:
    return _plan(base, "HOLD", reason)


def _history_key(chain_id: int, job_id: str) -> tuple[int, str]:
    return chain_id, job_id


def _positive_amount(value: Any) -> Decimal | None:
    """Parse a positive finite ACP event amount without assuming token units."""
    if type(value) not in (int, float):
        return None
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    return amount if amount.is_finite() and amount > 0 else None


def plan_events(
    raw_events: Any,
    *,
    provider_wallet: str,
    histories: dict[tuple[int, str], dict[str, Any]] | None = None,
    custodies: dict[tuple[int, str], dict[str, Any] | None] | None = None,
    bindings: dict[tuple[int, str], dict[str, Any]] | None = None,
    advisory_bytes: bytes | None = None,
) -> list[dict[str, Any]]:
    """Return safe action plans for an ordered event batch.

    ``histories`` and ``custodies`` are caller-owned evidence.  The event
    stream is never treated as authenticated by this module; the operator
    must obtain it from the authenticated provider session and retain the
    raw source separately.
    """
    provider_wallet = _identity(provider_wallet, "provider_wallet")
    histories = histories or {}
    custodies = custodies or {}
    bindings = bindings or {}
    raw = _as_events(raw_events)
    states: dict[tuple[int, str], dict[str, Any]] = {}
    plans: list[dict[str, Any]] = []
    for item in raw:
        try:
            event = normalize(item)
        except (TypeError, ValueError, KeyError) as exc:
            # No job identity is safe to invent from an invalid envelope.
            plans.append({"schema": "falsum.acp.provider.event-plan.v1",
                          "action": "HOLD", "reason": f"INVALID_EVENT:{exc}",
                          "mutation_executed": False,
                          "requires_authorized_operator": False})
            continue
        key = _history_key(event["chain_id"], event["job_id"])
        base = event
        state = states.setdefault(key, {"created": False, "budget": False,
                                        "funded": False, "prepared": False,
                                        "submitted": False, "terminal": False,
                                        "requirement": None, "buyer": None,
                                        "provider": None, "evaluator": None,
                                        "budget_amount": None})
        if state["terminal"]:
            plans.append(_refuse(base, "EVENT_AFTER_TERMINAL"))
            continue
        if "provider" not in event["roles"]:
            plans.append(_refuse(base, "PROVIDER_ROLE_NOT_PRESENT"))
            continue

        if event["kind"] == "message":
            if event["content_type"] != "requirement":
                plans.append(_plan(base, "WAIT", "NON_REQUIREMENT_MESSAGE"))
                continue
            if not state["created"]:
                plans.append(_refuse(base, "REQUIREMENT_BEFORE_JOB_CREATED"))
                continue
            try:
                sender = _identity(event["sender"], "requirement sender")
                requirement = parse(str(event["content"]).encode("utf-8"))
            except (TypeError, ValueError, KeyError, UnicodeError, RecursionError) as exc:
                plans.append(_refuse(base, f"MALFORMED_REQUIREMENT:{exc}"))
                continue
            if state["buyer"] is None:
                plans.append(_refuse(base, "BUYER_NOT_BOUND_BY_JOB_CREATED"))
                continue
            if sender.lower() != state["buyer"].lower():
                plans.append(_refuse(base, "BUYER_CHANGED_MID_JOB"))
                continue
            if state["requirement"] is not None:
                plans.append(_refuse(base, "DUPLICATE_REQUIREMENT"))
                continue
            supported_v1 = (gate.exact_fields(requirement, {"schema", "offering", "report_job", "report"})
                            and requirement.get("schema") == provider.REQUEST_SCHEMA)
            supported_v2 = (gate.exact_fields(requirement, provider.V2_REQUEST_FIELDS)
                            and requirement.get("schema") == provider.REQUEST_SCHEMA_V2)
            if not (supported_v1 or supported_v2):
                plans.append(_refuse(base, "UNSUPPORTED_VERIFICATION_REQUEST"))
                continue
            if supported_v2 and key not in bindings:
                plans.append(_refuse(base, "TELEGRAPH_BINDING_MANIFEST_REQUIRED"))
                continue
            if requirement.get("offering") != provider.OFFERING:
                plans.append(_refuse(base, "WRONG_OFFERING"))
                continue
            if "setBudget" not in event["available_tools"]:
                plans.append(_refuse(base, "SET_BUDGET_TOOL_NOT_AUTHORIZED_BY_EVENT"))
                continue
            state["requirement"] = requirement
            state["buyer"] = sender
            plans.append(_plan(base, "READY_FOR_BUDGET", "SUPPORTED_REQUIREMENT",
                               buyer=sender, offering=provider.OFFERING,
                               amount="0.01", requirement_digest=gate.digest(requirement),
                               command="acp provider set-budget --job-id " + event["job_id"]
                               + " --amount 0.01 --chain-id " + str(event["chain_id"])
                               + " --json"))
            continue

        system = event["event"]
        if system.get("provider") is not None:
            try:
                observed_provider = _identity(system["provider"], "event provider")
            except (TypeError, ValueError, KeyError) as exc:
                plans.append(_refuse(base, f"INVALID_PROVIDER_IDENTITY:{exc}"))
                continue
            if observed_provider.lower() != provider_wallet.lower():
                plans.append(_refuse(base, "PROVIDER_IDENTITY_MISMATCH"))
                continue
            state["provider"] = observed_provider
        event_type = event["event_type"]
        if event_type == "job.created":
            if state["created"]:
                plans.append(_refuse(base, "DUPLICATE_JOB_CREATED"))
                continue
            try:
                buyer = _identity(system.get("client"), "job client")
                observed_provider = _identity(system.get("provider"), "job provider")
                evaluator = _identity(system.get("evaluator"), "job evaluator")
            except (TypeError, ValueError, KeyError) as exc:
                plans.append(_refuse(base, f"INVALID_JOB_PARTICIPANT:{exc}"))
                continue
            if observed_provider.lower() != provider_wallet.lower():
                plans.append(_refuse(base, "PROVIDER_IDENTITY_MISMATCH"))
                continue
            if buyer.lower() == observed_provider.lower():
                plans.append(_refuse(base, "BUYER_AND_PROVIDER_MUST_BE_DISTINCT"))
                continue
            if evaluator.lower() == observed_provider.lower():
                plans.append(_refuse(base, "EVALUATOR_AND_PROVIDER_MUST_BE_DISTINCT"))
                continue
            state["created"] = True
            state["buyer"] = buyer
            state["provider"] = observed_provider
            state["evaluator"] = evaluator
            plans.append(_plan(base, "WAIT_FOR_REQUIREMENT", "JOB_CREATED"))
        elif event_type == "budget.set":
            if not state["created"] or state["requirement"] is None:
                plans.append(_refuse(base, "BUDGET_BEFORE_BOUND_REQUIREMENT"))
                continue
            if state["budget"]:
                plans.append(_refuse(base, "DUPLICATE_BUDGET"))
                continue
            budget_amount = _positive_amount(system.get("amount"))
            if budget_amount is None:
                plans.append(_refuse(base, "BUDGET_AMOUNT_INVALID"))
                continue
            if budget_amount != PROPOSED_BUDGET_CAP_USDC:
                plans.append(_refuse(base, "BUDGET_AMOUNT_OUTSIDE_APPROVED_CAP"))
                continue
            state["budget_amount"] = budget_amount
            state["budget"] = True
            plans.append(_plan(base, "WAIT_FOR_FUNDING", "BUDGET_SET"))
        elif event_type == "job.funded":
            if (not state["created"] or state["requirement"] is None
                    or not state["budget"] or state["funded"]):
                plans.append(_refuse(base, "FUNDED_BEFORE_EXACT_LIFECYCLE"))
                continue
            try:
                funded_buyer = _identity(system.get("client"), "funded job client")
            except (TypeError, ValueError, KeyError) as exc:
                plans.append(_refuse(base, f"INVALID_FUNDED_BUYER:{exc}"))
                continue
            if state["buyer"] is None or funded_buyer.lower() != state["buyer"].lower():
                plans.append(_refuse(base, "FUNDED_BUYER_MISMATCH"))
                continue
            funded_amount = _positive_amount(system.get("amount"))
            if funded_amount is None or state["budget_amount"] is None:
                plans.append(_refuse(base, "FUNDED_AMOUNT_INVALID"))
                continue
            if funded_amount != PROPOSED_BUDGET_CAP_USDC:
                plans.append(_refuse(base, "FUNDED_AMOUNT_OUTSIDE_APPROVED_CAP"))
                continue
            if funded_amount != state["budget_amount"]:
                plans.append(_refuse(base, "FUNDED_AMOUNT_MISMATCH"))
                continue
            if "submit" not in event["available_tools"]:
                plans.append(_refuse(base, "SUBMIT_TOOL_NOT_AUTHORIZED_BY_EVENT"))
                continue
            state["funded"] = True
            history = histories.get(key)
            if history is None:
                plans.append(_refuse(base, "AUTHENTICATED_HISTORY_REQUIRED"))
                continue
            context = {
                "chain_id": event["chain_id"],
                "job_id": event["job_id"],
                "buyer": state["buyer"],
                "offering": provider.OFFERING,
                "requirement_digest": gate.digest(state["requirement"]),
            }
            binding_ref = None
            custody = custodies.get(key)
            if state["requirement"].get("schema") == provider.REQUEST_SCHEMA_V2:
                manifest = bindings.get(key)
                if manifest is None:
                    plans.append(_refuse(base, "TELEGRAPH_BINDING_MANIFEST_REQUIRED"))
                    continue
                verified = binding.verify(manifest)
                if verified.get("decision") != "BOUND":
                    plans.append(_refuse(
                        base,
                        "TELEGRAPH_BINDING_HOLD:" + ":".join(verified.get("reasons", ["UNVERIFIED"])),
                    ))
                    continue
                if verified.get("acp_job") != {"chain_id": event["chain_id"], "job_id": event["job_id"]}:
                    plans.append(_refuse(base, "TELEGRAPH_BINDING_ACP_JOB_MISMATCH"))
                    continue
                binding_ref = verified["telegraph_binding"]
                custody = verified["trusted_custody"]
            raw_advisory = advisory_bytes
            if raw_advisory is None:
                source = next(s for s in anchor.protocol()["sources"] if s["key"] == "reviewed_advisory")
                raw_advisory = source_bytes(source)
            try:
                prepared = provider.prepare(context, history, custody, raw_advisory, binding_ref=binding_ref)
            except (TypeError, ValueError, KeyError, UnicodeError, RecursionError) as exc:
                plans.append(_refuse(base, f"PREPARATION_ERROR:{exc}"))
                continue
            if not prepared.get("prepared"):
                plans.append(_refuse(base, prepared.get("reason", "PREPARATION_REFUSED")))
                continue
            deliverable = prepared["deliverable"]
            state["prepared"] = True
            plans.append(_plan(base, "READY_TO_SUBMIT", "FUNDED_JOB_PREPARED",
                               recommendation=deliverable["report_evaluation"]["recommendation"],
                               deliverable=deliverable,
                               command="acp provider submit --job-id " + event["job_id"]
                               + " --deliverable <prepared-json> --chain-id " + str(event["chain_id"])
                               + " --json"))
        elif event_type == "job.submitted":
            if not state["funded"]:
                plans.append(_refuse(base, "SUBMITTED_BEFORE_FUNDING"))
                continue
            if not state["prepared"]:
                plans.append(_refuse(base, "SUBMITTED_BEFORE_PREPARATION"))
                continue
            if state["submitted"]:
                plans.append(_refuse(base, "DUPLICATE_SUBMISSION"))
                continue
            try:
                submitted_provider = _identity(system.get("provider"), "submitted provider")
            except (TypeError, ValueError, KeyError) as exc:
                plans.append(_refuse(base, f"INVALID_SUBMITTED_PROVIDER:{exc}"))
                continue
            if submitted_provider.lower() != provider_wallet.lower():
                plans.append(_refuse(base, "SUBMITTED_PROVIDER_MISMATCH"))
                continue
            state["submitted"] = True
            plans.append(_plan(base, "WAIT_FOR_OUTCOME", "DELIVERABLE_SUBMITTED"))
        elif event_type in TERMINAL:
            if not state["created"]:
                plans.append(_refuse(base, "TERMINAL_BEFORE_JOB_CREATED"))
                continue
            if event_type == "job.completed":
                try:
                    evaluator = _identity(system.get("evaluator"), "completion evaluator")
                except (TypeError, ValueError, KeyError) as exc:
                    plans.append(_refuse(base, f"INVALID_COMPLETION_EVALUATOR:{exc}"))
                    continue
                if not state["submitted"] or state["evaluator"] is None:
                    plans.append(_refuse(base, "COMPLETED_BEFORE_SUBMISSION"))
                    continue
                if evaluator.lower() != state["evaluator"].lower():
                    plans.append(_refuse(base, "COMPLETION_EVALUATOR_MISMATCH"))
                    continue
            if event_type == "job.rejected":
                try:
                    rejector = _identity(system.get("rejector"), "job rejector")
                except (TypeError, ValueError, KeyError) as exc:
                    plans.append(_refuse(base, f"INVALID_REJECTOR:{exc}"))
                    continue
                if rejector.lower() not in {
                    state["buyer"].lower(), provider_wallet.lower(),
                    state["evaluator"].lower(),
                }:
                    plans.append(_refuse(base, "REJECTOR_NOT_A_JOB_PARTICIPANT"))
                    continue
            state["terminal"] = True
            plans.append(_plan(base, "CLOSE", "TERMINAL_EVENT"))
    return plans


def _load_json(path: Path) -> Any:
    raw = path.read_bytes()
    require(len(raw) <= 2_000_000, "input exceeds byte limit")
    return parse(raw)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--events", type=Path, required=True,
                   help="JSON list or acp events drain JSON envelope")
    p.add_argument("--provider-wallet", required=True)
    p.add_argument("--history", type=Path,
                   help="optional funded history JSON for the single job in the event batch")
    p.add_argument("--trusted-custody", type=Path,
                   help="optional caller-verified Telegraph custody JSON")
    p.add_argument("--telegraph-binding", type=Path,
                   help="optional strict v2 Telegraph↔ACP binding manifest")
    p.add_argument("--advisory", type=Path)
    args = p.parse_args()
    protocol()
    events = _load_json(args.events)
    histories: dict[tuple[int, str], dict[str, Any]] = {}
    custodies: dict[tuple[int, str], dict[str, Any] | None] = {}
    bindings: dict[tuple[int, str], dict[str, Any]] = {}
    if args.history:
        history = _load_json(args.history)
        histories[(history["chainId"], history["jobId"])] = history
    if args.trusted_custody:
        custody = _load_json(args.trusted_custody)
        if args.history:
            custodies[(history["chainId"], history["jobId"])] = custody
    if args.telegraph_binding:
        manifest = _load_json(args.telegraph_binding)
        acp = manifest.get("acp", {})
        if isinstance(acp, dict):
            bindings[(acp.get("chain_id"), acp.get("job_id"))] = manifest
    advisory = args.advisory.read_bytes() if args.advisory else None
    print(json.dumps(plan_events(events, provider_wallet=args.provider_wallet,
                                 histories=histories, custodies=custodies,
                                 bindings=bindings,
                                 advisory_bytes=advisory), sort_keys=True,
                     allow_nan=False))


if __name__ == "__main__":
    main()
