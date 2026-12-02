# Phase 5CQ — IronBee source-anchor benchmark result

**Date:** 1 December 2026  
**Status:** completed; negative incremental result  
**PR:** [#245](https://github.com/Iniwura/falsum/pull/245)  
**Exact head:** 5a617173db96925cbfc4d3b07bae0dc787e60147

## Frozen cohort

The protocol was committed before implementation in [phase5cq-ironbee-source-anchor-protocol.json](../data/phase5cq-ironbee-source-anchor-protocol.json). The runner revalidates the Phase5CO source roster, reconstructs the exact Phase5CP prompts, fetches the pinned source PRs read-only, and evaluates every candidate without post-result filtering.

- External dataset: [ironbee-ai/code-review-benchmarks](https://github.com/ironbee-ai/code-review-benchmarks), MIT licence, commit [d7300e86b568dad527f501f50510ab5bdbff3bb5](https://github.com/ironbee-ai/code-review-benchmarks/commit/d7300e86b568dad527f501f50510ab5bdbff3bb5).
- 7 PRs, 5 repositories, 144 changed files.
- 46 published Claude Sonnet 5.5 / low / repeat-1 candidate findings.
- 11 security-category reference comments described by the dataset as human-checked.
- 7/7 exact prompts reconstructed; 31 source files fetched; zero unavailable.
- Five repository identities differ from the eight repositories in the earlier Phase5CM cohort. The bounded historical audit found no exact matches in 535 commits, 3,966 Git objects and 1,477 eligible blobs, but complete independence is not proven.

## Exact results

[Exact-head workflow 46543229272](https://github.com/Iniwura/falsum/actions/runs/46543229272) completed successfully. The focused source-anchor suite passed 12/12 tests. The workflow uploaded aggregate artifact [15437018193](https://github.com/Iniwura/falsum/actions/runs/46543229272/artifacts/15437018193).

- ZIP SHA-256: a7695a58e7f5488d894d905f67ddcb88a85e877c594d21f982dc4671d5f61ed0
- Extracted JSON SHA-256: e73c6ea1d07b7942a319d5e85e0b3c4950798ce16df2badd1628614f50bf51cc

| Gate | Accepted | Abstained | Coverage | Panel-relative false accepts | Panel-relative false rejects |
|---|---:|---:|---:|---:|---:|
| Verdict-only security-category filter | 6 | 40 | 6/46 (13.0%) | 0 | 3 |
| Context-aware exact source-file/line existence | 46 | 0 | 46/46 (100%) | 23 | 0 |
| FALSUM exact changed-file/line/new-diff-hunk gate | 46 | 0 | 46/46 (100%) | 23 | 0 |

All 46 candidates passed the changed-hunk gate. FALSUM did not change any decision relative to the source-line baseline. This is a negative result for incremental benefit on this cohort. The verdict-only filter had zero panel-relative false accepts but rejected three panel-matched security candidates and abstained on 40/46.

## What the errors mean

The 23 false accepts and 3 false rejects are measured against the published three-model semantic panel (Gemini 4 Argon, GPT-6.1 Sol and Grok 4.7). They are not human-ground-truth errors. The 11 comments are dataset-described human-checked references, but candidate-to-reference mapping uses the LLM panel; two security comments remained unmatched by that panel. No independent human AppSec adjudication was performed.

The candidate Claude Sonnet 5.5 / low configuration was selected on the full 50-PR benchmark that includes these cases. Only repeat 1 is frozen. This is not a blind model-selection holdout. The source-disjointness claim is limited to repository identities and the bounded historical scan; non-ancestor refs, attachments, semantic overlap and private Anjoman material were not exhaustively searched.

The source-line baseline checks exact changed-file path and line existence at the pinned PR head. FALSUM adds a new-side unified-diff-hunk condition. Because every candidate line was already in a valid hunk, that stricter condition had no effect. The gate validates source anchoring only; it does not establish whether a vulnerability is true, exploitable or safe.

## Relevance to Telegraph

This is adjacent source-level code-review evidence. It is not same-intent SECURITY_REVIEW_GENERAL miner responses, does not satisfy the missing licensed paired Telegraph corpus, and provides no evidence of material acceptance, live adapter registration, Ranking use or network scoring improvement.

## Decision

- Preserve the result and do not tune the gate on these seven PRs.
- Do not award measured-improvement points for a zero-delta comparison.
- Keep the internal score at **78/100**: 19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption.
- Official Evaluators scoring remains separate and no organizer score is assigned.
- Keep PR #245 draft pending review of the exact head and required status checks; the Vercel preview was rate-limited by the free-tier daily deployment cap.

## Next actionable handoff

Before the 1 December 2026 23:59 UTC deadline, pursue only genuinely available independent evidence: licensed same-intent security-review responses with human reference answers, a qualified external AppSec adjudication, an outside ResQ reproduction, or organizer/validator confirmation of actual Ranking-material use. Do not substitute additional adjacent scanner corpora or owner-run tests for these gates. If the internal score remains below 90 at the deadline, stop hackathon-specific work and report the shortfall; do not continue afterward without new permission.
