# Phase5DY — original-source ResQ ProgramTest runtime validation

## Purpose

Phase5DX established that all three ResQ programs compile to SBF ELF binaries when a disposable local clone is given self-consistent ephemeral program identities. This separate phase tests the original pinned source with its original declared program IDs using the upstream host-side Solana ProgramTest integration suites. It does not rely on the disposable identities from Phase5DX and does not run an Anchor deployment.

## Frozen source

Repository: `resq-software/programs`
Commit: `76ac2d3765b7d5defa403c1b141e898782b4c923`

The runner rechecks the four exact integration-test Git blobs:

- `resq-airspace/tests/integration.rs`: `2b8408f0f07f967b2181128b3b5bf191a65d1a58`
- `resq-airspace/tests/host_init_regression.rs`: `de6ed23b588488e87dea79c68d55f5f3950f6068`
- `resq-delivery/tests/integration.rs`: `8fe04ea6aabee11ce2956c19098de5fb9a032c32`
- `resq-gating/tests/integration.rs`: `b589b82650df69aa6ba934499000793702fee131`

The expected 31 named tests cover airspace initialization, access policies, permits, ownership and treasury controls, delivery-record validation, and signed telemetry attestation checks.

## Command

```sh
cargo test --workspace --tests --locked -- --test-threads=1
```

Toolchain is pinned to host Rust/Cargo 1.100.1. The runner executes in a fresh temporary clone, keeps original source IDs and Cargo.lock, uses the local ProgramTest bank harness, and checks that tracked source and lock files remain unchanged. It reports each observed test name, Cargo summaries, bounded sanitized diagnostics, and missing expected tests. The workflow uploads only the aggregate JSON result, not raw logs or private data.

## Scope and limitations

- ProgramTest is an in-process local runtime simulation of the Rust program entrypoints; its test transactions do not reach a public Solana cluster.
- It is not a deployed SBF runtime test, a mainnet/devnet transaction, a program audit, an independent developer reproduction, or maintainer approval.
- Phase5DX's SBF compilation result remains separate and is not inferred from a host test result.
- A failing or missing test remains a negative/incomplete result; thresholds are not weakened.

**Status: implemented; exact-head CI execution pending.**
