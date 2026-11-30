# Phase 5DF — live Telegraph mission Intent readback

**Purpose:** resolve the explicit Phase 5DE blocker before creating or relabelling any Mission 14 evaluation material.

Mission [#202](https://github.com/telegraphprotocol/bounties/issues/202) requires contributors to inspect the live canonical Intent list, exact request/response schemas, and ranked Providers before building. The pinned catalogue snapshot is not a substitute for the live node.

## What the probe does

The read-only probe calls the public development node:

- `GET /engine/v1/intents`
- `GET /engine/v1/intents/{exact-node-returned-intent_name}`
- `GET /engine/v1/intents/{exact-node-returned-intent_name}/miners`
- `GET /api/evalpool/status?intent_id={exact-node-returned-intent_name}`

It also checks FALSUM's committed Phase5BQ upload preview against the published third-party check-only rules in [telegraph-defi-eval-pack](https://github.com/lexuantamle8-tech/telegraph-defi-eval-pack). This is a compatibility audit of that public uploader's behavior, not an official Anjoman validator. It performs no signing or upload.

It filters the returned catalogue to canonical entries in the four mission families:

- `SMART_CONTRACT_AUDIT`
- `WASH_TRADING_DETECTION`
- `ONCHAIN_METRIC_VERIFY`
- `EVENT_OUTCOME_RESOLUTION`
- `CRYPTO_TRANSFER_VERIFY`
- `VULNERABILITY_TRIAGE`
- `SECURITY_REVIEW`
- `CODE_PATCH_VERIFY`

It only requests detail for names actually returned by the node. It never synthesizes `_GENERAL` or any other suffix. For each exact name it records the published request params, response fields, on-chain schema, canonical flag, catalogue miner count, a privacy-minimized provider summary, and the aggregate evaluation-pool state counts/submitter counts returned by the public status endpoint. Provider endpoint URLs are intentionally omitted from the artifact. The status snapshot is aggregate only and does not identify individual contributors' rows.

## Safety boundary

- GET requests only.
- No `/engine/v1/ask` call.
- No payment signature, API key, wallet, signature, escrow, transaction, or purchase.
- No third-party application code is executed.
- No external repository is modified.

The workflow has read-only repository permissions. Its artifact is a time-stamped public-node snapshot, not a permanent truth claim; node state can change.

## Reproduce locally

Requires Python 3.11+ and network access to `https://devnode.telegraphprotocol.com`.

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5df_live_intent_probe.py' -v
PYTHONPATH=src python -m falsum.phase5df_live_intent_probe \
  --output /tmp/phase5df-live-intent-readback.json
```

The GitHub Actions workflow runs the same tests and probe, then uploads the aggregate JSON artifact. A missing Intent, null schema, zero provider count, or HTTP failure is recorded as a blocker; it is not converted into a pass.

## Interpretation

A schema is considered complete only when the detail endpoint returns HTTP 200, the returned `intent_name` exactly matches the requested name, and both `request.params` and `response.fields` are non-empty published arrays.

A provider is counted only from the live catalogue's `miner_count` or a list returned by the documented miners endpoint. This is not a quality or uptime measurement.

The evaluation-pool status endpoint is a separate aggregate read. It reports counts by state and submitter counts for the exact Intent ID. `admitted` is not the same as `eligible`, and aggregate counts do not establish that FALSUM's own rows were admitted, promoted, included in an active snapshot, or used in ranking.

Even if `VULNERABILITY_TRIAGE_GENERAL` is present with providers, that alone does not establish the mission's broader CVSS, active-exploitation, and asset-criticality requirements. A licensed, source-disjoint reference corpus and a valid task/response mapping are still required.

## Decision gate

Do not create new triage evaluation material until the artifact answers all of these:

1. Does the live node publish the exact canonical Intent name?
2. Does its live request schema accept the intended vulnerability identifier and context?
3. Does its response schema expose the fields required by the mission?
4. Are there currently published Providers?
5. Can authentic, licensed, source-disjoint reference records support the fields being scored?

If any answer is no or unknown, preserve the precise blocker and do not relabel existing `SECURITY_REVIEW_GENERAL` rows as triage material.

**Score impact:** none by itself. A read-only schema probe is integration groundwork, not measured improvement, accepted evaluation material, independent reproduction, or adoption.


## Live readback result — 29 November 2026

- Branch head: `a56d1730d1c3dff35f681dcca73e0fd1376150cc`.
- [Read-only workflow run 46233242971](https://github.com/Iniwura/falsum/actions/runs/46233242971).
- [Artifact 15298742181](https://github.com/Iniwura/falsum/actions/runs/46233242971/artifacts/15298742181); ZIP SHA-256: `b65d7ca2158d5bf61f7acd221c4cbd5b4305fda82944f0a23a850ea1dee5f762`.
- The initial readback passed six offline contract tests and uploaded its JSON snapshot. The latest exact-head validation below supersedes that test count and artifact.

The node returned four exact canonical mission-family Intents:

| Exact live Intent | Listed providers | Request | Response | Readback |
|---|---:|---|---|---|
| `VULNERABILITY_TRIAGE_GENERAL` | 41 | required `cve_id: string` | `cvss_base_score: number`, 0–10, CVSS v3.1 base score | Complete |
| `SECURITY_REVIEW_GENERAL` | 37 | required `target: string` | `verdict`, `vulnerability_count`, off-chain `issues`, `summary` | Complete |
| `CODE_PATCH_VERIFY_GENERAL` | 26 | required `patch: string` | `conclusion`, `passed`, off-chain `commit`, `pipeline` | Complete |
| `SMART_CONTRACT_AUDIT_GENERAL` | 20 | not published | no response format | Incomplete |

The miners endpoint returned the same roster count as the catalogue for each listed Intent. These are published roster counts, not proof of provider uptime, quality, or successful requests.

### Mission 14 consequence

The live `VULNERABILITY_TRIAGE_GENERAL` contract is real and has 41 listed Providers, but its current request accepts only one CVE identifier and its scored response is only the CVSS v3.1 base score. It does not accept a batch of findings, active-exploitation evidence, or asset criticality, and it does not return a prioritization/ranking. It can supply one component of a larger workflow; it cannot by itself satisfy Mission #202's broader triage outcome.

The live `SMART_CONTRACT_AUDIT_GENERAL` catalogue entry lists 20 Providers but its detail response has no `request.params` or `response.fields`, and reports `onchain.ready=false` with reason `the intent has no response format`. Do not treat the presence of a miner roster as a usable typed Intent.

**Readback status:** `SCHEMA_READBACK_INCOMPLETE` because the Smart Contract Audit child has no published request/response schema. The triage Intent itself is schema-complete and has 41 listed Providers.

**No paid inference was made.** No `/engine/v1/ask` call, payment, API key, wallet, signature, transaction, or provider purchase occurred. The green workflow means the read-only probe completed; it does not mean the mission is complete.

### Latest exact-head validation — 29 November 2026

After the first live readback, the exact-head review found incomplete fake pool-status fixtures and an output label that incorrectly implied that a source kind not rejected by the third-party filter was attested. The fixtures were completed, and the report now separates “not rejected by filter” from any provenance attestation.

- Final PR head: `b822f543f775b21ae0e8be843348223ec839e55d`.
- [Exact-head readback run 46236376524](https://github.com/Iniwura/falsum/actions/runs/46236376524).
- [Artifact 15299597843](https://github.com/Iniwura/falsum/actions/runs/46236376524/artifacts/15299597843); ZIP SHA-256: `53b86d8b8c49e88c268faebcac327a6e532235fc9022d65ae36d66d3a0f1b26d`.
- All 12 offline contract tests passed, including fail-closed handling for incomplete pool snapshots; live GET readback and artifact upload passed.
- All eight PR workflows passed on the same head. These are owner-run checks, not independent reproduction.

The live Intent result did not change: 41 listed triage Providers; `cve_id` input; `cvss_base_score` numeric output; Smart Contract Audit still lacks a typed response schema. The overall status remains `SCHEMA_READBACK_INCOMPLETE`.

### Decision

- Exact live triage Intent: present.
- Required vulnerability identifier: accepted as `cve_id`.
- CVSS base score: returned.
- Active-exploitation and asset-criticality inputs/outputs: absent from this Intent's schema.
- Listed Providers: 41; actual uptime and quality remain unmeasured.
- Aggregate evaluation-pool state and submitter counts: captured separately for all four exact mission Intents in the refreshed artifact; these do not attribute rows to FALSUM.
- Licensed, source-disjoint triage reference corpus: not yet qualified.

Do not author or upload material claiming full Mission 14 triage coverage on this evidence alone. The next useful step is to freeze an independently sourced CVE reference cohort for the exact `cve_id → cvss_base_score` contract, while separately identifying whether active-exploitation and asset-criticality can be composed from other already-published Intents or must remain explicitly outside scope.


## Existing FALSUM candidate-material compatibility audit

The workflow also reads the committed `data/phase5bq-anjoman-pair-candidate-packet-v2.json` and `data/phase5bq-anjoman-upload-preview-v2.jsonl` and checks them against the public check-only rules visible in [the third-party uploader](https://github.com/lexuantamle8-tech/telegraph-defi-eval-pack/blob/main/submit_evalpool.mjs).

This external uploader rejects `provenance.source_kind` values `llm`, `synthetic`, `generated`, and `model`. The FALSUM preview has 14/14 distinct, structurally complete `preference_pair` rows with matching `SECURITY_REVIEW_GENERAL` intent IDs and HTTP(S) source URLs, but all 14 use `source_kind: generated`. The published filter only rejects those literal values; a value it does not reject is not an attestation of human authorship or source truth. FALSUM reports that filter result separately from its stricter packet flag requiring declared `human` source kind and human adjudication. The packet itself sets `network_eligibility=false`, `human_adjudication=false`, and `submission_state=OWNER_REVIEW_REQUIRED_NOT_SUBMITTED`.

Therefore the current 14-row preview is **not compatible with that third-party uploader's explicit source-kind check and is not submission-ready**. A public source URL does not turn generated preference wording into human-authored evaluation material. Do not relabel the rows as human. This finding does not invalidate the separate historical 20-row contributor readback; that endpoint did not expose row IDs or row hashes, so those rows cannot be attributed to this candidate packet.

The compatibility report contains only counts, row numbers and rule failures. It does not print prompts, answers, or source URLs. It is a local audit only; no wallet, signature, payment, POST, or upload occurs.


## Phase5DW update — public evaluator route and lifecycle (30 November 2026)

The Phase5DW extension captures the public Intent detail fields evaluation.kind, evaluation.via, evaluation.bootstrap_evaluator, and bounded lifecycle state. It removes the raw detail JSON and body excerpt from the artifact; only the response digest, status, and allow-listed summaries remain.

- [FALSUM PR #208](https://github.com/Iniwura/falsum/pull/208), source head ac2e576699ba0ce7dd86cb4b9bb8c29a3e3d2f90.
- [Exact live read 46370552092](https://github.com/Iniwura/falsum/actions/runs/46370552092): 13 offline contract tests passed, followed by a fresh GET-only read of eight exact canonical mission Intents.
- [Artifact 15354640629](https://github.com/Iniwura/falsum/actions/runs/46370552092/artifacts/15354640629), 13,205 bytes, ZIP SHA-256 2cccb6d2473623676379dbb32177b64f3997e4d0ed7e96e28ab8a71579b380eb.

Observed evaluator routing at 2026-11-30 07:02 UTC:

| Exact Intent | evaluation.via | lifecycle.state |
|---|---|---|
| CODE_PATCH_VERIFY_GENERAL | generic | active |
| CRYPTO_TRANSFER_VERIFY_GENERAL | generic | registered |
| EVENT_OUTCOME_RESOLUTION_GENERAL | generic | active |
| ONCHAIN_METRIC_VERIFY_GENERAL | generic | active |
| SECURITY_REVIEW_GENERAL | generic | active |
| SMART_CONTRACT_AUDIT_GENERAL | adapter | registered |
| VULNERABILITY_TRIAGE_GENERAL | generic | active |
| WASH_TRADING_DETECTION_GENERAL | generic | active |

All eight report kind=judgment and bootstrap_evaluator=false. SECURITY_REVIEW_GENERAL is active but the child Intent detail reports a generic evaluator route, not an adapter-backed route. SMART_CONTRACT_AUDIT_GENERAL reports an adapter route but remains uncallable: its schema readback is incomplete because request params and response fields are absent. CRYPTO_TRANSFER_VERIFY_GENERAL is also registered for missing formats.

This is a current public-node snapshot only. It does not identify the generic evaluator, prove whether a family-level FALSUM adapter is registered elsewhere, establish FALSUM row membership in the active Ranking half, or prove a miner score used FALSUM material. Per-row use remains unproven and requires an authorized private use record or maintainer/validator confirmation.

The Phase5DW implementation and limitations are documented in [PHASE5DW_EVALUATOR_ROUTE_READBACK.md](PHASE5DW_EVALUATOR_ROUTE_READBACK.md). The fixed internal score remains 78/100; this readback earns no points.


Final exact-head verification: [workflow 46370552092](https://github.com/Iniwura/falsum/actions/runs/46370552092) completed the live GET read and 13 tests on source head ac2e576699ba0ce7dd86cb4b9bb8c29a3e3d2f90. All ten GitHub Actions workflows passed. Vercel returned its free-tier build-rate-limit failure; PR #208 remains unmerged until the preview/branch-protection requirement is resolved.
