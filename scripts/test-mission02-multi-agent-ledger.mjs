import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {aggregateMultiAgentLedger} from './lib/mission02-multi-agent-ledger.mjs';

const id = (prefix, value) => createHash('sha256').update(`${prefix}:${value}`).digest('hex');
const row = (task, agent = 'a', amount = '10000') => ({agent_id: agent, task_id: task, mission: 'test', evidence_path: 'evidence.json', evidence_status: 'SETTLEMENT_VERIFIED', network: 'eip155:84532', currency: 'TEST_USDC', amount_micro: amount, receipt_hash: `0x${id('receipt', task)}`, transaction_hash: `0x${id('transaction', task)}`, signal_hash: `0x${id('signal', task)}`, signal_identifier_source: 'test.provider_signal_hash'});
const budgets = rows => ({agentBudgets: {a: '20000', b: '20000'}, taskBudgets: Object.fromEntries(rows.map(x => [x.task_id, x.amount_micro])), aggregateBudget: '40000'});

test('aggregates multiple agents and tasks with per-scope budgets', () => {
  const rows = [row('task-1', 'a'), row('task-2', 'a'), row('task-3', 'b')];
  const result = aggregateMultiAgentLedger({...budgets(rows), rows});
  assert.equal(result.status, 'REVIEW_MULTI_AGENT_LEDGER_RECONCILED');
  assert.equal(result.agents.length, 2);
  assert.equal(result.tasks.length, 3);
  assert.equal(result.aggregate.spend_micro, '30000');
  assert.equal(result.payment_authorized, false);
});

test('deduplicates identities and preserves capture holds without dropping spend', () => {
  const rows = [row('task-1'), {...row('task-2'), transaction_hash: row('task-1').transaction_hash}];
  assert.throws(() => aggregateMultiAgentLedger({...budgets(rows), rows}), /DUPLICATE_EXPENSE_IDENTITY/);
  const held = [{...row('task-1'), evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD'}];
  const result = aggregateMultiAgentLedger({...budgets(held), rows: held, historicalHolds: [{status: 'HISTORICAL_HOLD_UNRECONCILED_NOT_RERUN'}]});
  assert.equal(result.status, 'REVIEW_MULTI_AGENT_LEDGER_WITH_CAPTURE_HOLDS');
  assert.equal(result.aggregate.spend_micro, '10000');
  assert.equal(result.expenditure_summary.verified_settlement_micro, '0');
  assert.equal(result.expenditure_summary.unresolved_capture_hold_micro, '10000');
  assert.equal(result.historical_holds[0].status, 'HISTORICAL_HOLD_UNRECONCILED_NOT_RERUN');
});

test('missing original receipt identity is allowed only on a capture HOLD', () => {
  const held = [{...row('task-1'), receipt_hash: null, evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD'}];
  const result = aggregateMultiAgentLedger({...budgets(held), rows: held});
  assert.equal(result.rows[0].receipt_hash, null);
  assert.equal(result.status, 'REVIEW_MULTI_AGENT_LEDGER_WITH_CAPTURE_HOLDS');
  assert.throws(() => aggregateMultiAgentLedger({...budgets([{...held[0], evidence_status: 'SETTLEMENT_VERIFIED'}]), rows: [{...held[0], evidence_status: 'SETTLEMENT_VERIFIED'}]}), /ROW_RECEIPT_ID/);
});

test('public-signal file digests cannot be substituted for provider signal identifiers', () => {
  const candidate = {...row('task-1'), signal_identifier_source: 'public_signal_file_sha256', public_signal_file_sha256: id('signal-file', 'task-1')};
  assert.throws(() => aggregateMultiAgentLedger({...budgets([candidate]), rows: [candidate]}), /SIGNAL_ID_SOURCE/);
});

test('aggregate and task budget overrun blocks accounting without authorizing payment', () => {
  const rows = [row('task-1', 'a', '10000'), row('task-2', 'a', '10000')];
  const result = aggregateMultiAgentLedger({rows, agentBudgets: {a: '10000'}, taskBudgets: {'task-1': '10000', 'task-2': '10000'}, aggregateBudget: '10000'});
  assert.equal(result.status, 'BLOCK_BUDGET_EXCEEDED');
  assert.equal(result.payment_authorized, false);
  assert.equal(result.automatic_transfer_authorized, false);
});
