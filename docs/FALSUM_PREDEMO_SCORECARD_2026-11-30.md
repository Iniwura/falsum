# FALSUM pre-demo scorecard — 30 November 2026

**Current internal score: 78/100. Not demo-ready.** The user's hard pre-demo threshold remains **90/100**. No demo, official submission or external publication is authorized below it.

## Fixed internal rubric

| Criterion | Score | Maximum |
|---|---:|---:|
| Technical quality | 19 | 20 |
| Evaluation coverage / originality | 17 | 20 |
| Measured improvement | 13 | 20 |
| Evidence / reproducibility | 18 | 20 |
| Ecosystem impact / adoption | 11 | 20 |
| **Total** | **78** | **100** |

This is the unchanged user-provided split. No points are awarded for author-run CI, packaging, ingestion-only work, static findings, or unconfirmed adoption.

## Official Evaluators scoring — separate

The verified official Evaluators rubric is documented in [H2_EVALUATORS_RUBRIC_2026-11-27.md](H2_EVALUATORS_RUBRIC_2026-11-27.md), extracted from the official rules client bundle (SHA-256 `91c72d3f8dee162a9bc3a17aa90306cfc5b2dba08bc5d38055485ecdab119844`).

| Official criterion | Maximum |
|---|---:|
| Measurement validity, quality discrimination and baseline evidence | 40 |
| Integrity and robustness | 15 |
| Reproducibility and protocol compatibility | 10 |
| Useful evaluation coverage and demonstrated improvement | 10 |
| Documentation and integration clarity | 5 |
| Organic growth, education and developer activation | 20 |
| **Total** | **100** |

Official technical minimum: **28/40** for measurement validity. Common competition floor: **70/100**. Official organizer score: **not assigned / unknown**. The internal 90/100 gate is independent and remains mandatory.

