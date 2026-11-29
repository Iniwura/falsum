# Phase5DL — ResQ Anchor workspace-member discovery

**Status:** completed; exact three-arm hosted build was INCONCLUSIVE. The harness import failure was fixed on the PR branch and the corrected-head run completed.

This is a new experiment after Phase5DK's honest INCONCLUSIVE result. It does not overwrite or relabel [Phase5DK's original artifact](https://github.com/Iniwura/falsum/actions/runs/46265135554).

## Why a new experiment is needed

Phase5DK ran the same pinned ResQ source and toolchain in two arms:

- Original `Anchor.toml`: exit 1, sanitized excerpt `Error: String is the wrong size`, no program binary.
- ID-only patch: exit 0, but no `target/deploy` directory and no `.so`.

The pinned source shows the configured airspace ID is one character longer than the existing `declare_id!` and delivery-side `AIRSPACE_PROGRAM_ID`. The Phase5DK harness did not match the exact error string, so its published classification remains INCONCLUSIVE.

The source also has three Anchor program crates at repository-root paths. The root Cargo workspace lists `resq-delivery`, `resq-airspace`, and `resq-gating`; the original `Anchor.toml` has no `[workspace].members` table. Anchor's [configuration reference](https://www.anchor-lang.com/docs/references/anchor-toml#members) defines `workspace.members` as paths to the program manifests. The zero-exit/no-binary result makes program discovery a testable hypothesis, not an established cause.

## Frozen inputs

- ResQ repository: `resq-software/programs`
- Commit: `76ac2d3765b7d5defa403c1b141e898782b4c923`
- Nine Git blob IDs: fixed in [the protocol](../data/phase5dl-resq-anchor-workspace-protocol.json)
- ID-only patch: Phase5DK's existing SHA-256 `4b1f254cc33d7168dc4dfb21ab604e3585d4b9fd3c617b498fdde2fc3f31a2b8`
- Combined patch: [phase5dl-resq-anchor-workspace-members.patch](../patches/phase5dl-resq-anchor-workspace-members.patch), SHA-256 `d3e099315e447612370f1333a91aa5a093aaee9cc66e2d58a69632d65892ee82`
- Combined patch changes only `Anchor.toml`: 9 insertions, 2 deletions. It adds the three exact root-level workspace members and makes both airspace program-ID entries match the already-declared source ID.

## Three-arm experiment

All arms use fresh clones of the exact same commit and authenticate the same nine source blobs before building.

1. **Original:** no patch.
2. **ID-only:** apply the frozen Phase5DK two-line patch.
3. **ID + workspace members:** apply the new combined patch.

All three use the same `anchor build` command, Ubuntu 24.04, host Rust 1.79.0, Anchor CLI 0.30.1, Solana CLI 2.1.0 and SBF platform-tools 1.43. The script also audits each arm's Anchor program IDs against the pinned `declare_id!` values and checks that the Anchor workspace member list matches the root Cargo workspace list.

A zero exit without at least one `target/deploy/*.so` is never a successful build. If the combined arm reaches compilation but is blocked by the documented Anchor/Solana crate-version mismatch, the result will say so without attributing that blocker to the ID/workspace patch.

## Reproduction

The hosted workflow performs tool installation and the three-arm build. The local harness checks are:

~~~bash
python3 -m py_compile scripts/phase5dl_resq_anchor_workspace_build.py
python3 -m unittest discover -s tests -p 'test_phase5dl_resq_anchor_workspace_build.py' -v

python3 scripts/phase5dl_resq_anchor_workspace_build.py \
  --id-only-patch patches/phase5dc-resq-airspace-program-id.patch \
  --workspace-patch patches/phase5dl-resq-anchor-workspace-members.patch \
  --output /tmp/phase5dl-resq-anchor-workspace.json
~~~

The workflow uploads only aggregate JSON. Raw logs, temporary clones, build outputs and generated keypairs are not uploaded.

## Safety and claim limits

No external ResQ write, deployment, validator, RPC request, wallet, signature, transaction, paid service or official submission occurs. This owner-run build is not an independent reproduction, runtime security assessment, maintainer adoption, production deployment, or Telegraph material/ranking result.

**Score impact: none until evidence is reviewed.** Keep the fixed internal score at 78/100 (19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). Official Evaluators scoring remains separate.


## Observed result — 29 November 2026

- [Corrected-head Phase5DL run 46275650742](https://github.com/Iniwura/falsum/actions/runs/46275650742) completed on PR head `cc364bede2b0525638abf0a9930fa829ccfaf3b2`.
- [Aggregate-only artifact 15316650582](https://github.com/Iniwura/falsum/actions/runs/46275650742/artifacts/15316650582), ZIP SHA-256 `68d525cb3c98c0eeec73e88d89c94d0a774fccd876314c018a0ead38aa9efb82`.
- All nine PR-triggered workflows passed on that exact head.
- The first attempt [run 46270633235](https://github.com/Iniwura/falsum/actions/runs/46270633235) failed before the experiment because direct script execution could not import the shared Phase5DK module. The runner now adds the repository root to `sys.path`; a subprocess regression test invokes the script by path with `--help`. The corrected-head run completed the experiment.

| Arm | Config audit | Exit | Program binaries | Result |
|---|---|---:|---:|---|
| Original | malformed airspace ID; no Anchor members | 1 | 0 | `MALFORMED_PROGRAM_ID` |
| ID-only | IDs match; no Anchor members | 0 | 0 | `BUILD_OUTPUT_MISSING` |
| ID + workspace | IDs match; three members match Cargo | 1 | 0 | `OTHER`; program build not attempted |

The combined patch did correct the Anchor workspace-member list. It did **not** produce a program binary. The captured first error says `cargo metadata` failed while `Updating crates.io index`; the underlying stderr was not retained, so this run does not establish whether the cause was host Cargo age, registry/network resolution, or a dependency/toolchain incompatibility.

## Newly identified toolchain discrepancy

The pinned ResQ source's root `Cargo.toml` declares `anchor-lang = 1.0.0-rc.4`, `anchor-client = 1.0.0-rc.2`, and Solana crates across 3.x/4.x. Yet the same commit's README, AGENTS.md and flake.nix still document Anchor CLI 0.30.1 and Solana CLI 2.1.0. Its upstream reusable CI uses Rust `stable` and runs host Cargo build/check/test; it does not run `anchor build`. Phase5DL used host Rust 1.79.0. Official Rust release notes show stable 1.100.1 was current on 29 November 2026.

This mismatch is a plausible confounder, **not a proven root cause**. A separate Phase5DM experiment will use exact host Rust 1.100.1 while keeping the README-documented Anchor/Solana CLI pair and the same three frozen configuration arms. It will preserve this Phase5DL result and capture a bounded, sanitized Cargo metadata error tail if the build remains blocked.

**Interpretation:** INCONCLUSIVE. Workspace discovery now matches Cargo, but no program build was attempted in the combined arm. No ResQ maintainer adoption, independent reproduction, runtime correctness, deployment readiness, Telegraph material acceptance or ranking impact is established. No score points are awarded.
