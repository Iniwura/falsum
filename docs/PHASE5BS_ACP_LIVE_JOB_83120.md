# Live ACP v2 demonstration — job 83120 (2026-12-01)

**Classification: LIVE_SELF_CONTROLLED.** Two distinct agents, same owner; buyer is also evaluator. Owner-operated CLI, not autonomous production service or independent customer adoption.

## Observed execution

- Base Mainnet (8453); offering verifySecurityReport; job 83120.
- Buyer/evaluator: 0x811b2fc84d52683716973790f8470aadba44b9da; provider: 0x012501f623e8a45c0de5716d1228d2b61f1b3a0c.
- Owner supplied ACP CLI history, status completed, six entries. Epoch milliseconds and events as reported:
  - 1796113478078 job.created
  - 1796113480200 requirement (falsum.acp.live-signal.request.v1)
  - 1796114275183 budget.set 0.01
  - 1796114345118 job.funded 0.01
  - 1796114419487 job.submitted
  - 1796114490363 job.completed
- Deliverable hash (history): 0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb
- Completion reason hash (history): 0x2398c2cb4c4cf92e5a8d8e31aab0c1b44422ff3bbe34a0243ead31abc0a7b149
- Provider post-completion CLI balance: USDC contract 0x833589fcd6edb6e08f4c7c32d4f71b54bda02913, raw 0x2328 = 9000 units (6 decimals), 0.009 USDC; earlier provider balance contained ETH only. Difference from funded budget 0.001 USDC; fee allocation and exact settlement transaction logs not yet independently verified. ETH gas costs separate.
- Both agents needed ETH funding after gas precheck failures; restricted policies retained and owner manually approved EIP-7702 authorizations. Authentication expiration recovered; no duplicate job observed.

## Telegraph evidence and delivered evaluation

- Paid x402 purchase on Base Sepolia (84532), 10000 test-USDC units. Not a mainnet Telegraph purchase.
- Transaction: https://sepolia.basescan.org/tx/0x3e452d79b21e116daf3612458cdd61ed756b23a3337db057201f798e01161611
- Receipt hash: 0x6e7bd620a4289fcf8080f63aa788f45caf719ec1926d8496c92bba1c19831177
- Public signal: https://devnode.telegraphprotocol.com/engine/v1/signal/0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6
- Result ID: 44e27ae2-c49c-4e38-bfb8-9b6f02d4a1db
- Request SHA256: 27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386
- Response SHA256: 917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a
- Signal SHA256: b0c41d9003eb7115fabd875ee40902abb0b81532e7276897c00d1a47a68cb91a
- RPC SHA256: 2a8c37a7ed254f9112353e1b421690663dc70ec023c4449a9c12b9430ffe55ae
- Owner executed scripts/verify-live-telegraph-anchor.mjs at 84eb0a608a25272d52736065de1e3d012eed6d53 with original capture. Report REJECT, applicability APPLICABLE; anchor-lang 1.0.1 affected, fixed in 1.0.2; narrative about Instruction::deserialize contradicts pinned reviewed GHSA-c6rc-8jpp-2fgc root cause (typed Program<System> account validation bypass). Vulnerability count null. No security clearance.
- Reviewed advisory git blob 6330f908c7aedcfb1fb335aee605939e843cebc6. Endpoint reported signal verified; no independent Keccak recomputation; receipt miner 6121 vs response miner 9002 mapping not verified.
- Delivered evaluation deliberately retains automatic_settlement_authorized=false and live_acp_job_verified=false from pre-submission capture; subsequent owner completion is separate evidence. Do not rewrite historical deliverable.

## Evidence boundaries / next steps

This is a transcript-derived checkpoint, not original raw event bytes. Original history saved on owner machine as falsum-acp-83120-history.json; evidence folder falsum-telegraph-evidence-2026-12-01T04-09-16-145Z. Console history contains mojibake in Anchor hyphen; preserve original UTF-8 and check before asserting byte equality. Archive sanitized original bytes and corroborate mainnet settlement transfer/transaction and hashes; exclude private credentials and signatures. No new payments needed. No independent buyer, generalized semantic accuracy, autonomous end-to-end provider, or competition acceptance claimed. No score increase claimed. 


## December 1 — independently recomputed owner-transcript byte bindings

