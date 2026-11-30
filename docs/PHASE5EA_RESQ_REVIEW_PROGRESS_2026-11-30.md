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
