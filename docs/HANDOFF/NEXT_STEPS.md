# Exact continuation point — 30 November 2026

**Main head inspected:** e97b9bdd542ddeba2dda1452ab879299375ccc36  
**Current implementation PR:** [#204, Phase5DU](https://github.com/Iniwura/falsum/pull/204)  
**Latest inspected PR head at this checkpoint:** 39ea5d35ad2c6ba6464cb6132e3e71174632b697  
**Internal score:** 78/100  
**Required before demo:** 90/100  
**Official deadline:** 1 December 2026, 23:59 UTC

## 1. Finish PR #204 without bypassing checks

Phase5DU reads only the documented public SECURITY_REVIEW_GENERAL aggregate status endpoint. It does not query submitter-specific or write endpoints.

Verified at the preceding code/test head 5fa1e2e6347ab37c70d5943d57d1afd81603758d:
- [Foundation run 46345520525](https://github.com/Iniwura/falsum/actions/runs/46345520525): the complete 1,782-test suite passed on Python 3.11, 3.12 and 3.13, including all 16 Phase5DU tests on each version.
- The preceding dedicated [Phase5DU run 46345306436](https://github.com/Iniwura/falsum/actions/runs/46345306436) passed 14 focused tests and returned HTTP 200 / ACTIVE_SNAPSHOT_CONFIRMED at epoch 83. [Aggregate artifact 15344081148](https://github.com/Iniwura/falsum/actions/runs/46345306436/artifacts/15344081148).
- The sixteen tests include real socket-pair-backed http.client.HTTPResponse reproductions for Content-Length truncation, incomplete chunked framing, overlong chunk-size lines, and complete transport controls. They also cover redirect refusal, slow-trickle timeout, malformed status lines, oversized bodies, off-endpoint URLs, missing snapshot keys and sanitized failure reports.
- [Foundation run 46343807804](https://github.com/Iniwura/falsum/actions/runs/46343807804): Python 3.11, 3.12 and 3.13 passed; Phase5CO and Phase5DP jobs passed.
- The original public status read [run 46338250883](https://github.com/Iniwura/falsum/actions/runs/46338250883) reported epoch 83, 1,379 eligible rows, 44 near-duplicate rejections, and 11 eligible submitters against a minimum of 3. Latest and active snapshots matched.

The public endpoint proves a global active snapshot only. It does not prove that FALSUM's previously reported 20 eligible rows are members of the active snapshot or used in a miner score.

The current code/test head 39ea5d35ad2c6ba6464cb6132e3e71174632b697 passed the full Foundation matrix on all three Python versions. Seven inline review threads were answered and resolved; inspect any new re-review findings. Re-fetch the live PR head and broad workflows before merging. The Vercel status remains failed due to the free-tier daily deployment quota; branch-protection settings could not be read (GitHub API 403), so do not bypass or assume this check is optional. A prior Vercel preview attempt failed because the free-tier daily deployment quota was exhausted. Do not upgrade, pay, or bypass a required check. A re-review was requested after the transport fix; inspect its response.

Merge only if the expected head is unchanged, code review findings are resolved, required GitHub checks pass, and the merge is authorized. Otherwise leave the PR open and record the precise blocker.

## 2. Do not manufacture a new benchmark from the available corpora

- [PR Guard permission request #113](https://github.com/Iniwura/falsum/issues/113): the 80 preference pairs remain excluded until explicit permission. Do not repeat outreach or copy the material.
- [ReviewBench Phase5DT / PR #203](https://github.com/Iniwura/falsum/pull/203): MIT-licensed human-audited code-review references, but the same eight PR identities and 52 records were already ingested in Phase5CM. It adds zero new source identities, is not a blind holdout, and has no complete same-intent provider response pairs. Do not present it as a provider-response benchmark.
- [Phase5DR / PR #201](https://github.com/Iniwura/falsum/pull/201): eight preference pairs and six GHSA IDs. FALSUM 8/8, context-aware SemVer 7/8, published adapter 6/8. Labels are author-reviewed preferences, not independent AppSec gold; paired significance is not established. Do not generalize.
- [Phase5E / PR #193](https://github.com/Iniwura/falsum/pull/193): frozen source-owner-disjoint cohort failed the training surface-leakage gate at 66.7% vs the 65% maximum. Training and holdout scoring were skipped. Do not lower the threshold or tune on holdout.
- [Phase5CV / PR #167](https://github.com/Iniwura/falsum/pull/167): stronger context-aware Verified Ask baseline dominates FALSUM. Preserve the negative result.
- [Phase5CQ / PR #160](https://github.com/Iniwura/falsum/pull/160): verdict/category baseline outperforms FALSUM. Preserve the negative result.
- [Phase5DI / PR #184](https://github.com/Iniwura/falsum/pull/184): exact raw NVD response replay remains blocked by digest mismatch; zero of 15 responses authenticated. Do not relax the frozen hash or replace historical bytes with today's response.

The next valid benchmark requires a licensed, independently authored, source-disjoint same-Intent provider-response/reference cohort, frozen before candidate execution, with identical inputs for verdict-only, a competent context-aware evidence-checking baseline and FALSUM. Report false acceptance, false rejection, coverage and abstention. If the corpus cannot be obtained, record the external blocker and do not invent accuracy.

## 3. Resolve real ecosystem-impact gates

1. **Telegraph material:** the public status API exposes global snapshot state, not per-row miner use. Establish actual row membership/use only through an authorized verifiable per-row record or maintainer/validator confirmation. Do not infer it from 20/20 eligibility or global counts.
2. **Solana application:** issue #113 requests independent ResQ/Anchor reproduction; no independent reproduction is recorded. The four-positive-case ResQ replay lacks negative controls and does not prove adoption.
3. **Steady static finding:** possible sanctions fail-open remains unconfirmed. Its security policy requires private disclosure. The connected GitHub integration is read-only for Steady; do not publish the finding publicly or bypass access controls. Use an authorized private disclosure route only if available.
4. **Telegraph adapter kit:** current official kit path is MiniCheck. The old ModernBERT issue #223 is historical for a retired kit commit. No upstream write permission is available; do not use another identity.

## 4. Fixed score and stop conditions

The internal rubric remains 78/100:
- Technical quality 19/20
- Evaluation coverage/originality 17/20
- Measured improvement 13/20
- Evidence/reproducibility 18/20
- Ecosystem impact/adoption 11/20

The official Evaluators rubric is separately verified in docs/H2_EVALUATORS_RUBRIC_2026-11-27.md: 40/15/10/10/5/20, with a 28/40 measurement-validity minimum and 70/100 overall floor. Official organizer score remains unknown.

Do not award points for author-run CI, tokenizer compatibility, ingestion-only work, static findings, global pool activity or unconfirmed adoption. Preserve losses and failed gates.

No demo below 90. No official submission, public demo publication, payment, wallet action or signature. If the score is still below 90 at 1 December 2026 23:59 UTC, stop hackathon-specific work unless the user gives new permission.
