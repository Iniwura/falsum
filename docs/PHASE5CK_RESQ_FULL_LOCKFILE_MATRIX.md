# Phase 5CK — ResQ full-lockfile RustSec matrix

**Status:** source roster frozen before candidate implementation; exact PR-head replay completed successfully. Results and limits are recorded below.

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

## Results — exact PR-head replay, 28 November 2026

The exact PR-head [GitHub Actions run 46177318569](https://github.com/Iniwura/falsum/actions/runs/46177318569) completed successfully on `6abcc3040dacb403dd3ced170d4a9f1d74003219`. Its sole Phase5CK job passed all setup, pinned-tool installation, source verification, four test suites, full replay, and artifact upload steps. The [aggregate artifact 15275758086](https://github.com/Iniwura/falsum/actions/runs/46177318569/artifacts/15275758086) has ZIP SHA-256 `42e8e69ca79a40dab757ceda7d2ed6d0a7562c3ee200828e337b85063d9f99fc`.

| Population | Pairs | Reference positives | Reference negatives | Candidate coverage | Candidate abstentions | False acceptances | False rejections |
|---|---:|---:|---:|---:|---:|---:|---:|
| All primary vs cargo-audit | 168 | 4 | 164 | 160 | 8 | 0/164 | 0/4 |
| All primary vs semver@7.8.6 | 163 reference-known | 4 | 159 | 160 | 3 | 0/159 | 0/4 |
| Previously unused primary vs cargo-audit | 162 | **0** | 162 | 154 | 8 | 0/162 | **not estimable (0 positives)** |
| Previously unused primary vs semver@7.8.6 | 157 reference-known | **0** | 157 | 154 | 3 | 0/157 | **not estimable (0 positives)** |

The semver reference itself abstained on 5 of the 162 previously unused primary pairs. Across all primary pairs, cargo-audit covered all 168; semver@7.8.6 supplied a determinate reference for 163. FALSUM's candidate coverage was 160 and 154 respectively. Covered agreement was 160/160 and 154/154. These are tool-reference comparisons, not human-gold rates.

The 234 frozen pairs comprise 6 previously used calibration pairs and 228 previously unused pairs. Three advisories were withdrawn and 63 informational advisories, leaving 168 primary active-vulnerability pairs. Of the 162 previously unused primary pairs, **none was positive according to cargo-audit or semver@7.8.6**. All four positive pairs in the full primary matrix are the four previously used Phase5BY calibration findings. Consequently this run does not measure new-positive sensitivity or establish a reduction in false rejections. The zero false-rejection result on the new cohort is undefined, not zero-percent performance.

The always-APPLICABLE citation-only control produced 162 false acceptances against cargo-audit across the 162 previously unused primary pairs. It is a trivial diagnostic control, not a credible baseline and receives no improvement credit.

**Interpretation:** FALSUM matched both tool references on every case it covered, but it abstained on 8/162 new primary pairs while cargo-audit provided a result for all 162. The independent semver reference was determinate on 157/162; FALSUM covered 154/162. This is useful real-source negative-case compatibility evidence and a reproducible ingestion/replay artifact. It is not a measured accuracy improvement, does not test new positive cases, and does not meet the requested independent source-family holdout gate.

No score increase is justified. The result is retained as a negative/limited outcome rather than presented as a benchmark win.

## Limits

- One Solana application and one RustSec advisory source family.
- The 228 previously unused pairs are not a blind or independent source-family holdout.
- cargo-audit and semver@7.8.6 are tool references, not human AppSec gold.
- This measures package-version applicability only. It does not inspect Solana program source, call-site reachability, runtime behavior or exploitability.
- Owner-run CI is not independent reproduction or ResQ adoption.
- No Telegraph material acceptance, active ranking use, evaluator registration or network improvement is inferred.
