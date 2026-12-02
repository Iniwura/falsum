# Phase5EA — ResQ Solana review progress and execution plan

**Status:** in progress; independent adjudication and target-runtime reproduction remain outstanding.  
**Date:** 30 November 2026  
**FALSUM review PR:** [#217 — Phase5EA source-pointer queue](https://github.com/Iniwura/falsum/pull/217)  
**Pinned target:** [resq-software/programs@76ac2d3765b7d5defa403c1b141e898782b4c923](https://github.com/resq-software/programs/tree/76ac2d3765b7d5defa403c1b141e898782b4c923)  
**Pinned scanner:** [hasip-timurtas/solsec@98df9dda6f5c1572c0cb785b3e2048b6a1be52da](https://github.com/hasip-timurtas/solsec/commit/98df9dda6f5c1572c0cb785b3e2048b6a1be52da)

## Verified baseline

- Phase5EA authenticates the exact ResQ source commit and its 20-file Rust source roster before invoking the original SolSec scanner.
- The original SolSec report is validated through FALSUM's source-bound adapter.
- The resulting pointer-only queue contains 39 findings across 14 source files: 30 `integer_overflow`, 8 `missing_signer_check`, and 1 `unchecked_account`.
- All 39 queue entries remain `UNREVIEWED`. Queue generation is not adjudication.
- Exact-head workflow [46418460435](https://github.com/Iniwura/falsum/actions/runs/46418460435) passed. Artifact [15376843712](https://github.com/Iniwura/falsum/actions/runs/46418460435/artifacts/15376843712) contains the pointer-only queue.
- PR #217 remains draft and unmerged. No independent reviewer identity, independence, security clearance, precision/recall, scanner accuracy, score increase, upstream adoption, or deployment is claimed.

## Execution plan

### 1. Blind independent source adjudication
- Obtain a qualified Solana/Anchor reviewer with no authorship or decision-making role in this FALSUM work.
- Have the reviewer inspect all 39 pinned source locations and surrounding control flow before seeing any owner-side comparison.
- Require one decision per stable finding ID: `supported`, `contradicted`, or `insufficient_evidence`.
- Require source-line evidence, a rationale, reviewer qualifications, conflicts, and limitations.
- Preserve disagreements; never force consensus or silently rewrite the original queue.

### 2. Reproduction and target-runtime checks
- Reproduce the exact pinned source in an isolated, disposable checkout.
- Execute the existing Solana ProgramTest integration suites, not merely compile them.
- Add focused regression probes for account constraints, permit lifecycle, fee transfers, timestamp edges, signature/precompile parsing, and state transitions.
- Keep expected-failure probes separate from passing regression tests; report exact commands, toolchain versions, and output.
- Do not deploy, sign transactions with user wallets, or write to the upstream ResQ repository.

### 3. Broader implementation assessment
- Compare documented product guarantees with actual instruction behavior.
- Review PDA seeds, signer authority, account ownership, cross-program invocation, geospatial constraints, permit/route semantics, fee accounting, delivery evidence, and replay resistance.
- Separate confirmed defects from design questions, incomplete features, documentation inconsistencies, and defense-in-depth recommendations.
- Record each issue with impact, preconditions, source evidence, reproducibility status, and remediation options.

### 4. Existing configuration discrepancy
- Keep the previously recorded Anchor airspace program-ID mismatch as a separate configuration issue, not one of the 39 SolSec findings.
- The local correction proposal and verifier remain owner-side evidence only. No upstream ResQ change or deployment is claimed.

### 5. Measurement and reporting
- The 39-item queue is scanner-positive-only. It cannot estimate recall or false negatives.
- Do not publish precision, recall, accuracy, or security-clearance claims without an independently curated positive and negative reference set.
- Keep the internal FALSUM score unchanged at 78/100 until new evidence meets the existing scoring criteria.

## Current blockers and boundaries

- No independent Solana reviewer has yet submitted an adjudication in this workflow.
- The queue workflow validates source identity, stable IDs, and artifact integrity; it does not prove semantic correctness.
- ResQ's documented default test script compiles integration targets but runs library tests only; ProgramTest execution needs a separate explicit gate.
- The connected GitHub integration is read-only on the upstream ResQ repository. Any proposed target patch must remain a local/FALSUM-side proposal unless an authorized maintainer accepts it.
- No paid API calls, wallet actions, private keys, or deployment are required for the planned review.

## Acceptance criteria

This phase is not complete until:
1. A blind independent reviewer has submitted evidence-backed decisions for all 39 IDs, or clearly documented a partial review.
2. The target's relevant integration tests have actually executed on the pinned source, with results retained.
3. Broader implementation findings are separated into confirmed, conditional, and unresolved categories.
4. Every proposed remediation has a reproducible test and an explicit upstream-acceptance status.
5. The final report states exactly what was and was not verified.


## 6. Pinned behavioral characterization — PR #234 (1 December checkpoint)

PR #234 merged at [`60f243b27fb693d35043ab84ccf1d5575ad24aaf`](https://github.com/Iniwura/falsum/commit/60f243b27fb693d35043ab84ccf1d5575ad24aaf). Its exact-head runtime workflow [46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523) completed successfully on the pinned ResQ source. The runner reported `ALL_PINNED_AND_FALSUM_PROBES_PASSED`, 34/34 expected tests observed and passed (31 upstream tests plus 3 FALSUM-owned probes), 45 aggregate tests passed, zero failed and zero ignored. These are owner-run local ProgramTest results, not independent reviewer reproduction.

### RQ-BEH-01 — airspace polygon is not checked by `record_crossing`

- Pinned implementation: [`record_crossing.rs:71-146`](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-airspace/src/instructions/record_crossing.rs#L71-L146). The handler rejects `Deny`, validates timestamp, global latitude/longitude ranges and altitude bounds, and applies permit/fee policy. No point-in-polygon test reads `AirspaceAccount.poly` or `vertex_count` before emitting `CrossingRecorded`.
- Runtime probe: [`phase5ea_resq_geofence_probe.rs`](https://github.com/Iniwura/falsum/blob/main/tests/fixtures/phase5ea_resq_geofence_probe.rs) initializes a non-degenerate polygon around (0,0), then submits a globally valid New York coordinate under `Open` policy; the pinned implementation accepts the transaction.
- Documentation comparison: [README.md:37](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/README.md#L37) says geofencing is enforced on-chain. This is a confirmed implementation/documentation behavior gap. The runtime probe specifically establishes the `Open` case; source inspection shows the handler has no polygon check in any policy arm. No severity or exploit classification is assigned.

### RQ-BEH-02 — stored route root is not enforced by attestation submission

- Pinned implementation: [`resq-gating/src/lib.rs:96-103`](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-gating/src/lib.rs#L96-L103) accepts and stores `route_root`. [`submit_attestation` begins at line 109](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-gating/src/lib.rs#L109); its payload reconstruction and verification at lines 237-269 bind the permit ID, waypoint index, signed coordinates, altitude and timestamp, then store the attestation and advance the index. The `route_root` field is not read in that submission path, and no Merkle proof or route leaf is supplied.
- Runtime probe: [`phase5ea_resq_route_root_probe.rs`](https://github.com/Iniwura/falsum/blob/main/tests/fixtures/phase5ea_resq_route_root_probe.rs) initializes a nonzero arbitrary root and submits a valid drone-signed telemetry payload without route-membership evidence; the attestation is accepted and stored.
- Classification: confirmed current behavior, but intended contract unresolved. If `route_root` is intended to enforce route membership, a proof-validation path is absent. If it is only stored metadata or a future extension, the field's semantics and UI/README expectations need clarification. No vulnerability severity is assigned.

### RQ-BEH-03 — delivery record does not itself enforce referenced airspace policy

- Pinned account context: [`record_delivery.rs:29-50`](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-delivery/src/instructions/record_delivery.rs#L29-L50) requires a drone signer and a typed `AirspaceAccount` reference, but no Permit account or CPI account is declared. The handler at [`record_delivery.rs:64-103`](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-delivery/src/instructions/record_delivery.rs#L64-L103) validates CID, timestamp and global latitude/longitude bounds, then records the supplied altitude and coordinates. It does not compare coordinates or altitude to the airspace polygon/bounds or inspect the access policy.
- Runtime probe: [`phase5ea_resq_delivery_policy_probe.rs`](https://github.com/Iniwura/falsum/blob/main/tests/fixtures/phase5ea_resq_delivery_policy_probe.rs) supplies a Permit-policy airspace around (0,0) with a 100–200 m altitude band, then submits a New York delivery at 5,000 m without a Permit account; the delivery record is accepted.
- Documentation comparison: README architecture diagram line 57 depicts delivery verifying a Permit via CPI, while README prose at lines 266-269 says delivery does not directly invoke airspace and an off-chain/aggregator component coordinates the calls. This is a real design/documentation ambiguity. The current `record_delivery` instruction is a signed immutable record writer, not a self-contained proof that the delivery complied with airspace policy. Whether that is a defect depends on the intended trust boundary and downstream workflow. No severity is assigned.

### Review boundary and next decision

- These three probes are characterization tests, not assertions that the behavior is necessarily exploitable or that a specific severity applies.
- The first is the clearest README/implementation mismatch. The second and third need an explicit maintainer statement of intended semantics before vulnerability classification.
- No upstream ResQ source was modified. The tests run only in FALSUM's disposable clone of the pinned commit.
- PR #217's 39 SolSec source-pointer findings remain `UNREVIEWED`; the 35/4 owner-side static triage in PR #224 is a separate assistant-assisted review and is not converted into independent adjudication by these probes.
- Outstanding: one genuinely independent Solana developer replay, plus maintainer clarification for route-root and delivery-policy expectations. Do not count the local replay as independent adoption or security clearance.


### Remediation options for maintainer discussion (not implemented)

| Area | If enforcement is intended | If enforcement is not intended |
|---|---|---|
| Airspace polygon | Add a fixed-point point-in-polygon check to `record_crossing` before emitting `CrossingRecorded`; validate `vertex_count` and polygon geometry, define edge/boundary behavior, and test inside/outside/on-edge, antimeridian and arithmetic boundaries. Preserve the existing Permit/Auction checks separately. | Correct README claims and label coordinates as drone-reported rather than on-chain geofence-validated. |
| Route root | Define a versioned, domain-separated leaf schema (at minimum permit ID + waypoint index + canonical waypoint data), pass a Merkle proof, verify against `permit.route_root`, and advance the waypoint only after proof verification. Specify root update/rotation and replay semantics. | Rename or document `route_root` as informational/future metadata; do not imply that an attestation proves route membership. |
| Delivery policy | Decide whether delivery recording must be policy-compliant. If yes, pass a valid Permit PDA and check owner/airspace/drone/expiry plus polygon and altitude; preferably coordinate the policy check and immutable delivery write atomically via CPI or a shared audited validator. | State explicitly that `record_delivery` is an evidence-recording primitive only. Remove or qualify the diagram's CPI claim and explain that an off-chain/aggregator flow must separately establish policy compliance. |

These are design alternatives for maintainers, not a recommendation to deploy an unreviewed patch. Any code change should be accompanied by negative and positive ProgramTest cases, a migration/compatibility assessment, and independent review. No remediation is applied to the upstream repository.
