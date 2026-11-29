# Phase5DK — matched ResQ Anchor build compatibility

**Status:** the moving-stable attempt is preserved as a setup failure; a separately frozen stable-1.79.0 compatibility profile is now queued.  
**Frozen application:** [resq-software/programs at commit 76ac2d3765b7d5defa403c1b141e898782b4c923](https://github.com/resq-software/programs/commit/76ac2d3765b7d5defa403c1b141e898782b4c923).  
**Protocol:** [precommitted source/toolchain protocol](../data/phase5dk-resq-anchor-build-protocol.json), [classification amendment](../data/phase5dk-resq-anchor-build-protocol-amendment.json), [initial provisioning amendment](../data/phase5dk-resq-anchor-build-provisioning-amendment.json), and [pinned provisioning amendment v3](../data/phase5dk-resq-anchor-build-provisioning-amendment-v3.json).  
**Implementation:** [build harness](../scripts/phase5dk_resq_anchor_build.py), [workflow](../.github/workflows/phase5dk-resq-anchor-build.yml).

## Question

Does the documented anchor build command fail on the malformed resq_airspace program ID in Anchor.toml, and does the already-reviewed two-line local correction clear that parse-stage error under the same source revision and toolchain?

This is a build-only compatibility experiment. It is not a vulnerability benchmark, production outage claim, runtime test, deployment test, or provider-answer evaluation.

## Frozen inputs

- ResQ source commit: 76ac2d3765b7d5defa403c1b141e898782b4c923
- Nine source blob IDs: frozen in the protocol and authenticated in both fresh clones before each build.
- Proposed patch: [patches/phase5dc-resq-airspace-program-id.patch](../patches/phase5dc-resq-airspace-program-id.patch)
- Patch SHA-256: 4b1f254cc33d7168dc4dfb21ab604e3585d4b9fd3c617b498fdde2fc3f31a2b8
- Allowed patch: exactly two resq_airspace value replacements in Anchor.toml.
- Runner: ubuntu-24.04
- Host Rust for the secondary profile: stable release 1.79.0, pinned and checked exactly. The Solana CLI's separate SBF compiler is recorded with `cargo build-sbf --version`.
- Anchor CLI: 0.30.1
- Solana CLI: 2.1.0
- Command: anchor build

The documented toolchain is intentionally not modernized. The pinned Cargo.lock contains anchor-lang 1.0.0-rc.4 and Solana program/SDK 4.1.0; this discrepancy is a declared confounder, not something the harness silently repairs.

## Matched method

1. Install the exact documented CLI versions and record Rust/Cargo/Anchor/Solana versions.
2. Fetch two fresh clones of the same ResQ commit.
3. Authenticate all nine frozen Git blob IDs in each clone.
4. Run anchor build unchanged in the first clone.
5. Apply the frozen patch to the second clone. Require git diff --check, exactly one changed path (Anchor.toml), and exactly two insertions/two deletions.
6. Run the same anchor build command in the second clone.
7. Classify the pair using the precommitted protocol and amendment. A cleared program-ID parse error followed by a later toolchain/dependency failure is reported as ID_PARSE_CORRECTED_BUT_BUILD_BLOCKED, never as a successful build.
8. Require a generated .so output before treating a zero exit code as a successful build.

The harness does not change source, patch, toolchain, command, or classification after observing results.

## Reproduction

Requirements: Ubuntu 24.04, Git, Python 3.11+, host Rust 1.79.0, Anchor CLI 0.30.1, Solana CLI 2.1.0 and cargo build-sbf.

The workflow installs the pinned tools with the official Anza release installer and the Anchor v0.30.1 source tag. Two provisioning attempts failed before any ResQ clone or anchor build:

- [Run 46254347248](https://github.com/Iniwura/falsum/actions/runs/46254347248) used Cargo --locked. Anchor CLI v0.30.1's locked time 0.3.29 dependency failed with Rust E0282.
- [Run 46254815120](https://github.com/Iniwura/falsum/actions/runs/46254815120) removed --locked, but Cargo still selected time 0.3.29 and failed identically.

Anchor upstream issues [#3239](https://github.com/otter-sec/anchor/issues/3239) and [#3300](https://github.com/otter-sec/anchor/issues/3300) document this Rust 1.80+ incompatibility. The new pre-build provisioning amendment v3 keeps the exact Anchor v0.30.1 source commit, updates only the disposable Anchor installer Cargo.lock time dependency to exactly 0.3.36, records that lockfile's SHA-256, then installs from the local cli path with --locked. It requires the resulting CLI to report exactly 0.30.1. This does not alter the ResQ Cargo.lock, stable Rust channel, Solana CLI, patch, runner or anchor build command.

The first two attempts failed on the Anchor installer time 0.3.29 / Rust E0282 issue. The third attempt, [run 46255356845](https://github.com/Iniwura/falsum/actions/runs/46255356845), authenticated the exact Anchor v0.30.1 tag and resolved time to 0.3.36, but then failed compiling `solana-client 1.18.17` with E0277 under moving stable `rustc 1.100.1` (the never-type fallback change tracked by [Rust issue #148922](https://github.com/rust-lang/rust/issues/148922)). No ResQ source clone or `anchor build` ran in that attempt.

### Separate secondary profile — pinned stable Rust 1.79.0

The original moving-stable result is not overwritten. A separate, precommitted compatibility profile now pins host Rust to stable release 1.79.0, which predates the observed compiler behavior. It keeps the ResQ commit and nine blobs, two-line patch, Anchor CLI source tag/version, Solana CLI 2.1.0, Ubuntu runner, and `anchor build` command unchanged. The temporary Anchor installer lockfile still changes only `time` to 0.3.36. The workflow records `cargo build-sbf --version` so the separate SBF compiler version is visible. This is a second diagnostic profile, not a retroactive repair of the original moving-stable experiment. The result may still be a dependency/toolchain blocker from ResQ's newer locked Anchor/Solana crates; no successful build is assumed.

The harness and classification tests run before tool installation:

~~~bash
python3 -m py_compile scripts/phase5dk_resq_anchor_build.py
python3 -m unittest discover -s tests -p 'test_phase5dk_resq_anchor_build.py' -v

python3 scripts/phase5dk_resq_anchor_build.py \
  --patch patches/phase5dc-resq-airspace-program-id.patch \
  --output /tmp/phase5dk-resq-anchor-build.json
~~~

The script performs both clones and builds itself. The output is aggregate JSON only.

## Data and safety boundary

- ANCHOR_WALLET points to a nonexistent temporary path.
- SOLANA_CONFIG_FILE points to an empty temporary config file.
- No anchor test, deploy, validator, RPC request, wallet connection, signature, transaction, paid service or external write is run.
- Build logs and generated target/deploy material remain in temporary directories.
- Program keypairs, build caches and raw logs are never uploaded.
- The only workflow artifact is the aggregate JSON report: exit codes, sanitized error categories/signatures, tool versions, source hashes and binary counts.
- Temporary clones and build outputs are removed when the process exits.

## Interpretation limits

Even a successful patched build would establish only that this exact source/toolchain pair compiles after the local correction. It would not establish program correctness, runtime behavior, exploitability, deployment safety, production impact, ResQ maintainer adoption, independent reproduction, or Telegraph material acceptance/ranking use.

A single owner-run GitHub Actions replay is not independent developer validation. No internal score increase is automatic. The fixed internal score remains 78/100 until materially stronger evidence is verified. Official Evaluators scoring remains separate.

## Exact-head result — 29 November 2026

The frozen two-arm experiment completed on PR head `8bc6c6784705904aaaee5b168fc949115ad212bf`.

- [Exact Phase5DK workflow run 46265135554](https://github.com/Iniwura/falsum/actions/runs/46265135554) completed successfully.
- [Aggregate-only artifact 15311742579](https://github.com/Iniwura/falsum/actions/runs/46265135554/artifacts/15311742579), ZIP SHA-256 `ac2698ca5f43f9948d0b3ffa87f164ccf5c7a5fb29e4dc4b198d58e0df102012`.
- All nine PR-triggered workflows on the PR head completed successfully. These are owner-run CI checks, not independent reproduction.
- Toolchain: host Rust/Cargo 1.79.0, Anchor CLI 0.30.1 built from commit `e6d7dafe12da661a36ad1b4f3b5970e8986e5321`, Solana CLI 2.1.0, `cargo build-sbf` platform-tools v1.43.

| Arm | Exit | First-error category | `.so` count | Build success |
|---|---:|---|---:|---|
| Original Anchor.toml | 1 | OTHER; excerpt `Error: String is the wrong size` | 0 | No |
| Frozen two-line program-ID patch | 0 | BUILD_OUTPUT_MISSING | 0 | No |

**Classification: INCONCLUSIVE.** The before error is consistent with a Pubkey length parse failure, and the pinned source independently confirms the configured `resq_airspace` ID is 45 base58 characters / 33 decoded bytes while `declare_id!` is 44 characters / 32 bytes. However, the harness's frozen error classifier did not match the exact `String is the wrong size` message, so the artifact does not claim that the malformed-ID error was cleared. The patched command returned zero but produced no `target/deploy` directory and no program binary; this is not a successful build.

### Follow-up hypothesis, not yet verified

The pinned root Cargo workspace lists `resq-delivery`, `resq-airspace`, and `resq-gating` as root-level members. The pinned `Anchor.toml` has no `[workspace].members` declaration. Anchor's [configuration reference](https://www.anchor-lang.com/docs/references/anchor-toml#members) defines this field as the paths to program manifests and shows the conventional `programs/*` layout. The zero-exit/no-binary result may therefore mean Anchor CLI 0.30.1 discovered no programs under its default layout. This is a hypothesis, not a confirmed root cause.

Next: freeze a separate three-arm experiment (original, ID-only, and ID + explicit root-level Anchor workspace members) before running it. The third arm must use a new, separately hashed patch and must require actual `.so` output. Preserve the current INCONCLUSIVE result; do not retroactively relabel it as a successful fix. No ResQ upstream write, maintainer adoption, independent reproduction, deployment, runtime test, or Telegraph material/ranking impact is claimed.

**Score impact: none.** Preserve the fixed internal score at 78/100 (19 technical, 17 evaluation coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). Official Evaluators scoring remains separate and no organizer score is assigned.
