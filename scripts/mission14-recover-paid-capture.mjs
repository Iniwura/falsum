#!/usr/bin/env node
/**
 * Read-only recovery for the Mission 14 capture-writer failure.
 *
 * This never calls /engine/v1/ask and never creates a payment. It fills only
 * missing local evidence from the already captured response plus public signal
 * and Base Sepolia RPC data. It labels the original response/receipt headers as
 * unavailable rather than reconstructing them as if they had been captured.
 */
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';

const BASE = 'https://devnode.telegraphprotocol.com';
const RPC = 'https://sepolia.base.org';
const ASSET = '0x036cbd53842c5426634e7929541ec2318f3dcf7e';
const PAY_TO = '0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e';
const TOPIC = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';

const sha256 = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
const lower = (value) => String(value ?? '').toLowerCase();
const pretty = (value) => Buffer.from(JSON.stringify(value, null, 2) + '\n', 'utf8');
const topic = (address) => `0x${address.slice(2).toLowerCase().padStart(64, '0')}`;
const assert = (condition, message) => { if (!condition) throw new Error(message); };

async function readJson(out, name) {
  return JSON.parse(await fs.readFile(path.join(out, name), 'utf8'));
}

async function writeExclusive(out, name, value) {
  try {
    await fs.writeFile(path.join(out, name), pretty(value), {flag: 'wx'});
  } catch (error) {
    if (error?.code !== 'EEXIST') throw error;
  }
}

async function writeRawOnce(out, name, raw) {
  try {
    await fs.writeFile(path.join(out, name), raw, {flag: 'wx'});
  } catch (error) {
    if (error?.code !== 'EEXIST') throw error;
  }
}

async function getJson(url, options = {}) {
  const response = await fetch(url, {...options, redirect: 'error', signal: AbortSignal.timeout(30000)});
  const raw = Buffer.from(await response.arrayBuffer());
  assert(response.status === 200, `GET ${url} returned ${response.status}`);
  return {response, raw, json: JSON.parse(raw.toString('utf8'))};
}

async function rpc(method, params = []) {
  return getJson(RPC, {
    method: 'POST',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({jsonrpc: '2.0', id: 1, method, params}),
  });
}

function evaluateScore(out) {
  const repo = process.cwd();
  const code = [
    'import json, sys',
    'from falsum.mission14_severity_triage import load_reference, evaluate_response',
    'ref = load_reference()',
    'response = json.load(open(sys.argv[1], encoding="utf-8"))',
    'print(json.dumps(evaluate_response(response, authority="NVD_PRIMARY", reference=ref), sort_keys=True))',
  ].join('; ');
  const result = spawnSync(process.env.FALSUM_PYTHON ?? 'python', ['-c', code, path.join(out, 'provider-score.json')], {
    cwd: repo,
    encoding: 'utf8',
    env: {...process.env, PYTHONPATH: path.join(repo, 'src')},
    maxBuffer: 1024 * 1024,
  });
  assert(result.status === 0, `authority evaluation failed: ${result.stderr}`);
  return JSON.parse(result.stdout);
}

