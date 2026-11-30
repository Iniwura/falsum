# Exact continuation point

**Superseding checkpoint:** [30 November verified checkpoint](2026-11-30-VERIFIED-CHECKPOINT.md). Read it before following the older steps below; Phase5DI raw replay is now confirmed irreproducible because original NVD response bodies were never retained. A public same-Intent PR Guard fixture directory was also found (10 filename-labelled captures), but the repository has no declared license for its fixtures or generated pair files and no independent reference labels; do not inspect or reuse repository data pending permission and reference provenance.

**Snapshot:** 29 November 2026  
**Current main after handoff merge:** `810129c8d3cdb3ebc4ae5a57d1f470853d15159d`  
**Underlying project code/evidence snapshot:** `336d36b7ed62186a088315347f1fa80a0176caf6`  
**Deadline:** 1 December 2026, 23:59 UTC  
**Internal score:** 78/100  
**Required before demo:** 90/100

## Phase5DI — exact raw replay investigation completed; preserve the failure

[PR #184](https://github.com/Iniwura/falsum/pull/184) remains open/draft at head `9200b6c44314eb7adde17060efb81813aa9c81b4`. Exact-head workflow [46250796401](https://github.com/Iniwura/falsum/actions/runs/46250796401) failed closed on its first NVD case: expected raw-body SHA-256 `ff6aefe0fe857dab805495f9dff1633476c70ca66960a81cf299ad42638a3ca3`, observed `3e2a6729af62e992bd1e40c76a57f11bc1b2eba5860f2e7e4c94d70e6a5cddf3`; zero of 15 responses matched and zero provider comparisons ran.

The investigation is complete. Phase5DG's runner reads the NVD HTTP body, parses it, and records its SHA-256, but it does not persist the raw response bytes. The authenticated Phase5DG artifact [15302544801](https://github.com/Iniwura/falsum/actions/runs/46243692539/artifacts/15302544801) contains an aggregate JSON report with response digests and parsed metric provenance, not original NVD response bodies. Therefore the exact historical bytes cannot be replayed, and the mismatch cannot be classified as serialization/envelope variation versus changed source content. Do not weaken the digest, substitute a current response, or claim exact replay.

[PR #200 / Phase5DQ](https://github.com/Iniwura/falsum/pull/200) is merged and provides the separately versioned parsed-projection replay. Its final exact-head workflow [46317448220](https://github.com/Iniwura/falsum/actions/runs/46317448220) passed. It confirms 5/5 NVD-primary cases, 10/10 no-primary cases where the adapter emits a secondary/CNA value in the manifest-declared primary field, and 15/15 numeric permutation invariance; one case remains source/type ambiguous because original metric ordering was not retained. This is parsed-projection compatibility evidence, not exact raw replay or accuracy.

**Disposition:** retain PR #184's failed source-replay record unchanged. Do not spend further time re-fetching the same mutable NVD API responses. Reopen this line only if the original response bodies are recovered from an authenticated capture archive; none are currently retained.

## Then triage the two completed negative PRs

### PR #167 — Phase5CV

[PR #167](https://github.com/Iniwura/falsum/pull/167) has a completed 18-case, 1,440-row replay. The stronger context-aware Verified Ask baseline dominates FALSUM on this cohort. The report is valuable because it shows a real limitation. Do not tune thresholds against this cohort or turn the result into a win. Review whether tests, report and claim boundaries are complete, then decide with the owner whether to merge the negative result.

### PR #160 — Phase5CQ

[PR #160](https://github.com/Iniwura/falsum/pull/160) has a completed IronBee panel-relative transfer test. The category-only baseline is substantially stronger than FALSUM. The labels are an LLM panel, not independent human AppSec gold, and the model config was selected on the broader benchmark. Preserve the negative result. Do not present it as model improvement. Review and recommend merge/close without changing the cohort.

### PR #29 — demo capture

[PR #29](https://github.com/Iniwura/falsum/pull/29) contains an actual Chromium 1920×1080 capture workflow for the older static evidence experience. It was left open pending footage review and subtitle/audio editing. It is not a finished demo. Do not spend time polishing video before the 90/100 gate is met and the current product story is fixed.

## High-value work after Phase5DI

Prioritize these in order:

1. **Independent human review.** Get a qualified security reviewer to adjudicate a small, source-disjoint, pre-registered cohort. Use a clear review protocol and publish disagreement/abstention. No self-review or LLM-only panel may be labelled human gold.
2. **Independent developer reproduction.** Obtain a forked workflow run or an independently executed reproduction from a developer outside the project. Capture the exact public evidence URL and commit. An author-run workflow is not independent.
3. **Actual integration proof.** Find a real app/provider integration path that can consume the narrow output without implying security clearance. Prove a concrete input → FALSUM evidence decision → safe output workflow, with an external developer confirming it.
4. **Measurement validity.** Use a genuinely source-disjoint cohort, frozen before execution, and compare against strong, competent baselines on identical inputs. Report false accepts, false rejects, coverage, abstentions and selective accuracy. If FALSUM loses, preserve it and fix the underlying policy before another fresh holdout.
5. **Mission-specific usefulness.** Check current live Intent schemas before proposing a contribution. Do not relabel existing rows to fit a new mission.
6. **Developer activation.** Prefer actual outside runs, review contributions, repeat integrations and accepted fixes over more social posts, star counts or author-controlled CI.
7. **Re-audit.** Re-score all six official criteria independently. No score increases without evidence that directly satisfies a criterion.

Do not open a new benchmark phase until its question, source-disjoint cohort, independent label source, strong baselines, success/failure criteria and score relevance are stated first.

## Stop conditions

- If source data cannot be re-authenticated, stop and report the limitation.
- If a strong baseline dominates, preserve the negative result and do not tune on the holdout.
- If independent human reviewers are unavailable, do not call labels gold.
- If an external API is rate-limited or inaccessible, record the exact error and continue with non-dependent tasks.
- If the task requires a wallet signature, upload, payment, purchase, transaction, signer change or official submission, stop for owner approval.
- If no evidence justifies moving 78 to 90, report that the gate is not met. Never manufacture points to meet the target.
