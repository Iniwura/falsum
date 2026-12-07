import {createHash} from 'node:crypto';

export const TOKEN_MINT = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v';
export const TOKEN_PROGRAM = 'TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA';
export const REQUIRED_DOMAINS = Object.freeze([
  'candidate_identity',
  'onchain_supply',
  'contract_authenticity_and_audit',
  'treasury_ownership',
  'sanctions_and_counterparty',
  'market_integrity',
]);

const HASH = /^[0-9a-f]{64}$/;
const STATUSES = new Set(['VERIFIED', 'OBSERVED', 'CONFLICT', 'UNVERIFIED', 'UNAVAILABLE', 'ADVERSE']);
const assert = (condition, code) => { if (!condition) throw Error(code); };
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const canonical = value => JSON.stringify(value, Object.keys(value).sort(), 0);

function sourceDigest(source) {
  assert(source && typeof source === 'object' && typeof source.source_sha256 === 'string', 'SOURCE_DIGEST_REQUIRED');
  assert(HASH.test(source.source_sha256), 'SOURCE_DIGEST_INVALID');
  return source.source_sha256;
}

function validateCandidate(candidate) {
  assert(candidate && typeof candidate === 'object', 'CANDIDATE_REQUIRED');
  assert(candidate.network === 'solana-mainnet', 'CANDIDATE_NETWORK');
  assert(candidate.mint === TOKEN_MINT, 'CANDIDATE_MINT');
  assert(candidate.token_program === TOKEN_PROGRAM, 'CANDIDATE_TOKEN_PROGRAM');
  assert(typeof candidate.symbol === 'string' && candidate.symbol.length <= 16, 'CANDIDATE_SYMBOL');
}

/**
 * Join purchased intelligence, public chain evidence and operator-supplied
 * declarations into one fail-closed listing decision.  The engine never
 * treats a missing domain as a pass and never emits LIST from a declaration.
 */
export function evaluateListingRisk({candidate, sources, paidEvidence}) {
  validateCandidate(candidate);
  assert(Array.isArray(sources) && sources.length === REQUIRED_DOMAINS.length, 'SOURCE_DOMAIN_COUNT');
  const byDomain = new Map();
  for (const source of sources) {
    assert(source && REQUIRED_DOMAINS.includes(source.domain), 'SOURCE_DOMAIN');
    assert(!byDomain.has(source.domain), 'SOURCE_DOMAIN_DUPLICATE');
    assert(STATUSES.has(source.status), 'SOURCE_STATUS');
    sourceDigest(source);
    assert(typeof source.claim === 'string' && source.claim.length > 0, 'SOURCE_CLAIM');
    byDomain.set(source.domain, source);
  }
  assert(REQUIRED_DOMAINS.every(domain => byDomain.has(domain)), 'SOURCE_DOMAIN_MISSING');
  assert(paidEvidence && paidEvidence.paid_request_count === 1, 'PAID_EVIDENCE_COUNT');
  assert(paidEvidence.network === 'eip155:84532' && paidEvidence.amount_micro_test_usdc === '10000', 'PAID_EVIDENCE_SCOPE');
  assert(typeof paidEvidence.response_sha256 === 'string' && HASH.test(paidEvidence.response_sha256), 'PAID_RESPONSE_DIGEST');

  const findings = REQUIRED_DOMAINS.map(domain => {
    const source = byDomain.get(domain);
    return {
      domain,
      status: source.status,
      claim: source.claim,
      source: source.source,
      source_sha256: source.source_sha256,
      action: source.action ?? (source.status === 'VERIFIED' ? 'RETAIN' : 'MANUAL_REVIEW'),
      limitations: Array.isArray(source.limitations) ? [...source.limitations] : [],
    };
  });
  const adverse = findings.filter(item => item.status === 'ADVERSE' || item.status === 'CONFLICT');
  const unresolved = findings.filter(item => !['VERIFIED', 'OBSERVED'].includes(item.status));
  const decision = adverse.length ? 'REJECT' : unresolved.length ? 'REVIEW' : 'LIST';
  const memo = {
    schema: 'falsum.mission01.integrated-listing-risk.v1',
    candidate: {...candidate},
    decision,
    listing_authorized: decision === 'LIST',
    security_clearance: false,
    paid_intelligence: {
      intent: paidEvidence.intent,
      response_sha256: paidEvidence.response_sha256,
      provider_supply_whole_tokens: paidEvidence.provider_supply_whole_tokens,
      reference_supply_whole_tokens: paidEvidence.reference_supply_whole_tokens,
      semantic_status: paidEvidence.semantic_status,
      amount_micro_test_usdc: paidEvidence.amount_micro_test_usdc,
      network: paidEvidence.network,
    },
    findings,
    counts: {
      domains: findings.length,
      verified_or_observed: findings.length - unresolved.length,
      unresolved: unresolved.length,
      adverse: adverse.length,
    },
    next_action: decision === 'REJECT' ? 'REJECT_OR_ESCALATE' : decision === 'REVIEW' ? 'MANUAL_LISTING_REVIEW' : 'OWNER_APPROVAL_REQUIRED',
    automatic_action_authorized: false,
    new_paid_request: false,
    payment_authorized: false,
    mission_complete: false,
    limitations: [
      'A public mint-account observation is not proof of treasury ownership or contract audit.',
      'The paid supply answer is bound to a response and settlement but has no same-slot proof.',
      'LIST is unreachable while any required domain is unresolved or conflicting.',
    ],
  };
  const raw = Buffer.from(JSON.stringify(memo, null, 2) + '\n');
  return {...memo, memo_sha256: sha(raw)};
}

export function summarizeListingRisk(result) {
  assert(result?.schema === 'falsum.mission01.integrated-listing-risk.v1', 'RISK_SCHEMA');
  assert(result.decision !== 'LIST' || result.listing_authorized === true, 'LIST_AUTHORIZATION');
  assert(result.automatic_action_authorized === false && result.payment_authorized === false, 'RISK_SIDE_EFFECT');
  return {
    schema: 'falsum.mission01.integrated-listing-risk-summary.v1',
    decision: result.decision,
    next_action: result.next_action,
    domains: result.counts,
    unresolved_domains: result.findings.filter(item => !['VERIFIED', 'OBSERVED'].includes(item.status)).map(item => item.domain),
    adverse_domains: result.findings.filter(item => ['ADVERSE', 'CONFLICT'].includes(item.status)).map(item => item.domain),
    listing_authorized: false,
    security_clearance: false,
    new_paid_request: false,
    payment_authorized: false,
  };
}
