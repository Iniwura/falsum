import {createHash} from 'node:crypto';

const HASH = /^0x[0-9a-f]{64}$/;
const DIGEST = /^[0-9a-f]{64}$/;
const DECIMAL = /^(0|[1-9][0-9]{0,17})$/;
const assert = (condition, code) => { if (!condition) throw Error(code); };
const money = value => { assert(typeof value === 'string' && DECIMAL.test(value), 'INVALID_AMOUNT'); return BigInt(value); };
const digest = value => createHash('sha256').update(JSON.stringify(value)).digest('hex');

function validateRow(row) {
  assert(row && typeof row === 'object', 'ROW_REQUIRED');
  for (const key of ['agent_id', 'task_id', 'mission', 'evidence_path', 'evidence_status']) assert(typeof row[key] === 'string' && row[key].length > 0, 'ROW_METADATA');
  assert(typeof row.amount_micro === 'string' && DECIMAL.test(row.amount_micro), 'ROW_AMOUNT');
  assert(row.network === 'eip155:84532' && row.currency === 'TEST_USDC', 'ROW_ASSET_SCOPE');
  assert(HASH.test(row.transaction_hash) && HASH.test(row.signal_hash), 'ROW_PAYMENT_ID');
  assert(HASH.test(row.receipt_hash) || (row.receipt_hash === null && row.evidence_status === 'SETTLEMENT_VERIFIED_CAPTURE_HOLD'), 'ROW_RECEIPT_ID');
  assert(['SETTLEMENT_VERIFIED', 'SETTLEMENT_VERIFIED_CAPTURE_HOLD'].includes(row.evidence_status), 'ROW_EVIDENCE_STATUS');
}

/**
 * Aggregate expenses across agents and tasks while retaining the provenance
 * state of every row.  This is a read-only accounting layer: it cannot create
 * a payment claim and it never converts a historical capture HOLD into a pass.
 */
export function aggregateMultiAgentLedger({rows, agentBudgets, taskBudgets, aggregateBudget, historicalHolds = []}) {
  assert(Array.isArray(rows) && rows.length > 0, 'ROWS_REQUIRED');
  assert(agentBudgets && typeof agentBudgets === 'object', 'AGENT_BUDGETS_REQUIRED');
  assert(taskBudgets && typeof taskBudgets === 'object', 'TASK_BUDGETS_REQUIRED');
  const aggregateCap = money(aggregateBudget);
  const seen = new Set();
  const agents = new Map();
  const tasks = new Map();
  let total = 0n;
  for (const row of rows) {
    validateRow(row);
    const identities = [row.receipt_hash, row.transaction_hash, row.signal_hash].filter(identity => identity !== null);
    assert(identities.every(identity => !seen.has(identity)), 'DUPLICATE_EXPENSE_IDENTITY');
    identities.forEach(identity => seen.add(identity));
    const amount = money(row.amount_micro);
    total += amount;
    const agent = agents.get(row.agent_id) ?? {agent_id: row.agent_id, task_count: 0, spend_micro: 0n, rows: []};
    agent.task_count += 1; agent.spend_micro += amount; agent.rows.push(row.task_id); agents.set(row.agent_id, agent);
    const task = tasks.get(row.task_id) ?? {task_id: row.task_id, agent_id: row.agent_id, spend_micro: 0n, rows: 0};
    assert(task.agent_id === row.agent_id, 'TASK_AGENT_REBIND');
    task.spend_micro += amount; task.rows += 1; tasks.set(row.task_id, task);
  }
  const budgetIssues = [];
  for (const [agentId, summary] of agents) {
    const cap = money(agentBudgets[agentId]);
    if (summary.spend_micro > cap) budgetIssues.push({scope: 'agent', id: agentId, spend_micro: summary.spend_micro.toString(), budget_micro: cap.toString()});
  }
  for (const [taskId, summary] of tasks) {
    const cap = money(taskBudgets[taskId]);
    if (summary.spend_micro > cap) budgetIssues.push({scope: 'task', id: taskId, spend_micro: summary.spend_micro.toString(), budget_micro: cap.toString()});
  }
  if (total > aggregateCap) budgetIssues.push({scope: 'aggregate', id: 'all', spend_micro: total.toString(), budget_micro: aggregateCap.toString()});
  const captureHolds = rows.filter(row => row.evidence_status === 'SETTLEMENT_VERIFIED_CAPTURE_HOLD').map(row => row.task_id);
  const status = budgetIssues.length ? 'BLOCK_BUDGET_EXCEEDED' : captureHolds.length ? 'REVIEW_MULTI_AGENT_LEDGER_WITH_CAPTURE_HOLDS' : 'REVIEW_MULTI_AGENT_LEDGER_RECONCILED';
  return {
    schema: 'falsum.mission02.multi-agent-expense-ledger.v1',
    status,
    agents: [...agents.values()].map(item => ({...item, spend_micro: item.spend_micro.toString()})),
    tasks: [...tasks.values()].map(item => ({...item, spend_micro: item.spend_micro.toString()})),
    rows: rows.map(row => ({...row})),
    aggregate: {spend_micro: total.toString(), budget_micro: aggregateCap.toString(), remaining_micro: total <= aggregateCap ? (aggregateCap - total).toString() : null},
    budget_issues: budgetIssues,
    capture_holds: captureHolds,
    historical_holds: historicalHolds.map(item => ({...item})),
    accounting_scope: {network: 'eip155:84532', currency: 'TEST_USDC', gas_micro: null, mainnet_usdc_excluded: true, native_sol_excluded: true},
    new_paid_request: false,
    payment_authorized: false,
    wallet_signature: false,
    automatic_transfer_authorized: false,
    security_clearance: false,
    mission_complete: budgetIssues.length === 0 && captureHolds.length === 0,
    evidence_digest: digest(rows.map(row => ({task_id: row.task_id, transaction_hash: row.transaction_hash, amount_micro: row.amount_micro}))),
  };
}
