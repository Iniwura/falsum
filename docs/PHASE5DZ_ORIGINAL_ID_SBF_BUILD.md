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
