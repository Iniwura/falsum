/** Mission 10 bounded, testnet-only intelligence cost accounting.
 * Internal rows must come from an authenticated purchase verifier.
 * This aggregate function does not itself authenticate arbitrary callers.
 */
import assert from 'node:assert/strict';

export const NETWORK = 'eip155:84532';
export const CURRENCY = 'TEST_USDC';
const HASH = /^0x[0-9a-f]{64}$/;
const SHA = /^[0-9a-f]{64}$/;
const DECIMAL = /^[1-9][0-9]{0,17}$/;
const fields = ['network','currency','amount_micro','receipt_hash','transaction_hash',
  'signal_hash','request_sha256','response_sha256','decision','latency_ms'];

export function aggregateVerifiedPurchases(rows) {
  assert(Array.isArray(rows) && rows.length > 0 && rows.length <= 1000, 'INVALID_COHORT');
  const seen = new Map(['receipt_hash','transaction_hash','signal_hash','request_response'].map(k=>[k,new Set()]));
  const counts = {ACCEPT:0,REJECT:0,HOLD:0};
  let total = 0n;
  const latencies = [];
  for (const row of rows) {
    assert(row && typeof row === 'object' && !Array.isArray(row) &&
      Object.keys(row).length === fields.length && fields.every(k=>Object.hasOwn(row,k)), 'INVALID_ROW');
    assert(row.network === NETWORK && row.currency === CURRENCY, 'NETWORK_OR_CURRENCY_MISMATCH');
    assert(typeof row.amount_micro === 'string' && DECIMAL.test(row.amount_micro), 'INVALID_AMOUNT');
    assert(Object.hasOwn(counts,row.decision), 'INVALID_DECISION');
    assert(row.latency_ms === null || (Number.isSafeInteger(row.latency_ms) && row.latency_ms >= 0), 'INVALID_LATENCY');
    for (const k of ['receipt_hash','transaction_hash','signal_hash']) {
      assert(typeof row[k] === 'string' && HASH.test(row[k]), 'INVALID_PAYMENT_ID');
    }
    for (const k of ['request_sha256','response_sha256']) {
      assert(typeof row[k] === 'string' && SHA.test(row[k]), 'INVALID_REQUEST_RESPONSE_DIGEST');
    }
    const binding = row.request_sha256 + ':' + row.response_sha256;
    for (const [k, value] of [...['receipt_hash','transaction_hash','signal_hash'].map(k=>[k,row[k]]), ['request_response',binding]]) {
      assert(!seen.get(k).has(value),'DUPLICATE_PURCHASE_OR_BINDING');
      seen.get(k).add(value);
    }
    total += BigInt(row.amount_micro);
    counts[row.decision]++;
    if (row.latency_ms !== null) latencies.push(row.latency_ms);
  }
  const correct = counts.ACCEPT;
  const cohortSize = rows.length;
  return {
    network:NETWORK,currency:CURRENCY,total_paid_micro:total.toString(),
    responses:cohortSize,verified_correct:correct,rejected:counts.REJECT,held:counts.HOLD,
    first_pass_verified_correct_rate:{numerator:correct,denominator:cohortSize},
    rejected_rate:{numerator:counts.REJECT,denominator:cohortSize},
    held_rate:{numerator:counts.HOLD,denominator:cohortSize},
    cost_per_verified_correct_micro:correct === 0 ? null : {numerator:total.toString(),denominator:correct},
    latency_samples:latencies.length,
    // Deliberately no percentile for undersized or partly observed cohorts.
    latency_p95_ms:latencies.length === cohortSize && cohortSize >= 20
      ? latencies.sort((a,b)=>a-b)[Math.ceil(.95*cohortSize)-1] : null,
    provider_ranking_established:false,production_earnings:false,
    security_clearance:false,automatic_action_authorized:false
  };
}

