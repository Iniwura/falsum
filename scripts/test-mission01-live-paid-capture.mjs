import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import http from 'node:http';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {
  EXPECTED_ASSET,
  EXPECTED_AMOUNT_MICRO,
  EXPECTED_NETWORK,
} from './mission14-live-paid-capture.mjs';
import {
  APPROVED_WALLET,
  INTENT,
  TARGET_TEXT,
  executeMission01PaidOnce,
  ownerApprovalBoundary,
} from './mission01-live-paid-capture.mjs';

const baseUrl = 'https://example.test';
const askUrl = `${baseUrl}/engine/v1/ask`;
const from = `0x${'11'.repeat(20)}`;
const txHash = `0x${'ab'.repeat(32)}`;
const signalHash = `0x${'cd'.repeat(32)}`;
const signature = `0x${'12'.repeat(65)}`;
const transferTopic = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
const quote = {
  scheme: 'exact', network: EXPECTED_NETWORK, asset: EXPECTED_ASSET,
  payTo: '0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e', amount: EXPECTED_AMOUNT_MICRO,
  maxTimeoutSeconds: 60, extra: {name: 'USDC', version: '2'}, resource: {url: askUrl},
};
const encoded = (value) => Buffer.from(JSON.stringify(value), 'utf8').toString('base64');
const quoteHeader = encoded({x402Version: 2, resource: quote.resource, accepts: [quote]});
const requestRaw = Buffer.from(JSON.stringify({intent: INTENT, params: {token: TARGET_TEXT}}), 'utf8');

function auth() {
  const now = Math.floor(Date.now() / 1000);
  return {from, to: quote.payTo, value: EXPECTED_AMOUNT_MICRO,
    validAfter: String(now - 10), validBefore: String(now + 30), nonce: `0x${'34'.repeat(32)}`};
}

async function openServer() {
  const httpServer = http.createServer();
  await new Promise((resolve) => httpServer.listen(0, 'localhost', resolve));
  const port = httpServer.address().port;
  return {httpServer, port, path: '/submit', html: ''};
}

async function closeServer(server) {
  await new Promise((resolve) => server.httpServer.close(resolve));
}

async function submit(server) {
  return fetch(`http://localhost:${server.port}${server.path}`, {
    method: 'POST', headers: {origin: `http://localhost:${server.port}`, 'content-type': 'application/json'},
    body: JSON.stringify({authorization: auth(), signature}),
  });
}

function mockFetch() {
  const calls = [];
  const fetchImpl = async (url, options = {}) => {
    calls.push({url, options});
    if (url === askUrl) {
      return new Response(JSON.stringify({result: {total_supply: 8174006658.804059}, signal_hash: signalHash}), {
        status: 200,
        headers: {'content-type': 'application/json',
          'x-telegraph-receipt': encoded({tx_hash: txHash, payer: from,
            amount_uusdc: EXPECTED_AMOUNT_MICRO, settlement: 'onchain', receipt_hash: `0x${'ef'.repeat(32)}`}),
          'payment-response': encoded({success: true, transaction: txHash, amount_uusdc: EXPECTED_AMOUNT_MICRO}),
          'x-secret': 'must-not-persist'},
      });
    }
    if (url === `${baseUrl}/engine/v1/signal/${signalHash}`) {
      return new Response(JSON.stringify({signal: {tx_hash: txHash, wallet_address: from}}), {status: 200});
    }
    throw new Error(`unexpected mock URL: ${url}`);
  };
  return {fetchImpl, calls};
}

function rpcImpl(_fetchImpl, method) {
  if (method === 'eth_chainId') {
    const raw = Buffer.from(JSON.stringify({jsonrpc: '2.0', id: 1, result: '0x14a34'}));
    return Promise.resolve({json: JSON.parse(raw.toString('utf8')), raw});
  }
  const log = {address: EXPECTED_ASSET, removed: false, transactionHash: txHash,
    topics: [transferTopic, `0x${from.slice(2).padStart(64, '0')}`,
      `0x${quote.payTo.slice(2).toLowerCase().padStart(64, '0')}`],
    data: `0x${Number(EXPECTED_AMOUNT_MICRO).toString(16).padStart(64, '0')}`};
  const raw = Buffer.from(JSON.stringify({jsonrpc: '2.0', id: 1, result: {
    status: '0x1', transactionHash: txHash, logs: [log],
  }}));
  return Promise.resolve({json: JSON.parse(raw.toString('utf8')), raw});
}

