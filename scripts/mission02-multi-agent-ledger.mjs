import {readFile, writeFile} from 'node:fs/promises';
import {aggregateMultiAgentLedger} from './lib/mission02-multi-agent-ledger.mjs';

const root = process.cwd();
const outputPath = process.argv[2] ?? `${root}/evidence/mission02-multi-agent-ledger-2026-12-05.json`;
const financial = JSON.parse(await readFile(`${root}/evidence/mission02-2026-12-04-financial-replay.json`, 'utf8'));
const mission01 = JSON.parse(await readFile(`${root}/evidence/mission01-final-listing-decision-memo-2026-12-05.json`, 'utf8')).memo;
const mission09 = JSON.parse(await readFile(`${root}/evidence/mission09-paid-execution-2026-12-05.json`, 'utf8'));
const mission14 = JSON.parse(await readFile(`${root}/evidence/mission14-paid-result-2026-12-04.json`, 'utf8'));

const rows = [
  ...financial.financial_replay.rows.map(row => ({
    agent_id: 'agent-alpha', agent_attribution_basis: 'mission_scoped_replay_assignment', task_id: row.id, mission: '02/10 historical Anchor replay', evidence_path: 'evidence/mission02-2026-12-04-financial-replay.json', evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD', network: 'eip155:84532', currency: 'TEST_USDC', amount_micro: row.amount_micro, receipt_hash: row.receipt_hash, transaction_hash: row.transaction_hash, signal_hash: row.signal_hash, signal_identifier_source: 'financial_replay.signal_hash',
  })),
  {
    agent_id: 'agent-beta', agent_attribution_basis: 'mission_scoped_replay_assignment', task_id: 'mission01-usdc-supply', mission: '01 exchange listing supply', evidence_path: 'evidence/mission01-final-listing-decision-memo-2026-12-05.json', evidence_status: 'SETTLEMENT_VERIFIED', network: 'eip155:84532', currency: 'TEST_USDC', amount_micro: mission01.capture.settlement.amount_micro_test_usdc, receipt_hash: mission01.capture.settlement.receipt_hash, transaction_hash: mission01.capture.settlement.transaction_hash, signal_hash: mission01.capture.settlement.signal_hash, signal_identifier_source: 'mission01.capture.settlement.signal_hash',
  },
  {
    agent_id: 'agent-beta', agent_attribution_basis: 'mission_scoped_replay_assignment', task_id: 'mission09-rack-3-2-5', mission: '09 recurring heartbeat', evidence_path: 'evidence/mission09-paid-execution-2026-12-05.json', evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD', network: mission09.settlement.network, currency: 'TEST_USDC', amount_micro: mission09.settlement.amount_micro_test_usdc, receipt_hash: mission09.settlement.receipt_hash, transaction_hash: mission09.settlement.transaction_hash, signal_hash: mission09.settlement.signal_hash, signal_identifier_source: 'mission09.settlement.signal_hash',
  },
  {
    agent_id: 'agent-gamma', agent_attribution_basis: 'mission_scoped_replay_assignment', task_id: 'mission14-cve-2023-25915', mission: '14 responsible vulnerability triage', evidence_path: 'evidence/mission14-paid-result-2026-12-04.json', evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD', network: mission14.settlement_verification.network, currency: 'TEST_USDC', amount_micro: mission14.settlement_verification.amount_micro_test_usdc, receipt_hash: null, transaction_hash: mission14.settlement_verification.transaction_hash, signal_hash: mission14.paid_response.signal_hash, signal_identifier_source: 'mission14.paid_response.signal_hash', public_signal_file_sha256: mission14.settlement_verification.public_signal_sha256,
  },
];
// Mission 14's sanitized evidence intentionally does not publish the original
// receipt hash. The unified ledger retains that field as null and preserves
// the row as a settlement-verified capture HOLD. The provider signal hash is
// distinct from the SHA-256 digest of the public-signal file.

const result = aggregateMultiAgentLedger({
  rows,
  agentBudgets: {'agent-alpha': '20000', 'agent-beta': '20000', 'agent-gamma': '10000'},
  taskBudgets: Object.fromEntries(rows.map(row => [row.task_id, row.amount_micro])),
  aggregateBudget: '50000',
  historicalHolds: [{status: financial.strict_hold_preserved.status, reported_exposure_micro: financial.strict_hold_preserved.reported_exposure_micro, reason: financial.strict_hold_preserved.reason}],
});
const output = {schema: 'falsum.mission02.multi-agent-ledger-evidence.v1', source_files: ['evidence/mission02-2026-12-04-financial-replay.json', 'evidence/mission01-final-listing-decision-memo-2026-12-05.json', 'evidence/mission09-paid-execution-2026-12-05.json', 'evidence/mission14-paid-result-2026-12-04.json'], result};
await writeFile(outputPath, JSON.stringify(output, null, 2) + '\n', 'utf8');
console.log(JSON.stringify({schema: output.schema, output: outputPath, status: result.status, agents: result.agents.length, tasks: result.tasks.length, spend_micro: result.aggregate.spend_micro, new_paid_request: false}, null, 2));
