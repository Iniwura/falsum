# Phase 5CM — ReviewBench security subset ingestion

**Status:** source roster frozen before ingestion implementation. This phase validates real, externally authored security-review records. It does not score FALSUM or establish accuracy.

## Frozen source

- Dataset: [review-bench/ReviewBench](https://github.com/review-bench/ReviewBench)
- Pinned commit: `86b8fd643e7bbcf41d1cdddd54cc450a420075d1`
- Repository license: MIT
- Test manifest Git blob: `c2db3dcc84ff29ed0be540fea87fcad791b2c58f`
- Selection notes Git blob: `ea313893664db3ecc10742aeb100b08f5a91277c`
- Frozen protocol: [data/phase5cm-reviewbench-security-ingestion-protocol.json](../data/phase5cm-reviewbench-security-ingestion-protocol.json)

The selection includes every PR in ReviewBench's published 25-task test subset that the pinned selection notes identify as having at least one security true-positive finding. The eight selected repositories are:

1. [PierreJanineh/TechDebtMCP#135](https://github.com/PierreJanineh/TechDebtMCP/pull/135)
2. [simnaut/emdash#2](https://github.com/simnaut/emdash/pull/2)
3. [cmik/apilix#12](https://github.com/cmik/apilix/pull/12)
4. [DisciplinedSoftware/Codebase-Conversion#1](https://github.com/DisciplinedSoftware/Codebase-Conversion/pull/1)
5. [vanyastaff/nebula#224](https://github.com/vanyastaff/nebula/pull/224)
6. [mheuss/chronicle#14](https://github.com/mheuss/chronicle/pull/14)
7. [scottlz0310/Mcp-Docker#29](https://github.com/scottlz0310/Mcp-Docker/pull/29)
8. [Marvell-Consulting/statswales-frontend#626](https://github.com/Marvell-Consulting/statswales-frontend/pull/626)

Each PR's base and head SHA, golden-record path and exact Git blob are frozen in the protocol. The ingestion runner re-fetches each file from the pinned dataset commit, verifies the Git blob, cross-checks the PR identity against the pinned 25-PR manifest, and checks the security labels and producer provenance.

## Observed subset

| Measure | Count |
|---|---:|
| Selected PRs / repositories | 8 / 8 |
| Security-category findings | 52 |
| TP labels | 27 |
| FP labels | 25 |

The deduplicated producer counts are preserved in the protocol and emitted by the runner. They are not standalone producer accuracy estimates.

## Exact-head ingestion result

- Workflow: [Phase 5CM ReviewBench security ingestion, run 46182012810](https://github.com/Iniwura/falsum/actions/runs/46182012810)
- Tested code/protocol head: `e1f4a8e03155463092ed4180c0441d3658f9ac1f`
- Unit tests: 4 passed.
- Exact source replay: 8 PR identities, 8 repositories, 52 security findings, 27 TP and 25 FP.
- Published test export: 25 PR keys and 342 TP-only gold findings; the export contains neither `tp_fp` nor `producer` fields and is not a candidate trace.
- Historical source-name audit: 34 prior FALSUM data protocol/result files checked, zero exact repository-name matches; this remains partial, not a complete source-identity proof.
- Artifact: [phase5cm-reviewbench-security-ingestion](https://github.com/Iniwura/falsum/actions/runs/46182012810/artifacts/15277943940)
- Artifact ZIP SHA-256: `0456937eae678575c4fe8c67e5477550ce81369de592fabfd2a4b6791098fb47`
- All 19 GitHub Actions check runs on the tested code/protocol head passed. No candidate scoring or model calls were performed.

## Why the published test export is not a candidate trace

The pinned ReviewBench [`scripts/sync-test-set.ts`](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1cdddd54cc450a420075d1/scripts/sync-test-set.ts)
(blob `d3c790fcd20994a404d22662c3ecae311d7f33f1`) reads the golden records,
filters `tp_fp === "tp"`, and exports a reduced finding shape. It deliberately
drops both `tp_fp` and `producer`. The resulting
[`corpus/test/findings.json`](https://github.com/review-bench/ReviewBench/blob/86b8fd643e7bbcf41d1cdddd54cc450a420075d1/corpus/test/findings.json)
(blob `a533d5e6988058e9edbf26bdfab109e57d86a564`) is therefore a TP-only gold
projection, not raw candidate output. The Phase5CM runner now verifies the pinned
export and generator, confirms all 25 manifest PR keys, and checks that no
`tp_fp` or `producer` fields survive. This is the concrete reason the
published test subset cannot support a leave-producer-out FALSUM comparison as-is.

## Label provenance and limits

ReviewBench's methodology says the initial TP/FP labels are produced by a Claude Sonnet 5 classifier and then reviewed and corrected by humans. Findings from different producers are deduplicated; the surviving finding retains the label. The authors explicitly caution that per-producer TP rates after deduplication are not standalone producer evaluations. The golden set is not exhaustive.

The official ReviewBench judging pipeline uses model calls for semantic matching and classification of unmatched candidate findings. No model calls or paid calls were made in this phase.

An existing [ReviewBench issue #118](https://github.com/review-bench/ReviewBench/issues/118) reports grader/verifier concerns in a Harbor Hub public-task copy. A maintainer acknowledged it on 20 November and said a fix was planned. The report targets a copied task revision; its applicability to the pinned `review-bench/ReviewBench` commit is not established. The pinned evaluator does include candidate/golden deduplication and producer exclusion, but no independent reproduction was performed. The connected GitHub account has read-only access to ReviewBench (`pull=true`, `push=false`), so no comment or outreach was made.
 The published test findings export is derived from gold TP findings, and the deduplicated golden records do not provide a verified complete independent raw trace for each producer. Therefore:

- No FALSUM candidate accuracy or measured improvement is claimed.
- No per-producer TP rate is treated as standalone accuracy.
- GitHub repository code search returned no exact-name matches for any of the eight selected repositories. Exact substring scans also found no matches in 34 historical FALSUM data protocol/result files at main commit `2f942e3e0202c77ca5d500edeaf383bf700f79a8`. The full checked-file list is frozen in the protocol. This remains a partial repository-name audit, not a complete source-identity proof: it does not exhaust every historical file, PR/issue body, archived artifact, alternate repository alias, or compare source commit/patch hashes.
- Original PR source code is not copied into FALSUM; the source repositories retain their own licensing terms.
- No ReviewBench leaderboard submission, maintainer outreach, Telegraph pool acceptance or adoption is claimed.

## Reproduction

The exact-source workflow is [Phase 5CM ReviewBench security ingestion](../.github/workflows/phase5cm-reviewbench-security-ingestion.yml).

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5cm_reviewbench_security_ingestion.py' -v
PYTHONPATH=src python -m falsum.phase5cm_reviewbench_security_ingestion --out /tmp/PHASE5CM-REVIEWBENCH-INGESTION.json
```

The output contains only pinned source identities, hashes, counts and limitations. It does not persist raw PR diffs or finding messages.

## Next gate

Complete the full historical source-disjointness audit. Then determine whether a complete producer-specific candidate trace can be obtained under the published terms and whether the ReviewBench judge can be replaced by a permitted no-cost, independently adjudicated path. Until both are resolved, keep this phase ingestion-only. Do not use these records to claim a measured FALSUM improvement or a Telegraph network score.