// Frozen IDs from the previously documented Dec 1 owner-run capture.
const expected = Object.freeze({
  receipt_hash:'0x6e7bd620a4289fcf8080f63aa788f45caf719ec1926d8496c92bba1c19831177',
  transaction_hash:'0x3e452d79b21e116daf3612458cdd61ed756b23a3337db057201f798e01161611',
  signal_hash:'0xc6001731a0bc4b02d9c65e1f61a7b71228f07d2eab3dfa1f15c63572e94d4ee6',
  result_id:'44e27ae2-c49c-4e38-bfb8-9b6f02d4a1db',
  request_sha256:'27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386',
  response_sha256:'917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a',
  signal_sha256:'b0c41d9003eb7115fabd875ee40902abb0b81532e7276897c00d1a47a68cb91a',
  rpc_sha256:'2a8c37a7ed254f9112353e1b421690663dc70ec023c4449a9c12b9430ffe55ae',
  source_git_blob:'6330f908c7aedcfb1fb335aee605939e843cebc6'
});

/** Called only with stdout of the existing verifier after successful execution.
 * This checks the exact historical scope, not source authentication on its own.
 */
export function summarizeHistoricalVerifiedOutput(result) {
  assert(result && typeof result === 'object' &&
    result.schema === 'falsum.telegraph.live-signal-evaluation.v1' &&
    result.classification === 'LIVE_SELF_CONTROLLED', 'WRONG_VERIFIER_OUTPUT');
  for (const [k,v] of Object.entries(expected)) assert.equal(result[k],v,'HISTORICAL_BINDING_MISMATCH');
  assert.equal(result.decision,'REJECT','UNEXPECTED_HISTORICAL_VERDICT');
  assert.deepEqual(result.reasons,['AFFECTED_VERSION_CORRECT','NARRATIVE_ROOT_CAUSE_CONTRADICTS_PINNED_ADVISORY','MISSING_VULNERABILITY_COUNT']);
  assert.equal(result.applicability,'APPLICABLE');
  assert.equal(result.fixed_version,'1.0.2');
  assert.equal(result.transfer_confirmed_by_rpc,true);
  assert.equal(result.signal_endpoint_reported_verified,true);
  assert.equal(result.independent_keccak_recomputation,false);
  assert.equal(result.miner_id_mapping_verified,false);
  assert.equal(result.security_clearance,false);
  assert.equal(result.automatic_settlement_authorized,false);
  assert.equal(result.live_acp_job_verified,false);
  const purchase = {
    network:NETWORK,currency:CURRENCY,amount_micro:'10000',
    receipt_hash:result.receipt_hash,transaction_hash:result.transaction_hash,signal_hash:result.signal_hash,
    request_sha256:result.request_sha256,response_sha256:result.response_sha256,
    decision:result.decision,latency_ms:null
  };
  return {
    schema:'falsum.mission10.cost-report.v1',
    status:'HISTORICAL_PURCHASE_REPLAY_VERIFIED',
    classification:'LIVE_SELF_CONTROLLED_HISTORICAL_REPLAY',
    intent:'SECURITY_REVIEW_GENERAL',
    target:'anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc',
    purchase,
    metrics:aggregateVerifiedPurchases([purchase]),
    recommendation:'REJECT_PURCHASED_REPORT_AND_ESCALATE_FOR_MANUAL_PATCH_REVIEW',
    evidence:{advisory_git_blob:result.source_git_blob,source_url:result.source,
      reasons:result.reasons,affected_version:'1.0.1',fixed_version:'1.0.2',
      historical_transfer_corroborated:true,independent_miner_mapping_verified:false},
    new_paid_request:false,source_commit_bound_to_purchase:false,
    provider_comparison_established:false,independent_customer_adoption:false,
    mission_complete:false,competition_eligibility_confirmed:false,
    excluded_costs:['ACP service fees','gas','mainnet USDC'],
    limitations:['Only one previously purchased testnet report','Original report rejected; no verified correct answer','No live latency measurement','No new realistic paid input']
  };
}
