# Exact continuation point

**Snapshot:** 29 November 2026  
**Current main after handoff merge:** `810129c8d3cdb3ebc4ae5a57d1f470853d15159d`  
**Underlying project code/evidence snapshot:** `336d36b7ed62186a088315347f1fa80a0176caf6`  
**Deadline:** 1 December 2026, 23:59 UTC  
**Internal score:** 78/100  
**Required before demo:** 90/100

## Start here: open PR #184, Phase5DI

[PR #184](https://github.com/Iniwura/falsum/pull/184) is the most immediate unfinished source-bound investigation.

It attempts to execute the pinned VulnRank parser/selector/Telegraph adapter against 15 NVD responses previously authenticated by Phase5DG. The exact-head run failed closed before comparing provider code:

- Expected raw response digest for the first CVE: `ff6aefe0fe857dab805495f9dff1633476c70ca66960a81cf299ad42638a3ca3`.
- Re-fetched digest: `3e2a6729af62e992bd1e40c76a57f11bc1b2eba5860f2e7e4c94d70e6a5cddf3`.
- Zero of 15 raw NVD responses matched the frozen digests.
- Zero provider comparisons completed.
- The protocol tests passed, but the external comparison did not run.
- No score increase is claimed.

### Exact next action for Phase5DI

1. Check out PR #184 and read its protocol, runner, tests and report:
   - `data/phase5di-vulnrank-nvd-response-protocol.json`
   - `src/falsum/phase5di_vulnrank_nvd_replay.py`
   - `tests/test_phase5di_vulnrank_nvd_replay.py`
   - `docs/PHASE5DI_VULNRANK_NVD_RESPONSE_REPLAY.md`
2. Inspect Phase5DG's frozen capture method and exactly what its SHA-256 represents. Determine whether the old digest was over the full HTTP response envelope, a canonicalized body, or a parsed/extracted representation. Do not guess.
3. Fetch one CVE response independently and compare the old capture metadata to the current NVD response. Identify whether the mismatch is:
   - genuine source/content drift,
   - serialization/envelope variation,
   - response ordering or volatile metadata,
   - or a bug in the capture/digest protocol.
4. If the original raw response bytes were not retained, record that the exact replay is not reproducible from the saved artifact. Do not relax the hash, substitute today's response, or claim the 15-case replay passed.
5. Only if a defensible method exists, prepare a **new separately versioned protocol** that preserves the old failed run and clearly distinguishes immutable CVE List records from mutable NVD API response snapshots. Re-freeze new bytes before executing VulnRank. Keep the cohort retrospective, not blind.
6. Re-run the pinned VulnRank code only after the source-authentication gate is valid. Report exact NVD-primary vs secondary/CNA field provenance. A secondary score in a field declared NVD-primary is a field-contract mismatch, not proof that the numeric CNA score is wrong.
7. Ask for an independent developer reproduction only through a permitted, transparent channel. The previous VulnRank issue attempt returned HTTP 403; no issue was posted. Do not use another identity to bypass permissions.
8. Re-score only if a new result materially improves the fixed rubric and survives a strict judge audit. No automatic points for CI.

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


## 30 November 2026 — current actionable handoff

1. **Phase5DI v2 capture:** [PR #223](https://github.com/Iniwura/falsum/pull/223) remains draft. Code/test head `76e05f2c61d354f41be324aa9b591b92b2dd77bb` passed seven PR workflows, including redirect, endpoint, body-framing and strict-JSON regressions. Latest branch head `985582682c6635a645ed14bf423755c32f298308` only changes the live-capture workflow to manual-only and has no new PR workflow result. The 15-case NVD capture remains unexecuted; do not treat offline CI as a live source-capture result. V2 retains canonical hashes/projections, not raw response bodies.
2. **Do not expand RealVuln or PR Guard for points.** The former already produced a negative candidate result; the latter's 80 rows are a different Intent and currently lack a repository/evaluation LICENSE. No reuse without permission.
3. **Independent same-Intent material remains the critical blocker.** Require licensed provider responses and independent reference decisions, source-disjoint identities frozen before execution, at least five contributors and ten usable pairs before claiming the official 30-pair evaluation path. Preserve the current six training pairs / zero independent reviews as a negative gate.
4. **Preserve Phase5EB accurately.** [PR #225](https://github.com/Iniwura/falsum/pull/225) merged at `2741ba06e12753814a101daac0d1ff274e7a4859`. It records 24/24 through the production resolver on the same historical 24 cases; Phase5BN's 22/24 adapter result remains unchanged. No score increase.
5. **External reproduction:** do not repeat requests on [ResQ issue #105](https://github.com/resq-software/programs/issues/105) or FALSUM issue #113. Wait for the existing developer/maintainer responses; the ResQ SBF result is owner-run compatibility, not adoption.
6. **Current internal gate:** 78/100 against the fixed 90/100 pre-demo threshold. No demo or official submission below 90. Official competition deadline: 1 December 2026, 23:59 UTC.

If an external corpus, live capture, or independent review remains unavailable, keep the score unchanged and report the exact blocker. Do not replace missing evidence with more constructed tests or owner-run CI.
