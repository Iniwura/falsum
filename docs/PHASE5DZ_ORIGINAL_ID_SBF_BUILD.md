# Phase5DZ — original declared-ID SBF compilation

## Rationale

Phase5DX produced three SBF binaries only after generating disposable program identities that matched the source and configuration. Phase5DY ran 42 passing host-side ProgramTest tests against the original source IDs. A remaining compile question is whether the exact pinned Anchor CLI can produce SBF binaries from the original source declarations without possessing the original deployment keypairs.

The pinned Anchor RC4 CLI source documents `anchor build --ignore-keys` as skipping only the keypair-versus-`declare_id!` mismatch check. The Phase5DZ runner therefore applies the frozen workspace-members-only Anchor.toml patch, verifies original source/config IDs match, and invokes:

```sh
anchor build --ignore-keys --no-idl
```

IDL generation is disabled. Anchor RC4 nevertheless creates three local program keypair files during this build even with `--ignore-keys`; the first hosted run exposed this behavior. The revised runner validates that the exact three expected keypair files exist, parses each as a 64-byte Solana keypair, derives its public key with the pinned Solana CLI, and rejects any key that matches the original declared program ID. It then deletes these disposable keypair files and verifies none remain before starting SBF runtime tests. Unknown, malformed, mismatched-count, or original-ID keypairs fail closed. The runner also fails if any expected ELF binary is missing, if source/Cargo.lock changes, or if the original source/config audit fails.

## Scope

- Pinned ResQ commit: `76ac2d3765b7d5defa403c1b141e898782b4c923`
- Pinned Anchor CLI: `1.0.0-rc.4`, source commit `750b9338820ee5708e21034df3c2ff0864a4936c`
- Rust/Cargo: `1.100.1`
- Solana CLI: `3.1.10`
- SBF platform-tools: `1.52`
- No original program keypair or private key is supplied or proven. Disposable build-generated keypairs are validated and deleted before runtime; no deployment, RPC request, transaction, wallet signature, upstream write or paid service is performed.

## Interpretation

A successful build establishes that the original source `declare_id!` values can be compiled into SBF binaries under the pinned toolchain while the keypair mismatch check is explicitly bypassed; Anchor-generated disposable keypairs are removed before the runtime phase. The runtime phase sets `BPF_OUT_DIR` to the compiled SBF outputs and runs the pinned ResQ ProgramTest integration suite. A passing result supports local execution of the compiled SBF binaries under Agave ProgramTest, not public-cluster deployment or behavior. It does **not** establish possession of the original program private keys, ability to deploy, deployed bytecode identity, security certification, independent reproduction or maintainer adoption. The host-side ProgramTest result remains a separate control.

**Status: passed on exact head `b5ff7036fdb28f7691a159cf5c9052e4b517b9f2` in [run 46410001676](https://github.com/Iniwura/falsum/actions/runs/46410001676).** The original-declared-ID SBF build produced all three ELF binaries. Three build-generated disposable keypairs were validated as 64-byte Solana keypairs, confirmed not to match any original declared program ID, deleted, and absence rechecked before runtime. The pinned original-source ProgramTest suite then passed 42 tests, 0 failed, 0 ignored; all 31 expected upstream integration-test names were observed.

The receipt confirms `BPF_OUT_DIR` points to the SBF output directory and the pinned Agave v3.1.10 `ProgramTest::add_program` selects the `.so` when `prefer_bpf` is true and a matching file exists (`(true, Some(file), _) => add_bpf`), even where test source passes `processor!`. Program source and `Cargo.lock` remained unchanged; only the frozen `Anchor.toml` workspace/ID patch was present in the disposable clone.

Aggregate artifact: [15375452485](https://github.com/Iniwura/falsum/actions/runs/46410001676/artifacts/15375452485), ZIP SHA-256 `6d9bdf64f044637b49a71b6953060b3b89e0d519ea671e687569377ce2af02af`.

This proves local SBF compilation and local SBF execution under the pinned Agave ProgramTest harness. It does not prove original private-key possession, deployment authority, public-cluster deployment, security certification, independent reproduction or maintainer adoption.

## Strict per-test acceptance rerun — 30 November 2026

Final hardened run [46414246027, attempt 2](https://github.com/Iniwura/falsum/actions/runs/46414246027) completed successfully on code head `0817128d2ad74b60ddec55710e861b244eb2d092`.

- **Phase5DX:** 3/3 disposable-local-identity SBF ELF builds passed with normal Anchor key checks. Artifact [15377612023](https://github.com/Iniwura/falsum/actions/runs/46414246027/artifacts/15377612023), ZIP SHA-256 `faa4891b8477608c62545226acb8b4fe81f4fb7179ece9e8842d99fe6373e4ab`.
- **Phase5DY:** original-source host ProgramTest passed 42 tests, 0 failed, 0 ignored; all 31 expected integration tests individually passed exactly once, with no duplicate expected names. Artifact [15376353518](https://github.com/Iniwura/falsum/actions/runs/46414246027/artifacts/15376353518), ZIP SHA-256 `ba63d21d357c9eb2a4aae41025524ebaf7d1a2c113321b4140bec825c4361a26`.
- **Phase5DZ:** original-declared-ID SBF build passed for all 3 programs. Three generated 64-byte disposable keypairs were validated not to match any original declared program ID, deleted, and absence rechecked before runtime. Original-source SBF ProgramTest passed 42 tests, 0 failed, 0 ignored; all 31 expected integration tests individually passed exactly once, with no duplicate expected names. Receipt confirms `BPF_OUT_DIR` set, BPF preferred by pinned Agave v3.1.10 ProgramTest, original program IDs matched, source and `Cargo.lock` unchanged, and only the disposable `Anchor.toml` patch present. Artifact [15377706737](https://github.com/Iniwura/falsum/actions/runs/46414246027/artifacts/15377706737), ZIP SHA-256 `46b1179beeae452e39c9b33cee4731d57a9f7a75551f2e6bea54e4cbee4c119c`.

The strict parser now requires every pinned integration test to appear exactly once as `ok`; failed, ignored, missing or duplicate expected tests fail the gate. Regression tests cover an ignored expected test despite 42 aggregate passes and a duplicated expected name. This supersedes the earlier 46410001676 runtime acceptance result, which is retained as historical evidence only.

This completes local SBF compilation and execution under the pinned Agave ProgramTest harness. It does not prove original private-key possession, deployment authority, public-cluster deployment, security certification, independent reproduction or maintainer adoption.