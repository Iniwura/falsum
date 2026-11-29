# Phase5DN — ResQ build with Anchor RC4 and Solana 3.1.10

Date: 29 November 2026

## Why this experiment exists

The pinned ResQ source commit `76ac2d3765b7d5defa403c1b141e898782b4c923` has a source-backed toolchain discrepancy:

| Source | Declared version |
|---|---|
| ResQ root `anchor-lang` | `1.0.0-rc.4` |
| ResQ root `anchor-client` | `1.0.0-rc.2` |
| README Anchor CLI | `0.30.1` |
| README Solana CLI | `2.1.0` |
| flake Anchor CLI install hint | `0.30.1` |
| AGENTS framework description | `0.30` |
| Anchor CLI v1.0.0-rc.4 source `anchor-lang` / `anchor-client` | both `1.0.0-rc.4` |
| Anchor CLI v1.0.0-rc.4 source `solana-client` | `3.0.0` |

The Anchor RC4 source is pinned to commit `750b9338820ee5708e21034df3c2ff0864a4936c`. This is a closer toolchain-family match for the ResQ `anchor-lang` pin than the README/flake's legacy CLI 0.30.1 and Solana 2.1.0 pair. It is not proof that RC4 is the correct production toolchain.

The Anchor RC4 CLI source also confirms why the workspace-members patch is substantive. In [`cli/src/config.rs` lines 183–206](https://github.com/otter-sec/anchor/blob/750b9338820ee5708e21034df3c2ff0864a4936c/cli/src/config.rs#L183-L206), `get_rust_program_list` uses `[workspace].members` when supplied; otherwise it searches a `programs/*` directory beside `Anchor.toml`. The pinned ResQ repository places its three program manifests at root-level `resq-delivery`, `resq-airspace`, and `resq-gating`, and has no `programs/` directory. Therefore an empty Anchor workspace list does not discover these programs under the RC4 CLI; the three explicit members in the frozen patch match the actual source layout.

The official [Anchor 1.0.0 release notes](https://www.anchor-lang.com/docs/updates/release-notes/1-0-0) recommend Solana 3.1.10 for stable Anchor 1.0 and state that Solana 2.x projects must upgrade. RC4 is a pre-release, so this run is a compatibility experiment, not a claim of official support.

## Frozen protocol

The protocol was committed before runner, workflow, tests and result:

- Protocol-only commit: [bbbe0a24fde2fa32b05999d541ec3f14ee2ff839](https://github.com/Iniwura/falsum/commit/bbbe0a24fde2fa32b05999d541ec3f14ee2ff839)
- [Frozen protocol JSON](../data/phase5dn-resq-anchor-rc4-toolchain-protocol.json)
- Anchor source: [otter-sec/anchor v1.0.0-rc.4](https://github.com/otter-sec/anchor/tree/v1.0.0-rc.4)
- Exact Anchor CLI source commit: `750b9338820ee5708e21034df3c2ff0864a4936c`
- Host Rust/Cargo: `1.100.1`
- Solana CLI: `3.1.10`
- SBF platform-tools: record the exact version reported by `cargo build-sbf --version` and use it for all arms.
- ResQ source and both previously frozen configuration patches remain unchanged.

## Matched arms

| Arm | Source/configuration |
|---|---|
| Original | Exact pinned ResQ source, no patch |
| ID-only | Exact source plus the frozen two-line program-ID correction |
| ID + workspace | Exact source plus the frozen ID correction and three root-level Anchor workspace members |

Every arm authenticates the same nine source Git blob identities before running `cargo metadata --no-deps --format-version 1 --locked` and `anchor build`. A build succeeds only if at least one actual `target/deploy/*.so` exists.

Only eight sanitized diagnostic lines per command are retained, capped at 240 characters each. Raw logs, URLs, credentials, environment dumps, keypair paths and generated build outputs are not uploaded.

## Reproduction

With the pinned toolchain installed:

```bash
python3 -m py_compile scripts/phase5dn_resq_anchor_rc4_build.py
python3 -m unittest discover -s tests -p 'test_phase5dn_resq_anchor_rc4_build.py' -v

python3 scripts/phase5dn_resq_anchor_rc4_build.py \
  --id-only-patch patches/phase5dc-resq-airspace-program-id.patch \
  --workspace-patch patches/phase5dl-resq-anchor-workspace-members.patch \
  --output /tmp/phase5dn-resq-anchor-rc4.json
```

- [Hosted workflow](../.github/workflows/phase5dn-resq-anchor-rc4-build.yml)
- [Runner](../scripts/phase5dn_resq_anchor_rc4_build.py)
- [Toolchain and classification tests](../tests/test_phase5dn_resq_anchor_rc4_build.py)

## Observed result

Pending exact-head hosted execution. The protocol does not imply that the RC4 toolchain works. Preserve Phase5DL and Phase5DM as separate results; do not retroactively relabel either one.

## Claim limits

This is an owner-run build compatibility test on one pinned ResQ source revision. It is not independent reproduction, runtime correctness, security validation, deployment readiness, ResQ maintainer adoption, or Telegraph material acceptance/ranking impact. No ResQ upstream files are modified. No RPC, deployment, wallet, signature, transaction, paid service, official submission or public demo is used.

**Score impact: none pending evidence.** The fixed internal FALSUM score remains 78/100. Official Evaluators scoring is separate.
