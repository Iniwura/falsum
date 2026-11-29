# Phase 5DA — SolSec reentrancy guard-release regression proposal

**Status:** scoped FALSUM patch proposal and matched-input replay. It is not submitted to or adopted by SolSec.

## Why this patch exists

The pinned SolSec 0.2.1 `ReentrancyRule` scans the ten source lines after each `invoke` / `invoke_signed` and flags the first assignment. In the maintainer-published `examples/reentrancy/secure.rs`, four functions set a matching `.is_locked` or `.is_processing` guard to `true` before the external call and release that same guard to `false` after the call. The existing rule reports those releases as high-severity reentrancy findings.

The vulnerable fixture has four actual post-call balance/counter mutations. The baseline CLI reports four `reentrancy` findings on each fixture, plus five `unchecked_account` findings on each.

The original ten-line policy is preserved in [protocol v1](../data/phase5da-solsec-guard-release-patch-protocol.json). Its first implementation attempt failed on the fourth secure fixture function: `config.is_locked = true` is at line 126, while `invoke_signed` is at line 140. The ten-line lookback therefore left one secure guard-release finding. [Exact failed run 46225449157](https://github.com/Iniwura/falsum/actions/runs/46225449157) records that negative result. No candidate result or score credit was claimed.

The corrected, frozen policy is [protocol v2](../data/phase5da-solsec-guard-release-patch-protocol-v2.json). It uses a 20-line backward window and stops at the preceding function declaration, so it can recognize the line-126 guard without matching an assignment from another function.

## Proposed narrow correction

[apply_phase5da_solsec_guard_release_patch.py](../scripts/phase5da_apply_solsec_guard_release_patch.py) applies a pinned, fail-closed source transformation to exactly:

- Repository: [hasip-timurtas/solsec](https://github.com/hasip-timurtas/solsec)
- Commit: [98df9dda6f5c1572c0cb785b3e2048b6a1be52da](https://github.com/hasip-timurtas/solsec/commit/98df9dda6f5c1572c0cb785b3e2048b6a1be52da)
- Version: 0.2.1
- License: MIT

It suppresses only a post-call assignment whose right-hand side is exactly `false`, whose left-hand side ends in `.is_locked` or `.is_processing`, and whose same left-hand side was assigned `true` within the preceding 20 lines in the same function. The search stops at the nearest function declaration. It does not suppress post-call balance, counter, timestamp or other state mutations. The script checks the exact upstream commit and requires every source anchor to occur exactly once; it refuses to patch a changed source tree.

This is a narrow textual heuristic, not a control-flow analysis or proof that a guard is correct.

## Frozen matched-input acceptance

The exact same two published fixtures are scanned before and after the patch. The expected counts were frozen before implementation:

| Fixture | Baseline reentrancy | Patched reentrancy | Baseline / patched unchecked_account |
|---|---:|---:|---:|
| vulnerable.rs | 4 | 4 | 5 / 5 |
| secure.rs | 4 | 0 | 5 / 5 |

Expected total findings: vulnerable 9 → 9; secure 9 → 5.

The patch must preserve all four vulnerable reentrancy findings and all five unchecked-account findings on each fixture. It must remove only the four matched secure guard-release findings.

These counts test the behavior of this narrow regression proposal. The fixture names and README expectations are maintainer-authored, not independent AppSec gold. This is not a false-positive rate, precision/recall estimate, or general SolSec accuracy claim.

## Reproduction

Requirements: Git, Python 3.11+, Rust stable and Cargo. No API keys, paid calls, wallet, RPC, signatures or external account access are needed.

~~~bash
git clone https://github.com/Iniwura/falsum.git
cd falsum

git clone https://github.com/hasip-timurtas/solsec.git /tmp/solsec
git -C /tmp/solsec fetch --depth 1 origin 98df9dda6f5c1572c0cb785b3e2048b6a1be52da
git -C /tmp/solsec checkout --detach 98df9dda6f5c1572c0cb785b3e2048b6a1be52da

# Baseline: run both fixtures before applying the patch.
cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/solsec/examples/reentrancy/vulnerable.rs \
  --json-only --output /tmp/baseline-vulnerable.json --no-open

cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/solsec/examples/reentrancy/secure.rs \
  --json-only --output /tmp/baseline-secure.json --no-open

# Apply the exact-commit patch and run the upstream regression tests.
python scripts/phase5da_apply_solsec_guard_release_patch.py /tmp/solsec

cargo test --locked --manifest-path /tmp/solsec/Cargo.toml \
  test_reentrancy_rule -- --nocapture

# Candidate: repeat the exact same fixture inputs after the patch.
cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/solsec/examples/reentrancy/vulnerable.rs \
  --json-only --output /tmp/patched-vulnerable.json --no-open

cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/solsec/examples/reentrancy/secure.rs \
  --json-only --output /tmp/patched-secure.json --no-open
~~~

The hosted replay is [Phase 5DA workflow](../.github/workflows/phase5da-solsec-guard-release-patch.yml). It runs the same sequence, checks exact per-rule counts, and uploads only aggregate counts and hashes.

## Limits and external handoff

- The patch is not applied to the upstream SolSec repository.
- The connected GitHub integration has read-only access to that repository (the previous collaborator-permission lookup returned HTTP 403); no upstream issue or pull request was created.
- The two fixtures are maintainer-authored and do not provide independent AppSec ground truth.
- A passing replay proves only that this patch changes the pinned rule's output as specified on these two fixtures.
- It does not prove the guard's runtime correctness, exploitability, precision, recall, or broad vulnerability coverage.
- No FALSUM score increase is awarded for an owner-run patch proposal or CI.

**Next external action:** if a SolSec maintainer or independent Solana developer engages through the existing [FALSUM Solana reproduction discussion](https://github.com/Iniwura/falsum/issues/113), provide the exact patch and ask for review of the narrow guard-release condition. Do not retry external writes or send repeated outreach while the account remains read-only.


## Verified Phase 5DA v2 result — 29 November 2026

The first ten-line v1 attempt failed on the fourth secure function: its matching `config.is_locked = true` is at line 126, 14 lines before `invoke_signed` at line 140. The failure is preserved in [run 46225449157](https://github.com/Iniwura/falsum/actions/runs/46225449157). The v1 policy was superseded before the revised implementation.

[Protocol v2](../data/phase5da-solsec-guard-release-patch-protocol-v2.json) froze a 20-line backward search that stops at the preceding function declaration. The revised exact-commit replay passed: [run 46225690367](https://github.com/Iniwura/falsum/actions/runs/46225690367), head `a6bdb5ae686f6bf8e634a0df08bbf0771f85b8bc`.

The upstream ReentrancyRule tests passed 2/2, including both actual published fixtures. On identical inputs:

| Fixture | Baseline reentrancy | Patched reentrancy | Unchecked-account baseline → patched |
|---|---:|---:|---:|
| vulnerable.rs | 4 | 4 | 5 → 5 |
| secure.rs | 4 | 0 | 5 → 5 |

The patch preserves all four vulnerable-fixture reentrancy findings and all ten unchecked-account findings across the pair, while removing four secure guard-release findings. Aggregate-only artifact: [15295512718](https://github.com/Iniwura/falsum/actions/runs/46225690367/artifacts/15295512718), SHA-256 `66c81720952cd2c5a9242ea10af545b8f41368d5c0322165015e5838ee01d1d5`.

This is an owner-run patch proposal on two maintainer-authored fixtures. It is not independent AppSec gold, a general accuracy estimate, or upstream adoption. The connected account remains read-only on SolSec. No score increase is awarded.