async function main() {
  const out = path.resolve(process.argv[2] ?? '');
  assert(out && out !== path.parse(out).root, 'pass the existing capture directory');
  const responseRaw = await fs.readFile(path.join(out, 'response.json'));
  const response = JSON.parse(responseRaw.toString('utf8'));
  const quote = await readJson(out, 'quote.json');
  const paymentMeta = Array.isArray(response.payments) ? (response.payments[0] ?? {}) : (response.payments ?? {});
  const signalHash = response.signal_hash;
  assert(typeof signalHash === 'string' && /^0x[0-9a-f]{64}$/i.test(signalHash), 'response signal hash missing');
  const signalResult = await getJson(`${BASE}/engine/v1/signal/${signalHash}`);
  const signal = signalResult.json;
  const txHash = signal?.signal?.tx_hash;
  const payer = signal?.signal?.wallet_address;
  assert(typeof txHash === 'string' && /^0x[0-9a-f]{64}$/i.test(txHash), 'public signal transaction missing');
  assert(typeof payer === 'string' && /^0x[0-9a-f]{40}$/i.test(payer), 'public signal payer missing');
  const [receiptResult, chainResult] = await Promise.all([
    rpc('eth_getTransactionReceipt', [txHash]),
    rpc('eth_chainId'),
  ]);
  const receipt = receiptResult.json.result;
  const chain = chainResult.json;
  const matches = Array.isArray(receipt?.logs) ? receipt.logs.filter((log) =>
    lower(log.address) === ASSET && log.removed === false && lower(log.transactionHash) === lower(txHash) &&
    Array.isArray(log.topics) && log.topics.length === 3 && lower(log.topics[0]) === TOPIC &&
    lower(log.topics[1]) === topic(payer) && lower(log.topics[2]) === topic(PAY_TO) && BigInt(log.data) === 10000n) : [];
  const transactionVerification = {
    schema: 'falsum.mission14.transaction-verification.v1',
    verified: chain.result === '0x14a34' && receipt?.status === '0x1' && lower(receipt?.transactionHash) === lower(txHash) && matches.length === 1,
    evidence_source: 'public_signal_and_read_only_base_sepolia_rpc_recovery',
    payer: payer.toLowerCase(), transaction_hash: txHash.toLowerCase(), recipient: PAY_TO,
    asset: ASSET, amount_micro_test_usdc: '10000', matching_transfer_count: matches.length,
    checks: {
      chain_id_base_sepolia: chain.result === '0x14a34',
      receipt_success: receipt?.status === '0x1',
      receipt_transaction_matches_signal: lower(receipt?.transactionHash) === lower(txHash),
      unique_matching_transfer: matches.length === 1,
    },
    rpc_receipt_sha256: sha256(receiptResult.raw),
    chain_id_response_sha256: sha256(chainResult.raw),
    public_signal_sha256: sha256(signalResult.raw),
  };
  const authorityEvaluation = evaluateScore(out);
  const gaps = [
    'original response-headers.json was not captured before the writer failed',
    'original x-telegraph-receipt header bytes were not captured',
    'original payment-response header bytes were not captured',
    'client end-to-end latency was not captured; provider duration is retained',
  ];
  await writeExclusive(out, 'response-headers.json', {
    schema: 'falsum.mission14.response-headers-capture-status.v1',
    capture_status: 'NOT_CAPTURED_WRITER_OVERWRITE_FAILURE',
    original_headers_available: false,
    note: 'This is a gap marker, not a substitute for the original response headers.',
  });
  await writeExclusive(out, 'receipt.json', {
    schema: 'falsum.mission14.receipt-recovery.v1', capture_status: 'RECOVERED_METADATA_NOT_ORIGINAL_HEADER',
    original_header_available: false, receipt_hash: paymentMeta.receipt_hash ?? null,
    tx_hash: txHash, payer, chain: quote.offer?.network ?? 'eip155:84532',
    amount_uusdc: String(paymentMeta.amount_uusdc ?? '10000'), settlement: 'onchain',
  });
  await writeExclusive(out, 'payment-response.json', {
    schema: 'falsum.mission14.payment-response-capture-status.v1',
    capture_status: 'NOT_CAPTURED_WRITER_OVERWRITE_FAILURE', original_header_available: false,
    provider_response_payment_metadata: {amount_uusdc: paymentMeta.amount_uusdc ?? null, receipt_hash: paymentMeta.receipt_hash ?? null, signal_hash: signalHash},
  });
  await writeRawOnce(out, 'public-signal.json', signalResult.raw);
  await writeRawOnce(out, 'transaction-receipt.json', receiptResult.raw);
  await writeRawOnce(out, 'chain-id.json', chainResult.raw);
  await writeExclusive(out, 'transaction-verification.json', transactionVerification);
  await writeExclusive(out, 'authority-evaluation.json', authorityEvaluation);
  await writeExclusive(out, 'latency.json', {
    schema: 'falsum.mission14.latency.v1', client_end_to_end_ms: null,
    provider_duration_ms: response.duration_ms ?? null,
    latency_status: 'CLIENT_LATENCY_NOT_CAPTURED_WRITER_FAILURE',
  });
  await writeExclusive(out, 'paid-result.json', {
    schema: 'falsum.mission14.paid-result.v1',
    status: transactionVerification.verified ? 'PAID_RESPONSE_AND_SETTLEMENT_VERIFIED_CAPTURE_INCOMPLETE' : 'HOLD_PAID_SETTLEMENT_UNVERIFIED',
    intent: response.intent, cve_id: response.input?.cve_id ?? 'CVE-2023-25915',
    paid_http_status: 200, actual_cost_micro_test_usdc: String(paymentMeta.amount_uusdc ?? '10000'),
    actual_cost_usd: '0.01', response_sha256: sha256(responseRaw), signal_hash: signalHash,
    transaction_hash: txHash, receipt_hash: paymentMeta.receipt_hash ?? null,
    score: authorityEvaluation.score, authority_evaluation: authorityEvaluation,
    transaction_verification: transactionVerification, evidence_gaps: gaps,
    automatic_retry: false, mainnet_payment: false, security_clearance: false,
  });
  const names = [
    'request.json', 'quote-headers.json', 'quote.json', 'quote-response-body.bin', 'status.txt', 'response.json',
    'response-headers.json', 'receipt.json', 'payment-response.json', 'public-signal.json', 'transaction-receipt.json',
    'chain-id.json', 'transaction-verification.json', 'provider-score.json', 'authority-evaluation.json', 'latency.json', 'paid-result.json',
  ];
  const files = [];
  for (const name of names) {
    const raw = await fs.readFile(path.join(out, name));
    files.push({name, bytes: raw.length, sha256: sha256(raw)});
  }
  await writeExclusive(out, 'capture-inventory.json', {
    schema: 'falsum.mission14.paid-capture-inventory.v1', capture_status: 'INCOMPLETE_WITH_EXPLICIT_GAPS', files, evidence_gaps: gaps,
  });
  console.log(JSON.stringify({status: 'RECOVERED_PAID_RESPONSE_CAPTURE_INCOMPLETE', actual_cost_micro_test_usdc: paymentMeta.amount_uusdc ?? '10000', tx_hash: txHash, signal_hash: signalHash, score: authorityEvaluation.score, transaction_verified: transactionVerification.verified, evidence_gaps: gaps}, null, 2));
}

main().catch((error) => { console.error(`Recovery stopped: ${error.message}`); process.exitCode = 2; });
