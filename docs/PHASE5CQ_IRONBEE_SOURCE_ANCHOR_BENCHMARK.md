# Phase 5CQ — IronBee source-bound evidence gate

**Status:** completed on exact head 5a617173db96925cbfc4d3b07bae0dc787e60147; negative incremental result.  
**Purpose:** test whether FALSUM's source-bound file/line/diff-hunk gate adds useful evidence discipline on a real external code-review cohort. This is a bounded retrospective component evaluation, not a model-accuracy claim or Telegraph ranking result.

## Frozen inputs

- External dataset: [ironbee-ai/code-review-benchmarks](https://github.com/ironbee-ai/code-review-benchmarks), MIT-licensed repository, exact commit [d7300e86b568dad527f501f50510ab5bdbff3bb5](https://github.com/ironbee-ai/code-review-benchmarks/commit/d7300e86b568dad527f501f50510ab5bdbff3bb5).
- Selection protocol: [Phase5CO](../data/phase5co-ironbee-security-ingestion-protocol.json), Git blob df4ba0236043f16da25e3cb976764124ac9fb662.
- Exact prompt protocol: [Phase5CP](../data/phase5cp-ironbee-prompt-reconstruction-protocol.json), Git blob 0b29f29adec3a78d1d72261e8c93de690723f6c9.
- New comparison protocol: [Phase5CQ](../data/phase5cq-ironbee-source-anchor-protocol.json), Git blob c86920b94b365c2620f1400bc6c8d2bfe90077f4.
- Candidate configuration: Claude Sonnet 5.5 / low / repeat 1.
- Exact prompt reconstruction was previously verified 7/7 across 144 changed files in [run 46195626407](https://github.com/Iniwura/falsum/actions/runs/46195626407).

The frozen cohort contains seven PRs across five repositories, 11 human-checked security-category reference comments, and 46 published candidate findings. It is adjacent source-level code-review material, **not** same-intent SECURITY_REVIEW_GENERAL miner responses or a substitute for actual Telegraph evaluation-pool pairs. All seven source PR identities, base/head SHAs, candidate trace blob hashes and prompt SHA prefixes are copied into the Phase5CQ protocol. No PR or finding is added or removed after inspecting FALSUM results. The protocol also records two pre-execution clarifications: the cal.com source owner is corrected to calcom/cal.com, and a security-category nonmatch is distinguished from a panel-explicit false positive. Neither changes the frozen cohort or selection. The protocol includes an explicit 1 December correction of the cal.com source owner to calcom/cal.com, matching the frozen Phase5CO source URL; no cohort, commit, prompt, candidate trace or metric changed.

## Source-disjointness boundary

The five current repositories are distinct from the eight repositories in the earlier Phase5CM ReviewBench cohort. The Phase5CO bounded historical audit scanned 535 commits, 3,966 reachable Git objects and 1,477 eligible UTF-8 text blobs; it found zero exact source-identity matches and zero hits across seven issue/PR searches.

This is **not complete source-independence proof**. Non-ancestor branches, unmerged PR refs, review comments/diffs, attachments, archived artifacts, aliases, semantic overlap and private Anjoman material were not exhaustively searched. One oversized historical blob was skipped. The candidate model was selected on the full 50-PR benchmark that includes these cases, and only repeat 1 is frozen. This is not a blind model-selection holdout.

## Comparisons

All three gates receive the same 46 candidate findings and exact pinned PR source identities.

1. **Verdict-only:** accept a finding when its published category is exactly security.
2. **Context-aware source-line baseline:** require an exact changed-file path and a positive line number that exists in the source file at the pinned PR head.
3. **FALSUM source-bound diff-hunk gate:** require the source-line baseline plus the line must lie within a new-side unified-diff hunk from that exact PR file.

The published three-model judge panel (Gemini 4 Argon, GPT-6.1 Sol and Grok 4.7) is reported separately as the semantic comparison reference. Its prior result matched 9/11 security comments and left two unmatched. The verdict-only projection selected six security-category findings: five mapped to security references and one did not. That is a security-category nonmatch, not automatically a panel-explicit false positive, because a candidate can match a non-security gold. The panel's explicit false-positive list is reported separately.

The panel is a model-family-diverse semantic judge, not independent human AppSec adjudication. The 11 comments are described by the dataset as human-checked, but the candidate-to-reference mapping is performed by the published LLM panel. No generalized precision/recall or human-gold accuracy claim is permitted.

## FALSUM gate policy

A candidate is accepted only if:

- its file path is a canonical relative path and exactly matches a changed file in the pinned PR;
- the file is present at the exact pinned head;
- its 1-based line number exists in that file; and
- the line falls within a new-side unified-diff hunk.

Missing, removed, renamed-by-alias, unavailable, oversized, non-UTF-8, malformed, out-of-range or non-hunk references abstain. The candidate output has no structured source snippet, so the runner does not extract code from prose or perform fuzzy matching.

The gate never emits Secure or Insecure. It only decides whether a candidate finding has a verifiable source location in the change under review. A valid finding about unchanged surrounding context may be abstained; this is measured rather than hidden.

## Metrics

The aggregate report records:

- accepted and abstained candidates, coverage and abstention;
- panel-matched security candidates retained or abstained;
- panel false-positive candidates retained or abstained;
- non-security gold matches and unlabelled candidates;
- security comments matched by an accepted candidate and comments unmatched by the published panel;
- per-PR counts and anchor-failure reasons.

“False accept” means a candidate the published panel labels false positive that the gate nevertheless accepts. “False reject” means a panel-matched security candidate the gate abstains. These are **panel-relative diagnostics**, not human-ground-truth errors.

## Reproduction

The PR workflow runs the frozen Phase5CO ingestion check, reconstructs the seven prompts using Phase5CP, fetches exact pinned PR metadata and source files read-only, and emits an aggregate-only artifact.

Run the following commands from the repository root:

    PYTHONPATH=src python -m unittest discover -s tests -p "test_phase5cq_ironbee_source_anchor.py" -v
    PYTHONPATH=src GITHUB_TOKEN="$GITHUB_TOKEN" python -m falsum.phase5cq_ironbee_source_anchor --out /tmp/PHASE5CQ-IRONBEE-SOURCE-ANCHOR.json

No raw prompt, source code, candidate response or gold comment is written to the artifact. No model inference, paid call, Telegraph upload, wallet/signature action, external repository write, official submission or demo publication is performed.

## Interpretation and score policy

This is a source-disjoint-by-repository-identity, bounded retrospective test of a FALSUM evidence component. It is not proof of complete source independence, independent human adjudication, full AppSec correctness, provider accuracy, Telegraph material acceptance or ranking use.

The fixed internal score remains 78/100 unless the measured result and its limitations justify a change under the existing rubric. No increase is pre-authorized. Official Evaluators scoring remains separate; no organizer score is assigned. No demo is permitted below 90/100.


## Exact-head result — 1 December 2026

[Exact-head run 46543229272](https://github.com/Iniwura/falsum/actions/runs/46543229272) passed; 12 focused source-anchor tests passed. Aggregate artifact [15437018193](https://github.com/Iniwura/falsum/actions/runs/46543229272/artifacts/15437018193), ZIP SHA-256 a7695a58e7f5488d894d905f67ddcb88a85e877c594d21f982dc4671d5f61ed0.

| Gate | Accepted | Abstained | Coverage | Panel-relative false accepts | Panel-relative false rejects |
|---|---:|---:|---:|---:|---:|
| Verdict-only category filter | 6/46 | 40/46 | 13.0% | 0 | 3 |
| Exact source-file/line baseline | 46/46 | 0/46 | 100% | 23 | 0 |
| FALSUM changed-hunk gate | 46/46 | 0/46 | 100% | 23 | 0 |

All 46 candidate lines already lay inside valid new-side diff hunks, so FALSUM's stricter condition made no difference to the context-aware source-line baseline. This is a negative incremental result. Error labels are relative to the published three-model LLM panel, not independent human AppSec gold. The 11 reference comments are dataset-described as human-checked, but matching is panel-derived; two were unmatched. The candidate model was selected on the full 50-PR benchmark, so this is not a blind model-selection holdout. Source disjointness is bounded to repository identities and a historical scan. This adjacent code-review cohort is not same-intent Telegraph material or Ranking-use evidence.

Full exact counts, cohort provenance and limits are in [the Phase5CQ result report](https://github.com/Iniwura/falsum/pull/246). The fixed internal score remains 78/100; no measured-improvement point is awarded.
