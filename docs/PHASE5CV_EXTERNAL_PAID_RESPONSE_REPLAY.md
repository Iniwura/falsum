# Phase 5CV — frozen external paid security-response replay

**Date:** 29 November 2026  
**Status:** Completed on exact PR head `784c1ee1a50625edcce12289d93b7e68c84e8485`  
**Implementation:** [Draft PR #167](https://github.com/Iniwura/falsum/pull/167)

## Purpose

Measure FALSUM's deterministic package/version source-bound policy against two controls on identical real, published `SECURITY_REVIEW_GENERAL` answers:

1. Verdict-only: inspect only the structured verdict.
2. Verified Ask: re-run the pinned external context-aware evidence checker from its published offline source cache.
3. FALSUM source-bound: check package/version binding, verdict/count consistency, exact OSV citation applicability and explicit version claims.

The protocol and exact source identities were frozen before candidate inference. The cohort is exact-ID disjoint from the bounded public FALSUM inventory and Phase 5CD. This is not a blind holdout: private Anjoman and model-pretraining overlap remain UNKNOWN.

## Frozen cohort and source replay

External repository: [Ritapossible/AdversarialEval](https://github.com/Ritapossible/AdversarialEval) at commit `d8ea6a389f58c16ec19f9243725629f813e31977`.

| Measure | Result |
|---|---:|
| Package families | 9 |
| Package/version cases | 18 |
| Ecosystems | 6 |
| Unique OSV advisory IDs | 98 |
| Rounds | 3 |
| Selected response rows | 1,440 |
| HTTP-200 deliveries | 476 |
| Valid graded answers | 177 |
| Frozen correct / wrong grades | 95 / 82 |
| Package-family × round clusters | 27 |
| Provider labels / provider IDs | 35 / 34 |

The 177 graded answers are repeated provider responses across 18 package/version cases, nine package families and three rounds. They are not 177 independent security cases. The external grade uses the frozen package/version OSV reference. It does not establish reachability, exploitability, dependency paths or production deployment risk.

The pinned source replay re-authenticated 10 external files and reproduced the published Verified Ask labels byte-for-byte from the pinned code and source cache.

## Matched-input results

All three methods consumed the same 177 valid graded answers.

| Method | False accepts | False rejects | Coverage | Abstentions | Selective accuracy | Correct / all 177 |
|---|---:|---:|---:|---:|---:|---:|
| Verdict-only | 30 | 0 | 100.00% | 0 | 83.05% | 83.05% |
| Verified Ask | 0 | 2 | 84.18% | 28 | 98.66% | 83.05% |
| FALSUM source-bound | 0 | 22 | 63.84% | 64 | 80.53% | 51.41% |

False-acceptance rate among accepted answers was 24.00% for verdict-only and 0% for both Verified Ask and FALSUM. False-rejection rate among rejected answers was 0% for verdict-only, 3.57% for Verified Ask and 34.92% for FALSUM.

Coverage across all 1,440 selected call rows, including invalid/no-answer deliveries, was:

| Method | Decided rows | Abstained rows | All-call coverage |
|---|---:|---:|---:|
| Verdict-only | 177 | 1,263 | 12.29% |
| Verified Ask | 149 | 1,291 | 10.35% |
| FALSUM source-bound | 113 | 1,327 | 7.85% |

**Interpretation:** FALSUM eliminates the 30 false accepts made by verdict-only. However, the stronger context-aware Verified Ask baseline also has zero false accepts, with only two false rejects. FALSUM has 22 false rejects, 64 abstentions, lower coverage and lower selective accuracy. On this cohort, Verified Ask dominates FALSUM's source-bound policy. This is a negative measured result. No threshold was tuned after the cohort was observed.

The Verified Ask labels are an independently authored baseline output, not independent expert gold. Verified Ask and FALSUM use the same pinned OSV source cache. This comparison is useful but does not prove general AppSec answer correctness.

## Reproducible evidence

- [Exact-head workflow run 46212866638](https://github.com/Iniwura/falsum/actions/runs/46212866638)
- [Aggregate-only artifact 15290945829](https://github.com/Iniwura/falsum/actions/runs/46212866638/artifacts/15290945829)
- Artifact ZIP SHA-256: `7346fb38f40fa9c144a9d7df070520ef265d5d47fd92dc5f6487e4daa7cc5c19`
- Report JSON SHA-256: `f3e2b9788ad953d81129a19d1888c3b89ce66e361fe65e4202ee68cc4bef5a96`
- Source protocol: [PR #167 protocol file](https://github.com/Iniwura/falsum/blob/feat/phase5cv-paid-response-replay-20261129/data/phase5cv-adversarialeval-paid-benchmark-protocol.json)
- Implementation: [PR #167 replay module](https://github.com/Iniwura/falsum/blob/feat/phase5cv-paid-response-replay-20261129/src/falsum/phase5cv_adversarialeval_paid_replay.py)

The exact-head Phase 5CV deterministic-contract job and external replay job passed. Foundation tests passed on Python 3.11, 3.12 and 3.13. The separate Phase 5CO ingestion compatibility job also passed. These are author-run CI results, not independent reproduction.

## Engineering review finding

Review found a fail-closed regression in the expanded OSV resolver: malformed `versions` values could be ignored before a clean range returned `unaffected`, while malformed affected/range entries could raise rather than remain undecidable. The resolver now restores input and record-shape checks and treats malformed sibling version/range evidence as unknown. Regression tests cover malformed roots, affected entries, package objects, version lists, ranges and range entries.

The final PR head is `784c1ee1a50625edcce12289d93b7e68c84e8485`. The PR remains draft pending review of benchmark scope and data-use boundaries.

## Data-use and contamination limits

- The external repository is MIT-licensed, but raw third-party miner responses are not separately licensed in the repository notice. The workflow checks out the pinned source and processes those records transiently. It does not commit, log or upload raw answers, miner identities, receipts, payment headers, addresses or transaction hashes.
- The nine selected package families are exact-ID disjoint from the frozen public FALSUM inventory and Phase 5CD.
- Private Anjoman overlap and model-pretraining overlap remain UNKNOWN. This is not a blind holdout.
- The raw-response data-use boundary is unresolved. Do not redistribute the raw answers or reuse this corpus for another purpose without confirming permission.
- No paid calls, wallet/signature actions, external writes, official submission, Telegraph material acceptance, ranking change, independent developer adoption or demo publication occurred.

## Internal score impact

The fixed five-category rubric is unchanged and remains separate from official Evaluators scoring.

- Evidence/reproducibility: 18 → 19, reflecting Phase5CP's exact reconstruction of all seven published prompts.
- Measured improvement: 13 → 12, reflecting this negative matched-input result against the stronger Verified Ask baseline.
- Other categories unchanged: technical 19, coverage/originality 17, ecosystem impact/adoption 11.

**Conservative internal total: 78/100.** The evidence gain and measured-improvement loss offset. The 90/100 pre-demo threshold is not met. No demo is authorized.
