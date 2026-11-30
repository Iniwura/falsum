# FALSUM project state

**Snapshot:** 30 November 2026  
**Current main:** `e0de8c8a9ac77a9f89ce2c93de94f359fc89fcb7`  
**Open PR:** [#204](https://github.com/Iniwura/falsum/pull/204), current head `dbd24f1426542cfe197b66e0b6c76f8bad5a6b63`  
**Deadline:** 1 December 2026, 23:59 UTC

## Product and architecture

FALSUM is a Python-first evidence and evaluation lab. Its core workflow is to identify the exact ecosystem/package/program/version, bind claims to immutable source evidence, apply ecosystem-native version semantics, validate response claims/citations/actions, and return a supported decision or explicit unknown/hold.

Primary target: `SECURITY_REVIEW_GENERAL`. Official Intent mapping is to the `SECURITY_REVIEW` judgment family. This does not prove a registered adapter or maintainer acceptance.

## Fixed internal score

**78/100.** The user's rubric remains unchanged:

| Criterion | Score |
|---|---:|
| Technical quality | 19/20 |
| Evaluation coverage / originality | 17/20 |
| Measured improvement | 13/20 |
| Evidence / reproducibility | 18/20 |
| Ecosystem impact / adoption | 11/20 |
| **Total** | **78/100** |

No points for owner-run CI, ingestion-only work, packaging, static findings, repeated cases or unconfirmed adoption. The user's 90/100 pre-demo gate is independent of official competition scoring.

## Official Evaluators scoring — separate

The official rubric is recorded in [H2_EVALUATORS_RUBRIC_2026-11-27.md](../H2_EVALUATORS_RUBRIC_2026-11-27.md), extracted from the official rules client bundle. It allocates 40/15/10/10/5/20 across measurement validity, integrity, reproducibility, coverage/improvement, documentation/integration and organic growth. The technical minimum is 28/40 and the common competition floor is 70/100. **No organizer score has been assigned.**

Current internal scorecard: [FALSUM_PREDEMO_SCORECARD_2026-11-30.md](../FALSUM_PREDEMO_SCORECARD_2026-11-30.md).

## Main branch and merged work

- Current main is `e0de8c8a9ac77a9f89ce2c93de94f359fc89fcb7`, the merge of [PR #206](https://github.com/Iniwura/falsum/pull/206), following [PR #203](https://github.com/Iniwura/falsum/pull/203).
- [PR #200 / Phase5DQ](https://github.com/Iniwura/falsum/pull/200): pinned VulnRank parser/selector/adapter replay on a reused 15-case parsed CVSS projection. Five of five NVD-primary cases conform; ten of ten cases without NVD-primary metrics place a secondary/CNA value in the declared NVD-primary field while emitting a separate provenance flag. This is a field-contract finding, not a new holdout or accuracy result.
- [PR #201 / Phase5DR](https://github.com/Iniwura/falsum/pull/201): eight preference pairs, six GHSA IDs. Verdict-only 6/8, context-aware SemVer 7/8, FALSUM source-bound 8/8, published external adapter 6/8. Small, public, AI-assisted preference labels; paired significance not established. Not generalized security accuracy.
- [PR #202 / Phase5DS](https://github.com/Iniwura/falsum/pull/202): current official MiniCheck tokenizer gate passed 3,040 checked-in and 3,040 generated vectors on Python 3.11, 3.12 and 3.13 with zero mismatches. Tokenizer compatibility only; no model-quality result.
- [PR #203 / Phase5DT](https://github.com/Iniwura/falsum/pull/203): source-pinned MIT ReviewBench ingestion. The eight selected security PRs and 52 findings were already ingested in Phase5CM; Phase5DT adds zero new source identities and is not a new held-out cohort. The primary reference excludes ten Semgrep-produced findings, leaving 42 human-audited findings. No provider-response accuracy or false-acceptance/rejection metrics were calculated.

### PR #206 — ReviewBench duplicate-scoring regression

- [PR #206](https://github.com/Iniwura/falsum/pull/206) merged at `e0de8c8a9ac77a9f89ce2c93de94f359fc89fcb7`.
- Exact-head [workflow 46355757370](https://github.com/Iniwura/falsum/actions/runs/46355757370) passed baseline replay, `git apply --check`, patched replay and all 3 upstream regression tests.
- Controlled synthetic result: pinned scorer 0.667 augmented precision/recall; proposed duplicate exclusion 0.500. One exact duplicate was removed from the scored denominator.
- This does not use a real candidate-agent output, independent matcher, blind cohort or human AppSec gold. It is not a benchmark accuracy or Telegraph ranking result.
- The connected ReviewBench repository is pull/read-only. No upstream PR, patch submission or adoption is claimed. The maintainer's acknowledgment on [issue #118](https://github.com/review-bench/ReviewBench/issues/118) predates FALSUM's patch proposal.
- The merge commit's Vercel status failed due to the free-tier daily deployment quota; all nine exact-head GitHub Actions workflows and the pre-merge Vercel status passed.

## Open PR #204 / Phase5DU

[PR #204](https://github.com/Iniwura/falsum/pull/204) adds a read-only public GET to the documented `SECURITY_REVIEW_GENERAL` EvalPool status endpoint.

- Current head: `dbd24f1426542cfe197b66e0b6c76f8bad5a6b63`.
- Exact-head Actions: 11/11 workflow runs completed successfully; latest public snapshot job [46345930786](https://github.com/Iniwura/falsum/actions/runs/46345930786).
- At 2026-11-30 03:15:41 UTC the endpoint returned HTTP 200, epoch 83, `ACTIVE_SNAPSHOT_CONFIRMED`, 11 eligible submitters against minimum 3, and `latest_snapshot_is_active=true`. Response SHA-256: `e8eaf6a50dedf093d21c043d56ac32efbe1ff1a39c7a90937f48e90f1ddf106a`.
- The probe explicitly records `per_row_usage_proven=false`. The public status endpoint is aggregate-only.
- Seven automated review findings were addressed. The latest Codex review on code head `0d31fbbb1e8c76daf4671f9fc1b40fe6e39cbe86` reported no major issues. This is automated review, not independent human review.
- Vercel status for the current PR head is failure at 03:15:29 UTC due to `api-deployments-free-per-day`. Branch-protection settings returned 403 through the connected integration. Required-status policy is therefore unknown. Do not merge or bypass this status until resolved.

## Telegraph evaluation-material impact

Official [Anjoman contribution documentation](https://anjoman.ai/docs/scoring/contribute-evaluation-data) states:
- each row is assigned to a hidden testing half or a ranking half;
- the pool is frozen per epoch;
- eligible rows can wait for a future snapshot;
- per-row use is recorded internally when a miner is scored;
- there is no public endpoint for that per-row use record.

The historical 20/20 eligible-row readback is evidence of accepted material, not proof of active-snapshot membership, half assignment or miner scoring use. The 30 November global snapshot read proves the pool is active, not that any particular FALSUM row was used.

## Solana and external developer evidence

- [ResQ full lockfile replay](../PHASE5CX_RESQ_FULL_LOCKFILE_SCAN.md): 160 non-calibration package/advisory pairs, zero cargo-audit positives; FALSUM determinate on 152/160 versus SemVer on 155/160. FALSUM has three more abstentions. No positive sensitivity estimate on a zero-positive cohort.
- [SolSec adapter](../PHASE5CY_SOLSEC_TELEGRAPH_ADAPTER.md): published fixtures replayed owner-side; secure README fixture did not match. Unadjudicated scanner output maps to Needs changes, never Secure/Insecure.
- [RealVuln issue #68](https://github.com/kolega-ai/Real-Vuln-Benchmark/issues/68) led to maintainer-merged [PR #70](https://github.com/kolega-ai/Real-Vuln-Benchmark/pull/70). This is genuine upstream benchmark impact already represented in the ecosystem score; not Telegraph ranking uplift.
- [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113) requests independent Solana reproduction/critique and permission for the 80-pair PR Guard corpus. No permission grant or independent reproduction is recorded. Do not repeat outreach or use the unlicensed pairs.
- The Steady sanctions-check observation remains a static, unconfirmed potential finding. Keep details private; the connected repository is read-only and the project policy requires private disclosure.

## Demo state

- Internal score: 78/100; required: 90/100.
- Recording: not started.
- Official submission: not made.
- External demo publication: not authorized.
- Paid calls, wallet/signature actions and external write actions: none.
