# Phase5BH — Mission #08 buyer-side ACP job-fulfillment evaluator

**Scope:** a buyer-side evaluator for the actual self-controlled Virtuals ACP Job 83120. It checks whether FALSUM Provider fulfilled the purchased verifySecurityReport job for FALSUM Buyer. It is a bounded Anchor-advisory example, not a general-purpose corporate due-diligence engine.

## Mission #08 acceptance contract

The evaluator must judge the **provider's deliverable for the purchased ACP job**, not confuse that with the verdict inside the report the provider was asked to review.

For Job 83120, these are two different decisions:

- **Underlying Telegraph report:** REJECT. The purchased report contains a known false root-cause explanation and omits its vulnerability count.
- **FALSUM Provider's service delivery:** ACCEPT. The provider correctly identifies that contradiction, reports the affected version and fixed version, binds the receipt and response digests, cites the pinned advisory, and explicitly discloses the missing count and unverified limitations.

A provider can correctly fulfil a verification job by rejecting the underlying report. The buyer must not treat the report's REJECT verdict as a rejection of the provider's work.

## Existing live ACP job

[Job 83120](PHASE5BS_ACP_LIVE_JOB_83120.md) is the existing completed ACP v2 transaction:

- Buyer/evaluator: FALSUM Buyer, agent 01a22f5e-2b30-7bcc-b355-ca48018a5625.
- Provider: FALSUM, agent 01a21868-850b-7c91-80de-65e2add32087.
- Base Mainnet ACP chain 8453, job 83120, offering verifySecurityReport.
- ACP budget/funding 0.01 USDC; provider balance later showed 0.009 USDC.
- Telegraph report purchase: 0.01 test USDC on Base Sepolia (84532).

The two agents are separately registered but under the same owner. This is **LIVE_SELF_CONTROLLED**, not independent customer adoption. Job 83120 was already completed before Phase5BH existed, so the new evaluator is a **post-hoc buyer-side replay**. Do not claim it was used to approve the historical completion.

## Evaluator architecture

The implementation is in scripts/lib/mission08-report-evaluator.mjs and has two explicit layers.

### 1. Evaluate the purchased Telegraph report

evaluateMission08Report checks the exact request scope, the pinned GitHub-reviewed advisory identity and affected version range, the advisory reference, report verdict, root-cause narrative and completeness. It requires caller-verified Telegraph purchase evidence and pinned advisory bytes.

For the actual purchased response it returns **REJECT** because the narrative attributes the issue to an Instruction::deserialize flaw, contradicting the pinned advisory's typed Program<System> account-validation root cause. It separately records MISSING_VULNERABILITY_COUNT; it does not invent a count.

### 2. Evaluate provider fulfilment for the ACP job

evaluateMission08ProviderFulfillment checks the buyer-side job context, exact falsum.acp.live-signal.request.v1 requirement, Telegraph purchase binding and provider deliverable. It verifies that the provider:
- reports the same REJECT decision and reasons as the independent report evaluator;
- states the corroborated root cause and fixed version;
- preserves the source URL and pinned advisory Git blob;
- binds the receipt, transaction, signal, result ID, request digest and response digest to the buyer's requirement;
- binds the signal and RPC digests and miner identifiers to caller-verified evidence;
- requires both signal/RPC SHA-256 digests to be well-formed 64-character hexadecimal values and both miner identifiers to be non-empty positive identifiers before comparing them; null-equals-null is not accepted as provenance;
- explicitly retains limitations (independent_keccak_recomputation=false, miner_id_mapping_verified=false, live_acp_job_verified=false);
- does not claim security clearance or authorize automatic settlement.

For the supplied live FALSUM deliverable, the buyer-side result is **ACCEPT**, while the underlying Telegraph report remains **REJECT**. Missing or unbound purchase/source evidence produces HOLD. A false provider decision or incorrect root-cause explanation produces REJECT.

The evaluator reports acp_history_authenticated=false. ACP event and settlement authentication remain a separate read-only verification step; the evaluator itself never completes or settles a job.

### External buyer/provider identity compatibility

The fulfillment evaluator does not hardcode the Job 83120 wallet addresses. It validates a distinct buyer/provider pair, requires the evaluator to be the buyer, and accepts either LIVE_SELF_CONTROLLED or LIVE_EXTERNAL classification within this same pinned Anchor/Telegraph service contract. Constructed tests exercise external identities across ACCEPT, REJECT and HOLD, including non-post-hoc provenance.

This is identity-compatibility testing only. It is not a real external ACP transaction, independent customer adoption, or external settlement evidence. The three-outcome replay in this mission remains tied to the supplied Job 83120 self-controlled capture.

