# Phase5EA — ResQ owner-side preliminary static source triage

**Status:** preliminary owner-side static review; **not independent human adjudication**  
**Pinned target:** [resq-software/programs@76ac2d3765b7d5defa403c1b141e898782b4c923](https://github.com/resq-software/programs/tree/76ac2d3765b7d5defa403c1b141e898782b4c923)  
**Scanner:** [SolSec@98df9dda6f5c1572c0cb785b3e2048b6a1be52da](https://github.com/resq-software/programs/tree/98df9dda6f5c1572c0cb785b3e2048b6a1be52da)  
**Original queue digest:** `c76349f33847a19d6d899f6b11292ee56ddee1f10ee3dc17e1cfe3e05711fe82`  
**Source blob verification:** 14/14 referenced files matched the queue's recorded Git blob IDs  
**Findings inspected:** 39 across 14 files

## Results

| Decision | Count | Meaning |
|---|---:|---|
| Contradicted | 35 | Pinned source contradicts the scanner label at the cited location or proves the required control/boundary |
| Insufficient evidence | 4 | Unchecked clock arithmetic exists, but no attacker-controlled or feasible overflow path is established by this source-only pass |
| Supported | 0 | No finding met the threshold for a supported exploitable issue in this pass |

## Findings by rule

- **Missing signer checks — 8/8 contradicted.** Every flagged instruction context declares its authority as Anchor `Signer<'info>`; owner-sensitive instructions additionally enforce `has_one = owner`.
- **Unchecked account — 1/1 contradicted.** The flagged instructions-sysvar `AccountInfo` is constrained to `solana_instructions_sysvar::ID` and accessed through checked instruction-sysvar loaders.
- **Integer overflow — 26 contradicted, 4 insufficient evidence.** The contradicted anchors include error-message strings, compile-time account-size constants, test-only arithmetic, guarded subtraction, and bounded offset/slice calculations. The four unresolved anchors are the `Clock::get()` timestamp checks in `record_crossing` and `record_delivery`; checked arithmetic is recommended as defense in depth.

## Finding-by-finding disposition

| Finding ID | Rule | Pinned source anchor | Preliminary disposition |
|---|---|---|---|
| `0a566f170672…` | `missing_signer_check` | `resq-airspace/src/instructions/transfer_ownership.rs:43` | **contradicted** |
| `17ccd6c7cef8…` | `missing_signer_check` | `resq-airspace/src/instructions/grant_permit.rs:56` | **contradicted** |
| `1810ae7376a7…` | `integer_overflow` | `resq-delivery/src/error.rs:29` | **contradicted** |
| `1fa853e08183…` | `integer_overflow` | `resq-airspace/src/state/airspace_account.rs:81` | **contradicted** |
| `246218cf3f9f…` | `integer_overflow` | `resq-gating/src/lib.rs:379` | **contradicted** |
| `2d0a868201ba…` | `integer_overflow` | `resq-delivery/src/error.rs:32` | **contradicted** |
| `3511a01f8bbc…` | `integer_overflow` | `resq-airspace/src/instructions/record_crossing.rs:93` | **insufficient_evidence** |
| `3b98d0588cf7…` | `integer_overflow` | `resq-gating/src/lib.rs:221` | **contradicted** |
| `3c8291e01252…` | `integer_overflow` | `resq-airspace/src/error.rs:59` | **contradicted** |
| `4ee36e1a5e6e…` | `integer_overflow` | `resq-gating/src/lib.rs:369` | **contradicted** |
| `54f927254e1d…` | `integer_overflow` | `resq-delivery/src/state/delivery_record.rs:60` | **contradicted** |
| `5e44156ce9e1…` | `integer_overflow` | `resq-delivery/src/instructions/record_delivery.rs:80` | **insufficient_evidence** |
| `67487084fdac…` | `integer_overflow` | `resq-gating/src/lib.rs:403` | **contradicted** |
| `6bac8e2fc209…` | `integer_overflow` | `resq-gating/src/lib.rs:399` | **contradicted** |
| `724c06e0fc63…` | `integer_overflow` | `resq-gating/src/lib.rs:207` | **contradicted** |
| `76b24258e5d9…` | `integer_overflow` | `resq-delivery/src/error.rs:35` | **contradicted** |
| `843a34c1dc87…` | `integer_overflow` | `resq-gating/src/lib.rs:385` | **contradicted** |
| `89251ac073e1…` | `integer_overflow` | `resq-gating/src/lib.rs:215` | **contradicted** |
| `8faf56f96623…` | `integer_overflow` | `resq-gating/src/lib.rs:33` | **contradicted** |
| `98f595c74ef5…` | `integer_overflow` | `resq-gating/src/lib.rs:153` | **contradicted** |
| `9b8266ccf3cf…` | `missing_signer_check` | `resq-airspace/src/instructions/update_policy.rs:41` | **contradicted** |
| `9cebf8b53e11…` | `missing_signer_check` | `resq-airspace/src/instructions/close_permit.rs:53` | **contradicted** |
| `b33d19a33384…` | `integer_overflow` | `resq-gating/src/lib.rs:220` | **contradicted** |
| `b9337956a286…` | `unchecked_account` | `resq-gating/src/lib.rs:326` | **contradicted** |
| `baf9d63099a4…` | `integer_overflow` | `resq-gating/src/lib.rs:222` | **contradicted** |
| `c76e8b1c4130…` | `integer_overflow` | `resq-airspace/src/error.rs:62` | **contradicted** |
| `c9131bd7b9f2…` | `integer_overflow` | `resq-gating/src/lib.rs:416` | **contradicted** |
| `c943e3ad488d…` | `missing_signer_check` | `resq-airspace/src/instructions/initialize_property.rs:60` | **contradicted** |
| `ce035a0a40ae…` | `missing_signer_check` | `resq-delivery/src/instructions/record_delivery.rs:64` | **contradicted** |
| `ced0497299d6…` | `missing_signer_check` | `resq-airspace/src/instructions/record_crossing.rs:71` | **contradicted** |
| `cf125b5ee242…` | `integer_overflow` | `resq-gating/src/lib.rs:439` | **contradicted** |
| `d00384a74ed7…` | `integer_overflow` | `resq-gating/src/lib.rs:311` | **contradicted** |
| `d9982f878aa7…` | `integer_overflow` | `resq-gating/src/lib.rs:282` | **contradicted** |
| `d9e678c28f03…` | `integer_overflow` | `resq-gating/src/lib.rs:211` | **contradicted** |
| `e090f21a54c0…` | `integer_overflow` | `resq-gating/src/lib.rs:412` | **contradicted** |
| `e38575aa2089…` | `integer_overflow` | `resq-airspace/src/instructions/record_crossing.rs:89` | **insufficient_evidence** |
| `eb87a7c933e7…` | `integer_overflow` | `resq-airspace/src/state/permit.rs:51` | **contradicted** |
| `ef53c1a70ded…` | `integer_overflow` | `resq-delivery/src/instructions/record_delivery.rs:76` | **insufficient_evidence** |
| `fa819bbeb512…` | `missing_signer_check` | `resq-airspace/src/instructions/update_treasury.rs:41` | **contradicted** |

The companion JSON contains all 39 full finding IDs, source blob IDs, decisions, rationales and source links. It preserves the original queue digest. The original queue branch and its `UNREVIEWED` statuses are not modified.



## Submission accounting

The original `validate_review` accounting contract in `scripts/phase5ea_resq_review_queue.py` was run against the reconstructed original queue and this submission. It returned `complete=true`, `missing=0`, with 35 contradicted and 4 insufficient-evidence decisions. The result is `REVIEW_SUBMISSION_ACCOUNTING_ONLY`: it checks queue identity, coverage, allowed decision labels, rationale and evidence presence. It explicitly returns reviewer identity, independence, security clearance and accuracy claims as false; it does not validate semantic correctness.

## Full source-scope cross-check

The frozen Phase5DC scope contains 20 tracked Rust source files across the three program `src` roots. Fourteen contain the 39 scanner anchors; the other six were also inspected:

- `resq-airspace/src/instructions/mod.rs`
- `resq-airspace/src/lib.rs`
- `resq-airspace/src/state/mod.rs`
- `resq-delivery/src/instructions/mod.rs`
- `resq-delivery/src/lib.rs`
- `resq-delivery/src/state/mod.rs`

No additional source-level security issue was identified in these six unflagged files. They are mostly module exports, state declarations and Anchor dispatch wrappers, so this is **not** a representative negative sample and cannot support a recall or false-negative estimate.

### Existing Anchor program-ID mismatch — corroborated, not new

The same review independently rechecked a configuration discrepancy already documented in Phase5DC:

- [`Anchor.toml` localnet line 21 and devnet line 26](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/Anchor.toml#L21) use `A1rSpAcE1111111111111111111111111111111111111` (45 Base58 characters; 33 decoded bytes).
- [`resq-airspace/src/lib.rs` line 35](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-airspace/src/lib.rs#L35) declares `A1rSpAcE111111111111111111111111111111111111` (44 characters; 32 decoded bytes).
- Delivery and gating IDs match between configuration and their source declarations.

This is a corroboration of the existing Phase5DC record, **not a new scanner finding** and not part of the 39 decisions. The owner-run two-line local patch verifier [workflow 46228385962](https://github.com/Iniwura/falsum/actions/runs/46228385962) already passed. No Anchor CLI build/deployment was run, no ResQ file was changed, and no maintainer confirmation is claimed. See [the existing Phase5DC patch proposal](PHASE5DC_RESQ_ANCHOR_ID_PATCH_PROPOSAL.md) and [source replay result](PHASE5DC_RESQ_SOLANA_SOURCE_REPLAY_RESULTS_2026-11-29.md).


### Solana Clock runtime-context check

The frozen target `Cargo.lock` pins `solana-program 4.1.0` and `solana-runtime 3.1.10`. The [Solana sysvar documentation](https://edge.docs.solanalabs.com/ar/runtime/sysvars) states that `Clock::get()` reads the runtime-provided Clock sysvar without a caller-supplied account, sysvar accounts are readonly, and `unix_timestamp` is a validator-estimated value bounded by expected elapsed time since epoch start (25% deviation).

This supports the conclusion that the timestamp is not directly attacker-supplied through instruction arguments. It does **not** establish a universal absolute `i64` bound for every possible genesis/runtime configuration, so the four findings remain `insufficient_evidence`. No runtime exploit or arbitrary timestamp injection was demonstrated. `checked_add` / `checked_sub` remains the recommended defense-in-depth hardening.

## Limitations and non-claims

- This is an owner-side, assistant-assisted source inspection, not an independent human review or a substitute for a qualified Solana security audit.
- No exploit PoC, local-validator reproduction, fuzzing, or dynamic on-chain test was run.
- The input is scanner-positive-only. This review cannot estimate recall, false negatives, precision, or overall scanner accuracy.
- Four Clock arithmetic cases remain open pending a documented runtime bound or hardened target implementation plus tests.
- No security clearance, audit certification, Telegraph acceptance, third-party adoption, or FALSUM score increase is claimed.

## Next verification steps

1. Obtain an independent Solana reviewer and have them assess the 39 IDs without first showing them this preliminary classification.
2. Obtain a separate negative/missed-finding sample before making precision/recall claims.
3. Ask target maintainers to consider `checked_sub` / `checked_add` for the four Clock arithmetic sites.
4. Preserve disagreements as reviewer dissent; do not overwrite the original unadjudicated queue.
