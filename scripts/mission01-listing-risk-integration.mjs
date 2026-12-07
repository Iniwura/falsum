import {readFile, writeFile} from 'node:fs/promises';
import {evaluateListingRisk, summarizeListingRisk, TOKEN_MINT, TOKEN_PROGRAM} from './lib/mission01-listing-risk.mjs';

const root = process.cwd();
const evidencePath = process.argv[2] ?? `${root}/evidence/mission01-final-listing-decision-memo-2026-12-05.json`;
const outputPath = process.argv[3] ?? `${root}/evidence/mission01-integrated-listing-risk-2026-12-05.json`;
const evidence = JSON.parse(await readFile(evidencePath, 'utf8'));
const memo = evidence.memo;
const reference = memo.preparation.onchain_reference;
const provider = memo.provider_result;

const sources = [
  {
    domain: 'candidate_identity', status: 'VERIFIED',
    claim: `Solana mainnet mint ${TOKEN_MINT} is bound to the candidate and Token Program owner ${TOKEN_PROGRAM}.`,
    source: 'Solana finalized mint-account evidence in the existing Mission 01 capture',
    source_sha256: reference.primary_mint_response_sha256,
    action: 'RETAIN',
  },
  {
    domain: 'onchain_supply', status: provider.total_supply_whole_tokens === reference.supply_whole_tokens ? 'VERIFIED' : 'CONFLICT',
    claim: `Paid provider reported ${provider.total_supply_whole_tokens}; frozen finalized reference reported ${reference.supply_whole_tokens} at slot ${reference.supply_slot}.`,
    source: 'Existing paid Telegraph result plus two Solana mint/supply references',
    source_sha256: memo.capture.response_sha256,
    action: 'HOLD_TEMPORAL_OR_SCOPE_DIFFERENCE',
    limitations: ['Provider block is latest and does not carry the reference slot.'],
  },
  {
    domain: 'contract_authenticity_and_audit', status: 'OBSERVED',
    claim: `The account owner is the canonical SPL Token program ${TOKEN_PROGRAM}; no candidate-controlled program source or independent audit was supplied.`,
    source: 'Existing independent Solana mint-account evidence',
    source_sha256: reference.independent_mint_response_sha256,
    action: 'MANUAL_AUDIT_REQUIRED',
    limitations: ['Token-program identity is an on-chain observation, not a contract audit or authenticity clearance.'],
  },
  {
    domain: 'treasury_ownership', status: 'UNVERIFIED',
    claim: 'The operator-declared treasury proxy is retained as an input but no ownership or control proof is present in the captured evidence.',
    source: 'Operator declaration in the existing Mission 01 memo',
    source_sha256: memo.preparation.memo_sha256,
    action: 'OBTAIN_SIGNED_OWNERSHIP_PROOF',
  },
  {
    domain: 'sanctions_and_counterparty', status: 'UNAVAILABLE',
    claim: 'No independent sanctions or counterparty-screening result was acquired for the candidate or declared treasury proxy.',
    source: 'Existing Mission 01 capture inventory',
    source_sha256: memo.capture.capture_inventory_sha256,
    action: 'OBTAIN_SCREENING_RESULT',
  },
  {
    domain: 'market_integrity', status: 'UNAVAILABLE',
    claim: 'No holder-concentration, liquidity, market-manipulation or exchange-specific market-integrity result was acquired.',
    source: 'Existing Mission 01 capture inventory',
    source_sha256: memo.capture.capture_inventory_sha256,
    action: 'OBTAIN_MARKET_INTEGRITY_RESULT',
  },
];

const result = evaluateListingRisk({
  candidate: {network: memo.candidate.network, symbol: memo.candidate.symbol, mint: memo.candidate.mint, token_program: TOKEN_PROGRAM},
  sources,
  paidEvidence: {
    paid_request_count: memo.procurement.paid_request_count,
    intent: memo.live_intent.name,
    response_sha256: memo.capture.response_sha256,
    provider_supply_whole_tokens: provider.total_supply_whole_tokens,
    reference_supply_whole_tokens: reference.supply_whole_tokens,
    semantic_status: memo.comparator.status,
    amount_micro_test_usdc: memo.procurement.paid_micro_test_usdc,
    network: memo.procurement.network,
  },
});
const output = {schema: 'falsum.mission01.integrated-listing-risk-evidence.v1', source_evidence: evidencePath, result, summary: summarizeListingRisk(result)};
await writeFile(outputPath, JSON.stringify(output, null, 2) + '\n', 'utf8');
console.log(JSON.stringify({schema: output.schema, output: outputPath, decision: result.decision, unresolved_domains: result.counts.unresolved, adverse_domains: result.counts.adverse, new_paid_request: false}, null, 2));
