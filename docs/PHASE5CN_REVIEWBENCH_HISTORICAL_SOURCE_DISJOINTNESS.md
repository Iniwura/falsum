# Phase 5CN — ReviewBench historical source-disjointness audit

**Status:** the first GitHub code-search attempt was incomplete for all eight source identities. The revised audit replaces that unusable surface with a bounded scan of the pre-roster FALSUM Git history plus searchable issue/PR titles and bodies. The source roster remains frozen; no candidate inference is performed.

## Frozen source roster and cutoff

- Dataset: [review-bench/ReviewBench](https://github.com/review-bench/ReviewBench)
- Pinned dataset commit: `86b8fd643e7bbcf41d1cdddd54cc450a420075d1`
- Frozen source roster: [Phase 5CM protocol](../data/phase5cm-reviewbench-security-ingestion-protocol.json)
- Roster was introduced in [PR #151](https://github.com/Iniwura/falsum/pull/151).
- Exact pre-roster cutoff: [PR #151 base commit `469482da855783aa3a79c40288f55aec4677cdfa`](https://github.com/Iniwura/falsum/commit/469482da855783aa3a79c40288f55aec4677cdfa).
- Audit protocol: [Phase 5CN history-scan protocol](../data/phase5cn-reviewbench-history-scan-protocol.json), pinned Git blob SHA-1 `5e05d71764f96e9b69684352c7f87ff3db2ff6a8`.

The cutoff is the exact main-branch base of PR #151, before the frozen ReviewBench source identities and ingestion artifacts were introduced. This avoids counting the roster itself or later audit documentation as historical overlap.

For each of the eight frozen source PRs, the scan checks four exact identity forms: repository path, repository path plus PR number, base SHA and head SHA.

## Historical Git scan

The workflow uses `actions/checkout` with `fetch-depth: 0`, then scans all unique Git objects reachable from the frozen cutoff commit:

- Every reachable commit message is searched.
- Every UTF-8 text blob up to 5,000,000 bytes is searched.
- Binary blobs containing NUL, non-UTF-8 blobs and larger blobs are counted and skipped.
- Only object SHA, path, source identity and matched-term labels are written to the aggregate artifact. No source contents are persisted.
- Historical deleted files remain in the object graph and are included.

This covers the main-branch ancestry up to the exact cutoff. It does not include unmerged PR refs or historical branches that are not ancestors of that commit.

## Searchable issue and PR metadata

The runner performs eight authenticated GitHub issue-search queries, one per frozen source identity. GitHub issue search covers searchable issue and pull-request titles/bodies. A truncated result set or `incomplete_results=true` marks the audit incomplete. Positive hits require manual classification.

The earlier 24-query implementation also used GitHub code search. Its exact-head run [46185009934](https://github.com/Iniwura/falsum/actions/runs/46185009934) returned zero reported hits, but `incomplete_results=true` for all eight code queries. That run is **not** evidence of no code overlap. The revised scanner does not count those results.

## Remaining scope limits

This audit still cannot prove complete source independence. It excludes:

- Non-ancestor historical branches and unmerged PR refs.
- PR review comments, issue comments and review diffs.
- Archived workflow artifacts and attachments.
- Private Anjoman material.
- External repository aliases, forks and semantic similarity.

A positive match must be classified manually; a zero-match result only means no exact identity string was found in the scanned scope.

## Why the benchmark remains blocked

The pinned ReviewBench tree contains golden records, agent configuration JSON files, the test manifest and a TP-only `corpus/test/findings.json` export. It does not publish complete producer-specific raw candidate traces for the selected eight PRs.

The pinned [sync script](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1cdddd54cc450a420075d1/scripts/sync-test-set.ts) filters golden records to `tp_fp === "tp"` and drops producer and label metadata. The exported 25-task findings file is gold-only, not candidate output.

The pinned [judging instructions](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1/docs/JUDGING.md) say the local judge accepts already-produced candidate findings, then invokes a selected LLM for semantic matching and unmatched-finding classification. It does not generate candidate findings, accept precomputed judgments or provide a no-cost independent adjudication route. No API key or paid judge call is authorized.

## Reproduction

The hosted workflow fetches full history automatically. For a local clone, ensure the cutoff commit is present and run:

    git fetch --unshallow 2>/dev/null || true
    PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5cn_reviewbench_source_disjointness.py' -v
    GITHUB_TOKEN="$GITHUB_TOKEN" PYTHONPATH=src python -m falsum.phase5cn_reviewbench_source_disjointness --out /tmp/PHASE5CN-REVIEWBENCH-SOURCE-DISJOINTNESS.json

The token must be read-only and must never be printed or included in artifacts.

## Exact-head result

The revised audit completed successfully on main commit e831d1612b67770cc97f4f1b5d0145aaa0216050:

- [Hosted run 46189877369](https://github.com/Iniwura/falsum/actions/runs/46189877369)
- [Aggregate artifact 15281083617](https://github.com/Iniwura/falsum/actions/runs/46189877369/artifacts/15281083617)
- Artifact JSON SHA-256: 97a2181fc3834cabac5f37b92e5095e5ecd256a93c094a9fc4ea5bc34c308f5b

| Measure | Result |
|---|---:|
| Frozen source identities | 8 |
| Historical commits | 527 |
| Git objects | 3,876 |
| Blob objects | 1,445 |
| Eligible UTF-8 text blobs scanned | 1,444 |
| Large blobs skipped | 1 |
| Binary / non-UTF-8 blobs skipped | 0 / 0 |
| Historical blob / commit-message identity matches | 0 / 0 |
| Complete issue/PR title-body queries | 8/8 |
| Issue/PR title-body hits | 0 |
| Overall status | NO_EXACT_MATCHES_IN_SCANNED_PRE_FREEZE_HISTORY_OR_SEARCHABLE_ISSUES |

This is a useful negative exact-identity result within the frozen scope. It supersedes the earlier 34-file substring scan and the incomplete GitHub code-search results. It is **not** a complete source-disjointness proof: one oversized blob was skipped, non-ancestor branches and unmerged PR refs were excluded, and issue comments, review diffs, archived artifacts, private Anjoman material, aliases and semantic overlap remain unsearched. The report correctly keeps complete_source_identity_proof=false.

The result does not supply candidate traces, independent labels, an accuracy comparison, or evidence of Telegraph pool use. No score increase is justified.

## Score and next gate

The fixed internal score remains 78/100 until evidence supports a change. This audit cannot raise measured improvement or ecosystem adoption. Official Evaluators scoring remains separate; no organizer score is assigned.

The ReviewBench ingestion remains **ingestion-only**, not a FALSUM accuracy benchmark. No candidate inference, paid call, independent AppSec gold label, adoption, Telegraph pool acceptance or ranking-use claim is made.

Next:
1. Manually classify any exact identity hits.
2. If the scoped history and issue scan finds no exact hits, retain the result as partial source-disjointness evidence, not proof.
3. Obtain complete producer-specific candidate traces under ReviewBench's terms, or select a separately licensed corpus that publishes them.
4. Find a genuinely independent, no-cost adjudication route. Do not reconstruct candidate traces from deduplicated gold or manufacture answer pairs.
5. Continue genuine ResQ/Truvian reproduction requests only through existing discussions, without repeated outreach.

No demo below 90.
