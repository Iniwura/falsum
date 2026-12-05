#!/usr/bin/env node
/**
 * Offline supplemental demonstration of the two authorized live captures.
 * It reads evidence only; it cannot quote, sign, pay, retry, or contact a
 * provider.
 */
import fs from 'node:fs/promises';
import path from 'node:path';

const mission10 = path.resolve(process.argv[2] ?? 'work/mission10-live-20261205-retry2');
const mission09 = path.resolve(process.argv[3] ?? 'work/mission09-live-20261205');
const read = async (dir, name) => JSON.parse(await fs.readFile(path.join(dir, name), 'utf8'));
const fail = (message) => { throw new Error(message); };

const [m10Paid, m10Tx, m10Evaluation, m10Economic, m09Summary, m09Paid, m09Tx, m09Notifications] = await Promise.all([
  read(mission10, 'paid-result.json'),
  read(mission10, 'transaction-verification.json'),
  read(mission10, 'authority-evaluation.json'),
  read(mission10, 'combined-economic-evaluation.json'),
  read(mission09, 'recurring-lifecycle-summary.json'),
  read(mission09, 'paid-result.json'),
  read(mission09, 'transaction-verification.json'),
  read(mission09, 'operator-notifications.json'),
]);

for (const [label, paid, tx] of [['Mission 10', m10Paid, m10Tx], ['Mission 09', m09Paid, m09Tx]]) {
  if (paid.status !== 'PAID_RESPONSE_AND_TRANSACTION_VERIFIED') fail(`${label}: paid status is not verified`);
  if (paid.transaction_verified !== true || tx.verified !== true) fail(`${label}: transaction is not verified`);
  if (String(paid.actual_cost_micro_test_usdc) !== '10000') fail(`${label}: unexpected cost`);
  if (paid.automatic_retry !== false || paid.mainnet_payment !== false) fail(`${label}: safety boundary failed`);
}
if (m10Evaluation.decision !== 'ACCEPT' || m10Evaluation.verified_correct !== true) fail('Mission 10: advisory evaluation did not accept the verified answer');
if (m10Evaluation.security_clearance !== false || !m10Evaluation.reasons.includes('DEPLOYMENT_APPLICABILITY_REMAINS_UNPROVEN')) fail('Mission 10: limitation was lost');
if (m10Economic.aggregate.total_paid_micro !== '20000' || m10Economic.aggregate.verified_correct !== 1 || m10Economic.aggregate.rejected !== 1) fail('Mission 10: combined economics are inconsistent');
if (m09Summary.durable_restart_recovered !== true || m09Summary.duplicate_purchase_prevented !== true) fail('Mission 09: durable duplicate controls are missing');
if (m09Summary.additional_paid_posts !== 0 && m09Summary.additional_paid_posts !== undefined) fail('Mission 09: additional paid posts were recorded');
if (m09Summary.budget_exhaustion?.tick?.decision !== 'FLAG_FOR_REVIEW' || m09Summary.budget_exhaustion?.tick?.procurement !== 'HOLD_INSUFFICIENT_BUDGET') fail('Mission 09: corrected budget tick is missing');
if (m09Summary.budget_exhaustion?.claim?.decision !== 'HOLD_INSUFFICIENT_BUDGET') fail('Mission 09: corrected budget claim is missing');
if (m09Summary.mission_complete !== false || m09Summary.security_clearance !== false) fail('Mission 09: unresolved boundary was cleared');
const notificationEvents = m09Notifications.notifications.map((item) => item.event);
for (const event of ['PAID_PROVIDER_RESPONSE_SETTLED', 'DUPLICATE_PURCHASE_PREVENTED', 'BUDGET_EXHAUSTED']) {
  if (!notificationEvents.includes(event)) fail(`Mission 09: missing notification ${event}`);
}

console.log(JSON.stringify({
  schema: 'falsum.final-authorized-live-demonstration.v1',
  payment_boundary: {
    network: 'eip155:84532',
    wallet: 'Rabby',
    per_mission_cap_micro_test_usdc: '10000',
    combined_cap_micro_test_usdc: '20000',
    actual_total_micro_test_usdc: '20000',
    paid_posts: {mission10: 1, mission09: 1, additional: 0},
  },
  mission10: {
    status: m10Paid.status,
    decision: m10Evaluation.decision,
    verified_correct: m10Evaluation.verified_correct,
    transaction_hash: m10Paid.transaction_hash,
    signal_hash: m10Paid.signal_hash,
    response_sha256: m10Paid.response_sha256,
    security_clearance: m10Evaluation.security_clearance,
    deployment_applicability: 'UNPROVEN',
  },
  mission09: {
    status: m09Paid.status,
    provider_evaluation: m09Summary.paid_execution.authority_evaluation.status,
    transaction_hash: m09Paid.transaction_hash,
    signal_hash: m09Paid.signal_hash,
    response_sha256: m09Paid.response_sha256,
    durable_restart_recovered: m09Summary.durable_restart_recovered,
    duplicate_purchase_prevented: m09Summary.duplicate_purchase_prevented,
    budget_exhaustion: m09Summary.budget_exhaustion.claim.decision,
    mission_complete: m09Summary.mission_complete,
    unresolved_requirements: m09Summary.unresolved_requirements,
  },
  evidence_only: true,
  payment_attempted: false,
}, null, 2));