async function writePreparation(output, stateRoot) {
  const packet = Buffer.from(JSON.stringify({intent: INTENT, target: {mint: 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'},
    provider_result_obtained: false}), 'utf8');
  const now = Math.floor(Date.now() / 1000);
  const manifest = {task_id: 'mission01-usdc-solana-token-supply',
    packet_sha256: crypto.createHash('sha256').update(packet).digest('hex'),
    captured_at_epoch: now - 1, ttl_seconds: 300, budget_micro: 10000,
    quote_micro: 10000, purchase_state: 'NOT_ATTEMPTED'};
  await fs.mkdir(output, {recursive: true});
  await fs.writeFile(path.join(output, 'request.json'), requestRaw, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote-headers.json'), `${JSON.stringify({'payment-required': quoteHeader}, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote.json'), `${JSON.stringify(quote, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote-summary.json'), `${JSON.stringify({selected_offer: quote}, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'manifest.json'), JSON.stringify(manifest), {flag: 'wx'});
  await fs.writeFile(path.join(output, 'packet.json'), packet, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'state.db'), Buffer.alloc(0), {flag: 'wx'});
  const files = ['request.json', 'quote-headers.json', 'quote.json', 'quote-summary.json', 'manifest.json', 'packet.json', 'state.db'];
  await fs.writeFile(path.join(output, 'preparation-inventory.json'), JSON.stringify({
    schema: 'falsum.mission01.preparation-file-inventory.v1',
    files: await Promise.all(files.map(async (name) => {const raw=await fs.readFile(path.join(output,name));return {name,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')};})),
  }), {flag: 'wx'});
  return {manifest, packet};
}

test('Mission 01 owner gate stays closed without approval', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission01-ready-'));
  await writePreparation(output, output);
  const result = await executeMission01PaidOnce({output, baseUrl, quote, quoteHeader});
  assert.equal(result.status, 'READY_FOR_OWNER_APPROVAL');
  assert.equal(result.approved_wallet, APPROVED_WALLET);
  assert.equal(result.payment_attempted, false);
});

test('Mission 01 mocked paid path claims once and blocks a duplicate restart', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'mission01-paid-'));
  const output1 = path.join(root, 'capture-one');
  const output2 = path.join(root, 'capture-two');
  await writePreparation(output1, root);
  await fs.mkdir(output2, {recursive: false});
  for (const name of ['request.json', 'quote-headers.json', 'quote.json', 'quote-summary.json', 'manifest.json', 'packet.json']) {
    await fs.copyFile(path.join(output1, name), path.join(output2, name));
  }
  await fs.writeFile(path.join(output2, 'state.db'), Buffer.alloc(0), {flag: 'wx'});
  await fs.writeFile(path.join(output2, 'preparation-inventory.json'), JSON.stringify({
    schema: 'falsum.mission01.preparation-file-inventory.v1',
    files: await Promise.all(['request.json','quote-headers.json','quote.json','quote-summary.json','manifest.json','packet.json','state.db'].map(async name=>{const raw=await fs.readFile(path.join(output2,name));return {name,bytes:raw.length,sha256:crypto.createHash('sha256').update(raw).digest('hex')};})),
  }), {flag: 'wx'});
  const mock = mockFetch();
  const statePath = path.join(root, 'shared-state.db');
  const server1 = await openServer();
  const firstPromise = executeMission01PaidOnce({server: server1, fetchImpl: mock.fetchImpl,
    output: output1, baseUrl, quote, quoteHeader, providerCount: 2,
    statePath, manifestPath: path.join(output1, 'manifest.json'), packetPath: path.join(output1, 'packet.json'),
    ownerAuthorized: true, walletName: APPROVED_WALLET, rpcImpl,
    evaluateImpl: async () => ({status: 'HOLD_REFERENCE_REVIEW', security_clearance: false})});
  const firstResponse = await submit(server1);
  const first = await firstPromise;
  assert.equal(firstResponse.status, 200);
  await firstResponse.text();
  assert.equal(first.resultSummary.intent, INTENT);
  assert.equal(first.resultSummary.payment_attempted, true);
  assert.equal(first.resultSummary.security_clearance, undefined);
  assert.equal(mock.calls.filter((call) => call.url === askUrl).length, 1);
  await closeServer(server1);

  const server2 = await openServer();
  const secondPromise = executeMission01PaidOnce({server: server2, fetchImpl: mock.fetchImpl,
    output: output2, baseUrl, quote, quoteHeader, providerCount: 2,
    statePath, manifestPath: path.join(output2, 'manifest.json'), packetPath: path.join(output2, 'packet.json'),
    ownerAuthorized: true, walletName: APPROVED_WALLET, rpcImpl,
    evaluateImpl: async () => ({status: 'unexpected'})});
  const secondResponse = await submit(server2);
  const second = await secondPromise;
  assert.equal(secondResponse.status, 500);
  await secondResponse.text();
  assert.match(second.error, /DUPLICATE_PURCHASE_PREVENTED/);
  assert.equal(mock.calls.filter((call) => call.url === askUrl).length, 1);
  await closeServer(server2);
});

