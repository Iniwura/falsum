# Phase 5CN — ReviewBench historical source-disjointness audit

**Status:** reproducible GitHub-search audit. This phase checks whether the eight frozen ReviewBench source identities already occur in FALSUM's searchable public repository history. It does not score FALSUM or establish semantic independence.

## Frozen source and query protocol

- Dataset: [review-bench/ReviewBench](https://github.com/review-bench/ReviewBench)
- Pinned dataset commit: 86b8fd643e7bbcf41d1cdddd54cc450a420075d1
- Frozen source roster: [Phase 5CM protocol](../data/phase5cm-reviewbench-security-ingestion-protocol.json)
- Search implementation: [phase5cn_reviewbench_source_disjointness.py](../src/falsum/phase5cn_reviewbench_source_disjointness.py)
- Workflow: [phase5cn-reviewbench-source-disjointness.yml](../.github/workflows/phase5cn-reviewbench-source-disjointness.yml)

For each of the eight source PRs, the audit searches the current FALSUM default branch, issue/PR titles and bodies, and searchable commit messages. Each query includes the exact source repository, source PR identity, base SHA, and head SHA. Results retain only paths, identifiers, titles, and URLs; no issue body, diff, source code, token, or secret is written to the artifact.

The workflow runs 24 authenticated GitHub Search API queries. Requests are spaced at 2.5 seconds. HTTP 429 and explicit rate-limit 403 responses honor Retry-After or X-RateLimit-Reset, with bounded retries. Search runs on main rather than alongside the large PR-check matrix to reduce concurrent secondary-rate-limit pressure. HTTP errors after bounded retries, incomplete search responses, truncated result sets, malformed API responses, and missing authentication fail closed or mark the report incomplete.

## Search scope and limits

- Code search covers the current default branch only.
- Issue search includes searchable issue and pull-request titles/bodies, including closed items.
- Commit search covers searchable commit messages.
- A positive hit is not automatically treated as overlap; it requires manual classification.
- Zero hits are not proof of semantic source disjointness.

The audit does not exhaust historical branches, deleted refs, every review diff, comments on PR review threads, archived workflow artifacts, GitHub attachments, alternate repository aliases, forks, private Anjoman material, or exact patch-content hashes. It therefore never sets complete_source_identity_proof to true.

## Exact-head result

This section is updated only after the hosted main-branch workflow completes.

- First PR-triggered live attempt: HTTP 429 on the first code-search request while the repository's other PR workflows were starting; no result artifact was produced.
- Main-branch run [46183993202](https://github.com/Iniwura/falsum/actions/runs/46183993202) also exhausted its bounded retries with HTTP 429; no result artifact was produced. The final response exposed Retry-After=21 and X-RateLimit-Reset=1795896392 (2026-11-28 20:06:32 UTC); the previous error omitted X-RateLimit-Remaining.
- The first backoff fix always waited for the later primary reset whenever both headers were present. Because the prior runner did not record X-RateLimit-Remaining, we could not establish whether the primary quota was exhausted. The next correction prioritizes Retry-After unless X-RateLimit-Remaining is zero, then waits for the primary reset. It also records the remaining-quota header and allows four bounded retries. Live search remains main-only, outside the PR matrix.
- Next main-branch run: pending.
- Queries: 24 expected.
- Status: pending.

## Why the benchmark remains blocked

The pinned ReviewBench tree contains golden records, agent configuration JSON files, the test manifest, and a TP-only corpus/test/findings.json export. It does not publish complete producer-specific raw candidate traces for the selected eight PRs.

The pinned [sync script](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1cdddd54cc450a420075d1/scripts/sync-test-set.ts) filters the gold records to tp_fp === "tp" and drops producer and label metadata. The exported 25-task findings file is therefore gold-only, not candidate output.

The pinned [judging instructions](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1/docs/JUDGING.md) say the local judge accepts already-produced candidate findings, then invokes a selected LLM for semantic matching and unmatched-finding classification. It does not generate candidate findings, accept precomputed judgments, or provide a no-cost independent adjudication route. No API key or paid judge call is authorized for this sprint.

ReviewBench issue [#118](https://github.com/review-bench/ReviewBench/issues/118) reports verifier concerns in a Harbor Hub copy at a different revision. The issue itself says applicability to the pinned repository revision is unproven. The pinned source was inspected; no independent reproduction was performed. The connected account is read-only on ReviewBench, so no upstream changes or comments were attempted.

## Reproduction

    PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5cn_reviewbench_source_disjointness.py' -v
    GITHUB_TOKEN="$GITHUB_TOKEN" PYTHONPATH=src python -m falsum.phase5cn_reviewbench_source_disjointness --out /tmp/PHASE5CN-REVIEWBENCH-SOURCE-DISJOINTNESS.json

The token is read-only and supplied by GitHub Actions. Do not paste it into a shell command, issue, artifact, or report.

## Score and next gate

The fixed internal score remains 78/100 unless later independent evidence changes one of its five categories. This audit alone cannot raise measured improvement or ecosystem adoption. Official Evaluators scoring remains separate; no organizer score is assigned.

Next:
1. Resolve any exact source-identity hits manually before calling this cohort source-disjoint.
2. Obtain complete producer-specific candidate traces under ReviewBench's terms, or select a separately licensed corpus that publishes them.
3. Find a genuinely independent, no-cost adjudication route. Do not call the private LLM judge, reconstruct candidate traces from deduplicated gold, or manufacture answer pairs.
4. Keep the eight-case Phase 5CD preference comparison exploratory and do not extrapolate it to AppSec accuracy.

No accuracy, adoption, Telegraph material acceptance, ranking use, or score increase is claimed by this audit.
