#!/usr/bin/env node
/** Offline finalization of an already-paid Mission 10 capture. Never pays. */
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {evaluateLiveResponse} from './mission10-live-execution.mjs';
import {aggregateVerifiedPurchases} from './lib/mission10-cost-accounting.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const advisoryPath = path.join(ROOT, 'data', 'mission10-anchor-advisory-reference.json');
const historicalPath = path.join(ROOT, 'evidence', 'mission02-2026-12-04-financial-replay.json');
const json = async (file) => JSON.parse(await fs.readFile(file, 'utf8'));
const sha256 = (raw) => crypto.createHash('sha256').update(raw).digest('hex');

const output = path.resolve(process.argv[2] ?? '');
if (!process.argv[2]) throw new Error('usage: node scripts/finalize-mission10-live-evaluation.mjs CAPTURE_DIR');
const advisory = await json(advisoryPath);
const paid = await json(path.join(output, 'paid-result.json'));
const historical = await json(historicalPath);
const historicalRow = historical.financial_replay.rows.find((row) => row.id === 'historical-101');
const evaluation = await evaluateLiveResponse(path.join(output, 'response.json'), advisory);
const latency = await json(path.join(output, 'latency.json'));
const requestRaw = await fs.readFile(path.join(output, 'request.json'));
const liveDecision = ['ACCEPT', 'REJECT', 'HOLD'].includes(evaluation.decision) ? evaluation.decision : 'HOLD';
const combined = aggregateVerifiedPurchases([
  {network: 'eip155:84532', currency: 'TEST_USDC', amount_micro: String(historicalRow.amount_micro), receipt_hash: historicalRow.receipt_hash, transaction_hash: historicalRow.transaction_hash, signal_hash: historicalRow.signal_hash, request_sha256: historicalRow.request_sha256, response_sha256: historicalRow.response_sha256, decision: 'REJECT', latency_ms: null},
  {network: 'eip155:84532', currency: 'TEST_USDC', amount_micro: String(paid.actual_cost_micro_test_usdc), receipt_hash: paid.receipt_hash, transaction_hash: paid.transaction_hash, signal_hash: paid.signal_hash, request_sha256: sha256(requestRaw), response_sha256: paid.response_sha256, decision: liveDecision, latency_ms: Number.isFinite(latency.paid_post_round_trip_ms) ? Math.max(0, Math.round(latency.paid_post_round_trip_ms)) : null},
]);
await fs.writeFile(path.join(output, 'authority-evaluation.json'), JSON.stringify(evaluation, null, 2) + '\n');
paid.authority_evaluation = evaluation;
await fs.writeFile(path.join(output, 'paid-result.json'), JSON.stringify(paid, null, 2) + '\n');
await fs.writeFile(path.join(output, 'combined-economic-evaluation.json'), JSON.stringify({
  schema: 'falsum.mission10.combined-economic-evaluation.v1',
  task_key: 'anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc',
  candidate_provider: {id: '4876', slug: 'zk-secaudit', distinct_from_original_provider: true},
  historical_provider: {id: 'telegraph-historical-capture', decision: 'REJECT', authentic_capture: true},
  live_provider: {id: '4876', decision: liveDecision, verified_correct: evaluation.verified_correct, response_sha256: paid.response_sha256, signal_hash: paid.signal_hash, transaction_hash: paid.transaction_hash},
  aggregate: combined, payment_count: 2, new_paid_requests: 1,
  total_expenditure_micro_test_usdc: combined.total_paid_micro,
  cost_per_verified_correct_micro: combined.cost_per_verified_correct_micro,
  comparison_limitations: ['The live answer is correct at the pinned advisory/applicability level but explicitly does not establish a deployed installation.', 'Historical provider response bytes remain represented by authenticated digest evidence.', 'No provider ownership independence claim is made from catalogue metadata.', 'No automatic action or security clearance is authorized.'],
}, null, 2) + '\n');
console.log(JSON.stringify({decision: liveDecision, verified_correct: evaluation.verified_correct, total_paid_micro: combined.total_paid_micro, verified_correct_total: combined.verified_correct, cost_per_verified_correct_micro: combined.cost_per_verified_correct_micro, new_paid_requests: 0, output}, null, 2));
