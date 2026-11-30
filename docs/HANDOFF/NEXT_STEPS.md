# Exact continuation point

**Snapshot:** 30 November 2026  
**Current main:** `74d4daeb4fb32541f1078970222511702d4162df`  
**Underlying project code/evidence snapshot:** `74d4daeb4fb32541f1078970222511702d4162df`  
**Deadline:** 1 December 2026, 23:59 UTC  
**Internal score:** 78/100  
**Required before demo:** 90/100

## Phase5DI status: source-drift diagnosis recorded; provider comparison remains blocked

[PR #184](https://github.com/Iniwura/falsum/pull/184) remains open and draft. Its v1 exact-source replay correctly failed closed:
- Expected raw response digest for the first CVE: `ff6aefe0fe857dab805495f9dff1633476c70ca66960a81cf299ad42638a3ca3`.
- First re-fetch digest: `3e2a6729af62e992bd1e40c76a57f11bc1b2eba5860f2e7e4c94d70e6a5cddf3`.
- Zero of 15 raw NVD responses authenticated; zero VulnRank comparisons ran.

The Phase5DG artifact was downloaded and verified. It contains only an aggregate JSON report: hashes and selected parsed metadata were retained, but original raw NVD bodies, response headers and the top-level API timestamp were not. The exact original body cannot be reconstructed from that artifact.

[Diagnostic PR #222](https://github.com/Iniwura/falsum/pull/222) compares the capture methods and records a bounded observation of the first CVE:
- [Run 46433843024](https://github.com/Iniwura/falsum/actions/runs/46433843024) obtained three HTTP 200 responses out of four requests. Their raw body hashes differed, while the canonical full-payload hash after removing only the top-level NVD timestamp was identical. The top-level timestamp changed on each response.
- A second run, [46433901771](https://github.com/Iniwura/falsum/actions/runs/46433901771), timed out on its first request.
- A third run, [46434986490](https://github.com/Iniwura/falsum/actions/runs/46434986490), completed all four requests with HTTP 200. All four raw body hashes differed; all four top-level timestamps differed; the canonical full-payload hash excluding only that timestamp was identical across all four and both User-Agent profiles.
- The current NVD projection had `lastModified=2026-11-30T13:13:17.500` and `vulnStatus=Analyzed`, versus Phase5DG's `2026-11-28T05:17:40.107` and `Modified`. The inspected CVSS v3.1 secondary score, source and vector remained unchanged; NVD-primary count remained zero.
- All reports are aggregate-only, and the 10 offline diagnostic tests passed. The completed run's ZIP hash was independently recomputed and matched GitHub metadata.
- This confirms volatile response-envelope bytes and later NVD metadata drift. It does not recover the original Phase5DG body or prove the exact composition of the old raw digest.

### Decision for Phase5DI

1. Preserve PR #184 v1 exactly. Do not alter its frozen hashes, substitute current NVD bodies, or report the 15-case provider comparison as complete.
2. Do not execute VulnRank until a new source snapshot is authenticated.
3. If NVD access becomes reliable, prepare a separately versioned v2 protocol. It must preserve v1's failed result, distinguish immutable CVE List records from mutable NVD API snapshots, and freeze a new 15-case cohort snapshot before candidate execution. A canonical full-payload digest may exclude only the volatile top-level timestamp; it must not be described as replaying the original raw bytes.
4. The NVD API has been intermittent, but one complete four-request diagnostic succeeded. If continuing Phase5DI, first freeze a separately versioned 15-case v2 capture protocol using the canonical full-payload hash that excludes only the top-level timestamp. Attempt one paced capture; if any case times out or fails identity checks, preserve the partial result and stop. Do not execute VulnRank until all 15 snapshots are authenticated and the new replay protocol is frozen.
5. No score increase is claimed. Internal score remains 78/100.

## Completed since the previous handoff

- PR #213 merged to main as commit `74d4daeb4fb32541f1078970222511702d4162df`. The strict Phase5DX/DY/DZ source-ID-corrected SBF build and local ProgramTest run passed; this is local SBF execution, not deployment or public-cluster proof.
- PR #221 adds a separate Phase5DS Foundation release digest lock. Exact-head Python 3.11/3.12/3.13 jobs and the repository Foundation tests passed. It remains draft/unmerged and adds no score.
- PR #222 records the bounded NVD envelope diagnostic above. It remains draft/unmerged because the planned four-request source observation did not complete.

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
