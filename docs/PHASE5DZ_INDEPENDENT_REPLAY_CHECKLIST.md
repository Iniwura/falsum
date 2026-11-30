# Independent Solana replay checklist — FALSUM / ResQ

**Purpose:** enable one independent Solana developer to reproduce or challenge the local SBF evidence without relying on FALSUM's hosted workflow artifacts.

## Exact evidence to reproduce

- FALSUM code head: `0817128d2ad74b60ddec55710e861b244eb2d092` (PR #213; later PR commit `4aa8ec5376aa14cbfc5caf5af381234c29eb376f` is documentation-only).
- Exact strict workflow: [run 46414246027, attempt 2](https://github.com/Iniwura/falsum/actions/runs/46414246027).
- ResQ source: `resq-software/programs` commit `76ac2d3765b7d5defa403c1b141e898782b4c923`, Apache-2.0.
- Toolchain: Rust `1.100.1`, Solana CLI `3.1.10`, pinned Anchor CLI RC4, Agave ProgramTest source `v3.1.10`.
- Full implementation and commands: [`PHASE5DZ_ORIGINAL_ID_SBF_BUILD.md`](PHASE5DZ_ORIGINAL_ID_SBF_BUILD.md).

## Reproduction scope

1. Verify the pinned ResQ commit, workspace members, three `declare_id!` values, and the two `resq_airspace` `Anchor.toml` entries.
2. Confirm the only source-clone patch is the frozen `Anchor.toml` workspace/ID correction. Rust program source and `Cargo.lock` must remain unchanged.
3. Run the disposable-local-identity SBF build with normal Anchor key checks (Phase5DX).
4. Run the original-source host ProgramTest suite (Phase5DY).
5. Run the original-declared-ID SBF build (Phase5DZ). Validate every build-generated 64-byte disposable keypair, prove none matches an original declared program ID, delete the generated keypairs, and verify absence before runtime.
6. Run the original-source ProgramTest suite with `BPF_OUT_DIR` pointing to the compiled `target/deploy` directory. Verify the pinned Agave v3.1.10 `ProgramTest::add_program` path selects the matching `.so` when BPF is preferred, rather than silently using the native processor callback.
7. Inspect each test line and the aggregate report; do not rely only on a total pass count.

## Strict acceptance criteria

- Phase5DX: exactly 3 expected SBF ELF outputs built with normal Anchor key checks.
- Phase5DY host suite: 42 passed, 0 failed, 0 ignored; each of the 31 pinned integration tests appears exactly once as `ok`.
- Phase5DZ SBF suite: 3 original-ID ELF outputs; 42 passed, 0 failed, 0 ignored; each of the 31 pinned integration tests appears exactly once as `ok`.
- No duplicate expected test names, missing expected tests, ignored tests or failed tests.
- The three generated disposable keypairs are validated not to match any original declared ID, deleted and absent before runtime.
- `BPF_OUT_DIR` is set and the matching SBF `.so` files are selected by the pinned Agave ProgramTest implementation.
- Source/config IDs and workspace members match; no Rust source or `Cargo.lock` modification is needed.

## What to challenge independently

- Is the `resq_airspace` localnet/devnet program ID mismatch real at the pinned source commit, and does the frozen `Anchor.toml` correction match the Rust `declare_id!`?
- Do the compiled `.so` files correspond to the three expected programs and IDs?
- Does the ProgramTest harness actually load SBF binaries when `BPF_OUT_DIR` is set, even though the upstream tests also provide native processor callbacks?
- Does the test parser correctly reject an ignored expected test even when the aggregate total still reports 42 passes, and reject duplicated expected test names?
- Are generated keypairs truly disposable, unrelated to the original IDs, removed before runtime, and absent from the retained artifact?
- Are there test cases or runtime conditions that remain untested despite the local SBF pass?

## Independent report template

Please record only what was independently observed:

- Reviewer / public profile (optional):
- Date and environment:
- FALSUM commit and ResQ commit:
- Exact toolchain versions:
- Commands executed:
- Phase5DX result:
- Phase5DY per-name result:
- Phase5DZ per-name result:
- BPF/SBF loading evidence:
- Disposable-keypair cleanup evidence:
- Differences, failures or missing assumptions:
- Independent conclusion and limitations:

Do not copy FALSUM's artifact hashes as a substitute for an independent run. Preserve your own command output and aggregate evidence. If the result differs, report the exact command and failure; do not modify the pinned source or weaken acceptance criteria to make it pass.

## Safety and claim limits

- This checklist requires no wallet, deployment key, signing, payment, public RPC transaction or testnet deployment.
- Do not use a production keypair or attempt a deployment.
- Do not change Rust source, `Cargo.lock`, test expectations or the frozen toolchain to obtain a pass.
- A successful reproduction proves local SBF execution under the pinned Agave ProgramTest harness only. It does not prove production deployment, original private-key possession, security certification, independent maintainer adoption or Telegraph ranking/acceptance.