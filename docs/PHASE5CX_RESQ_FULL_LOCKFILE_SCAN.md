# Phase 5CX — full ResQ Solana lockfile × RustSec compatibility replay

**Date:** 29 November 2026  
**Status:** completed on exact PR head `133ad1ef7e4e8ec4ac896c3491494b1f1a91b46c`  
**Implementation:** [Draft PR #169](https://github.com/Iniwura/falsum/pull/169)

## Purpose and frozen sources

Run a source-bound package-version applicability audit over the complete registry dependency inventory in one real Solana application's pinned `Cargo.lock`, comparing FALSUM with both the exact prior `cargo-audit` full-lockfile result and an independent SemVer range implementation.

- ResQ Programs: commit `76ac2d3765b7d5defa403c1b141e898782b4c923`
- `Cargo.lock` Git blob: `73f06efd4b385fb1629ccf06d2e1f540d42c47d7`
- RustSec advisory DB: commit `c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd`
- `cargo-audit`: 0.22.2; exact prior full-lockfile report SHA-256 `fcd77ef9fd48c0ba2380b785d93e54761f9746ed9658711f5acf7b977abbb135`
- Independent range reference: `semver@7.8.6`
- Frozen protocol Git blob: `3938f952a6617f239642809412496ae746fd82ca`
- Pre-candidate roster SHA-256: `abaab61b7db495aa3e88e9f51b28b1efdd22438301db7300268d1c4c90cd38d9`

The protocol and source roster were frozen before candidate inference. The selection is every unique registry package/version × every active, non-withdrawn, non-informational RustSec advisory for that package. Candidate and baseline outputs do not affect inclusion.

## Source roster

| Frozen item | Count |
|---|---:|
| RustSec advisory files inspected | 1,551 |
| Informational advisories excluded | 519 |
| Withdrawn advisories excluded | 25 |
| Active advisories matching ResQ packages | 151 |
| ResQ registry package/version tuples | 799 |
| Unique package names | 710 |
| Selected package/version × advisory pairs | 168 |
| Previously unused advisory-ID pairs | 160 |
| Prior calibration pairs | 8 |
| Pinned cargo-audit dependency records | 805 |
| Pinned cargo-audit findings | 4 |

The 160 "novel" pairs are new relative to the six explicitly marked Phase5BY calibration advisory IDs. They are **not** a blind or independent source-family holdout: this replay uses the same ResQ application and RustSec source family as Phase5BY.

## Exact-head results

- Exact-head Phase5CX run: [46214554995](https://github.com/Iniwura/falsum/actions/runs/46214554995)
- Exact PR head: [`133ad1e`](https://github.com/Iniwura/falsum/commit/133ad1ef7e4e8ec4ac896c3491494b1f1a91b46c)
- Aggregate artifact: [15291620597](https://github.com/Iniwura/falsum/actions/runs/46214554995/artifacts/15291620597)
- The complete source roster and aggregate report are in the artifact. No raw third-party provider answers or private data are included.
- All seven PR workflows completed successfully on the exact head. These are owner-run GitHub Actions checks, **not independent developer reproduction**.

### FALSUM vs pinned cargo-audit 0.22.2

| Population | Pairs | Reference positives | Reference negatives | FALSUM accepted | Rejected | Abstained | Coverage | False accepts | False rejects |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All pairs | 168 | 4 | 164 | 4 | 156 | 8 | 160/168 (95.24%) | 0/164 | 0/4 |
| Previously unused pairs | 160 | **0** | 160 | 0 | 152 | 8 | 152/160 (95.00%) | 0/160 | **not estimable (0 positives)** |
| Prior calibration | 8 | 4 | 4 | 4 | 4 | 0 | 8/8 (100%) | 0/4 | 0/4 |

All four positive findings are the previously used Phase5BY calibration identities. The new 160-pair slice contains no positive cargo-audit reference cases. Therefore new-positive sensitivity and false-rejection performance on that slice cannot be estimated. A zero false-rejection count with a zero-positive denominator is not evidence of sensitivity.

### Independent semver@7.8.6 range reference

| Population | Pairs | Reference determinate | FALSUM coverage | FALSUM abstentions | SemVer coverage | SemVer abstentions |
|---|---:|---:|---:|---:|---:|---:|
| All pairs | 168 | 163 | 160/168 (95.24%) | 8 | 163/168 (97.02%) | 5 |
| Previously unused pairs | 160 | 155 | 152/160 (95.00%) | 8 | 155/160 (96.88%) | 5 |

Both implementations agree with cargo-audit on every case where they return a determinate result. SemVer has three fewer abstentions than FALSUM on the previously unused slice. On the three differing rows, FALSUM returns insufficient evidence while semver and cargo-audit return inapplicable:

- `zstd 0.13.4 / RUSTSEC-2026-0391`
- `zstd-safe 7.4.0 / RUSTSEC-2026-0398`
- `zstd-safe 7.4.0 / RUSTSEC-2026-0403`

Five additional novel rows are abstentions for both implementations. This is a concrete coverage limitation. Do not tune the parser or thresholds against these observed rows and then claim this same cohort as held out.

## Interpretation

This is useful real-Solana-application compatibility and reproducible ingestion evidence. It is **not** a measured improvement:

- FALSUM ties the pinned cargo-audit reference on all 160 previously unused pairs it decides, but abstains on eight.
- SemVer 7.8.6 covers three more previously unused pairs.
- The new slice has zero reference-positive pairs, so it cannot measure new-positive sensitivity or false-rejection performance.
- All four positive reference cases are prior calibration, not holdout.
- The application and RustSec source family were already used by Phase5BY.
- cargo-audit and semver are tool references, not human AppSec gold.
- Package-version applicability does not establish source reachability, function use, runtime behavior, exploitability, or deployed-binary risk.

No accuracy gain, source-disjoint holdout, ResQ maintainer adoption, independent developer reproduction, Telegraph material acceptance, ranking change, or network improvement is claimed.

## Reproduction

The exact hosted workflow pins Python 3.11, Node 22, RustSec commit, ResQ commit, lockfile blob, baseline report hash, and semver version. It authenticates the full source roster before replay and rejects any mismatch before evaluating candidate results.

After installing the pinned tools and checking out the exact source revisions:

```sh
PYTHONPATH=src FALSUM_PHASE5BO_NODE_PATH=.phase5cx-node/node_modules \
  python -m unittest discover -s tests -p 'test_phase5cx_resq_full_lockfile_scan.py' -v

PYTHONPATH=src FALSUM_PHASE5BO_NODE_PATH=.phase5cx-node/node_modules \
  python -m falsum.phase5cx_resq_full_lockfile_scan \
    --db-dir /path/to/pinned/rustsec-advisory-db \
    --baseline-report /path/to/RESQ-CARGO-AUDIT-BASELINE.json \
    --out /tmp/RESQ-FULL-LOCKFILE-REPORT.json
```

See the [frozen protocol](../data/phase5cx-resq-full-lockfile-scan-protocol.json) and [implementation](../src/falsum/phase5cx_resq_full_lockfile_scan.py) for exact source pins and arguments.

## Score and next action

**No score increase.** The conservative internal score remains 78/100. The fixed internal categories are unchanged; the current repository scorecard records 19 technical, 17 evaluation coverage/originality, 12 measured improvement, 19 evidence/reproducibility, and 11 ecosystem impact/adoption. This is separate from the official Evaluators rubric; no official organizer score is available.

Next: do not tune on this ResQ/RustSec cohort. Any future Cargo VersionReq work must start from a separately frozen grammar-conformance suite derived from Cargo's published semantics, then be evaluated on a new source-disjoint application/advisory cohort. Seek independent reproduction only through an existing genuine ResQ developer channel. No external write, paid call, wallet/signature action, official submission, or demo publication occurred.
