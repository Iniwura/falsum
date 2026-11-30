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

### Phase5DU — live public EvalPool snapshot state

- [FALSUM PR #204](https://github.com/Iniwura/falsum/pull/204).
- [Exact-head live read run 46338250883](https://github.com/Iniwura/falsum/actions/runs/46338250883); [aggregate artifact 15340768021](https://github.com/Iniwura/falsum/actions/runs/46338250883/artifacts/15340768021).
- Read at 2026-11-30 02:01:02 UTC; HTTP 200; current epoch 83.
- The latest and active snapshots match: corpus version `e08f9e9d3077c4f3939a7f9c6267d3fcf512078063fd111892656bcec86efb9c`, 1,379 rows, 11 submitters, activation epoch 11. The endpoint reports 1,379 eligible rows and 44 rejected as near-duplicates; 11 eligible submitters exceed the minimum of 3.
- This confirms a global active `SECURITY_REVIEW_GENERAL` snapshot. It does **not** prove that FALSUM's 20 previously reported eligible rows are members of that snapshot or were used in a miner score. The public endpoint has no per-row use record. No score points are awarded for global pool activity alone.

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
- **Telegraph material:** the 28 November operator-reported readback records 20/20 eligible rows for the submitter; that address is not reproduced here. The fresh [Phase5DU live status check](https://github.com/Iniwura/falsum/actions/runs/46338250883) confirms that the global `SECURITY_REVIEW_GENERAL` pool is active at epoch 83: the latest and active snapshots match at 1,379 rows / 11 submitters, with 11 eligible submitters against a minimum of 3. The endpoint reports 44 rejected rows as `near_duplicate`. The [aggregate artifact](https://github.com/Iniwura/falsum/actions/runs/46338250883/artifacts/15340768021) is pinned by response SHA-256 in the Phase5DU report. The public API does not expose per-row miner use, and this global read does not prove the 20 FALSUM rows were included in the active snapshot or affected a miner score. The previous eligibility result is evidence of accepted material, not proven scoring impact. Maintainer/validator confirmation and canonical live adapter registration remain unverified.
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


### Phase5DU transport-integrity review follow-up — 30 November 2026

A code review found that a valid-looking body shorter than its declared Content-Length could be accepted by HTTPResponse.read1() at EOF. The probe now rejects mismatches as INCOMPLETE_RESPONSE before JSON parsing and retains only declared/received byte counts. Three real HTTPResponse transport cases are covered: truncated body rejected, exact declared length accepted, and absent Content-Length accepted.

- [Exact-head Phase5DU workflow 46343807778](https://github.com/Iniwura/falsum/actions/runs/46343807778): live read succeeded and all 8 focused tests passed.
- [Foundation matrix 46343807804](https://github.com/Iniwura/falsum/actions/runs/46343807804): Python 3.11, 3.12 and 3.13 passed.
- At last check, 12/13 PR workflow runs completed successfully; the unrelated Phase5DG source audit remained in progress. Vercel preview was blocked by the free-tier daily deployment cap.

This hardens transport evidence only. It does not prove FALSUM row membership, miner use, provider accuracy, ranking improvement or independent adoption.

**Score impact: none.** Keep the fixed internal score at **78/100** (19/20 technical, 17/20 coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption).


### Phase5DU chunked-response integrity follow-up — 30 November 2026

Automated review found that an HTTP chunked response missing its terminal zero chunk raises http.client.IncompleteRead and could bypass the sanitized report path. The probe now converts this into INCOMPLETE_RESPONSE with framing and byte counts only. Real socket-pair-backed HTTPResponse tests cover truncated and complete chunked bodies, in addition to the Content-Length controls.

- [Exact-head Phase5DU run 46344727440](https://github.com/Iniwura/falsum/actions/runs/46344727440): all 10 focused tests passed; fresh aggregate read returned HTTP 200 / ACTIVE_SNAPSHOT_CONFIRMED at epoch 83.
- [Aggregate artifact 15343013353](https://github.com/Iniwura/falsum/actions/runs/46344727440/artifacts/15343013353).
- At the last check, broad Foundation, Phase5DR, Phase5DG, Windows and Playwright workflows were still in progress. Vercel status was failed due to the free-tier daily deployment quota.

This hardens failure handling only. It does not establish FALSUM row inclusion, miner use, provider accuracy, ranking improvement or independent adoption.

**Score impact: none.** Internal score remains **78/100** under the unchanged five-category rubric.


### Phase5DU full transport review closure — 30 November 2026

Seven automated review findings were addressed and all seven inline threads were answered/resolved. The final 16-test Phase5DU suite passed inside the complete Foundation test matrix on Python 3.11, 3.12 and 3.13: [run 46345520525](https://github.com/Iniwura/falsum/actions/runs/46345520525). Each version passed the full 1,782-test repository suite and all 16 Phase5DU regressions.

The additional cases cover redirects, slow-trickle timeout, malformed endpoint, oversized Content-Length, Content-Length truncation, incomplete chunked framing, overlong chunk-size lines and malformed HTTP status lines. All failure reports remain body-free and bounded.

The live aggregate status is still only global state. The public endpoint does not prove per-row inclusion or miner use. The Vercel status is failed due to the free-tier daily deployment quota; branch-protection policy could not be read through the connected GitHub integration (403). PR #204 remains open pending final check/review policy.

**Score impact: none.** Preserve the fixed internal score at **78/100**. No measured improvement, new held-out corpus, external reproduction or Telegraph ranking impact was established by this transport work.
