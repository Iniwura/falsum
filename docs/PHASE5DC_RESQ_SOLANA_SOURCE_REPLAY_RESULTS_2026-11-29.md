# Phase 5DC — ResQ Solana source replay result

**Date:** 29 November 2026  
**Implementation:** [PR #174](https://github.com/Iniwura/falsum/pull/174), merged as [`0e6fcb5`](https://github.com/Iniwura/falsum/commit/0e6fcb53b96b5af8b48ddaf9c01613b20489b885)  
**Pinned ResQ source:** [`76ac2d3`](https://github.com/resq-software/programs/commit/76ac2d3765b7d5defa403c1b141e898782b4c923)  
**Pinned scanner:** [SolSec 0.2.1 at `98df9dd`](https://github.com/hasip-timurtas/solsec/commit/98df9dda6f5c1572c0cb785b3e2048b6a1be52da)

## Frozen source and method

The workflow authenticated the exact Apache-2.0 LICENSE, workspace Cargo.toml, Anchor.toml, README, and all 20 tracked Rust source files beneath:

- `resq-airspace/src`
- `resq-delivery/src`
- `resq-gating/src`

The 20-file roster was hashed and staged before either scanner run. Every source file had the Apache-2.0 SPDX header. Every file was SHA-256-disjoint from the two SolSec fixtures used to develop Phase5DA v2.

Original SolSec and the same pinned SolSec checkout with the Phase5DA v2 patch were run against the identical staged source tree. Both reports passed FALSUM's source-bound `SECURITY_REVIEW_GENERAL` adapter, including path, line, column and snippet checks. The adapter does not independently adjudicate findings.

## Matched-input result

[Exact-head workflow 46227669774](https://github.com/Iniwura/falsum/actions/runs/46227669774) passed. [Aggregate-only artifact 15296715693](https://github.com/Iniwura/falsum/actions/runs/46227669774/artifacts/15296715693), ZIP SHA-256 `1f7f42ed164804ce9672128a6109a0c2886471e8e01786d0af746043a7c3dc50`.

| SolSec rule | Original | Phase5DA v2 |
|---|---:|---:|
| `integer_overflow` | 30 | 30 |
| `missing_signer_check` | 8 | 8 |
| `unchecked_account` | 1 | 1 |
| **Total** | **39** | **39** |
| Added normalized signatures | — | 0 |
| Removed normalized signatures | — | 0 |
| Telegraph adapter issues | 39 | 39 |
| Telegraph verdict | Needs changes | Needs changes |

The candidate produced no changes. The 39 findings are unadjudicated tool output. No accuracy, precision, recall, exploitability, false-acceptance or false-rejection metric is available. The source tree contains no reentrancy findings, so this real-app replay does not exercise the Phase5DA guard-release branch.

All seven PR workflows passed on the exact head: Phase5DC replay, Foundation tests, Windows LF reproducibility, Phase5AG source contract, Independent Reviewer Replay, Telegraph data gate (diagnostic only), and counterfactual diagnostics. These are owner-run checks, not independent reproduction.

## Concrete Anchor program-ID discrepancy

The same pinned source preflight found one deterministic configuration mismatch:

- [`Anchor.toml`, localnet line 21 and devnet line 26](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/Anchor.toml#L21) configures `resq_airspace` as `A1rSpAcE1111111111111111111111111111111111111`.
- [`resq-airspace/src/lib.rs`, line 35](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/resq-airspace/src/lib.rs#L35) declares `A1rSpAcE111111111111111111111111111111111111`.
- The configured value is 45 Base58 characters and decodes to 33 bytes; the source declaration is 44 characters and decodes to 32 bytes.
- The delivery and gating IDs match in source, localnet and devnet.
- ResQ's own [AGENTS.md line 46](https://github.com/resq-software/programs/blob/76ac2d3765b7d5defa403c1b141e898782b4c923/AGENTS.md#L46) says Anchor.toml and declare_id! program IDs must match.

This is a strong static configuration discrepancy and likely an Anchor deployment/configuration blocker. It is not a SolSec finding or a security vulnerability. No Anchor CLI build/deployment was run, no external file was changed, and no ResQ maintainer has confirmed the issue. Treat it as a maintainer-verification request, not a confirmed production outage.

## Limits and score impact

This is owner-run source compatibility/regression evidence. SolSec findings are not independent AppSec gold. It does not establish scanner accuracy, ResQ adoption, upstream SolSec adoption, or Telegraph ranking use. The Phase5DA patch remains unsubmitted because the connected account is read-only on SolSec. No external ResQ write was attempted.

**Score impact: none.** The fixed internal score remains 78/100 (19 technical, 17 coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). The new configuration discrepancy is useful application-specific evidence but has not yet been independently confirmed or corrected.

## Next handoff

1. Seek one independent ResQ/Solana maintainer verification of the Anchor.toml mismatch through an existing genuine discussion if an authorized channel becomes available; do not bypass read-only permissions.
2. Preserve the 39 scanner findings as unadjudicated. Do not convert them to TP/FP or claim detection quality.
3. Keep seeking one independent replay of the pinned SolSec/ResQ workflow through [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113), without repeated generic outreach.
4. Keep the internal score at 78 until genuine independent validation, useful measurement improvement, or verified Telegraph impact supports a change.
