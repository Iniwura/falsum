# Phase 5DB — final source-disjoint SolSec replay result

**Date:** 29 November 2026  
**Status:** completed on exact PR head `1a0af25bd06792cfc7072c1ae46eb159e3a21ce3`  
**Implementation PR:** [#172](https://github.com/Iniwura/falsum/pull/172), merged as [`e50159f`](https://github.com/Iniwura/falsum/commit/e50159fb5bc409c06c58717189187f8608730efd)

## Frozen sources

- Corpus: [AIOilShield/solana-scanner-benchmark](https://github.com/AIOilShield/solana-scanner-benchmark), commit `ae49bbfaca14367d6eb654f7d055bb651532a073`.
- Scanner: [hasip-timurtas/solsec](https://github.com/hasip-timurtas/solsec), commit `98df9dda6f5c1572c0cb785b3e2048b6a1be52da`, version 0.2.1.
- Patch: FALSUM Phase5DA v2, same-function 20-line guard-release proposal.
- Corpus roster: 26 exact Git blob identities, 19 published vulnerable labels and 7 published clean labels.
- The corpus is MIT-licensed; LICENSE, README, manifest and all sample blobs were authenticated before scanning.
- The 26 files are source-disjoint from the two SolSec fixtures used to develop Phase5DA. This is a narrow split against those two fixtures, not proof of global or semantic independence.

## Exact matched-input result

[Final workflow run 46227035373](https://github.com/Iniwura/falsum/actions/runs/46227035373) passed on the exact PR head. All eight PR workflows passed.

| Measurement | Original SolSec | Phase5DA v2 |
|---|---:|---:|
| Source files | 26 | 26 |
| `integer_overflow` findings | 12 | 12 |
| `unchecked_account` findings | 8 | 8 |
| Total normalized findings | 20 | 20 |
| Added finding signatures | — | 0 |
| Removed finding signatures | — | 0 |
| Telegraph adapter issues | 20 | 20 |
| Telegraph verdict | Needs changes | Needs changes |

The same 20 normalized finding signatures were reproduced. The adapter validated source paths, line numbers and exact snippets for both reports.

Descriptive manifest grouping (not ground truth):

| Published group | `integer_overflow` | `unchecked_account` | Total |
|---|---:|---:|---:|
| 19 vulnerable-labelled files | 7 | 5 | 12 |
| 7 clean-labelled files | 5 | 3 | 8 |

The corpus contains **zero reentrancy findings**. Therefore this replay does not exercise Phase5DA's changed guard-release branch. It only demonstrates that the proposal caused no normalized finding changes on these 26 source-disjoint files.

## Evidence

- [Exact-head run 46227035373](https://github.com/Iniwura/falsum/actions/runs/46227035373)
- [Aggregate-only artifact 15296670271](https://github.com/Iniwura/falsum/actions/runs/46227035373/artifacts/15296670271)
- Artifact ZIP SHA-256: `f30f4fb809894c7fff7b86f71c6709b2cc614ac064e5145b8e784e789ed6fe85`
- Exact final PR head: `1a0af25bd06792cfc7072c1ae46eb159e3a21ce3`
- Squash merge: `e50159fb5bc409c06c58717189187f8608730efd`

The eight successful PR workflows were Phase5DB replay, Foundation tests, Windows LF reproducibility, Phase5AG source contract, Independent Reviewer Replay, public Playwright/accessibility, Telegraph official data gate (diagnostic only), and counterfactual diagnostics. These are owner-run checks, not independent developer reproduction.

## Preserved failures and fixes

Two failed workflow attempts are retained rather than hidden:

1. [Run 46226280870](https://github.com/Iniwura/falsum/actions/runs/46226280870) exposed a manifest-path mismatch. Manifest entries omit the `samples/` prefix while the frozen roster includes it. The workflow now canonicalizes both paths and rejects absolute paths and traversal.
2. [Run 46226946459](https://github.com/Iniwura/falsum/actions/runs/46226946459) exposed a report-path mismatch. SolSec emitted paths relative to the sample directory while the frozen roster used `samples/...`. The comparison now prefixes the canonical relative path consistently.

Neither failure changed the frozen corpus, scanner version, patch, inputs or acceptance criteria.

## Interpretation and limitations

The AIOilShield README states that its previous benchmark results were withdrawn after contamination, remeasurement had not yet been published, and its maintainer-authored ground truth may still be wrong. AIOilShield also sells a competing commercial scanner. Although the MIT license is authenticated, the published labels are **not** treated as TP/FP/FN gold.

This result is not scanner accuracy, precision, recall, false-acceptance, false-rejection, independent adjudication, or evidence that Phase5DA improves detection. The unchanged output is a negative regression result. It does not prove the guard-release heuristic is generally correct.

The adapter returns `Needs changes` for both reports because unadjudicated scanner output is not promoted to Secure or Insecure. This is owner-run compatibility against a real scanner and a source-disjoint Solana corpus, not FALSUM adoption, independent reproduction, SolSec upstream adoption, or Telegraph ranking use.

The connected account remains read-only on AIOilShield and SolSec. No upstream issue or PR was attempted. No score increase is claimed.

## Next handoff

1. Prefer a source-pinned scan of a real ResQ Solana program tree over further expansion of this competing scanner's benchmark corpus, if the ResQ source roster and license can be authenticated.
2. Keep the Phase5DA patch proposal unsubmitted until an authorized maintainer review path exists; do not retry the blocked SolSec write.
3. Continue to seek one independent Solana developer replay through the existing [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113), without repeated outreach.
4. Keep the internal score at 78/100. This replay earns no accuracy, improvement, adoption or Telegraph-use credit.