## Three provider-submission outcomes

The live capture verifier writes mission08-three-outcome-replay.json after verifying the x402 quote, receipt/payment response, public signal, Base Sepolia USDC transfer and pinned advisory source.

| Provider submission | Provenance | Buyer-side decision | Why |
|---|---|---|---|
| Correct | Supplied live FALSUM deliverable | **ACCEPT** | The provider accurately rejects the false Telegraph report, cites the pinned source, binds purchase evidence and discloses limitations |
| Incorrect | Constructed counterfactual | **REJECT** | The provider falsely changes its decision to ACCEPT or otherwise contradicts the independent report evaluation |
| Incomplete | Constructed counterfactual | **HOLD** | A required purchase-response digest is missing |

The underlying Telegraph report decision is REJECT in all three cases. The replay tests whether the **provider** fulfilled the outer ACP job. Only the correct row reuses the actual live provider deliverable; the incorrect and incomplete rows are counterfactuals, not additional paid purchases or ACP jobs.

Run the deterministic evaluator tests:

    node scripts/test-mission08-report-evaluator.mjs

Run the live capture verifier with the original capture folder as read-only input and a **new, separate output directory**:

    node scripts/verify-live-telegraph-anchor.mjs <original-telegraph-capture-directory> <new-replay-output-directory>

Then run the read-only ACP settlement verifier with the same two directories:

    node scripts/verify-acp-83120-settlement.mjs <original-telegraph-capture-directory> <same-replay-output-directory>

The verifier reads and compares the original live-evaluation.json but never rewrites it. Signal, RPC, advisory, requirement and provider-fulfilment replay artifacts are written to the separate output directory. Use a fresh output directory; existing derived artifacts are not overwritten. The settlement verifier first binds the replay's job ID and chain ID to Job 83120 on Base Mainnet (8453), then reads the replay from that output directory and writes its settlement replay there too.

## Verification and limitations

The Phase5BH GitHub Actions workflow runs the three-outcome evaluator and existing Phase5BB, Phase5BC, Phase5BD, Phase5BE and Phase5BG regressions on Python 3.11, 3.12 and 3.13, with Node 22 syntax checks.

Boundaries:
- The live job is self-controlled; no independent third-party customer is claimed.
- The replay is post-hoc; it does not prove the evaluator ran before the historical buyer completed Job 83120.
- Correct/incorrect/incomplete are provider-submission cases; only the correct case is the supplied live deliverable.
- The evaluator is pinned to one advisory and one known report pattern. It is not a general-purpose semantic auditor for arbitrary reports or corporate due diligence.
- No security clearance, automatic settlement, independent adoption or competition acceptance is inferred.
- No new wallet, signer, payment, Telegraph purchase, ACP job or escrow funding is required.

## Final ACP evidence closure — 2026-12-05

The reviewer-ready closure is [`MISSION08_FINAL_ACP_EVIDENCE_CLOSURE_2026-12-05.md`](MISSION08_FINAL_ACP_EVIDENCE_CLOSURE_2026-12-05.md), with machine evidence in [`evidence/mission08-final-acp-closure-2026-12-05.json`](../evidence/mission08-final-acp-closure-2026-12-05.json). It preserves both historical jobs:

- Job 83120: the captured full event scan is independently corroborated by fresh receipts and canonical finalized block identities from `https://base-rpc.publicnode.com` and `https://mainnet.base.org`; funding is 10,000 micro-USDC, provider payout is 9,000, and other observed outflows total 1,000.
- Job 83150: the existing two-RPC settlement corroboration remains authoritative; funding is 10,000 micro-USDC, provider payout is 9,000, and other outflows total 1,000.

Both deliverable commitments recompute from the authentic local deliverable. The completion-reason commitments are observed on chain, but exact authentic reason bytes were not recovered for either job; no bytes were reconstructed and fee attribution was not inferred. The residual outflows are therefore not described as fees.

The closure preserves the semantic distinction `provider fulfillment = ACCEPT`, `underlying intelligence = REJECT`, incorrect provider submission = `REJECT`, and incomplete submission = `HOLD`. It makes no independent-adoption, security-clearance, evaluator-process or competition-eligibility claim. The closure consumed zero additional spend and created no ACP jobs.

To reproduce the final read-only package after producing the two verifier JSON files:

    node scripts/finalize-mission08-acp-evidence.mjs <83120-settlement-json> <83150-settlement-json> <three-outcome-replay-json> evidence/mission08-final-acp-closure-2026-12-05.json
