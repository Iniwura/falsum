# Mission 08 — ACP job 83150 settlement replay

Replay date: 2026-12-04. Source revision: `d5d792d4fe2ab104330f219a3b01cdfc9c521f67`.

Status: `SETTLEMENT_CORROBORATED`.

The exact original Job 83150 transaction identifiers were recovered from the Base mainnet ACP event history and were verified with the original delivered UTF-8 bytes. No Job 83120 transaction identifier was reused.

| Observation | Sanitized result |
|---|---|
| Chain | Base mainnet, chain ID 8453 |
| Currency | USDC |
| Funding transaction | `0xaf743457d4b07ee3afa7e700cc2201948384f246d8e3808f99fbd420691d4b67` |
| Submit transaction | `0xe921a4889d36544398d2c2489d1c7623b00e58ee5c3ffe9c0c408c9ba59178ca` |
| Completion/release transaction | `0x8b88951fcc0fd1da084bb5ca96a04399be2d8969538e092818f2448b4b5b160e` |
| Funded | 10,000 micro-USDC |
| Actual provider payout | 9,000 micro-USDC |
| Other outflows | 1,000 micro-USDC; fee attribution not established |
| Total escrow outflow | 10,000 micro-USDC |
| Deliverable Keccak-256 | `0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb` |
| Local deliverable SHA-256 | `fff642bd6ff908e2deaf7f3adda960777f4eced398ad692db3e94c0cf2da8d38` |

Receipt block numbers were 65675436 (funding), 65675712 (submission), and 65676309 (completion/release). The funding, submission, completion, and release events were unique, in order, and the release event shared the completion transaction. The funding transfer and provider transfer were each unique and matched the event amounts. All receipts were successful, canonical, and at or below each endpoint’s finalized height.

`https://mainnet.base.org` and `https://base-rpc.publicnode.com` agreed on the bounded normalized observations, including transaction, receipt, block, log, event, transfer, amount, and finality checks.

The completion event’s reason commitment was observed as `0xd741bf951ad8e5597d5cf9e7751d28bb909b00bfd81ca060f5aff62f34cf9192`. The exact original reason bytes were not available to this replay, so the reason commitment is recorded but not independently recomputed. The delivered bytes were independently hashed and matched the on-chain submission hash.

This is bounded, owner-controlled historical settlement evidence. It does not establish independent adoption, on-chain evaluator process, fee attribution, security clearance, official acceptance, competition eligibility, or automatic settlement authorization. No new ACP job, payment, wallet access, signing, or transaction submission occurred.
