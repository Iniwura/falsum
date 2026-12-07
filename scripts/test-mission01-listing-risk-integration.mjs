import test from 'node:test';
import assert from 'node:assert/strict';
import {evaluateListingRisk, REQUIRED_DOMAINS, TOKEN_MINT, TOKEN_PROGRAM} from './lib/mission01-listing-risk.mjs';

const source = (domain, status = 'VERIFIED') => ({domain, status, claim: domain, source: 'fixture', source_sha256: 'a'.repeat(64)});
const paidEvidence = {paid_request_count: 1, intent: 'TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL', response_sha256: 'b'.repeat(64), provider_supply_whole_tokens: '1', reference_supply_whole_tokens: '1', semantic_status: 'MATCH', amount_micro_test_usdc: '10000', network: 'eip155:84532'};
const candidate = {network: 'solana-mainnet', symbol: 'USDC', mint: TOKEN_MINT, token_program: TOKEN_PROGRAM};

test('integrates all listing-risk domains and routes unresolved evidence to review', () => {
  const result = evaluateListingRisk({candidate, sources: REQUIRED_DOMAINS.map(domain => source(domain, domain === 'treasury_ownership' ? 'UNVERIFIED' : 'VERIFIED')), paidEvidence});
  assert.equal(result.decision, 'REVIEW');
  assert.equal(result.listing_authorized, false);
  assert.equal(result.counts.unresolved, 1);
  assert.equal(result.payment_authorized, false);
});

test('paid supply conflict is an actionable adverse finding, not a passive unresolved note', () => {
  const result = evaluateListingRisk({candidate, sources: REQUIRED_DOMAINS.map(domain => source(domain, domain === 'onchain_supply' ? 'CONFLICT' : 'VERIFIED')), paidEvidence});
  assert.equal(result.decision, 'REJECT');
  assert.deepEqual(result.findings.filter(item => item.status === 'CONFLICT').map(item => item.domain), ['onchain_supply']);
  assert.equal(result.next_action, 'REJECT_OR_ESCALATE');
});

test('missing source domain and side-effect flags fail closed', () => {
  assert.throws(() => evaluateListingRisk({candidate, sources: REQUIRED_DOMAINS.slice(1).map(source), paidEvidence}), /SOURCE_DOMAIN_COUNT/);
  const result = evaluateListingRisk({candidate, sources: REQUIRED_DOMAINS.map(domain => source(domain)), paidEvidence});
  assert.equal(result.automatic_action_authorized, false);
  assert.equal(result.new_paid_request, false);
});