test('Mission 01 approval boundary records Rabby and exact cap without payment', () => {
  const boundary = ownerApprovalBoundary({quote, baseUrl});
  assert.equal(boundary.wallet, 'Rabby');
  assert.equal(boundary.amount_micro_test_usdc, '10000');
  assert.equal(boundary.no_payment_attempted, true);
});

test('Mission 01 can claim durably before the Rabby signing boundary', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission01-pre-sign-'));
  await writePreparation(output, output);
  const events = [];
  const server = await openServer();
  const execution = executeMission01PaidOnce({
    server, output, baseUrl, quote, quoteHeader, ownerAuthorized: true,
    fetchImpl: async () => { throw new Error('mock stopped before upstream payment'); },
    walletName: APPROVED_WALLET,
    preSigningClaimImpl: async () => {
      events.push('claim-before-signing');
      return {claimed: true, decision: 'PROCUREMENT_CLAIMED'};
    },
    claimProcurementImpl: async () => {
      events.push('post-authorization-claim');
      return {claimed: true, decision: 'PROCUREMENT_CLAIMED'};
    },
    evaluateImpl: async () => ({status: 'HOLD_REFERENCE_REVIEW', security_clearance: false}),
  });
  await new Promise((resolve) => setImmediate(resolve));
  assert.deepEqual(events, ['claim-before-signing']);
  const response = await submit(server);
  assert.equal(response.status, 500);
  await response.text();
  await execution;
  await closeServer(server);
});

test('Mission 01 rejects altered or missing quote artifacts before a paid handler is installed', async () => {
  const output=await fs.mkdtemp(path.join(os.tmpdir(),'mission01-inventory-'));
  try {
    await writePreparation(output,output);
    await fs.writeFile(path.join(output,'quote.json'),'{}');
    await assert.rejects(executeMission01PaidOnce({output,baseUrl,quote,quoteHeader}),/Preparation artifact mismatch/);
    await fs.unlink(path.join(output,'quote-headers.json'));
    await assert.rejects(executeMission01PaidOnce({output,baseUrl,quote,quoteHeader}));
  } finally {await fs.rm(output,{recursive:true,force:true});}
});

test('Mission 01 refuses missing fetch before durable claim or signing', async () => {
  const output=await fs.mkdtemp(path.join(os.tmpdir(),'mission01-missing-fetch-'));
  let claims=0;
  try {
    await writePreparation(output,output);
    await assert.rejects(executeMission01PaidOnce({output,baseUrl,quote,quoteHeader,ownerAuthorized:true,preSigningClaimImpl:async()=>{claims++;return {claimed:true};}}),/fetch implementation missing before procurement claim/);
    assert.equal(claims,0);
  } finally {await fs.rm(output,{recursive:true,force:true});}
});
