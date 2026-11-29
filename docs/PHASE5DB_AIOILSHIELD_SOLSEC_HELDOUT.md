# Phase 5DB — source-disjoint AIOilShield SolSec regression replay

**Purpose:** test whether the Phase5DA SolSec guard-release patch changes unrelated findings on an independent, MIT-licensed Solana source corpus. This is a matched-input regression/compatibility check, not a gold-scored accuracy benchmark.

## Frozen corpus and provenance

- Repository: [AIOilShield/solana-scanner-benchmark](https://github.com/AIOilShield/solana-scanner-benchmark)
- Exact commit: `ae49bbfaca14367d6eb654f7d055bb651532a073`
- License: MIT; frozen LICENSE blob `96eeb5e6489e646153034ff1986e72ffb11d7fa5`
- README blob: `8da34b6dc46787a52ddf55dcc429bec5a1fe7fcf`
- Manifest blob: `4ed0f0a0813780c6c327f5fad0224ee86c294d9c`
- 19 maintainer-labeled vulnerable samples and 7 maintainer-labeled clean samples, 26 total.
- Exact path and Git blob SHA roster: [phase5db-aioilshield-solsec-heldout-protocol.json](../data/phase5db-aioilshield-solsec-heldout-protocol.json).

The roster is source-disjoint from the two SolSec reentrancy fixtures used to develop Phase5DA. The workflow checks the exact commit, LICENSE/README/manifest blobs, every sample blob SHA, file count, and the source-disjoint SHA-256 set before any scanner run. It also checks for comment markers and the benchmark's legacy explicit verdict markers. This is a mechanical contamination check, not proof of perfect decontamination.

## Important benchmark limitations

The corpus is maintained by AIOilShield, which also sells a competing commercial scanner. The source corpus itself is MIT-licensed. Its README says prior benchmark results were withdrawn after contamination, remeasurement had not yet been published, and its maintainer-authored ground truth may still be wrong. The manifest documents 19 vulnerable and 7 clean labels plus secondary defects on seven samples. Those labels are recorded only as published group metadata; they are not used as TP/FP/FN gold.

No regex matching against the legacy `keywords` field is used. No false-acceptance, false-rejection, precision, recall, accuracy or superiority claim is computed.

## Frozen matched-input method

1. Run unmodified SolSec 0.2.1 at commit `98df9dda6f5c1572c0cb785b3e2048b6a1be52da` against the complete `samples/` directory.
2. Convert the real report through FALSUM's merged SolSec-to-Telegraph adapter. This validates every finding's path, line number and exact code snippet against the source files.
3. Apply the exact Phase5DA v2 patch to the same pinned SolSec checkout, run its upstream reentrancy regression tests, then scan the identical `samples/` directory.
4. Convert the patched report through the same adapter.
5. Compare normalized finding signatures and per-file/per-rule counts. Any changed finding must belong to the `reentrancy` rule; other rule changes fail the replay.
6. Upload aggregate counts, source hashes, finding-signature hashes and response-contract results only. Raw source, reports and snippets are not uploaded.

The Phase5DA patch is narrowly intended to suppress a post-call `.is_locked` / `.is_processing = false` assignment only when the same field was set to `true` in the same function within the preceding 20 source lines. This corpus is an external regression check for unintended effects, not a new tuning set.

## Reproduction

Requirements: Git, Python 3.11+, Rust stable and Cargo. No API keys, paid calls, wallets, RPC endpoints or signatures.

~~~bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
git clone https://github.com/AIOilShield/solana-scanner-benchmark.git /tmp/aioilshield
git -C /tmp/aioilshield fetch --depth 1 origin ae49bbfaca14367d6eb654f7d055bb651532a073
git -C /tmp/aioilshield checkout --detach ae49bbfaca14367d6eb654f7d055bb651532a073
git clone https://github.com/hasip-timurtas/solsec.git /tmp/solsec
git -C /tmp/solsec fetch --depth 1 origin 98df9dda6f5c1572c0cb785b3e2048b6a1be52da
git -C /tmp/solsec checkout --detach 98df9dda6f5c1572c0cb785b3e2048b6a1be52da

# Original scanner, all 26 inputs.
cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/aioilshield/samples --json-only --output /tmp/solsec-baseline.json --no-open
PYTHONPATH=src python -m falsum.phase5cy_solsec_telegraph_adapter \
  --report /tmp/solsec-baseline.json --source-root /tmp/aioilshield/samples \
  --source-commit 98df9dda6f5c1572c0cb785b3e2048b6a1be52da \
  --output /tmp/telegraph-baseline.json

# Apply the frozen Phase5DA v2 proposal and replay identical inputs.
python scripts/phase5da_apply_solsec_guard_release_patch.py /tmp/solsec
cargo test --locked --manifest-path /tmp/solsec/Cargo.toml test_reentrancy_rule -- --nocapture
cargo run --locked --manifest-path /tmp/solsec/Cargo.toml -- \
  scan /tmp/aioilshield/samples --json-only --output /tmp/solsec-patched.json --no-open
PYTHONPATH=src python -m falsum.phase5cy_solsec_telegraph_adapter \
  --report /tmp/solsec-patched.json --source-root /tmp/aioilshield/samples \
  --source-commit 98df9dda6f5c1572c0cb785b3e2048b6a1be52da \
  --output /tmp/telegraph-patched.json
~~~

The hosted replay is [phase5db-aioilshield-solsec-heldout.yml](../.github/workflows/phase5db-aioilshield-solsec-heldout.yml).

## Score and interpretation

Any result is owner-run and source-disjoint, but not independent developer reproduction. A no-change result means only that the Phase5DA patch did not alter SolSec's normalized findings on these 26 programs. A change is reported by file/rule/signature hash and inspected; no manifest label is converted into ground truth. No FALSUM score increase is awarded for this replay.

**External blocker:** AIOilShield and SolSec repositories are read-only to the connected account. No issue, pull request or external comment is attempted. If a maintainer or independent Solana developer engages through the existing FALSUM issue #113, the exact aggregate artifact can be offered for review.
