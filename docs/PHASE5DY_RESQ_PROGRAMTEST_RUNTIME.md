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

**Latest owner-run status (30 November 2026):** [PR #234](https://github.com/Iniwura/falsum/pull/234) merged as `60f243b27fb693d35043ab84ccf1d5575ad24aaf`. Exact-head [run 46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523) passed all nine PR workflows. Phase5DX built 3 verified SBF ELFs and passed 3/3 disposable-identity checks; Phase5DY passed 45 host tests, including all 34 expected tests (31 pinned upstream plus three FALSUM characterization probes), with zero failures, ignored or missing expected tests; Phase5DZ built all three original-declared-ID SBF ELFs and passed 42/42 SBF runtime tests, with tracked source unchanged. Aggregate artifacts: [Phase5DX 15405189616](https://github.com/Iniwura/falsum/actions/runs/46475902523/artifacts/15405189616), [Phase5DY 15407027795](https://github.com/Iniwura/falsum/actions/runs/46475902523/artifacts/15407027795), [Phase5DZ 15407395311](https://github.com/Iniwura/falsum/actions/runs/46475902523/artifacts/15407395311). The three FALSUM-owned probes found one README/implementation geofencing mismatch and two contract/design questions. This is local SBF compilation and ProgramTest only, not a public-cluster transaction, security audit, maintainer acceptance or independent developer reproduction.


## Reproduce from a fork — no secrets, wallet or paid calls

The pinned workflow is publicly available at [Phase5DX - ResQ disposable local identity build](https://github.com/Iniwura/falsum/actions/workflows/phase5dx-resq-local-identity-build.yml). It supports `workflow_dispatch`, declares only `contents: read`, and does not require repository secrets.

1. Fork [Iniwura/falsum](https://github.com/Iniwura/falsum) and enable GitHub Actions in the fork.
2. In the fork, open **Actions → Phase5DX - ResQ disposable local identity build → Run workflow** and run it on the fork's `main` branch.
3. Allow up to 120 minutes. The workflow installs the pinned Rust 1.100.1, Solana CLI 3.1.10 and Anchor CLI 1.0.0-rc.4 toolchain, verifies the pinned Anchor source blobs, clones the exact ResQ source commit, and runs the disposable-key build, original-source ProgramTest and original-ID SBF checks.
4. Inspect the three aggregate JSON artifacts. The workflow does not deploy, submit an RPC transaction, access a wallet, sign, pay a provider or write to the ResQ repository.
5. For an independent reproduction or discrepancy, report the fork commit, workflow URL, source revision and exact aggregate result in [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113). Clearly distinguish your run from FALSUM's owner-run evidence.

The current owner-run reference is [exact-head run 46475902523](https://github.com/Iniwura/falsum/actions/runs/46475902523), with [Phase5DY ProgramTest aggregate 15407027795](https://github.com/Iniwura/falsum/actions/runs/46475902523/artifacts/15407027795) and [Phase5DZ original-ID SBF aggregate 15407395311](https://github.com/Iniwura/falsum/actions/runs/46475902523/artifacts/15407395311). **No independent fork run has been recorded yet.** A forkable workflow is a reproduction path, not adoption or independent validation.