The original owner-supplied ACP CLI transcript (SHA-256 `85ef172d24645e59e2f4e072d8f8b55153985fd47232e2109d38fd2179144d7b`) contains the actual serialized successful submit response and six-entry history. The exact UTF-8 deliverable bytes recovered from the successful submit record and history are identical (1,879 bytes), SHA-256 `fff642bd6ff908e2deaf7f3adda960777f4eced398ad692db3e94c0cf2da8d38`. OpenSSL Keccak-256 was used after a known empty-input vector self-test, not NIST SHA3-256.

- Computed deliverable Keccak-256: `0x839e9cd4efbf68c43fd8d7911d6192b21b8ff6915025bd2bf086b8c2dfe29ceb` — exact match to submitted-history hash.
- Computed completion reason Keccak-256 from 107 UTF-8 bytes: `0x2398c2cb4c4cf92e5a8d8e31aab0c1b44422ff3bbe34a0243ead31abc0a7b149` — exact match to completed-history reason hash; repeated completion responses have identical reason text.
- All six history entries have the expected job and chain identifiers, ordered timestamps, participant consistency, and equal 0.01 budget/funded amounts. Altered deliverable text, altered reason hash, and wrong-chain transcript controls were rejected by the local verifier.
- [Settlement verifier hardening](https://github.com/Iniwura/falsum/commit/81787dfce75d06fc46337bc6641a2a26a2363653): now hashes the raw byte buffer, fails closed on a mismatch before RPC calls, offers an offline `--verify-deliverable-only` mode, and orders events by block and log index. The patched JS verifier itself has not yet been executed against the owner file or RPC; local verification used an independent Python/OpenSSL script.
- Original transcript and recovered deliverable are not published by this checkpoint. The local result proves byte-to-transcript-hash consistency, not independent receipt retrieval, chain settlement, miner mapping, or independent adoption. The original delivered flags remain unchanged. Blockscout and RPC access from the current container were unavailable; actual funded/submit/complete receipt verification and provider payout/fee attribution remain pending. No paid call or wallet operation was made.


## December 3 — Mission #08 buyer-side evaluator bridge

[Phase5BH](PHASE5BH_MISSION08_ACP_EVALUATOR.md) adds a buyer-side evaluator for whether FALSUM Provider fulfilled the purchased verifySecurityReport job. It reuses the existing Telegraph capture and pinned GitHub-reviewed Anchor advisory; it does not create another purchase or ACP job.

Two verdicts must be kept separate:
- The underlying Telegraph report is **REJECT** because it attributes the advisory to an Instruction::deserialize flaw that contradicts the pinned advisory, and it omits vulnerability_count.
- FALSUM Provider's service delivery is **ACCEPT** because the provider correctly identified and explained that contradiction, cited the pinned source, bound the purchase evidence and disclosed the missing count and verification limitations.

The live capture verifier now runs both the underlying-report evaluator and the buyer-side provider-fulfillment evaluator after checking the x402 quote, receipt/payment response, public signal, Base Sepolia token-transfer receipt and pinned advisory blob. It writes mission08-three-outcome-replay.json as a separate artifact; the original 1,879-byte live-evaluation.json deliverable and its recorded Keccak hash are not rewritten.

The provider-submission replay distinguishes:
- **ACCEPT:** the supplied live FALSUM Provider deliverable, which accurately rejects the underlying Telegraph report and meets the buyer's requirements;
- **REJECT:** a constructed provider submission that falsely changes its decision to ACCEPT;
- **HOLD:** a constructed provider submission missing the required purchase-response digest.

Only the correct case reuses the supplied live provider deliverable. Incorrect and incomplete cases are counterfactuals, not extra Telegraph purchases or ACP jobs. The read-only settlement verifier checks these outcomes alongside the historical deliverable hash and Base Mainnet ACP event/receipt evidence.

This remains a single-advisory, known-claim evaluator, not a general-purpose semantic auditor or independent customer deployment. The original job remains LIVE_SELF_CONTROLLED; the buyer and provider have the same owner. The new evaluator is post-hoc and was not used before the historical buyer completed Job 83120. It does not authenticate ACP history itself, authorize settlement, grant security clearance, or establish third-party adoption. The live verifier must still be run on the owner's original capture directory to regenerate the replay artifact and confirm unchanged deliverable bytes.
