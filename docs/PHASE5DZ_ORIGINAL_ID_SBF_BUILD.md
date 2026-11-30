# Phase5DZ — original declared-ID SBF compilation

## Rationale

Phase5DX produced three SBF binaries only after generating disposable program identities that matched the source and configuration. Phase5DY ran 42 passing host-side ProgramTest tests against the original source IDs. A remaining compile question is whether the exact pinned Anchor CLI can produce SBF binaries from the original source declarations without possessing the original deployment keypairs.

The pinned Anchor RC4 CLI source documents `anchor build --ignore-keys` as skipping only the keypair-versus-`declare_id!` mismatch check. The Phase5DZ runner therefore applies the frozen workspace-members-only Anchor.toml patch, verifies original source/config IDs match, and invokes:

```sh
anchor build --ignore-keys --no-idl
```

IDL generation is disabled so the compile path does not need to derive or publish a program identity. The runner fails if any `*-keypair.json` file is generated, if any of the three expected ELF binaries is missing, if source/Cargo.lock changes, or if the original source/config audit fails.

## Scope

- Pinned ResQ commit: `76ac2d3765b7d5defa403c1b141e898782b4c923`
- Pinned Anchor CLI: `1.0.0-rc.4`, source commit `750b9338820ee5708e21034df3c2ff0864a4936c`
- Rust/Cargo: `1.100.1`
- Solana CLI: `3.1.10`
- SBF platform-tools: `1.52`
- No deployment, RPC request, transaction, wallet, signature, program keypair, upstream write or paid service.

## Interpretation

A successful result establishes that the original source `declare_id!` values can be compiled into SBF binaries under the pinned toolchain while the keypair mismatch check is explicitly bypassed. It does **not** establish possession of the original program private keys, ability to deploy, deployed bytecode identity, runtime correctness, security, independent reproduction or maintainer adoption. The host-side ProgramTest result remains separate.

**Status: implementation and unit tests committed; hosted exact-head build plus SBF runtime execution pending.**
