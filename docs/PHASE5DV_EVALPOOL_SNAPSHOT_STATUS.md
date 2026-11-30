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

The published Anjoman guide says question material is used once at least five contributors have supplied material. The live status endpoint separately exposes a runtime `min_submitters` field. The probe reports both values without assuming which is authoritative.

The latest exact-head read is [Phase5DV workflow 46362127013](https://github.com/Iniwura/falsum/actions/runs/46362127013), retrieved at **2026-11-30 05:49:20 UTC**:

- HTTP 200; current epoch **84**.
- Latest and active snapshots match: corpus `e08f9e9d3077c4f3939a7f9c6267d3fcf512078063fd111892656bcec86efb9c`, **1,379 rows**, **11 submitters**, activation epoch 11.
- Counts: **1,379 eligible**; **44 rejected as `near_duplicate`**.
- Runtime `min_submitters=3`; 11 eligible submitters meet that runtime value.
- Published guide minimum: **5**. The values differ; this is surfaced as a documentation/runtime discrepancy, not treated as a confirmed protocol defect.
- Raw response SHA-256: `89555c2e4fb491cb4104c43619e52d1ad5b4c7f021e8ec026ecdfde850b65b05`.
- [Aggregate-only artifact 15350492481](https://github.com/Iniwura/falsum/actions/runs/46362127013/artifacts/15350492481), 988 bytes; ZIP SHA-256 `312d118c746b7fcfb2d2838eb32cbe669d5513110524d0333bbe1ae0ef15a453`.

The earlier epoch-83 read [run 46338250883](https://github.com/Iniwura/falsum/actions/runs/46338250883) is superseded by this newer observation. Neither read establishes any particular FALSUM row's active-snapshot membership or Ranking-half assignment. The public endpoint still exposes only aggregate snapshots; `per_row_usage_proven=false`. The contribution guide says the per-row use record is private and has no public endpoint. That evidence requires authorized maintainer/validator confirmation or a private use record.

The historical Phase5DG contributor readback reported 20/20 rows as eligible. It did not expose row-to-snapshot identity or ranking-use records. No fresh per-contributor query is needed to interpret this phase.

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

### Exact-head review and CI update — 30 November 2026

Current PR [#207](https://github.com/Iniwura/falsum/pull/207) head: `6e62a52168301bf41e94c6615f756b5995374a48`.

Two outdated review findings are addressed and their threads resolved:

- The monotonic 25-second deadline wraps connection setup and every asynchronous status/header/body/chunk/trailer read. A real slow-header wire regression now sends CRLF bytes, rather than literal backslash characters.
- The chunked reader requires the terminating empty trailer-section line. A valid-JSON response ending immediately after the zero-size chunk is rejected as `INCOMPLETE_RESPONSE`; malformed trailer syntax is rejected as `INVALID_RESPONSE`.
- The explicit-null snapshot fixture now distinguishes an omitted argument from JSON `null`. The previous helper silently substituted a default snapshot for `None`, making its null test invalid.

The exact-head dedicated workflow [46362127013](https://github.com/Iniwura/falsum/actions/runs/46362127013) passed all **27** focused transport/schema tests and the live aggregate read. The Foundation suite [46362126941](https://github.com/Iniwura/falsum/actions/runs/46362126941) passed on Python 3.11, 3.12 and 3.13; Windows LF [46362127015](https://github.com/Iniwura/falsum/actions/runs/46362127015), Playwright/accessibility [46362126948](https://github.com/Iniwura/falsum/actions/runs/46362126948), independent reviewer replay [46362126993](https://github.com/Iniwura/falsum/actions/runs/46362126993), Phase5DG source audit [46362126850](https://github.com/Iniwura/falsum/actions/runs/46362126850), counterfactual [46362126846](https://github.com/Iniwura/falsum/actions/runs/46362126846), Telegraph data gate [46362126868](https://github.com/Iniwura/falsum/actions/runs/46362126868), and Phase5AG source contract [46362126930](https://github.com/Iniwura/falsum/actions/runs/46362126930) also passed on this head. These are owner-run checks, not independent reproduction.

The Vercel preview check remains failed with `api-deployments-free-per-day` (>100 deployments/day). The connected integration could not verify branch-protection requirements. Do not bypass the check or merge while its required status is unresolved. No payment or upgrade was attempted.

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
