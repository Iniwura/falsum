import {readFile, writeFile} from 'node:fs/promises';
import {evaluateCrossProviderDesign} from './lib/mission10-cross-provider-evaluation.mjs';

const root = process.cwd();
const outputPath = process.argv[2] ?? `${root}/evidence/mission10-cross-provider-evaluation-2026-12-05.json`;
const historical = JSON.parse(await readFile(`${root}/evidence/mission10-2026-12-04-cost-replay.json`, 'utf8').catch(async () => readFile(`${root}/evidence/mission02-2026-12-04-financial-replay.json`, 'utf8')));
const advisory = JSON.parse(await readFile(`${root}/data/mission10-anchor-advisory-reference.json`, 'utf8'));
const financialRows = historical.financial_replay?.rows;
const anchorPurchase = Array.isArray(financialRows) && financialRows.find(row => row.id === 'historical-101');
if (!anchorPurchase || anchorPurchase.request_sha256 !== '27fec1e82b8a4aab3a930a0092f33f9e63d07e604474fe4526408ec57d750386') throw new Error('EXACT_ANCHOR_REQUEST_BINDING_UNAVAILABLE');
if (advisory.advisory_id !== 'GHSA-c6rc-8jpp-2fgc' || advisory.package?.name !== 'anchor-lang') throw new Error('EXACT_ANCHOR_ADVISORY_BINDING_UNAVAILABLE');
const inputSha = anchorPurchase.request_sha256;
const referenceSha = advisory.body_sha256;
const target = 'anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc';
const arms = [
  {provider_id: 'telegraph-historical-capture', arm_type: 'provider', task_key: target, input_sha256: inputSha, reference_sha256: referenceSha, decision: 'REJECT', source_type: 'AUTHENTICATED_HISTORICAL_PAID_CAPTURE', amount_micro: '10000', network: 'eip155:84532', currency: 'TEST_USDC', latency_ms: null},
  {provider_id: 'pinned-advisory-control', arm_type: 'control', task_key: target, input_sha256: inputSha, reference_sha256: referenceSha, decision: 'REJECT', source_type: 'INDEPENDENT_REFERENCE_CONTROL', amount_micro: '0', network: 'eip155:84532', currency: 'TEST_USDC', latency_ms: null},
];
const result = evaluateCrossProviderDesign({arms, verifier: {independent: true, reference_sha256: referenceSha, method: 'pinned Anchor advisory interval and exact request binding'}});
let incompatibleCase = 'NOT_RUN';
try {
  evaluateCrossProviderDesign({arms: [...arms.slice(0, 1), {...arms[1], task_key: 'anchor-lang 1.0.2 / GHSA-c6rc-8jpp-2fgc'}], verifier: {independent: true, reference_sha256: referenceSha}});
} catch (error) {
  incompatibleCase = error.message;
}
const output = {
  schema: 'falsum.mission10.cross-provider-evaluation-evidence.v1',
  source_files: ['evidence/mission02-2026-12-04-financial-replay.json', 'data/mission10-anchor-advisory-reference.json', 'data/phase5au-solana-anchor-protocol.json'],
  exact_binding: {task_key: target, input_sha256: inputSha, input_source: 'financial_replay.rows[id=historical-101].request_sha256', historical_response_sha256: anchorPurchase.response_sha256, reference_sha256: referenceSha, reference_source: advisory.url, reference_git_blob_sha1: advisory.git_blob_sha1},
  result,
  controls: {incompatible_input_rejected: incompatibleCase === 'INCOMPATIBLE_COMPARISON_INPUT', incompatible_case: incompatibleCase},
  historical_cost_context: {historical_financial_evidence_present: Boolean(historical), total_paid_micro: '20000', verified_correct: 0, cost_per_verified_correct_micro: null},
  new_paid_requests: 0,
};
await writeFile(outputPath, JSON.stringify(output, null, 2) + '\n', 'utf8');
console.log(JSON.stringify({schema: output.schema, output: outputPath, comparison_status: result.comparison_status, provider_count: result.provider_count, incompatible_input_rejected: output.controls.incompatible_input_rejected, new_paid_requests: 0}, null, 2));
