# Phase 5CL — Jito-Solana lockfile and audit-policy reconciliation

**Status:** exact-head replay completed successfully on 28 November 2026. The source roster was frozen before candidate implementation.

## Frozen sources

Original pair-roster freeze commit (before candidate implementation): `575b18c071d43c63943b98b09a048086966ceb14`  
Follow-up policy-context extension commit (Clippy source pinned before any candidate inference): `301c64cac730a352f7b3d4942200954642ee75ef`  
Current protocol Git blob: `1676002943fa5d351dc825d75ca4667b11ca8a87`

- Application repository: [jito-foundation/jito-solana](https://github.com/jito-foundation/jito-solana)
- Application commit: `7a60412bdd4175b7d2782d3314c95ccd30190566`
- RustSec advisory DB commit: `c5279d0b0c9e8b70df666eb6d1edbabcfd1176bd`
- Project policy: [ci/do-audit.sh](https://github.com/jito-foundation/jito-solana/blob/7a60412bdd4175b7d2782d3314c95ccd30190566/ci/do-audit.sh)
- Dev-dependency context: [precompiles/Cargo.toml](https://github.com/jito-foundation/jito-solana/blob/7a60412bdd4175b7d2782d3314c95ccd30190566/precompiles/Cargo.toml)\n- Function-use guard: [clippy.toml](https://github.com/jito-foundation/jito-solana/blob/7a60412bdd4175b7d2782d3314c95ccd30190566/clippy.toml)

Four lockfiles are pinned by exact Git blob:

| Lockfile | crates.io registry records | Git blob |
|---|---:|---|
| `Cargo.lock` | 947 | `06c8ae25f5acdff9d88fc662e17752012c8497aa` |
| `programs/sbf/Cargo.lock` | 820 | `cf3fa0d92dddff1ebf27973b45d285cab6b9e1ef` |
| `dev-bins/Cargo.lock` | 820 | `fc28c31d679a7a5a182645cc8dd13c92c7105b99` |
| `ci/xtask/Cargo.lock` | 290 | `bae414fae0926a6bea045345764ef13eca60f3dc` |
| **Total** | **2,877** | |

## Frozen selection

The roster contains exactly the seven RustSec advisories explicitly ignored by the pinned project audit script. It pairs those advisories with every matching crates.io package/version record in the four lockfiles.

| Frozen quantity | Count |
|---|---:|
| Lockfiles | 4 |
| Registry package records | 2,877 |
| Relevant package records | 27 |
| Advisory files | 7 |
| Lockfile pair occurrences | 27 |
| Unique package/version/advisory pairs | 10 |
| Previously used calibration pairs | 2 |
| Previously unused unique pairs | 8 |

The two prior calibration identities are `ed25519-dalek 1.0.1 / RUSTSEC-2022-0093` and `curve25519-dalek 3.2.0 / RUSTSEC-2024-0344`. They are not held out. The eight new unique identities are retained separately from the 27 repeated lockfile occurrences.

The seven pinned advisories are:

- RUSTSEC-2022-0093 — ed25519-dalek
- RUSTSEC-2024-0421 — idna
- RUSTSEC-2024-0344 — curve25519-dalek
- RUSTSEC-2026-0387 — crypto-bigint
- RUSTSEC-2026-0592 — url
- RUSTSEC-2026-0381 — webpki-roots
- RUSTSEC-2023-0071 — rsa (no matching package/version in these four frozen lockfiles)

## Why this is a useful integration

Jito's own CI has two different ignore scopes: six default exceptions for the root, SBF and dev-bins lockfiles, and one RSA exception for `ci/xtask/Cargo.lock`.

The pinned sources expose concrete context that a package-version-only result cannot represent:

- `ed25519-dalek 1.0.1` is explicitly declared under `[dev-dependencies]` in the precompiles manifest; its lockfile dependency edge brings in `curve25519-dalek 3.2.0`.
- The current lockfile has `idna 0.1.5` through `url 1.7.2`, alongside patched `idna 1.1.0` and `url 2.5.9`.
- RustSec's `url` advisory is function-scoped to `Url::origin` and `url::quirks::origin`. Jito's ignore comment says these functions are disallowed by Clippy; this run records that as a maintainer policy rationale, not as independently proven reachability evidence.
- `webpki-roots 0.26.11` resolves to `webpki-roots 1.0.10`; RustSec explicitly lists 0.26.11 as unaffected.
- The audit script's `crypto-bigint` note names 0.5.5, but all four selected lockfiles contain 0.7.10, which is within the advisory's patched range.
- The audit script's curve25519 note says 3.2.1, while the root lockfile contains 3.2.0. The older version remains inside the affected range, so the note's version is stale even though the exception still concerns a present affected package.
- The xtask RSA ignore names 0.9.10, but no `rsa` package is present in the four selected lockfiles.

These are policy/lockfile reconciliation observations, not proof that Jito is vulnerable or safe. The project policy is source-maintainer context, not human AppSec gold.

## Reproduction plan

The executable Phase5CL runner:

1. Verifies the four exact lockfile blobs, audit script and precompiles manifest from the pinned Jito commit.
2. Verifies all seven RustSec advisory blobs from the pinned database commit.
3. Runs cargo-audit 0.22.2 against each exact lockfile, once without ignores and once with the exact per-lockfile Jito ignore scope.
4. Evaluates the frozen package/version/advisory identities with FALSUM's Python SemVer candidate and semver@7.8.6 on the same ranges.
5. Reports false acceptance, false rejection, coverage, abstention and denominators for all unique pairs and the eight previously unused identities.
6. Separately reports which findings the Jito policy suppresses and whether each policy comment's package/version matches the pinned lockfiles.

Local commands after installing Python 3.11, Rust 1.88.0, cargo-audit 0.22.2 and semver@7.8.6:

    PYTHONPATH=src FALSUM_PHASE5BO_NODE_PATH=.phase5cl-node/node_modules python -m unittest discover -s tests -p 'test_phase5cl_jito_solana_audit_policy.py' -v
    PYTHONPATH=src FALSUM_PHASE5BO_NODE_PATH=.phase5cl-node/node_modules python -m falsum.phase5cl_jito_solana_audit_policy --db-dir /path/to/pinned/rustsec-advisory-db --out /tmp/PHASE5CL-JITO-REPORT.json --baseline-out /tmp/PHASE5CL-JITO-BASELINE.json

## Exact-head replay result

- Workflow: [Phase 5CL Jito-Solana audit-policy replay](https://github.com/Iniwura/falsum/actions/runs/46180400995)
- Tested commit: `076be950b5b003216c352054355c822692ee592b`
- Result artifact: [phase5cl-jito-audit-policy](https://github.com/Iniwura/falsum/actions/runs/46180400995/artifacts/15277261703)
- Artifact ZIP SHA-256: `e6ae29b5816f2a8326cfb1effdcd959d7eef7493ec1bf5211bf8b12a46ca3a46`
- Phase5CL unit tests: 10 passed.
- All 19 GitHub Actions check runs on this exact head passed. The separate Vercel deployment status remains rate-limited and is not a code-test result.

On the eight previously unused unique package/advisory pairs, cargo-audit 0.22.2, semver@7.8.6 and FALSUM produced identical applicability results:

| Metric | Result |
|---|---:|
| Previously unused pairs | 8 |
| Reference positives (cargo-audit) | 2 |
| Reference negatives (cargo-audit) | 6 |
| FALSUM coverage | 8/8 |
| FALSUM abstentions | 0 |
| FALSUM false acceptances | 0/6 |
| FALSUM false rejections | 0/2 |
| Agreement on covered pairs | 8/8 |
| SemVer reference agreement | 8/8 |

The candidate ties both references on this cohort. This is a successful reproducible compatibility result, **not a measured improvement**. The positive/negative labels here are package/advisory applicability references, not human AppSec adjudications.

The runner also observed eight lockfile finding occurrences suppressed by Jito's project policy across four unique package/advisory pairs. This policy suppression is reported separately from version applicability. The stale crypto-bigint and curve25519 version notes, the absent RSA package, and the function-scoped URL Clippy guard remain reconciliation observations. They do not establish that the affected functions are unreachable or that the application is safe.

The source reader originally failed because the shared cross-app helper's 200,000-byte cap was smaller than Jito's 326,971-byte largest Cargo.lock. The Jito-specific 512 KiB bounded reader now accepts the pinned lockfiles, rejects larger responses, and still verifies each exact Git blob. Its two regression tests passed in the final run.

## Limits

- One Jito-Solana/Agave application repository with four lockfiles; application-source-disjoint from ResQ but using the same RustSec advisory-database source family.
- Only seven project-ignored advisories are in scope. This is not a full RustSec audit of every dependency.
- Repeated package/advisory identities across lockfiles are contexts, not independent cases; unique-pair metrics deduplicate them.
- cargo-audit and semver are tool references, not human AppSec gold. Jito's ignore comments are project policy, not independent adjudication.
- Package-version applicability does not establish runtime reachability, exploitability, or severity in a particular program.
- No Jito maintainer adoption, independent reproduction, Telegraph material acceptance, active ranking use or network improvement is claimed.
- No score increase is justified: FALSUM ties cargo-audit and semver on all eight previously unused pairs, and no independent review or maintainer adoption is available.
