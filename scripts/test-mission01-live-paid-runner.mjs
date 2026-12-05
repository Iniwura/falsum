import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {spawn} from 'node:child_process';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {INTENT, TARGET_TEXT} from './mission01-live-paid-capture.mjs';
import {EXPECTED_ASSET, EXPECTED_NETWORK} from './mission14-live-paid-capture.mjs';

const baseUrl = 'https://example.test';
const askUrl = `${baseUrl}/engine/v1/ask`;
const quote = {
  scheme: 'exact', network: EXPECTED_NETWORK, asset: EXPECTED_ASSET,
  payTo: '0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e', amount: '10000',
  maxTimeoutSeconds: 60, extra: {name: 'USDC', version: '2'}, resource: {url: askUrl},
};
const requestRaw = Buffer.from(JSON.stringify({intent: INTENT, params: {token: TARGET_TEXT}}), 'utf8');
const quoteHeader = Buffer.from(JSON.stringify({x402Version: 2, resource: quote.resource, accepts: [quote]}), 'utf8').toString('base64');
const sha256 = (raw) => crypto.createHash('sha256').update(raw).digest('hex');

async function writeFixture(output) {
  const packet = Buffer.from(JSON.stringify({intent: INTENT, target: {mint: 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'}, provider_result_obtained: false}), 'utf8');
  const now = Math.floor(Date.now() / 1000);
  const manifest = {task_id: 'mission01-usdc-solana-token-supply', packet_sha256: sha256(packet), captured_at_epoch: now - 1, ttl_seconds: 300, budget_micro: 10000, quote_micro: 10000, purchase_state: 'NOT_ATTEMPTED'};
  const memo = {memo: {provider_availability: {mapped_compatible_count: 2}}};
  await fs.mkdir(output, {recursive: true});
  const files = {
    'request.json': requestRaw,
    'quote-headers.json': Buffer.from(`${JSON.stringify({'payment-required': quoteHeader}, null, 2)}\n`),
    'quote.json': Buffer.from(`${JSON.stringify(quote, null, 2)}\n`),
    'quote-summary.json': Buffer.from(`${JSON.stringify({selected_offer: quote}, null, 2)}\n`),
    'manifest.json': Buffer.from(JSON.stringify(manifest)),
    'packet.json': packet,
    'state.db': Buffer.alloc(0),
    'listing-decision-memo.json': Buffer.from(JSON.stringify(memo)),
  };
  for (const [name, bytes] of Object.entries(files)) await fs.writeFile(path.join(output, name), bytes, {flag: 'wx'});
  const inventoryFiles = Object.keys(files).filter((name) => name !== 'listing-decision-memo.json').map((name) => ({name, bytes: files[name].length, sha256: sha256(files[name])}));
  await fs.writeFile(path.join(output, 'preparation-inventory.json'), Buffer.from(JSON.stringify({schema: 'falsum.mission01.preparation-file-inventory.v1', files: inventoryFiles})), {flag: 'wx'});
}

function runRunner(output) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, ['scripts/mission01-live-paid-runner.mjs', '--out', output, '--base-url', baseUrl, '--mock', 'true'], {cwd: path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..'), env: {...process.env, FALSUM_PYTHON: process.env.FALSUM_PYTHON ?? 'python'}});
    let stdout = ''; let stderr = '';
    child.stdout.on('data', (chunk) => { stdout += chunk; });
    child.stderr.on('data', (chunk) => { stderr += chunk; });
    child.on('error', reject);
    child.on('close', (code) => resolve({code, stdout, stderr}));
  });
}

test('corrected Mission 01 runner completes one mocked paid capture and rejects duplicate submission', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'mission01-runner-e2e-'));
  try {
    await writeFixture(root);
    const run = await runRunner(root);
    assert.equal(run.code, 0, `${run.stderr}\n${run.stdout}`);
    assert.match(run.stdout, /"status": "READY_FOR_RABBY_SIGNATURE"/);
    assert.match(run.stdout, /"first_status": 200/);
    assert.match(run.stdout, /"second_status": 409/);
    assert.match(run.stdout, /"mock_ask_calls": 1/);
    assert.match(run.stdout, /"status": "PAID_CAPTURE_COMPLETE"/);
    const paid = JSON.parse(await fs.readFile(path.join(root, 'paid-result.json'), 'utf8'));
    const verification = JSON.parse(await fs.readFile(path.join(root, 'transaction-verification.json'), 'utf8'));
    assert.equal(paid.transaction_verified, true);
    assert.equal(verification.verified, true);
    for (const name of ['response.json', 'response-headers.json', 'status.txt', 'latency.json', 'receipt.json', 'payment-response.json', 'public-signal.json', 'transaction-receipt.json', 'chain-id.json', 'transaction-verification.json', 'authority-evaluation.json', 'paid-result.json', 'capture-inventory.json']) {
      await fs.access(path.join(root, name));
    }
  } finally {
    await fs.rm(root, {recursive: true, force: true});
  }
});
