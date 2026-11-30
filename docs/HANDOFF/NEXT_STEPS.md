# Exact continuation point — 30 November 2026

**Main:** `e0de8c8a9ac77a9f89ce2c93de94f359fc89fcb7`  
**Internal score:** 78/100  
**Pre-demo gate:** 90/100  
**Deadline:** 1 December 2026, 23:59 UTC

## Merged PR #206 — ReviewBench scorer-path reproducer

[PR #206](https://github.com/Iniwura/falsum/pull/206) merged at `e0de8c8a9ac77a9f89ce2c93de94f359fc89fcb7`. Its [exact-head workflow 46355757370](https://github.com/Iniwura/falsum/actions/runs/46355757370) passed the pinned baseline replay, patch application, patched replay and 3 upstream regression tests (3 passed, 0 failed). The controlled case moved augmented precision/recall from 0.667 to 0.500 by excluding one exact duplicate candidate. Matcher correspondences were supplied; this is a synthetic minimal scorer-input counterexample, not a real agent-output benchmark, accuracy estimate or network improvement. ReviewBench remains pull/read-only; no upstream patch or adoption is claimed. The merge commit's Vercel status later failed because the free-tier daily deployment quota was exhausted; all nine exact-head GitHub Actions runs and the pre-merge Vercel check passed.

Do not spend another run expanding this synthetic case. Monitor the existing [ReviewBench issue #118](https://github.com/review-bench/ReviewBench/issues/118) without repeated outreach; if the maintainer publishes a fix, compare against that new immutable commit.

## 1. Preserve PR #204 without bypassing checks

[PR #204 / Phase5DU](https://github.com/Iniwura/falsum/pull/204) is open at `dbd24f1426542cfe197b66e0b6c76f8bad5a6b63`.

- All 11 exact-head GitHub Actions workflow runs passed.
- The live public EvalPool status read at 03:15:41 UTC returned HTTP 200 and `ACTIVE_SNAPSHOT_CONFIRMED` at epoch 83.
- Seven automated review findings were addressed; the latest automated review found no major issue.
- Vercel reports failure for the current head due to the free-tier daily deployment limit. Branch-protection settings returned 403 through the connected GitHub integration, so whether Vercel is a required check is unknown.

Do not merge, disable the check, change deployment settings or pay to bypass this. Re-check only after the deployment quota naturally resets or the required-status policy can be read through permitted access. The previous 11/11 Actions result is already verified; do not rerun unchanged workflows just to count them again.

## 2. Highest-value measurement work

The requested same-Intent paired benchmark is still blocked by the lack of a licensed, independently authored, source-disjoint provider-response/reference corpus.

- The 80 PR Guard preference pairs remain excluded pending explicit permission in [issue #113](https://github.com/Iniwura/falsum/issues/113). No permission grant is recorded. Do not copy or execute those rows and do not repeat outreach.
- Phase5DR's eight pairs are public, small, preference-labeled and not blind. Do not expand or retune on them.
- Phase5DT's eight ReviewBench PR identities were already used in Phase5CM. It adds zero new source identities and does not provide same-Intent provider responses. Do not present it as a holdout.
- Do not expand RealVuln scanner-ranking data solely for points; preserve the earlier zero-candidate result and the accepted upstream deterministic-matching patch.

Next useful corpus must be licensed for reuse, frozen before candidate analysis, source-disjoint from all enumerated prior FALSUM cases, and contain complete same-intent inputs plus independently authored provider responses/reference decisions. Compare verdict-only, a credible context-aware evidence checker and FALSUM on identical inputs. Report exact false accepts, false rejects, coverage, abstentions and sample sizes. If no such corpus is accessible, record the blocker and do not manufacture accuracy.

## 3. Telegraph material use

Official [Anjoman documentation](https://anjoman.ai/docs/scoring/contribute-evaluation-data) says the pool is split into a hidden testing half and a ranking half. Per-row use is recorded internally when a miner is scored, but there is no public endpoint for that record.

The historical 20/20 eligible-row readback plus the live global active-snapshot result does not prove FALSUM row membership or use. Do not infer use from the global 1,379-row snapshot or from eligibility. A maintainer/validator confirmation or a new documented per-row usage interface is required; do not repeatedly contact maintainers.

## 4. Solana utility and independent reproduction

- Preserve the ResQ negative result: on 160 non-calibration package/advisory pairs, FALSUM decided 152 while SemVer decided 155; there were zero positive cargo-audit findings in that slice.
- Preserve the SolSec secure-fixture mismatch and the safe Needs changes mapping.
- The existing [issue #113](https://github.com/Iniwura/falsum/issues/113) is the single legitimate request for an independent ResQ/SolSec reproduction or qualified critique. No independent response is recorded. Do not send another request.
- Keep the Steady static observation private. Its disclosure policy requires a private security report; the connected repository integration does not provide that write path. Do not publish a public issue or vulnerability details.

## 5. Scoring and demo gate

Keep the fixed internal rubric at 19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility and 11/20 ecosystem impact/adoption: **78/100**. No points for author-run CI, ingestion-only work, static findings, packaging or unconfirmed adoption.

Official Evaluators scoring remains separate; the official organizer score is unknown. See [the current scorecard](../FALSUM_PREDEMO_SCORECARD_2026-11-30.md).

No demo below 90. At 90 or higher, record a truthful 2–5 minute walkthrough only if recording capability is actually available. Otherwise provide a runnable demo plan and disclose the limitation. Do not submit officially or publish externally without authorization.

If the score remains below 90 at **1 December 2026, 23:59 UTC**, stop hackathon-specific work unless the owner grants new permission.
