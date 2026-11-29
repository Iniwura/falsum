# Phase5DR — published external adapter baseline comparison

**Status: reproduced on the exact PR head; exploratory result only.** This phase adds a fourth method to the already frozen Phase5CD eight-pair comparison. It does not change the candidate roster, rerun FALSUM inference, train a model, or make a Telegraph submission.

## Frozen inputs

- [Protocol](../data/phase5dr-adversarialeval-published-adapter-protocol.json), committed before implementation; protocol blob SHA-1: `247232a6d3dba739f2fa8ef001e31c7acee97d11`.
- [FALSUM PR #201](https://github.com/Iniwura/falsum/pull/201); exact verified head: `1d866d1f95b32eb8c311ecea63c918b4067d52fe`.
- External MIT corpus: [Ritapossible/AdversarialEval at `09f9fa4`](https://github.com/Ritapossible/AdversarialEval/tree/09f9fa4a584b513720b215731baf54187039ac10).
- Published score file: `eval/reports/raw/2026-11-24-test-scores.json`, Git blob SHA-1 `d2d162855e3a3b188aca4cd8f8e9b702e06965e3`.
- Exact frozen Phase5CC/Phase5CD subset: 8 pairs, 16 candidate answers, 6 distinct GHSA identifiers; two identifiers occur twice.
- The published adapter's full-corpus report is 31/40 (77.5%). That full-corpus figure is context only; it is not compared directly with this selected eight-pair slice.

## Matched-input result

All four methods receive the same eight chosen/rejected pairs.

| Method | Correct pairs | Pairwise agreement | Answer coverage | Pair coverage | False accepts | False rejects | Abstained answers |
|---|---:|---:|---:|---:|---:|---:|---:|
| Verdict-only | 6/8 | 75.0% | 87.5% | 87.5% | 1 | 1 | 2 |
| Context-aware SemVer | 7/8 | 87.5% | 87.5% | 87.5% | 0 | 0 | 2 |
| FALSUM source-bound | 8/8 | 100.0% | 100.0% | 100.0% | 0 | 0 | 0 |
| Published external adapter | 6/8 | 75.0% | 100.0% | 100.0% | 2 | 2 | 0 |

Definitions:
- False acceptance: the method selects the externally rejected answer.
- False rejection: the method rejects the externally chosen answer.
- Answer coverage: decided answers / 16.
- Pair coverage: decided pairs / 8.
- Abstentions count as incorrect in pairwise agreement.

On this bounded slice, FALSUM source-bound preference agreement is **+25 percentage points** over the published external adapter and **+12.5 points** over the context-aware SemVer baseline. FALSUM also decides all eight pairs; the context-aware baseline abstains on one pair. The published adapter decides all pairs but selects the rejected answer on two.

This is a narrow, real matched-input result, not a generalized performance claim. The Phase5CD FALSUM decisions are reused unchanged; the only new arm is the external authors' published adapter score direction.

## Reproduction

- [Exact-head Phase5DR workflow 46321983349](https://github.com/Iniwura/falsum/actions/runs/46321983349).
- [Aggregate-only artifact 15334123142](https://github.com/Iniwura/falsum/actions/runs/46321983349/artifacts/15334123142).
- Artifact ZIP digest: `sha256:0abe4aa55c56d30e74c2cb27e337ea5e66cc3e994e0c5e10b1c04c51d4d02bb9`.
- Report JSON SHA-256: `0a9546974f61fde8ddc94af2aba6b22c68d80711d940593a29a71e1f82b61137`.
- All eight PR-triggered GitHub Actions workflows passed on the exact head:
  - [Foundation](https://github.com/Iniwura/falsum/actions/runs/46321983340)
  - [Windows LF reproduction](https://github.com/Iniwura/falsum/actions/runs/46321983552)
  - [Phase5DG source audit](https://github.com/Iniwura/falsum/actions/runs/46321983393)
  - [Counterfactual evaluation](https://github.com/Iniwura/falsum/actions/runs/46321983372)
  - [Phase5AG source contract](https://github.com/Iniwura/falsum/actions/runs/46321983363)
  - [Independent Reviewer Replay](https://github.com/Iniwura/falsum/actions/runs/46321983355)
  - [Telegraph data gate](https://github.com/Iniwura/falsum/actions/runs/46321983351)
  - [Phase5DR baseline replay](https://github.com/Iniwura/falsum/actions/runs/46321983349)
- The dedicated Phase5DR workflow ran the deterministic join tests on Python 3.11, 3.12 and 3.13, reauthenticated the pinned external raw-score bytes and Phase5CD inputs, and emitted aggregate-only results. It contains no raw answer text or raw score values.

The Vercel preview deployment was blocked by its free-tier daily deployment cap (>100 deployments/day). No upgrade or payment was attempted. This did not fail any of the eight GitHub Actions workflows.

## Interpretation limits

- The external adapter's model inference was **not rerun**. The external authors' immutable raw scores were reauthenticated and their strict score ordering was replayed.
- The eight pairs are disjoint only from the frozen four-file public FALSUM inventory. Private Anjoman overlap remains **UNKNOWN**; this is not a blind holdout.
- The two external authors used AI assistance and reviewed their pairs. Chosen/rejected are author-preference labels, not independent AppSec expert gold.
- The cohort contains eight pairs and six unique GHSA identifiers, with two repeated identifiers. It is too small to support generalized accuracy or statistical superiority claims.
- This measures preference agreement on a bounded package/version applicability slice. It does not establish vulnerability recall, exploitability, production safety, independent reproduction, Telegraph material acceptance, network ranking improvement, or external adoption.
- No FALSUM candidate inference or training was performed in Phase5DR. No official score was assigned.

## Score and next action

**Internal score remains 78/100** under the fixed 19/20, 17/20, 13/20, 18/20, 11/20 rubric. The result strengthens the measured-comparison evidence but is too small and too weakly independent to award a point. Official Evaluators scoring remains separate; no organizer score is assigned.

Next: obtain a larger licensed, same-intent, source-disjoint response/reference cohort and an independent reproduction. The 80-pair PR Guard material remains excluded pending explicit permission in [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113); no permission response has been received, and no repeated outreach is planned. Do not treat this result as a Telegraph ranking improvement. No demo below 90.
