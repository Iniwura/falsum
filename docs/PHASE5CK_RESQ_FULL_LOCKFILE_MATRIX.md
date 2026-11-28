# Phase 5CK — ResQ full-lockfile RustSec matrix (frozen protocol)

**Status:** protocol-only freeze. No Phase 5CK candidate implementation or candidate result existed when this protocol was committed.

## Frozen source identities

- ResQ Programs: [`76ac2d3765b7d5defa403c1b141e898782b4c923`](https://github.com/resq-software/programs/commit/76ac2d3765b7d5defa403c1b141e898782b4c923)
- Cargo.lock Git blob: `73f06efd4b385fb1629ccf06d2e1f540d42c47d7`
- RustSec advisory DB: [`c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd`](https://github.com/rustsec/advisory-db/commit/c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd)
- Frozen advisory tree: `c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd`

The protocol file records every registry package/version/checksum and every matching advisory path/blob. It is the exact source roster, not a post-run sample.

## Frozen inclusion rule

For each registry package/version record in the pinned ResQ lockfile, include every advisory Markdown file under the exact matching `crates/<package>/` directory in the pinned RustSec tree. Create one pair per package-version/advisory. Keep all pairs in the output. The primary active-vulnerability metrics exclude only advisories explicitly marked withdrawn or informational in their pinned frontmatter; those exclusions must be counted and reported separately. Missing or unsupported range metadata must abstain or fail closed.

## Frozen size

- Cargo-audit lockfile dependency count: 805.
- Registry package records: 799.
- Unique registry package versions: 799.
- Unique registry crate names: 710.
- Matched advisory files: 210.
- Matched package-version/advisory pairs: 234.
- Previously used calibration pairs: 6.
- Previously unused pairs: 228.

The six prior pairs are explicitly identified in the protocol: two anchor-lang calibration negatives from Phase 5BU and four positive findings from Phase 5BY. They remain calibration and are never relabeled as held-out.

## Planned matched-input references

- `cargo-audit 0.22.2` on the same pinned full lockfile and RustSec database.
- Independent `semver@7.8.6` range evaluation over the same pinned advisory ranges.
- FALSUM's own Python SemVer implementation.

Report false accepts, false rejects, true positives, true negatives, coverage and abstentions for each reference, with exact denominators. These are tool-reference compatibility metrics, not human AppSec gold rates. A citation-only or always-applicable control may be reported descriptively but earns no measured-improvement credit.

## Scope limits

This is one Solana application and one RustSec source family. It is not a blind holdout or an independent source-family test. It measures package-version applicability only; it does not inspect ResQ program source, call-site reachability, runtime behavior or exploitability. Owner-run CI is not independent reproduction or ResQ adoption. No Telegraph acceptance, ranking use or network improvement is inferred.

## Execution gate

The next commit may implement the frozen protocol. It must verify the exact Cargo.lock blob, every advisory blob, exact package/advisory counts, and cargo-audit version before comparing results. If any frozen identity or count differs, fail closed rather than editing the protocol after seeing candidate output.
