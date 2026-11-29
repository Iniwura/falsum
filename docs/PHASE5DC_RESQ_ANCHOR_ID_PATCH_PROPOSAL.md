# Phase 5DC — proposed ResQ airspace program-ID correction

**Status:** local patch proposal only; not submitted to or applied in `resq-software/programs`.

## Pinned evidence

Repository: [resq-software/programs](https://github.com/resq-software/programs)  
Commit: [`76ac2d3765b7d5defa403c1b141e898782b4c923`](https://github.com/resq-software/programs/commit/76ac2d3765b7d5defa403c1b141e898782b4c923)  
License: Apache-2.0.

The mismatch is independently corroborated inside the same pinned repository:

- [Anchor.toml localnet line 21 and devnet line 26](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/Anchor.toml#L21) use `A1rSpAcE1111111111111111111111111111111111111`.
- [resq-airspace/src/lib.rs line 35](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-airspace/src/lib.rs#L35) declares `A1rSpAcE111111111111111111111111111111111111`.
- [resq-delivery/src/lib.rs line 32](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-delivery/src/lib.rs#L32) independently uses the same airspace program ID as `AIRSPACE_PROGRAM_ID`.
- [AGENTS.md line 46](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/AGENTS.md#L46) explicitly requires Anchor.toml and declare_id! IDs to match.

The configured value has 45 Base58 characters and decodes to 33 bytes. The source and delivery-constant value has 44 characters and decodes to 32 bytes. The delivery and gating IDs otherwise match across source, localnet and devnet.

## Proposed one-file correction

[`patches/phase5dc-resq-airspace-program-id.patch`](../patches/phase5dc-resq-airspace-program-id.patch) changes only the two `resq_airspace` entries in `Anchor.toml` to match the corroborated 32-byte source/delivery ID.

No source code, deployed program, wallet, keypair, cluster setting or external account is changed.

## Reproduction

Requirements: Git and Python 3.11+. No Anchor CLI, wallet, RPC, signature or payment is used.

~~~bash
git clone https://github.com/resq-software/programs.git /tmp/resq-programs
git -C /tmp/resq-programs checkout --detach 76ac2d3765b7d5defa403c1b141e898782b4c923

git apply --check patches/phase5dc-resq-airspace-program-id.patch
git apply patches/phase5dc-resq-airspace-program-id.patch

python scripts/verify_phase5dc_resq_anchor_id_patch.py \
  --repo /tmp/resq-programs \
  --patch patches/phase5dc-resq-airspace-program-id.patch \
  --output /tmp/phase5dc-anchor-id-patch-summary.json
~~~

The verifier authenticates the exact source blobs, checks the source and delivery program IDs agree, applies the patch only to a disposable local clone, requires exactly two line replacements in `Anchor.toml`, and confirms all localnet/devnet IDs match their `declare_id!` values and decode to 32 bytes.

The hosted check is [Phase5DC Anchor ID patch verification](../.github/workflows/phase5dc-resq-anchor-id-patch-verification.yml). It uploads only aggregate verification data.

## Verification result

- [Patch verifier workflow 46228385962](https://github.com/Iniwura/falsum/actions/runs/46228385962) passed on final branch head `105fecc512413289be4347e4d7cfd5d9f43e0f79`.
- [Aggregate artifact 15296596919](https://github.com/Iniwura/falsum/actions/runs/46228385962/artifacts/15296596919), ZIP SHA-256 `9be5c1840299d545922b7c983274c89d55b546cdccaa3a13bb57e2ee7ebef661`.
- Verified patch SHA-256: `4b1f254cc33d7168dc4dfb21ab604e3585d4b9fd3c617b498fdde2fc3f31a2b8`.
- Before: Anchor localnet/devnet ID 33 decoded bytes; source and delivery constant 32 bytes.
- After: all three program IDs match in localnet and devnet; all decode to 32 bytes.
- The local diff changed only `Anchor.toml`, exactly 2 insertions and 2 deletions.

The first [verification attempt 46228328924](https://github.com/Iniwura/falsum/actions/runs/46228328924) failed because the initial zero-context patch hunk was rejected by `git apply`. The patch was rewritten with surrounding context; the pinned source, intended two-line correction, acceptance criteria and external safety boundary did not change.

## Limits

This is a proposed configuration correction, not a confirmed production outage or security vulnerability. No Anchor CLI build/deployment or runtime test was run. The connected account is read-only on the ResQ repository; no external issue, pull request or file write was attempted. No ResQ maintainer has confirmed or adopted this patch.

The result may be offered to an authorized ResQ maintainer for review. Do not claim ResQ adoption, FALSUM adoption, or Telegraph ranking impact.
