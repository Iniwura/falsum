# Mission #08 — final ACP evidence closure

Audit date: 2026-12-05. PR #271 remains draft, open and unmerged. This is a read-only closure of the existing owner-local ACP captures; it created zero ACP jobs, sent zero paid requests and used no wallet or credential access.

Machine-readable package: [`evidence/mission08-final-acp-closure-2026-12-05.json`](../evidence/mission08-final-acp-closure-2026-12-05.json).

## Settlement result

Both jobs are on Base mainnet (chain 8453) and use USDC. The provider payout is the only amount treated as a verified provider release. The residual amount is reported as observed outflow only; it is not called a fee.

| Job | Funding | Submission | Completion/release | Funded | Provider payout | Other outflows | Settlement verification |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 83120 | [`0x5e6104…25397d`](https://basescan.org/tx/0x5e6104ea402acd4614409fa76af65ffdeff3cffaf20561c0f42a94db0b25397d) | [`0xa97192…0de2fc`](https://basescan.org/tx/0xa9719202b6659017ba7571951a895116eb93d1fd6fb10a6a9dbcf4416b0de2fc) | [`0x2f8ba9…494c7`](https://basescan.org/tx/0x2f8ba9c999d5b8700d635fea12fa8f40da0f5e648be2229dcab3b716a0e494c7) | 10,000 | 9,000 | 1,000 (500 + 500) | Fresh receipts and block identities agree across PublicNode and Base RPC; all three blocks are finalized/canonical. |
| 83150 | [`0xaf7434…1d4b67`](https://basescan.org/tx/0xaf743457d4b07ee3afa7e700cc2201948384f246d8e3808f99fbd420691d4b67) | [`0xe921a4…9178ca`](https://basescan.org/tx/0xe921a4889d36544398d2c2489d1c7623b00e58ee5c3ffe9c0c408c9ba59178ca) | [`0x8b8895…5b160e`](https://basescan.org/tx/0x8b88951fcc0fd1da084bb5ca96a04399be2d8969538e092818f2448b4b5b160e) | 10,000 | 9,000 | 1,000 | Existing verifier corroborates successful receipts, canonical finalized blocks, event chronology and the exact escrow reconciliation across two public RPCs. |

All amounts in the table are micro-USDC. For Job 83120, the current read-only scan observed the residual transfers to `0x3f833be7447f82e8654bc634981899db0ee8042e` and the buyer `0x811b2fc84d52683716973790f8470aadba44b9da`, 500 micro-USDC each. No authoritative contract evidence establishes either transfer as a fee. Job 83150 retains the same explicit non-attribution rule from its existing verifier.

### Job 83120 independent receipt check

The full event scan was performed against `https://base-rpc.publicnode.com`. The finalizer then fetched `eth_chainId`, `eth_getTransactionReceipt`, `eth_getBlockByHash` and `eth_getBlockByNumber("finalized")` from both `https://base-rpc.publicnode.com` and `https://mainnet.base.org`. Both returned chain 8453, status `0x1`, identical transaction/block hashes and identical logs for all three transactions. The blocks were 64619846, 64620218 and 64620573, each at or before the endpoint’s finalized block.

Observed chronology is funding → submission → completion/release. The completion transaction contains the provider’s 9,000-micro-USDC release and the two 500-micro-USDC residual transfers. The authentic deliverable bytes recompute to:

- Keccak-256: `0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb`
- SHA-256: `fff642bd6ff908e2deaf7f3adda960777f4eced398ad692db3e94c0cf2da8d38`

The completion event exposes commitment `0x2398c2cb4c4cf92e5a8d8e31aab0c1b44422ff3bbe34a0243ead31abc0a7b149`. The exact authentic owner-local completion-reason bytes were not recovered in the current search of the owner-local ACP/history locations. The commitment is therefore observed but not recomputed from bytes. No missing bytes were reconstructed and no prose-only hash was promoted to verified byte evidence.

### Job 83150 preserved corroboration

The existing two-RPC verifier remains the source of truth for Job 83150. It reports `SETTLEMENT_CORROBORATED`, 10,000 micro-USDC funded, 9,000 paid to the provider and 1,000 other outflows, with deliverable Keccak matching the authentic local capture. Completion commitment `0xd741bf951ad8e5597d5cf9e7751d28bb909b00bfd81ca060f5aff62f34cf9192` is observed; exact reason bytes were not recovered and were not reconstructed. Fee attribution remains false.

## Evaluation semantics

These are separate denominators:

| Case | Decision | Meaning |
| --- | --- | --- |
| Supplied live provider deliverable | **ACCEPT** | The provider fulfilled the verification request and correctly identified the underlying report’s contradiction and limitations. |
| Underlying Telegraph intelligence | **REJECT** | The purchased report contains the false root-cause narrative and omits the vulnerability count. Provider fulfillment does not make that intelligence correct. |
| Incorrect provider counterfactual | **REJECT** | A provider answer contradicting the pinned evidence is rejected. |
| Incomplete provider counterfactual | **HOLD** | Missing required purchase/response evidence is held for review. |

The capture is `LIVE_SELF_CONTROLLED` and post-hoc. The onchain buyer and provider addresses are distinct, but both agents are under the same owner; this is not independent customer adoption. No independent evaluator process, security clearance, automatic settlement authorization or competition eligibility is claimed.

## Final mission assessment

The seven classifications remain unchanged:

| Mission | Classification | Requirement-level result |
| --- | --- | --- |
| #01 | `IMPLEMENTED_REVIEW` | Listing-risk integration is real and fail-closed; unresolved same-slot and risk-domain evidence remains REVIEW. |
| #02 | `IMPLEMENTED_WITH_PRESERVED_HOLD` | Unified ledger and signal binding are implemented; unrecovered strict historical artifacts remain HOLD. |
| #08 | `FULLY_COMPLETED` | ACCEPT/REJECT/HOLD evaluator and bounded settlement evidence are preserved; settlement limitations are explicit. |
| #09 | `IMPLEMENTED_WITH_PRESERVED_HOLD` | Recurring lifecycle and paid capture execute; provider schema and customer-boundary evidence remain unresolved. |
| #10 | `IMPLEMENTED_WITH_PRESERVED_LIMITATION` | Two paid arms were evaluated; advisory correctness is accepted, while deployment applicability and ranking remain limited. |
| #14 | `IMPLEMENTED_WITH_PRESERVED_HOLD` | Offline applicability and validated simulated reward logic execute; original capture limitations remain HOLD. |
| #33 | `PARTIALLY_COMPLETED_EXTERNAL_API_BLOCKER` | Accepted partial completion; API activation is not pursued. |

No classification treats a justified HOLD or REJECT as an implementation failure. They are the actual fail-closed outcomes of the workflows.

## Remaining limitations and external actions

No further paid or privileged action is indispensable for this closure: total new spend is **0 micro-TEST_USDC**. The genuine remaining evidence limitations are (1) missing authentic completion-reason bytes for both jobs, (2) unattributed 1,000-micro-USDC residual outflows, and (3) absent independent adoption/evaluator-process/security-clearance evidence. Addressing (1) or (2) requires authentic owner-local artifact recovery or authoritative public contract/accounting evidence; it does not authorize a purchase or a reconstructed claim. Mission #33 remains accepted partial and is closed for further development.

## Reproduction and CI

```text
node scripts/test-mission08-report-evaluator.mjs
node --test scripts/test-acp-83150-settlement.mjs
FALSUM_ACP_RPC_URL=https://base-rpc.publicnode.com node scripts/verify-acp-83120-settlement.mjs <owner-local-capture> <separate-output>
node scripts/verify-acp-83150-settlement.mjs <owner-local-deliverable> <owner-local-private-manifest>
node scripts/finalize-mission08-acp-evidence.mjs <83120-json> <83150-json> <three-outcome-replay-json> evidence/mission08-final-acp-closure-2026-12-05.json
```

The finalizer is read-only and validates the second-RPC receipts before writing the sanitized package. Exact-head CI for the commit containing this report must be checked after push; the report does not claim CI success for a future commit.
