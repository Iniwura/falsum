# FALSUM continuation handoff — 30 November 2026

Read these first:
- [Master completion plan](MASTER_COMPLETION_PLAN.md)
- [Master progress ledger](MASTER_PROGRESS.md)
- [Fixed pre-demo scorecard](../FALSUM_PREDEMO_SCORECARD_2026-11-29.md)
- [Current draft Solana runtime PR #213](https://github.com/Iniwura/falsum/pull/213)

## Current verified state

- Main: [f95d6112](https://github.com/Iniwura/falsum/commit/f95d6112a71b9d38b3b1ba7ec2bce5ef465d63d7).
- [PR #214](https://github.com/Iniwura/falsum/pull/214) merged the read-only Steady Solana replay. [Exact run 46404377625](https://github.com/Iniwura/falsum/actions/runs/46404377625) passed all nine PR workflows; the published transaction finalized at slot 475692597 with `meta.err === null`. This is owner-run compatibility evidence, not independent adoption or ranking impact.
- [PR #213](https://github.com/Iniwura/falsum/pull/213) remains draft. Historical [run 46410001676](https://github.com/Iniwura/falsum/actions/runs/46410001676) passed the original-ID SBF build/runtime, but code review found its test parser did not require each expected integration test to pass individually.
- The parser now requires all 31 pinned integration tests exactly once as `ok`, with no duplicates, ignored or failed tests. The focused regression step passed on exact head `0817128d2ad74b60ddec55710e861b244eb2d092`; [run 46414246027](https://github.com/Iniwura/falsum/actions/runs/46414246027) is still in progress. Do not make a strict-gate SBF claim until this run completes and its aggregate artifact is inspected.
- The current official Evaluators client-bundle extraction records 40/15/10/10/5/20 and a 28/40 measurement-validity minimum; common overall floor 70/100. This is separate from the user's fixed internal rubric.

## Fixed internal score

**78/100**, unchanged:
- Technical quality: 19/20
- Evaluation coverage/originality: 17/20
- Measured improvement: 13/20
- Evidence/reproducibility: 18/20
- Ecosystem impact/adoption: 11/20

The user's pre-demo threshold is **90/100**. No demo, official submission, paid request, wallet action, signature, deployment or external publication below/without authorization.

## Highest-value next actions

1. Verify [run 46414246027](https://github.com/Iniwura/falsum/actions/runs/46414246027) to completion. Inspect its exact-head jobs and the new Phase5DZ aggregate artifact. If it fails, preserve the negative result and fix only a demonstrated defect; do not weaken the gate.
2. After the run, update [PR #213](https://github.com/Iniwura/falsum/pull/213), this handoff and the scorecard with the exact final result. Keep PR #213 draft; its branch is one commit behind current main and no merge is needed for this verification.
3. After the strict run completes, add one factual update to the existing [independent reproduction discussion, issue #113](https://github.com/Iniwura/falsum/issues/113), linking the strict-gate result and the Steady replay. The public Mission 10/14 threads contain other teams' work, not FALSUM adoption; the Steady transfer-verification provider cited there is Truvian node 8453. A single targeted clarification comment in Mission 10 issue #198 was denied with 403 Resource not accessible by integration; no comment was posted. Do not bypass that read-only boundary, repeat the existing permission/reproduction asks, or contact the same developers again without a substantive response.
4. Keep the same-intent accuracy comparison blocked until a licensed, independently authored, source-disjoint provider-response/reference corpus exists. The PR Guard 80-pair set remains excluded without license/permission. The MIT AdversarialEval corpus has 40 preference pairs, but only eight match FALSUM's frozen GHSA/package-advisory scope; the other 32 are outside this source-bound policy. The published adapter's 31/40 is not FALSUM performance. The FALSUM candidate model artifact was not retained; its separate model gate remains 1/8.
5. Treat [telegraph-wasm-baseline commit a2f02cd](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5) as the current adapter kit: MiniCheck-DeBERTa-v3-Large 512, lora-v2. ModernBERT/lora-v1 is incompatible. FALSUM's MiniCheck data gate failed on 103 training pairs (66.7% answer-only surface probe >65%, unique_prompts=false); no training/export ran. The live node says SECURITY_REVIEW_GENERAL is judgment while the offline kit whitelist says hybrid. Keep both blockers visible; do not weaken the data gate, tune the failed holdout, register a package or bypass the read-only Telegraph integration.
6. Keep FALSUM's 20/20 SECURITY_REVIEW_GENERAL rows described as eligible only. Per-row active-snapshot membership and actual ranking use remain unverified.
7. Re-score only if new independent measurement, an accepted material event, or an outside developer reproduction directly supports a fixed category. Do not award points for owner-run CI, packaging, compatibility replay or unanswered outreach.

## Deadline and stop condition

Official deadline: **1 December 2026, 23:59 UTC**. If the fixed internal score remains below 90 at that time, stop hackathon-specific work and report the shortfall. Do not continue past the deadline without new permission. No recording capability has been established; if the threshold is reached before the deadline but recording is unavailable, provide a runnable 2–5 minute demo plan instead of claiming a recording.

