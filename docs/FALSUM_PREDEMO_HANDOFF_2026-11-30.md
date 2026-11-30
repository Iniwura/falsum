# FALSUM pre-demo handoff — 30 November 2026, 20:05 UTC

## Decision

**Internal score: 78/100. Pre-demo gate: 90/100. No demo.** Keep the user's fixed rubric unchanged:

| Criterion | Score |
|---|---:|
| Technical quality | 19/20 |
| Evaluation coverage / originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence / reproducibility | 18/20 |
| Ecosystem impact / adoption | 11/20 |
| **Total** | **78/100** |

Official Evaluators scoring is separate and remains unknown. The official general competition floor is 70/100; it does not replace the user's 90/100 gate.

## Current main and verified merges

Current main: [`60f243b27fb693d35043ab84ccf1d5575ad24aaf`](https://github.com/Iniwura/falsum/commit/60f243b27fb693d35043ab84ccf1d5575ad24aaf).

- [PR #219](https://github.com/Iniwura/falsum/pull/219) merged as `7cdb42558ac6c684a6f27e2ec8a0e2cc9f9a1c10`. Its exact code head `7c52b3ac71e937acba7901639addbec90ed5e382` passed 28/28 PR workflows. It freezes and verifies the outside developer's Axios 1.7.2/1.7.4 boundary counterexample, with unknown advisory IDs failing closed. This is one genuine counterexample and a merged fix, not a broad accuracy benchmark.
- [PR #220](https://github.com/Iniwura/falsum/pull/220) merged as `f6f18bedd43bfa6478fc69d82f5c3ab4409f7d8c`; it records the fixed internal score and official Evaluators evidence separately.
- [PR #233](https://github.com/Iniwura/falsum/pull/233) merged as `df193d758f6facbf68e5ce7a41b8eece44f0b9cd`; all 9 exact-head workflows passed. Its nine source-disjoint VulnSage CVE/commit records have 0/9 model-output coverage and no human reference answers or same-Intent provider responses. This is a paired-corpus availability blocker, not an accuracy result.
- [PR #234](https://github.com/Iniwura/falsum/pull/234) merged as `60f243b27fb693d35043ab84ccf1d5575ad24aaf` from exact head `5bee71d3781725c4933b3ed80625e9d4178945a4`. All 9 PR-triggered GitHub Actions workflows passed on that exact head, including [Phase5DX run 46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523).

### ResQ exact-head result

The pinned upstream source is [ResQ commit `76ac2d3765b7d5defa403c1b141e898782b4c923`](https://github.com/resq-software/programs/tree/76ac2d3765b7d5defa403c1b141e898782b4c923).

The final Phase5DX log reports 3/3 verified SBF builds and 3/3 disposable-identity checks. Phase5DY reports 45 tests passed, including all 34 expected integration tests individually observed and passed, with zero failures or ignored tests. Phase5DZ reports 3/3 original-declared-ID SBF builds and 42/42 local SBF runtime tests passed; tracked source remained unchanged. The aggregate artifacts are linked from [run 46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523).

The three behavior probes establish:
1. An Open-policy crossing outside the stored polygon is accepted, although the README says geofencing is enforced on-chain. This is a reproducible README/implementation mismatch.
2. A correctly signed route attestation is accepted without checking the stored `route_root`. This remains a contract question without a confirmed route-proof requirement.
3. A delivery record outside the polygon/altitude band is accepted. The README describes delivery as a separately coordinated immutable record, so this remains a design-boundary question, not a confirmed bypass.

[ResQ issue #105](https://github.com/resq-software/programs/issues/105) received one factual evidence update. No maintainer reply or independent reproduction is recorded. The connected ResQ repository permission is pull-only; no upstream source or account was changed.

**CI caveat:** the PR-head Vercel status was a free-tier build-rate-limit failure; all nine GitHub Actions workflows passed. The merged commit's Vercel status is success. The connected integration cannot read branch-protection settings (403), so whether Vercel was a required check could not be independently established. No paid retry or upgrade was attempted. Do not conceal this limitation.

## Official Evaluators and evaluation-material status

The official client-bundle extraction recorded in the scorecard gives the Evaluators categories as 40/15/10/10/5/20 (measurement validity; integrity/robustness; reproducibility/protocol compatibility; useful coverage/improvement; documentation/integration; organic growth/developer activation). The organizer has not assigned FALSUM an official score.

The current [Anjoman evaluation-pool guide](https://anjoman.ai/docs/scoring/contribute-evaluation-data) clarifies:
- Question material needs at least five contributors before it is used.
- The pool is split into a hidden Testing half and a Ranking half. Only Ranking material is asked of miners for epoch ranking.
- A use record is created only after a miner answer to a Ranking question is scored and the resulting ranking is applied.
- **There is no public endpoint for that use record.**
- `GET /api/evalpool/submissions/mine` exposes row status/reason and identities, not content or actual Ranking use.

The last recorded aggregate read, [run 46362673384](https://github.com/Iniwura/falsum/actions/runs/46362673384), observed epoch 84, 1,379 eligible rows and 11 eligible submitters, with latest and active snapshots matching. That global aggregate and the historical 20/20 eligible FALSUM rows do not prove FALSUM row membership in the active snapshot or Ranking use. The public docs' five-contributor question-material minimum and the endpoint's reported `min_submitters=3` are both recorded; no defect is inferred without authoritative clarification.

The [official adapter guide](https://anjoman.ai/docs/scoring/build-a-scoring-module) says the adapter class must match the live prefix kind and the registration check scores up to 30 questions (15 public pairs), requiring at least 70% correct ordering. The hidden competition split is not sent to the endpoint. The offline kit/live-node class conflict remains unresolved; the separate model-quality gate remains 1/8 and the dataset surface probe remains failed at 66.7% against a 65% maximum. No package export or registration is justified.

## Independent evidence already obtained

- Femtech-web supplied one same-Intent Axios version-boundary counterexample; PR #219 contains the source-bound fix. The follow-up has no further reply.
- Truvian's maintainer confirmed two stored memo fixtures field-for-field; this validates those records only, not general adoption or AppSec gold.
- Swiftbot Labs reconciled specific public ledger counts.
- RealVuln's maintainer merged and deployed the deterministic maximum-matching correction after FALSUM's reproduction ([upstream PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70), v4.0.0). This is genuine upstream benchmark impact, not Telegraph ranking improvement.
- PR Guard and Truvian public fixtures are already represented in existing Phase5Q/5AR/5CE/5X work. Do not duplicate those fixtures or present them as a new holdout.

## Open external gates

1. A qualified independent AppSec reviewer must adjudicate the frozen 14-pair candidate packet and/or the 39 ResQ source-pointer findings. The worksheet requires source-only Stage 1 before answer review, disclosure of prior exposure, dissent and abstentions. The 14-pair packet is retrospective and is not a blind holdout.
2. An independent Solana developer must replay the pinned ResQ SBF workflow and assess the source findings. Owner-run CI is not independent reproduction.
3. A licensed, source-disjoint same-Intent cohort with independent human reference answers is still missing. The nine VulnSage auxiliary records have no paired model outputs; the external 80-pair VULNERABILITY_TRIAGE material is a different Intent and has no permission for reuse.
4. Actual FALSUM row-level Ranking use requires a private use record or organizer/validator confirmation; public docs explicitly say no public endpoint exposes it.
5. The official adapter class conflict needs authoritative live-node clarification, but even resolving it would not cure the failed dataset/model gates.

## Next action

The remaining high-value work is externally gated, not another batch of first-party tests:

- Owner: arrange the qualified reviewer and independent Solana replay; request authorized row-use evidence from the node operator/organizer; secure licensed same-Intent reference material.
- Assistant: do not send repeated nudges, impersonate a reviewer, query a wallet address from repository history, upload/sign/pay, or manufacture labels. Preserve negative results and update the score only when new evidence directly changes a rubric category.
- Keep PR #207 and this documentation PR unmerged while Vercel/branch-protection requirements remain unresolved. The current docs PR has 7/7 GitHub Actions success on its recorded head but a Vercel build-rate-limit failure; no paid bypass.

**Deadline:** 1 December 2026, 23:59 UTC. If the fixed internal score is still below 90/100 then, stop hackathon-specific work and report the shortfall. No demo, official submission, deployment, wallet/signature action or external publication is authorized below the gate.

## 30 November follow-up: exact-head replay repair and external corpus gate

### Phase5BO historical-result assertion repair

- The exact-head run [46500871491](https://github.com/Iniwura/falsum/actions/runs/46500871491) exposed a test-import error in the first repair attempt. The earlier failure [46464966358](https://github.com/Iniwura/falsum/actions/runs/46464966358) was the byte-for-byte comparison of the frozen historical result (4 prerelease cases) against a recomputed report (5, with explicit metadata correction).
- The scoped PR #231 branch now tests the real offline audit against the frozen result, verifies the historical Git blob, preserves all 14 case decisions and policy scores, and normalizes only the documented prerelease-count correction before exact comparison.
- Current code head: [`bd76bfe6b6b88b5c489c177432c32eb1d6e6053b`](https://github.com/Iniwura/falsum/commit/bd76bfe6b6b88b5c489c177432c32eb1d6e6053b). Exact-head run [46501294518](https://github.com/Iniwura/falsum/actions/runs/46501294518) is queued. Do not call this fix verified until the Phase5BO matrix passes on this head. The previous test-import failure is not evidence of a product defect and receives no score credit.

### ReviewBench candidate-duplicate issue

- The upstream issue [review-bench/ReviewBench#118](https://github.com/review-bench/ReviewBench/issues/118) remains open with one maintainer acknowledgement and no confirmed fix.
- Current upstream main at [`86b8fd643e7bbcf41d1cdddd54cc450a420075d1`](https://github.com/review-bench/ReviewBench/commit/86b8fd643e7bbcf41d1cdddd54cc450a420075d1) still appears to classify one-to-one duplicate matches as unmatched candidates and count every unmatched classifier TP. The new golden-corpus deduplication is a different path; it does not establish candidate-scoring deduplication.
- A commit-pinned clarification was prepared, but the connected GitHub integration returned HTTP 403 for adding another issue comment. No alternative account or channel was used. Treat upstream confirmation/adoption as externally blocked.

### Corpus decision

- No new same-Intent, independently authored paired corpus with reusable human reference answers was secured this run.
- Do not import datasets whose task intent differs or whose data-level license/provenance is unclear. The existing NVD snapshot path remains a source-ingestion harness, not a paired response benchmark. Its live retry has not been independently verified.

### Score

Internal score remains **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). No points for owner-run CI, source-level review, or unconfirmed adoption. No demo below 90.

### Telegraph data gate: exact negative result (30 November)

The read-only diagnostic on [exact-head run 46501294517](https://github.com/Iniwura/falsum/actions/runs/46501294517) completed successfully as a diagnostic, while confirming that the current draft is not eligible:

- `network_eligible=false`
- `official_gate_ran=false`
- `model_training_authorized=false`
- Only 6 training pairs are present; the preflight says at least 50 are needed for the official 2% single-negative cap.
- One rejected answer is reused in 1/6 pairs (16.7%, above the 2% cap).

The workflow deliberately expects this data-quality failure and confirms that no training or Telegraph submission occurred. Removing or paraphrasing the repeated answer would not solve the 6-versus-50 shortage and would not create independent references. No synthetic rows or labels were added. This is a hard evidence/eligibility blocker, not a reason to lower the internal threshold.

### Phase5EB/EC + Phase5BO exact-head replay completed

The scoped retrospective branch `feat/phase5eb-ec-historical-count-fix-20261130` at [`bd76bfe6b6b88b5c489c177432c32eb1d6e6053b`](https://github.com/Iniwura/falsum/commit/bd76bfe6b6b88b5c489c177432c32eb1d6e6053b) now has **16/16 PR-triggered workflows passing**.

- Phase5BO passed on Python 3.11, 3.12 and 3.13. Each job ran 17 tests and replayed 14 frozen cases from committed snapshots only.
- The candidate and structured claim/action checks remain 14/14. The corrected prerelease count is 5; the historical result remains 4. The exact historical blob and all historical case decisions/policy scores are preserved.
- Phase5EB and Phase5EC retrospective replays passed. These replays verify reproducibility on existing records; they are not new held-out examples or independent human labels.
- The Telegraph data-gate workflow passed as a diagnostic while correctly reporting the draft ineligible, as recorded above.

This closes the Phase5BO CI defect only. PR #231 remains draft and unmerged; no internal score change is justified.

### Phase5DI v2 live-capture gate

PR #223 contains a pinned 15-record NVD snapshot-capture harness and an immutable retry marker, but the live capture artifact is still absent. The workflow is `workflow_dispatch` plus a push trigger on the retry marker; the workflow file itself exists only on the draft PR branch, not on default `main`. The connected GitHub integration exposes no workflow-dispatch action, and the execution container has no outbound network. The marker is frozen and will not be edited or duplicated to force another request.

The precise remaining dependency is a manual Actions dispatch by an authorized repository maintainer after reviewing the pinned protocol. Until that one-time read-only capture produces all 15 authenticated NVD records, this remains an ingestion harness rather than a validated live snapshot or paired same-Intent benchmark. No provider, Telegraph /ask, paid call, wallet, signature or transaction was run.

