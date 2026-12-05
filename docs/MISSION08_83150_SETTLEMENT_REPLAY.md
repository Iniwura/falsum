# Job 83150 settlement reproduction
Read [contract](MISSION08_83150_SETTLEMENT_CONTRACT.md). The historical 83120 verifier must not be used as fresh job proof. Locate exact original 83150 fund/submit/complete transaction hashes in local history or public chain events. Create a private manifest containing exactly {"job_id":"83150","chain_id":8453,"fund_tx":"<actual hash>","submit_tx":"<actual hash>","complete_tx":"<actual hash>"}; placeholders cannot pass. Use original delivered UTF-8 bytes (same pinned Keccak); optional reason file must be exact original completion reason bytes, never reconstruct from memory. Existing local viem dependency only; no CLI login, wallets or signing required.
```powershell
node --test scripts/test-acp-83150-settlement.mjs
node scripts/verify-acp-83150-settlement.mjs "$originalDeliverable" "$job83150Manifest"
```
Optional third argument is path to exact original reason bytes. If absent, reason commitment is observed but not independently recomputed. Two public RPC endpoints must agree; errors => HOLD, no new jobs/payments. Record sanitized actual output and any missing evidence. No assumed provider payout, no fee attribution, no inference of independent adoption or proof of evaluator timing from settlement. Tests constructed, not chain evidence. Do not publish raw payloads or private local paths.

## 2026-12-05 final closure readback

The existing `SETTLEMENT_CORROBORATED` result is preserved in the consolidated [ACP evidence closure](MISSION08_FINAL_ACP_EVIDENCE_CLOSURE_2026-12-05.md). It records Job 83150's exact funding, submission and completion/release links, 10,000/9,000/1,000 micro-USDC reconciliation and two-RPC finalized canonical receipt agreement. The deliverable Keccak is recomputed from the authentic local file.

The observed completion-reason commitment remains `0xd741bf951ad8e5597d5cf9e7751d28bb909b00bfd81ca060f5aff62f34cf9192`, while exact authentic reason bytes remain unavailable. The 1,000-micro-USDC residual is recorded as other outflow only; `fee_attribution_verified` remains false. No bytes were reconstructed, no fee was inferred and no new ACP activity occurred.
