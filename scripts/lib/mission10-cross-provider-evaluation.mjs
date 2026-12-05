const DIGEST = /^[0-9a-f]{64}$/;
const DECIMAL = /^(0|[1-9][0-9]{0,17})$/;
const assert = (condition, code) => { if (!condition) throw Error(code); };

function validateArm(arm) {
  assert(arm && typeof arm === 'object', 'ARM_REQUIRED');
  for (const key of ['provider_id', 'arm_type', 'task_key', 'input_sha256', 'reference_sha256', 'decision', 'source_type']) assert(typeof arm[key] === 'string' && arm[key].length > 0, 'ARM_METADATA');
  assert(['provider', 'control'].includes(arm.arm_type), 'ARM_TYPE');
  assert(DIGEST.test(arm.input_sha256) && DIGEST.test(arm.reference_sha256), 'ARM_DIGEST');
  assert(['ACCEPT', 'REJECT', 'HOLD'].includes(arm.decision), 'ARM_DECISION');
  assert(typeof arm.amount_micro === 'string' && DECIMAL.test(arm.amount_micro), 'ARM_AMOUNT');
  assert(arm.network === 'eip155:84532' && arm.currency === 'TEST_USDC', 'ARM_ASSET');
  assert(arm.latency_ms === null || (Number.isSafeInteger(arm.latency_ms) && arm.latency_ms >= 0), 'ARM_LATENCY');
}

/** Fixed-input cross-provider protocol. It refuses to rank incompatible work. */
export function evaluateCrossProviderDesign({arms, verifier}) {
  assert(Array.isArray(arms) && arms.length >= 2, 'AT_LEAST_TWO_ARMS_REQUIRED');
  assert(verifier && verifier.independent === true && typeof verifier.reference_sha256 === 'string' && DIGEST.test(verifier.reference_sha256), 'INDEPENDENT_VERIFIER_REQUIRED');
  const ids = new Set();
  const first = arms[0];
  for (const arm of arms) {
    validateArm(arm);
    assert(!ids.has(arm.provider_id), 'DUPLICATE_PROVIDER');
    ids.add(arm.provider_id);
    assert(arm.task_key === first.task_key && arm.input_sha256 === first.input_sha256 && arm.reference_sha256 === first.reference_sha256, 'INCOMPATIBLE_COMPARISON_INPUT');
  }
  assert(arms.some(arm => arm.arm_type === 'provider'), 'PROVIDER_ARM_REQUIRED');
  const providers = [...new Set(arms.filter(arm => arm.arm_type === 'provider').map(arm => arm.provider_id))];
  const byProvider = providers.map(providerId => {
    const rows = arms.filter(arm => arm.provider_id === providerId);
    const correct = rows.filter(arm => arm.decision === 'ACCEPT').length;
    const paid = rows.reduce((sum, arm) => sum + BigInt(arm.amount_micro), 0n);
    return {provider_id: providerId, responses: rows.length, accepted: correct, rejected: rows.filter(arm => arm.decision === 'REJECT').length, held: rows.filter(arm => arm.decision === 'HOLD').length, paid_micro: paid.toString(), cost_per_correct_micro: correct ? {numerator: paid.toString(), denominator: correct} : null};
  });
  const hasTwoPaidProviders = providers.length >= 2;
  return {
    schema: 'falsum.mission10.cross-provider-evaluation.v1',
    protocol: {same_input_required: true, independent_verifier_required: true, compatible_network_currency_required: true, outcome_set: ['ACCEPT', 'REJECT', 'HOLD']},
    comparison_status: hasTwoPaidProviders ? 'CROSS_PROVIDER_COMPARISON_READY' : 'CONTROLLED_REFERENCE_ONLY',
    same_input_across_arms: true,
    independent_verifier: {...verifier},
    provider_count: providers.length,
    provider_summaries: byProvider,
    arms: arms.map(arm => ({...arm})),
    production_cross_provider_comparison: hasTwoPaidProviders,
    provider_ranking_established: false,
    customer_adoption: false,
    new_paid_requests: 0,
    payment_authorized: false,
    security_clearance: false,
    limitations: [
      hasTwoPaidProviders ? 'This cohort is bounded to the supplied arms.' : 'Only one paid provider arm is available; the second arm is an independent reference control, not a second purchased provider.',
      'No provider ranking or production earnings claim is made.',
    ],
  };
}
