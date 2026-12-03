# Phase 5CA — independent ACP job-fulfillment evaluator

**Status: implemented locally; constructed three-outcome demonstration passes. No new live ACP job or settlement is claimed.**

Phase 5CA adds a contract-driven evaluator for report-style ACP jobs. It is separate from Phase 5BB's narrow Anchor advisory applicability gate. The buyer's job contract defines the requested subject, required report sections, required factual claims, accepted source authorities, source freshness, and budget. The seller's submission is checked against an independently supplied source bundle and a normalized ACP submission history.

## Decision policy

| Decision | Meaning |
|---|---|
| `ACCEPT` | Every required section and claim is present; required report fields are populated; seller citations resolve to allowlisted source snapshots; every independent source in scope agrees with the submitted claim; source snapshots are fresh and hash-valid; the exact job and deliverable are bound to the caller-verified ACP history and custody digests. |
| `REJECT` | At least one submitted factual claim is contradicted by consistent, allowlisted independent source evidence. |
| `HOLD` | The submission is incomplete, evidence is missing/untrusted/stale/tampered, independent sources conflict, or the ACP job/history/custody binding cannot be established. |

The evaluator checks *all* independent source snapshots in scope for each claim, not only the source IDs selected by the seller. This prevents a seller from cherry-picking one favourable citation while ignoring a conflicting allowlisted source. Source disagreement produces `HOLD`, not an arbitrary verdict.

## Input trust boundary

The CLI accepts five separate JSON inputs:

1. **Buyer job contract** — the agreed ACP job identity, scope, required sections/claims, source allowlist and freshness policy.
2. **Seller submission** — the exact report content, sections, claims and source references.
3. **Evaluator source bundle** — separately collected structured source snapshots with exact allowlisted source IDs/URLs, retrieval dates, HTTP status and canonical SHA-256 content digests.
4. **Normalized ACP history** — the caller-authenticated job lifecycle, buyer/provider/evaluator identities, exact requirement digest, budget/funded amount and submitted-deliverable digest.
5. **Buyer-side custody** — a separate `CALLER_VERIFIED` wrapper binding the exact job, history and source bundle digests. It must be created by the trusted adapter, never from seller-controlled input.

The module verifies the normalized-history and custody bindings, but it does **not** itself authenticate ACP RPC/event history, fetch URLs, validate TLS, or prove that a source snapshot came from the named publisher. Those are responsibilities of the trusted ACP-history adapter and evaluator-side source collector. A seller must never be allowed to create or replace the source bundle or custody wrapper.

## Structured-claim boundary

Phase 5CA evaluates the structured `claims` records in the submission. It does **not** parse arbitrary PDF/HTML documents, discover claims in free-form prose, or semantically verify the `executive_summary` and `limitations` text; those fields are checked for presence only. Every material assertion in a real report must first be normalized into the buyer's required claim schema by a trusted ingestion/review stage. A narrative-only report or a report with unrepresented material assertions must not receive `ACCEPT` from this evaluator. The machine-readable result therefore sets `free_text_semantics_verified=false`.

## Reproduce the three required outcomes

From the repository root:

```bash
PYTHONPATH=src python -m falsum.phase5ca_acp_job_fulfillment --demo
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ca_acp_job_fulfillment.py' -v
```

The demonstration uses a **fictional** entity, `Northstar Holdings Ltd`, and `.example.test` source URLs, with distinct synthetic buyer, seller and evaluator identities on a Base Sepolia fixture chain ID. No real company, public registry, paid model, wallet, ACP transaction or external source was queried. The deterministic outcomes are:

| Demonstration submission | Deliberate condition | Expected evaluator decision |
|---|---|---|
| Correct | All five required sections and claims are present; all claims match the independent source snapshots. | `ACCEPT` |
| Incorrect | The report claims sanctions `MATCH` while the allowlisted sanctions snapshot says `NO_MATCH`. | `REJECT` |
| Incomplete | The litigation section and required litigation claim are omitted. | `HOLD` |

The tests also cover altered submission bytes, custody digest mismatch, source-content tampering, unallowlisted source IDs, stale snapshots, contradictory independent sources, wrong ACP job identity and missing claim evidence. The demo result explicitly keeps `automatic_settlement_authorized=false`. The committed outcome summary is [phase5ca-acp-job-fulfillment-demo.json](../evidence/phase5ca-acp-job-fulfillment-demo.json); CI compares it with the freshly generated CLI output.

## Run against supplied inputs

```bash
PYTHONPATH=src python -m falsum.phase5ca_acp_job_fulfillment \\
  --job buyer-job.json \\
  --submission seller-submission.json \\
  --sources evaluator-sources.json \\
  --history normalized-acp-history.json \\
  --custody buyer-custody.json
```

All JSON inputs are size-bounded, duplicate keys are rejected by the CLI parser, schemas use exact field sets, and malformed/unbound inputs fail closed. Digests use SHA-256 over sorted compact ASCII JSON.

## ACP integration and remaining external evidence

The evaluator contract is designed to sit behind a trusted ACP adapter: read the buyer's authenticated job and lifecycle, retain the exact submitted deliverable, independently collect the required sources, then pass those artifacts to Phase 5CA. It is read-only and returns a recommendation; the buyer/evaluator must inspect the result and use the platform's authorized ACP action separately.

This commit establishes the evaluator and a reproducible correct/incorrect/incomplete demonstration. The historical self-controlled ACP job 83120 predates Phase 5CA, used the narrower `verifySecurityReport` flow, and has **not** been evaluated by this new engine. This commit does **not** claim a new live corporate-due-diligence ACP purchase, an independent third-party buyer, automatic ACP `complete`/`reject`, an organizer-approved evaluator role, or customer adoption. A live run through Phase 5CA remains the next external validation step.
