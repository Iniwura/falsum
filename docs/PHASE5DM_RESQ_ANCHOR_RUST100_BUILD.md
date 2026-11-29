# Phase5DM — ResQ Anchor build under host Rust 1.100.1

Date: 29 November 2026

## Purpose

Phase5DL corrected the pinned ResQ `Anchor.toml` program IDs and declared the three root-level Anchor workspace members, but the combined arm failed before program compilation. The recorded message was that `cargo metadata` failed while updating the crates.io index; the underlying stderr was not retained.

Phase5DM tests one narrow hypothesis: the host Rust/Cargo 1.79.0 used in Phase5DL is too old for the pinned source's dependency metadata. It repeats the same three source/configuration arms with host Rust/Cargo 1.100.1. It does not change the ResQ source, either patch, Anchor CLI 0.30.1, Solana CLI 2.1.0, SBF platform-tools 1.43, or `anchor build` command.

## Frozen protocol

The protocol was committed before the runner, workflow, tests, or result were implemented:

- Protocol-only commit: [7c6581c25737f6c5c53f6ffa573d73178f0c2446](https://github.com/Iniwura/falsum/commit/7c6581c25737f6c5c53f6ffa573d73178f0c2446)
- [Frozen protocol JSON](../data/phase5dm-resq-anchor-rust100-protocol.json)
- Source: `resq-software/programs` at `76ac2d3765b7d5defa403c1b141e898782b4c923`
- Nine source Git blob identities are reauthenticated independently in every fresh clone.
- Phase5DK ID-only patch SHA-256: `4b1f254cc33d7168dc4dfb21ab604e3585d4b9fd3c617b498fdde2fc3f31a2b8`
- Phase5DL combined ID + workspace patch SHA-256: `d3e099315e447612370f1333a91aa5a093aaee9cc66e2d58a69632d65892ee82`

## Matched arms

| Arm | Source/configuration |
|---|---|
| Original | Exact pinned source, no patch |
| ID-only | Exact pinned source plus the frozen two-line Anchor ID correction |
| ID + workspace | Exact pinned source plus the frozen Anchor ID and three workspace-member correction |

All arms use the same runner, environment, Anchor CLI, Solana CLI, SBF platform tools, command, and timeout. Only the host Rust/Cargo used by the experiment changes from Phase5DL's 1.79.0 to 1.100.1.

The Anchor CLI executable itself is built from the pinned v0.30.1 source under Rust 1.79.0. This is deliberate: a separate earlier attempt to compile Anchor CLI 0.30.1 under Rust 1.100.1 failed inside `solana-client 1.18.17` with E0277 after the never-type fallback change. The Phase5DM experiment then switches the active host toolchain to 1.100.1 before invoking Cargo metadata and Anchor. This isolates the host Cargo used by the program build from the CLI's own build.

## Diagnostics and success contract

For each arm, the runner:

1. Authenticates all nine source blobs.
2. Audits Anchor program IDs against Rust `declare_id!` values and compares Anchor workspace members with Cargo workspace members.
3. Runs `cargo metadata --no-deps --format-version 1 --locked` as a manifest-only preflight.
4. Runs `anchor build` and checks the actual `target/deploy/*.so` output.

Only the last eight diagnostic lines are retained, each sanitized and capped at 240 characters. Raw logs, registry URLs, environment dumps, keypair paths, temporary clones, and build outputs are not uploaded. A zero exit code without a program binary is still a non-build.

## Reproduction

From the FALSUM repository root, with the exact host/CLI toolchain installed:

```bash
python3 -m py_compile scripts/phase5dm_resq_anchor_rust100_build.py
python3 -m unittest discover -s tests -p 'test_phase5dm_resq_anchor_rust100_build.py' -v

python3 scripts/phase5dm_resq_anchor_rust100_build.py \
  --id-only-patch patches/phase5dc-resq-airspace-program-id.patch \
  --workspace-patch patches/phase5dl-resq-anchor-workspace-members.patch \
  --output /tmp/phase5dm-resq-anchor-rust100.json
```

The hosted workflow installs the exact tools and uploads only the aggregate JSON artifact:

- [Phase5DM workflow](../.github/workflows/phase5dm-resq-anchor-rust100-build.yml)
- [Runner](../scripts/phase5dm_resq_anchor_rust100_build.py)
- [Classification and diagnostic privacy tests](../tests/test_phase5dm_resq_anchor_rust100_build.py)

## Observed result — 29 November 2026

- Exact PR head: `4b791f606ec667d564d9ca0718e58e77339a3ea7`.
- [Exact Phase5DM workflow 46278648259](https://github.com/Iniwura/falsum/actions/runs/46278648259).
- Aggregate-only artifact [15317795479](https://github.com/Iniwura/falsum/actions/runs/46278648259/artifacts/15317795479), ZIP SHA-256 `71080764779bbf017d6977fed9f4baaae525b805698725829dd7b8646a25a5ea`.
- All 11 PR-triggered workflows passed on this head. These are owner-run checks, not independent reproduction.
- Verified toolchain: host Rust/Cargo 1.100.1, Anchor CLI 0.30.1, Solana CLI 2.1.0, SBF platform-tools 1.43.
- The original arm again fails on the malformed Airspace program ID (exit 1, zero binaries). The ID-only arm exits 0 but emits no program binary.
- The ID + workspace arm passes `cargo metadata --no-deps --format-version 1 --locked` with three packages and three workspace members, but `anchor build` exits 1 before program compilation. The bounded diagnostic contains only `Updating crates.io index`, `error: failed to parse manifest at <PATH>`, and `Caused by:`; the underlying cause was not retained. No `.so` was produced.
- Classification: **INCONCLUSIVE**. Moving host Rust/Cargo from 1.79.0 to 1.100.1 did not establish a successful build or explain the blocker.

The Phase5DL workspace-member correction remains a verified configuration correction, not a build fix. No root cause is assigned to the manifest failure.

## Claim limits

This is an owner-run build compatibility experiment on one pinned ResQ revision. It is not an independent reproduction, source-code security audit, runtime test, deployment, maintainer adoption, or Telegraph evaluation-material/ranking result. No ResQ upstream files are modified. No RPC, wallet, signature, transaction, paid service, official submission, or demo publication is used.

**Score impact: none.** Preserve the fixed internal score at 78/100. Official Evaluators scoring remains separate.
