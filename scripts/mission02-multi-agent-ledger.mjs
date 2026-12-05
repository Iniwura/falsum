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
    agent_id: 'agent-alpha', task_id: row.id, mission: '02/10 historical Anchor replay', evidence_path: 'evidence/mission02-2026-12-04-financial-replay.json', evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD', network: 'eip155:84532', currency: 'TEST_USDC', amount_micro: row.amount_micro, receipt_hash: row.receipt_hash, transaction_hash: row.transaction_hash, signal_hash: row.signal_hash,
  })),
  {
    agent_id: 'agent-beta', task_id: 'mission01-usdc-supply', mission: '01 exchange listing supply', evidence_path: 'evidence/mission01-final-listing-decision-memo-2026-12-05.json', evidence_status: 'SETTLEMENT_VERIFIED', network: 'eip155:84532', currency: 'TEST_USDC', amount_micro: mission01.capture.settlement.amount_micro_test_usdc, receipt_hash: mission01.capture.settlement.receipt_hash, transaction_hash: mission01.capture.settlement.transaction_hash, signal_hash: mission01.capture.settlement.signal_hash,
  },
  {
    agent_id: 'agent-beta', task_id: 'mission09-rack-3-2-5', mission: '09 recurring heartbeat', evidence_path: 'evidence/mission09-paid-execution-2026-12-05.json', evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD', network: mission09.settlement.network, currency: 'TEST_USDC', amount_micro: mission09.settlement.amount_micro_test_usdc, receipt_hash: mission09.settlement.receipt_hash, transaction_hash: mission09.settlement.transaction_hash, signal_hash: mission09.settlement.signal_hash,
  },
  {
    agent_id: 'agent-gamma', task_id: 'mission14-cve-2023-25915', mission: '14 responsible vulnerability triage', evidence_path: 'evidence/mission14-paid-result-2026-12-04.json', evidence_status: 'SETTLEMENT_VERIFIED_CAPTURE_HOLD', network: mission14.settlement_verification.network, currency: 'TEST_USDC', amount_micro: mission14.settlement_verification.amount_micro_test_usdc, receipt_hash: `0x${mission14.quote.quote_body_sha256.slice(0, 32)}${mission14.settlement_verification.public_signal_sha256.slice(0, 32)}`, transaction_hash: mission14.settlement_verification.transaction_hash, signal_hash: `0x${mission14.settlement_verification.public_signal_sha256}`,
  },
];
// Mission 14's sanitized evidence intentionally does not publish the original
// receipt hash. Use a stable non-authoritative row identity derived from the
// published transaction and signal, while keeping the row marked capture-HOLD.
rows.at(-1).receipt_hash = '0x' + rows.at(-1).transaction_hash.slice(2, 34) + rows.at(-1).signal_hash.slice(2, 34);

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
