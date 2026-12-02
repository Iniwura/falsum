# FALSUM — current pre-demo handoff

**Updated:** 1 December 2026, 00:20 UTC  
**Main at checkpoint:** 2fd8c366f1aa418b3382a4e6b3ccb335a3fb5217  
**Active benchmark:** [PR #245](https://github.com/Iniwura/falsum/pull/245)  
**Competition deadline:** 1 December 2026, 23:59 UTC

## Decision

**Internal score: 78/100. Demo gate: at least 90/100. No demo.**

| Fixed internal criterion | Score |
|---|---:|
| Technical quality | 19/20 |
| Evaluation coverage / originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence / reproducibility | 18/20 |
| Ecosystem impact / adoption | 11/20 |
| **Total** | **78/100** |

Official Evaluators scoring is separate. The official client-bundle extraction recorded in the existing scorecard gives a distinct 100-point Evaluators rubric; no organizer score is assigned. The general competition floor is not the user's internal pre-demo gate.

## New result — Phase 5CQ

- Frozen protocol: [Phase5CQ JSON](../data/phase5cq-ironbee-source-anchor-protocol.json); full report: [Phase5CQ results](PHASE5CQ_IRONBEE_SOURCE_ANCHOR_RESULTS_2026-12-01.md).
- [Exact-head run 46543229272](https://github.com/Iniwura/falsum/actions/runs/46543229272) passed on 5a617173db96925cbfc4d3b07bae0dc787e60147; 12 focused tests passed. Aggregate [artifact 15437018193](https://github.com/Iniwura/falsum/actions/runs/46543229272/artifacts/15437018193), ZIP SHA-256 a7695a58e7f5488d894d905f67ddcb88a85e877c594d21f982dc4671d5f61ed0.
- Same 46 candidates: verdict-only accepted 6/46 (13.0% coverage), abstained 40, panel-relative false accepts 0 and false rejects 3. Exact source-line baseline accepted 46/46, with 23 panel-relative false accepts and zero false rejects. FALSUM's stricter diff-hunk gate also accepted 46/46 and had exactly the same 23/0 panel-relative errors. All candidate lines already fell within valid new-side diff hunks; **no incremental benefit was measured**.
- The 11 references are dataset-described human-checked comments, but matching uses a published three-model LLM panel, not independent human AppSec adjudication. The candidate model was selected on the full benchmark; this is not a blind model-selection holdout. Repository identity disjointness is bounded, not a proof of complete independence. This is not same-intent Telegraph miner material or Ranking-use evidence.
- **Score impact: none.** Keep 78/100.

## Existing hard blockers

1. Licensed, independently authored same-intent SECURITY_REVIEW_GENERAL responses with human reference answers are not secured. The current six-pair packet fails local preflight (one reused rejected answer; 16.7% reuse vs 2% cap; five remaining vs 50-pair minimum). No official training gate or model training ran.
2. Qualified independent AppSec adjudication of the frozen packet / 39 ResQ source pointers is absent.
3. Independent ResQ Solana fork reproduction is absent. Owner-run CI is not independent adoption.
4. Telegraph's official docs and live node classify SECURITY_REVIEW_GENERAL as Judgment while the pinned offline kit resolves it as Hybrid. Do not build/register until reconciled.
5. Public EvalPool endpoints do not expose per-row Ranking use. Aggregate pool membership and eligibility are not proof of scoring impact.
6. PR Guard issue #187 comment attempt returned HTTP 403; no comment was posted and no permission bypass/repeated outreach is permitted.

## Other verified work to preserve

- [PR #234](https://github.com/Iniwura/falsum/pull/234): ResQ pinned SBF/runtime compatibility, 45 host tests and 42/42 original-ID SBF runtime tests; one README/implementation geofence mismatch and two contract/design questions. No independent reproduction or maintainer confirmation.
- [PR #240](https://github.com/Iniwura/falsum/pull/240): pinned PR Guard routed/fallback replay. FALSUM withheld clearance on two malformed raw routes; PR Guard's own fallback pipeline returned BLOCK. Retrospective compatibility only.
- [PR #243](https://github.com/Iniwura/falsum/pull/243): corrected report precision; raw-route REVIEW vs REJECT is not exact policy agreement.
- [PR #219](https://github.com/Iniwura/falsum/pull/219): one outside Axios version-claim counterexample converted into source-bound verification; not broad accuracy/adoption.
- [PR #233](https://github.com/Iniwura/falsum/pull/233): nine source-disjoint VulnSage records had zero model-output coverage and no human references.
- RealVuln maintainer merged the deterministic matching correction after [issue #68](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68) / [PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70). Genuine external benchmark impact, not Telegraph ranking impact.

## Next execution order before deadline

1. Inspect PR #245 exact diff and statuses; preserve its negative result. Do not claim a gain or tune on its seven PRs. Keep draft if any required check is unresolved; Vercel preview is rate-limited and branch-protection requirements are not exposed to the connected integration.
2. Work only on an actually obtainable licensed same-intent corpus or a genuine independent review/reproduction through existing discussions. Do not send repeated outreach or bypass 403 permissions.
3. Seek authoritative class reconciliation or validator evidence only if an existing permitted channel is available. Do not upload or register a mismatched adapter.
4. Re-score only when evidence supports a change under the fixed rubric. Do not award points for owner-run CI, additional tests or off-network results as network improvement.
5. At 1 December 2026 23:59 UTC, if score is below 90, stop hackathon-specific work and report the shortfall. No continuation beyond the deadline without new permission.

## Safety and demo

No official submission, external demo publication, deployment, payment, paid call, wallet action, signature, transaction, secret exposure or external account-setting change is authorized. No demo below 90/100. Recording has not been attempted because the threshold is unmet. If the threshold is later met but recording is unavailable, disclose that and provide a runnable 2–5 minute demo plan.


## Official evaluation-material intake boundary (1 December 2026)

The current [Telegraph Evaluation Material guidance](https://docs.telegraphprotocol.com/docs/bounties/evaluation-material) says to start with an open issue labelled `work:evaluator`; that issue defines public category, permitted scope, acceptance evidence and authorized submission channel. It also prohibits publishing hidden qualification prompts, expected answers, evaluation distributions, private node diagnostics, customer inputs or source credentials. A read-only query of the official bounties repository for open issues carrying `work:evaluator` returned zero results at this checkpoint. Therefore there is no currently discoverable issue-specific acceptance channel for a new FALSUM material contribution. Do not repurpose Mission 14 or another unrelated issue, upload material, or publish protected examples as a workaround. This is an external governance blocker, not evidence of material rejection.




## Latest Telegraph live readback — 1 December 2026 00:33 UTC

The last successful exact-head read-only contributor run [46546128644](https://github.com/Iniwura/falsum/actions/runs/46546128644) at 00:33 UTC returned **20/20 Eligible rows** for the public `/submit` comment address. Aggregate-only artifact [15438607758](https://github.com/Iniwura/falsum/actions/runs/46546128644/artifacts/15438607758), SHA-256 `674cec839f0a55fb29807ce72dde63f0e6e15f4d31761b397c24be7e5b72e010`.

A later 00:41 UTC attempt [46547211109](https://github.com/Iniwura/falsum/actions/runs/46547211109) returned HTTPError for the contributor-specific endpoint; that is unavailable/unknown, not zero. Its separate Intent-wide readback still returned 1,379 eligible rows, 11 eligible submitters, current epoch 90, active snapshot epoch 11 and runtime minimum 3; threshold reached. The contributor endpoint proves address-level row status only. The aggregate endpoint identifies no contributor or row, so it does not prove FALSUM's 20 rows are in the active snapshot or were used for Ranking. Cryptographic address ownership, maintainer acceptance, independent expert validation and adapter registration remain unverified.
## Growth evidence correction — 1 December 2026

Four original public technical updates are verified on four distinct dates (2, 17, 21 and 24 November) in [H2_VERIFIED_GROWTH_EVIDENCE.md](H2_VERIFIED_GROWTH_EVIDENCE.md). The official rules permit GitHub as a public developer channel. This supports the update/distribution evidence; it does not assign organizer points or prove adoption by itself.
