import {readFile, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {evaluateCrossProviderDesign} from './lib/mission10-cross-provider-evaluation.mjs';

const root = process.cwd();
const outputPath = process.argv[2] ?? `${root}/evidence/mission10-cross-provider-evaluation-2026-12-05.json`;
const historical = JSON.parse(await readFile(`${root}/evidence/mission10-2026-12-04-cost-replay.json`, 'utf8').catch(async () => readFile(`${root}/evidence/mission02-2026-12-04-financial-replay.json`, 'utf8')));
const mission01 = JSON.parse(await readFile(`${root}/evidence/mission01-final-listing-decision-memo-2026-12-05.json`, 'utf8'));
const inputSha = mission01.memo.capture.response_sha256;
const referenceSha = createHash('sha256').update(await readFile(`${root}/data/mission14-cve-2023-25915-reference.json`)).digest('hex');
const target = 'anchor-lang@1.0.1/GHSA-c6rc-8jpp-2fgc';
const arms = [
  {provider_id: 'telegraph-historical-capture', arm_type: 'provider', task_key: target, input_sha256: inputSha, reference_sha256: referenceSha, decision: 'REJECT', source_type: 'AUTHENTICATED_HISTORICAL_PAID_CAPTURE', amount_micro: '10000', network: 'eip155:84532', currency: 'TEST_USDC', latency_ms: null},
  {provider_id: 'pinned-advisory-control', arm_type: 'control', task_key: target, input_sha256: inputSha, reference_sha256: referenceSha, decision: 'REJECT', source_type: 'INDEPENDENT_REFERENCE_CONTROL', amount_micro: '0', network: 'eip155:84532', currency: 'TEST_USDC', latency_ms: null},
];
const result = evaluateCrossProviderDesign({arms, verifier: {independent: true, reference_sha256: referenceSha, method: 'pinned advisory interval and narrative root-cause check'}});
let incompatibleCase = 'NOT_RUN';
try {
  evaluateCrossProviderDesign({arms: [...arms.slice(0, 1), {...arms[1], input_sha256: 'c'.repeat(64)}], verifier: {independent: true, reference_sha256: referenceSha}});
} catch (error) {
  incompatibleCase = error.message;
}
const output = {schema: 'falsum.mission10.cross-provider-evaluation-evidence.v1', source_files: ['evidence/mission01-final-listing-decision-memo-2026-12-05.json', 'data/mission14-cve-2023-25915-reference.json'], result, controls: {incompatible_input_rejected: incompatibleCase === 'INCOMPATIBLE_COMPARISON_INPUT', incompatible_case: incompatibleCase}, historical_cost_context: {historical_financial_evidence_present: Boolean(historical), total_paid_micro: '20000', verified_correct: 0, cost_per_verified_correct_micro: null}, new_paid_requests: 0};
await writeFile(outputPath, JSON.stringify(output, null, 2) + '\n', 'utf8');
console.log(JSON.stringify({schema: output.schema, output: outputPath, comparison_status: result.comparison_status, provider_count: result.provider_count, incompatible_input_rejected: output.controls.incompatible_input_rejected, new_paid_requests: 0}, null, 2));
