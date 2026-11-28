# Phase 5CK — ResQ full-lockfile RustSec matrix

**Status:** the source roster was frozen before candidate implementation. The executable replay and CI are now added; no benchmark result is recorded until the exact-head workflow produces its artifact.

## Frozen protocol

Protocol-only freeze commit: 333bf16e055a63f75b6cd0bfe65f19da3e5e85a0  
Protocol Git blob: 3f3556f04a4ca8e99c75b7e0826e1b8ea853a4f5

- ResQ Programs commit: 76ac2d3765b7d5defa403c1b141e898782b4c923
- Cargo.lock Git blob: 73f06efd4b385fb1629ccf06d2e1f540d42c47d7
- RustSec advisory DB commit: c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd

The protocol JSON contains every registry package/version/checksum and every matching advisory path/blob. The deterministic match produces 234 package-version/advisory pairs.

| Frozen item | Count |
|---|---:|
| Cargo-audit lockfile dependency records | 805 |
| crates.io registry package records | 799 |
| Unique registry package names | 710 |
| Matching RustSec advisory files | 210 |
| Package-version/advisory pairs | 234 |
| Previously used calibration pairs | 6 |
| Previously unused pairs | 228 |

The six prior cases are explicitly marked calibration: two anchor-lang negatives from Phase 5BU and four positive findings from Phase 5BY. They are not held out.

## Implementation

The new Phase5CK runner:

1. Verifies the exact ResQ Cargo.lock blob and the complete 799-record registry inventory.
2. Verifies the exact RustSec commit and all 210 frozen advisory blobs.
3. Runs the existing full-lockfile cargo-audit 0.22.2 baseline on the same lockfile and database.
4. Evaluates all 234 package-version/advisory pairs with FALSUM's Python SemVer candidate.
5. Runs a batched semver@7.8.6 reference over the full RustSec comparator sets, including compound ranges, using includePrerelease=true.
6. Reports true/false acceptances, true/false rejections, coverage, abstentions, exact denominators, prior calibration vs previously unused cases, and withdrawn/informational metadata exclusions.

Missing or malformed version metadata abstains or fails closed. Withdrawn and informational records remain in the frozen output but are excluded from active-vulnerability metrics and counted separately.

## Metric denominator semantics

For each reference, false-acceptance and false-rejection denominators count **all** eligible reference-negative and reference-positive pairs, including pairs where the candidate abstains. An abstention is not silently converted into either error. Coverage and abstention counts are reported separately.

The selective/covered rates use only reference-negative or reference-positive pairs for which the candidate returned a determinate status. Their denominators are emitted separately as `covered_false_acceptance_denominator` and `covered_false_rejection_denominator`. This prevents an abstaining candidate from shrinking the primary reference denominators while making the coverage trade-off explicit.

## Reproduction

The hosted workflow pins Python 3.11, Node 22, Rust 1.88.0, cargo-audit 0.22.2, semver@7.8.6, the ResQ commit and the RustSec commit. It runs the existing Phase5BU and Phase5BX tests, the Phase5BY real-source tests against the same pinned RustSec checkout, and the Phase5CK tests, then runs the complete source-bound replay.

Local commands after installing the same pinned tools:

    PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ck_resq_full_lockfile_matrix.py' -v
    PYTHONPATH=src FALSUM_PHASE5BO_NODE_PATH=.phase5ck-node/node_modules python -m falsum.phase5ck_resq_full_lockfile_matrix --db-dir /path/to/pinned/rustsec-advisory-db --out /tmp/RESQ-FULL-RUSTSEC-MATRIX.json --baseline-out /tmp/RESQ-CARGO-AUDIT-BASELINE.json

## Results

Pending exact PR-head CI. No candidate accuracy, improvement or coverage claim is made before the aggregate artifact exists.

## Limits

- One Solana application and one RustSec advisory source family.
- The 228 previously unused pairs are not a blind or independent source-family holdout.
- cargo-audit and semver@7.8.6 are tool references, not human AppSec gold.
- This measures package-version applicability only. It does not inspect Solana program source, call-site reachability, runtime behavior or exploitability.
- Owner-run CI is not independent reproduction or ResQ adoption.
- No Telegraph material acceptance, active ranking use, evaluator registration or network improvement is inferred.