Sources: [Season II rules](https://hackathon.telegraphprotocol.com/rules), [official Intent catalogue](https://github.com/telegraphprotocol/bounties/blob/main/docs/INTENTS.md), [evaluation-material contribution requirements](https://anjoman.ai/docs/scoring/contribute-evaluation-data).

## Newest verified work

### Phase5DT — ReviewBench security corpus ingestion

- [FALSUM PR #203](https://github.com/Iniwura/falsum/pull/203).
- Pinned external source: [ReviewBench commit 86b8fd6](https://github.com/review-bench/ReviewBench/commit/86b8fd643e7bbcf41d1cdddd54cc450a420075d1), MIT.
- Eight security-TP PRs from eight distinct repository owners.
- 52 security findings (27 TP / 25 FP). The primary reference excludes 10 Semgrep-produced findings (1 TP / 9 FP) to avoid evaluating Semgrep against its own prior output, leaving 42 human-audited reference findings (26 TP / 16 FP).
- [Frozen protocol](../data/phase5dt-reviewbench-security-corpus-protocol.json) pins the source commit and all 13 relevant Git blob identities.
- [Ingestion report](PHASE5DT_REVIEWBENCH_SECURITY_INGEST.md).
- [Exact-head ingestion workflow](https://github.com/Iniwura/falsum/actions/runs/46336888816) on corrected head `5b0b32b12418166e8d6e94d0baecf26ecc4da105`.
- [Aggregate-only artifact 15340595885](https://github.com/Iniwura/falsum/actions/runs/46336888816/artifacts/15340595885).
- The first exact-head run exposed a field-name mismatch in the source-owner addendum; the script and test were corrected, and the corrected exact-head ingestion plus all eight other PR workflows passed.

This is a real, independently maintained, human-audited code-review reference corpus. **Cohort-lineage correction:** the exact same eight PR identities and 52 golden records were already ingested in Phase5CM; Phase5DT adds a Semgrep-excluded derived primary reference and a full-manifest owner-uniqueness check, but adds zero new source identities and is not a new held-out cohort. Its findings are not wholly human-authored or independent AppSec expert gold. The public test set is not blind. It does not provide complete provider response objects paired to the same Anjoman task. The official semantic matcher requires model calls and was not run. Phase5DT therefore calculates **no** FALSUM accuracy, false-acceptance, false-rejection, coverage or abstention metrics. It does not establish provider-response parity or Telegraph network impact. A follow-up audit of the full 219-PR ReviewBench manifest (177 owners) confirms each selected owner occurs exactly once; see the [source-owner addendum](../data/phase5dt-reviewbench-source-owner-disjointness-addendum.json). This proves source-owner disjointness within ReviewBench's full corpus, not against every prior/private FALSUM corpus; private Anjoman overlap remains unknown.

### Phase5DS — current official MiniCheck tokenizer path

- [FALSUM PR #202](https://github.com/Iniwura/falsum/pull/202).
- [Exact workflow 46331885080](https://github.com/Iniwura/falsum/actions/runs/46331885080).
- The pinned official MiniCheck tokenizer passed 3,040 checked-in and 3,040 generated vectors under Python 3.11, 3.12 and 3.13 with zero mismatches.
- This verifies a finite tokenizer compatibility set only. No model training, adapter export, inference-quality result, registration, ranking improvement or independent reproduction is claimed.

### Phase5DR — published external adapter comparison

- [FALSUM PR #201](https://github.com/Iniwura/falsum/pull/201).
- On the same eight preference pairs: verdict-only 6/8, context-aware SemVer 7/8, FALSUM source-bound 8/8, published external adapter 6/8.
- The sample contains eight pairs and six GHSA identifiers. The external adapter's published raw-score arithmetic was reauthenticated, but its inference was not rerun. Paired significance was not established. Authors used AI assistance; labels are preferences, not independent AppSec gold.
- This is a bounded preference-agreement result, not generalized security accuracy or a Telegraph ranking improvement.

## External impact and unresolved gates

- **RealVuln:** maintainer merged [PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70) after the FALSUM reproduction in [issue #68](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68). This is genuine upstream benchmark impact already represented in the existing ecosystem score; it is not a Telegraph ranking result.
- **Telegraph material:** the last captured readback (28 November) records 20/20 eligible rows for the operator-reported address and an aggregate pool of 1,379 rows / 11 submitters at epoch 72. The current [Anjoman contribution docs](https://anjoman.ai/docs/scoring/contribute-evaluation-data) specify that `/api/evalpool/submissions/mine` returns row hashes, case IDs and states, while `/api/evalpool/status` returns `snapshot` and `active_snapshot` aggregates. The docs explicitly say there is no public endpoint for the per-row use record; the node records use internally when a miner is scored. `eligible` means a row is in a frozen snapshot, but it may still be waiting for the next active epoch. Thus 20/20 eligible is evidence of an accepted individual contribution, not proof each row was active or actually used for ranking. Maintainer/validator confirmation is still needed for use. A fresh live endpoint read could not be completed because `devnode.telegraphprotocol.com` did not resolve in this run. Maintainer acceptance and canonical live adapter registration remain unverified.
- **PR Guard 80-pair corpus:** excluded pending explicit permission. The one request in [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113) has no permission grant. Do not repeat outreach or copy the data.
- **Official adapter kit:** current main is MiniCheck. The old ModernBERT tokenizer issue and [PR #9](https://github.com/telegraphprotocol/telegraph-wasm-baseline/pull/9) are based on the retired kit commit; do not treat them as current unresolved defects. The connected Telegraph repositories are read-only, so no upstream patch/adoption is claimed.
- **Solana app utility:** the existing ResQ and SolSec work remains owner-run compatibility/static evidence, not independent AppSec adjudication. No new independent Solana developer reproduction or confirmed external application adoption was obtained in this run.

## Next actionable handoff

1. Use the frozen ReviewBench corpus only for a clearly labeled offline, no-cost source-bound compatibility experiment. Do not call it a provider-response benchmark or blind holdout.
2. Obtain a licensed, independently authored, source-disjoint same-Intent provider-response/reference corpus. Keep the PR Guard data excluded until permission is explicit.
3. Establish actual Telegraph material admission and active-snapshot/ranking use through a verifiable per-row endpoint or maintainer confirmation; do not infer it from eligibility or aggregate pool counts.
4. Pursue independent Solana developer reproduction and a private disclosure path for the Steady static finding. Do not publish vulnerability details.
5. Preserve failed model/data gates and negative scanner results. Do not tune on public holdouts or claim improvements without matched-input measurements.

## Demo and deadline

- Internal score: **78/100**.
- Required: **90/100**.
- Recording: not started.
- Official submission: not made.
- External demo publication: not authorized.
- Paid calls, wallet/signature actions: none.

Official deadline: **1 December 2026, 23:59 UTC**. If the score remains below 90 at that deadline, hackathon-specific work stops unless the user grants new permission. No demo below 90.


## Phase5DU — ReviewBench duplicate-scoring regression

- [Reproduction report](PHASE5DU_REVIEWBENCH_DUPLICATE_SCORING_REPRODUCER.md).
- [Pinned upstream issue #118](https://github.com/review-bench/ReviewBench/issues/118), still open at the inspected source commit; maintainer acknowledged it and said a fix was planned.
- Exact ReviewBench commit: [86b8fd643e7bbcf41d1cdddd54cc450a420075d1](https://github.com/review-bench/ReviewBench/commit/86b8fd643e7bbcf41d1cdddd54cc450a420075d1). Four relevant source Git blob IDs are pinned in the Phase5DU protocol.
- Deterministic reproduction uses the actual upstream resolver and scorer with supplied matcher correspondences. A duplicate candidate is classified as an additional TP, raising augmented precision and recall from 0.500 to 0.667 in the controlled 2-golden / 3-candidate counterexample.
- [Proposed patch](../patches/phase5du-reviewbench-candidate-duplicate-dedup.patch) separates duplicates from truly unmatched findings, excludes duplicates from classification and the scored candidate denominator, and preserves candidates that also match a new golden.
- This is a synthetic minimal scoring-path reproducer, not a benchmark or accuracy result. No model or paid call was made. The other issue #118 concerns (bot-review leakage and network/API access) remain outside this patch.
- ReviewBench connected permission is pull/read-only; no upstream PR or issue comment was submitted. No maintainer adoption is claimed.
- **Score unchanged: 78/100 (19/20, 17/20, 13/20, 18/20, 11/20).** No credit for a reproducer or author-run CI.

### Next actionable handoff

1. Run the Phase5DU baseline reproducer against the exact pinned ReviewBench commit.
2. Apply the proposal only to the temporary checkout and run the patched regression tests.
3. Keep the patch in FALSUM until an authorized upstream contribution path or maintainer request exists.
4. Monitor existing issue #118 for a maintainer fix; do not repeat outreach.
5. Continue the separate same-Intent response corpus and actual Telegraph/Solana adoption work. Phase5DU does not close those gates.


## Phase5DW — live evaluator route and lifecycle readback (30 November 2026)

- [FALSUM PR #208](https://github.com/Iniwura/falsum/pull/208), exact source head ac2e576699ba0ce7dd86cb4b9bb8c29a3e3d2f90.
- [Live readback workflow 46370552092](https://github.com/Iniwura/falsum/actions/runs/46370552092) completed successfully. The workflow ran 13 offline contract tests, then performed GET-only reads of the eight exact canonical mission-family Intents and uploaded [artifact 15354640629](https://github.com/Iniwura/falsum/actions/runs/46370552092/artifacts/15354640629), 13,205 bytes; ZIP SHA-256 2cccb6d2473623676379dbb32177b64f3997e4d0ed7e96e28ab8a71579b380eb.
- Live SECURITY_REVIEW_GENERAL: evaluation.kind=judgment, evaluation.via=generic, bootstrap_evaluator=false, lifecycle active. The public detail therefore does not report an adapter-backed evaluator route for this child Intent at this read. It does not identify which generic evaluator is active.
- Live SMART_CONTRACT_AUDIT_GENERAL: evaluation.via=adapter, but lifecycle remains registered; the node reports that both input and output schemas are absent. This is a concrete example that an adapter route alone does not make an Intent callable.
- The other six mission Intents were also read. Seven of eight report via=generic; one (SMART_CONTRACT_AUDIT_GENERAL) reports via=adapter. Two remain registered because their response/input formats are missing. All eight report kind=judgment and bootstrap_evaluator=false.
- The probe now stores only allow-listed evaluator fields, lifecycle state/timestamp, HTTP status, and response digests. It no longer copies the full detail JSON, raw body excerpt, or free-text lifecycle reasons into the artifact. Tests cover malformed/missing fields and ensure unreviewed fields are omitted.
- The current SECURITY_REVIEW_GENERAL route is generic, not adapter-backed. This does not prove that no FALSUM adapter is registered at the family level, nor does it prove whether FALSUM rows are in the Ranking half or have affected miner scores. No public per-row use record is available; maintainer/validator confirmation remains necessary.
- Owner-run evidence only. This is not an independent reproduction, accuracy result, ranking improvement, or new adoption. The live read did not change the internal score.

**Score impact: none.** Preserve **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official Evaluators scoring remains separate; no organizer score is assigned.

### Next action

1. Resolve the family-level SECURITY_REVIEW adapter identity and child-intent routing with an authorized maintainer or public registration record; do not infer identity from via=generic.
2. Obtain private per-row Ranking-use confirmation for FALSUM's material or keep network use unproven.
3. Keep the 80 PR Guard pairs excluded until permission is granted; keep the same-Intent source-disjoint response corpus gate open.
4. Keep PR #207 unmerged while its Vercel quota/branch-protection requirement is unresolved. PR #208 may merge only after all exact-head checks pass.


Final Phase5DW exact-head verification on 30 November: all ten GitHub Actions workflows passed on ac2e576699ba0ce7dd86cb4b9bb8c29a3e3d2f90, including the live Intent readback. Vercel preview returned a free-tier build-rate-limit failure. PR #208 remains open and unmerged pending the external preview/branch-protection gate. Score remains 78/100.
