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

The 31 source-pinned named tests cover airspace initialization, access policies, permits, ownership and treasury controls, delivery-record validation, and signed telemetry attestation checks. The FALSUM Phase5EA extension adds three separate characterization tests, injected only into the disposable clone: (1) a crossing far outside a valid stored polygon is submitted against an Open-policy airspace; (2) a valid signed telemetry attestation is submitted without any route-membership proof, despite a nonzero stored route root; (3) a delivery record is submitted outside the referenced Permit-policy airspace's polygon and altitude band, without a permit account. The runner now requires all 34 expected test names (31 source-pinned plus three FALSUM probes) exactly once, with no failures or ignored tests.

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

**Baseline status:** Run [46402046100](https://github.com/Iniwura/falsum/actions/runs/46402046100) produced 42 passing host-side tests, 0 failures, 0 ignored; all 31 source-pinned expected integration tests were observed. Aggregate artifact 15370168188 (SHA-256 `05cd9e145e3e8a6d87dda086eb7144f3b6d11c54231fe7e7aec047f5b1050607`). Cargo.lock and tracked source remained unchanged. The 11 additional tests include package unit tests and are retained in the aggregate report. PR #229 extends the same runner with three FALSUM-owned characterization probes (outside-polygon crossing, missing route-membership proof, and delivery outside policy); their results are pending and must not be inferred from the baseline run. This remains local ProgramTest simulation, not deployed SBF runtime.


## Reproduce from a fork — no secrets, wallet or paid calls

The pinned workflow is publicly available at [Phase5DX - ResQ disposable local identity build](https://github.com/Iniwura/falsum/actions/workflows/phase5dx-resq-local-identity-build.yml). It supports `workflow_dispatch`, declares only `contents: read`, and does not require repository secrets.

1. Fork [Iniwura/falsum](https://github.com/Iniwura/falsum) and enable GitHub Actions in the fork.
2. In the fork, open **Actions → Phase5DX - ResQ disposable local identity build → Run workflow** and run it on the fork's `main` branch.
3. Allow up to 120 minutes. The workflow installs the pinned Rust 1.100.1, Solana CLI 3.1.10 and Anchor CLI 1.0.0-rc.4 toolchain, verifies the pinned Anchor source blobs, clones the exact ResQ source commit, and runs the disposable-key build, original-source ProgramTest and original-ID SBF checks.
4. Inspect the three aggregate JSON artifacts. The workflow does not deploy, submit an RPC transaction, access a wallet, sign, pay a provider or write to the ResQ repository.
5. For an independent reproduction or discrepancy, report the fork commit, workflow URL, source revision and exact aggregate result in [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113). Clearly distinguish your run from FALSUM's owner-run evidence.

The current owner-run reference is [exact-head run 46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523), with [ProgramTest aggregate 15401279019](https://github.com/Iniwura/falsum/actions/runs/46465682937/artifacts/15401279019). **No independent fork run has been recorded yet.** A forkable workflow is a reproduction path, not adoption or independent validation.
