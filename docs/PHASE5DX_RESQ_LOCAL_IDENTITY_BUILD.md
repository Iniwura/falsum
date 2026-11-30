# Phase5DX — ResQ local identity build diagnostic

## Source-backed diagnosis

The previous [Phase5DN run](https://github.com/Iniwura/falsum/actions/runs/46278648302) produced no SBF binary. The observed delivery program-ID diagnostic is a check against the keypair, not merely Anchor.toml. At the pinned Anchor RC4 commit 750b9338820ee5708e21034df3c2ff0864a4936c, [cli/src/config.rs](https://github.com/otter-sec/anchor/blob/750b9338820ee5708e21034df3c2ff0864a4936c/cli/src/config.rs) (blob 28ee6b20423310002f38c3f2c2e59289c1761552) lazily creates a new program keypair when the target/deploy file is absent. [cli/src/lib.rs](https://github.com/otter-sec/anchor/blob/750b9338820ee5708e21034df3c2ff0864a4936c/cli/src/lib.rs) (blob 7b8c298871e10c1e3901aa2d7fb2765b7ea8217f) compares that keypair's public key against the source declare_id! literal. This explains the observed class of error, even when config matches source. The precise prior generated identity is not retained, so do not assert a reconstructed exact historical key.

## Separate experiment

Frozen protocol: commit 31c537b7ded2f6383e7f4b422ce9e68991d68f2e. Start from authenticated ResQ commit 76ac2d3765b7d5defa403c1b141e898782b4c923 and apply the previously frozen combined config patch. In a temporary clone only, generate three disposable program identities using local solana-keygen. Replace three declared IDs and corresponding localnet/devnet entries; no upstream file, production identity or real wallet is changed. Require matching program keypair, source and configuration before standard anchor build. Do not use --ignore-keys. Require all three expected ELF outputs and no tracked source/lock drift to classify build success. The changed identity variant cannot certify original program deployment identity. No network deployment or local validator runtime is attempted here.

Run the focused unit tests:
```sh
python3 -m unittest discover -s tests -p 'test_phase5dx_resq_local_identity_build.py' -v
```
The dedicated hosted workflow installs the same pinned RC4/Rust/Solana toolchain, validates both CLI source blobs, runs the experiment and publishes aggregate metadata only. No raw private keys, logs or binary files are uploaded. Temporary clones and ephemeral keys are removed. Build outcomes may be negative or inconclusive even if CI executes successfully.

**Status: implemented, execution pending.** No build result, runtime correctness, independent reproduction or score increase is claimed. The original Phase5DN result remains unchanged.
