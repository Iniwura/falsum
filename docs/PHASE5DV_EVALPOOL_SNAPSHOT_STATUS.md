# Phase5DV — public EvalPool snapshot and material-use contract

**Status:** read-only live pool integration and contract clarification. No measurement-quality gain is claimed.

## Why this phase exists

The previous Phase5DU implementation was built on an older main head and collided with the already merged Phase5DU ReviewBench duplicate-scoring reproducer. This rebased work uses the next phase identifier, starts from the current main branch, and keeps the two investigations distinct.

The probe reads only:

`GET https://devnode.telegraphprotocol.com/api/evalpool/status?intent_id=SECURITY_REVIEW_GENERAL`

It performs no upload, POST, signature, wallet operation, payment, provider purchase, or account change.

## Official material lifecycle

The current [Anjoman contribution guide](https://anjoman.ai/docs/scoring/contribute-evaluation-data) documents the following:

- Judgment and hybrid question material is divided into fixed Testing and Ranking halves.
- Testing rows are used to compare scoring modules; Ranking rows are used for miner questions.
- The guide states that question material is used once at least five contributors have supplied material.
- `eligible` means a row is in a frozen snapshot; only eligible rows are used.
- The read-only `/api/evalpool/submissions/mine` endpoint returns row identity, state and provenance metadata, not row content.
- The guide explicitly says the per-row use record is not publicly exposed. That private record contains the epoch, Intent, question, contributor address and scoring module, and is finalized after the resulting ranking is applied.

Therefore, an aggregate active snapshot plus a historical 20/20 contributor eligibility readback cannot establish that any particular FALSUM row entered the active snapshot's Ranking half or affected a miner score. That evidence requires authorized maintainer/validator confirmation or a private use record.

## Runtime/documentation threshold discrepancy

The last authenticated public status read [run 46338250883](https://github.com/Iniwura/falsum/actions/runs/46338250883) returned:

- Retrieved at 2026-11-30 02:01:02 UTC; HTTP 200.
- Current epoch 83.
- 1,379 eligible rows and 44 `near_duplicate` rejections.
- 11 submitters / 11 eligible submitters.
- Runtime `min_submitters=3`.
- Latest and active snapshots had the same corpus version, `e08f9e9d3077c4f3939a7f9c6267d3fcf512078063fd111892656bcec86efb9c`, with 1,379 rows and 11 submitters.

The published guide says five contributors for question material, while the live status response reported a configured minimum of three. The probe now reports both values separately. It uses the endpoint's `min_submitters` for the live status calculation and flags the documentation/runtime difference. It does not assume which value is intended or call the difference a confirmed protocol defect.

The historical Phase5DG contributor readback reported 20/20 rows as eligible. It did not expose row-to-snapshot identity or ranking-use records. No fresh per-contributor query is required to interpret this phase.

## Implementation and verification history

The original Phase5DU code received seven automated review findings: redirect handling, total elapsed-time bounds, missing-vs-null fields, sanitized transport failures, Content-Length truncation, incomplete chunked framing, and other HTTP framing exceptions.

The implementation uses:
- an exact HTTPS host, port, path and query allowlist;
- no redirect following;
- a 25-second monotonic total budget and bounded socket I/O;
- a 1 MB response cap;
- strict snapshot schema checks;
- real socket-pair-backed HTTPResponse regression cases for truncated Content-Length, incomplete chunked bodies, overlong chunk-size lines, malformed status lines, and valid controls;
- aggregate-only output without response bodies, row identities or contributor addresses.

The prior exact code/test head passed the complete 1,782-test repository suite on Python 3.11, 3.12 and 3.13, including all 16 focused tests: [Foundation run 46345520525](https://github.com/Iniwura/falsum/actions/runs/46345520525). The dedicated live read [run 46345306436](https://github.com/Iniwura/falsum/actions/runs/46345306436) returned HTTP 200 / ACTIVE_SNAPSHOT_CONFIRMED at epoch 83.

Those runs were on the superseded Phase5DU branch. This Phase5DV PR reruns the checks against the current main base. Owner-run CI is reproducibility evidence, not independent reproduction.

## Reproduction

Requirements: Python 3.11+ and network access to the public development node.

```bash
python scripts/phase5dv_evalpool_snapshot_status.py --out /tmp/phase5dv-evalpool-status.json
python -m unittest tests.test_phase5dv_evalpool_snapshot_status -v
```

The scoped workflow is [phase5dv-evalpool-snapshot.yml](../.github/workflows/phase5dv-evalpool-snapshot.yml). Its artifact contains an allow-listed aggregate report only.

## Limitations and score

This phase does not establish:
- membership of FALSUM's specific rows in the currently active snapshot;
- whether any FALSUM row is assigned to the Ranking half;
- whether a miner answered a FALSUM question or a scoring module used it;
- maintainer acceptance or live evaluator registration;
- provider accuracy, false-acceptance/rejection rates, or ranking improvement;
- independent developer reproduction or new external adoption.

**Internal score impact: none.** Preserve the fixed user rubric at **78/100** (19/20 technical, 17/20 evaluation coverage/originality, 13/20 measured improvement, 18/20 evidence/reproducibility, 11/20 ecosystem impact/adoption). Official Evaluators scoring remains separate; no organizer score is assigned.
