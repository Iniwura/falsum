import assert from 'node:assert/strict';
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
  executeMission09PaidOnce,
  dependencySecurityEvaluation,
  ownerApprovalBoundary,
} from './mission09-live-paid-capture.mjs';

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
    method: 'POST',
    headers: {origin: `http://localhost:${server.port}`, 'content-type': 'application/json'},
    body: JSON.stringify({authorization: auth(), signature}),
  });
}

function mockFetch() {
  const calls = [];
  const fetchImpl = async (url, options = {}) => {
    calls.push({url, options});
    if (url === askUrl) {
      return new Response(JSON.stringify({
        verdict: 'Needs changes', vulnerability_count: 1,
        issues: ['GHSA-live'], summary: 'Mock dependency-security response.', signal_hash: signalHash,
      }), {status: 200, headers: {
        'content-type': 'application/json',
        'x-telegraph-receipt': encoded({tx_hash: txHash, payer: from,
          amount_uusdc: EXPECTED_AMOUNT_MICRO, settlement: 'onchain', receipt_hash: `0x${'ef'.repeat(32)}`}),
        'payment-response': encoded({success: true, transaction: txHash, amount_uusdc: EXPECTED_AMOUNT_MICRO}),
      }});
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
      `0x${quote.payTo.slice(2).toLowerCase().padStart(64, '0')}`], data: `0x${Number(EXPECTED_AMOUNT_MICRO).toString(16).padStart(64, '0')}`};
  const raw = Buffer.from(JSON.stringify({jsonrpc: '2.0', id: 1, result: {
    status: '0x1', transactionHash: txHash, logs: [log],
  }}));
  return Promise.resolve({json: JSON.parse(raw.toString('utf8')), raw});
}

async function prepareFiles(directory, statePaths) {
  const packet = Buffer.from(JSON.stringify({
    intent: INTENT, target: {ecosystem: 'RubyGems', package: 'rack', version: '3.2.5'},
    references: ['GHSA-live'], response: {verdict: 'Needs changes', vulnerability_count: 1,
      issues: ['GHSA-live'], summary: 'independent fixture'},
  }), 'utf8');
  const now = Math.floor(Date.now() / 1000);
  const manifest = {task_id: 'mission09-rack-3-2-5',
    packet_sha256: (await import('node:crypto')).createHash('sha256').update(packet).digest('hex'),
    captured_at_epoch: now - 1, ttl_seconds: 300, budget_micro: 10000,
    quote_micro: 10000, purchase_state: 'NOT_ATTEMPTED'};
  await fs.writeFile(statePaths.packetPath, packet);
  await fs.writeFile(statePaths.manifestPath, JSON.stringify(manifest));
  await fs.writeFile(statePaths.referencePath, JSON.stringify({vulns: [{id: 'GHSA-live', affected: [{
    package: {ecosystem: 'RubyGems', name: 'rack'}, ranges: [{type: 'ECOSYSTEM', events: [{introduced: '0'}, {fixed: '3.3.0'}]}],
  }]}]}));
  await fs.writeFile(path.join(directory, 'request.json'), Buffer.from(JSON.stringify({intent: INTENT, params: {target: TARGET_TEXT}})), {flag: 'wx'});
  await fs.writeFile(path.join(directory, 'quote-headers.json'), `${JSON.stringify({'payment-required': quoteHeader}, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(directory, 'quote.json'), `${JSON.stringify(quote, null, 2)}\n`, {flag: 'wx'});
  return now;
}

test('Mission 09 owner gate stays closed without approval', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission09-ready-'));
  const result = await executeMission09PaidOnce({output, baseUrl, quote, quoteHeader, ownerAuthorized: false});
  assert.equal(result.status, 'READY_FOR_OWNER_APPROVAL');
  assert.equal(result.approved_wallet, APPROVED_WALLET);
  assert.equal(result.payment_attempted, false);
});

test('Mission 09 mocked paid path claims once, evaluates OSV, and blocks restart duplicate', async () => {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'mission09-paid-'));
  const output1 = await fs.mkdtemp(path.join(root, 'capture-one-'));
  const output2 = await fs.mkdtemp(path.join(root, 'capture-two-'));
  const statePaths = {manifestPath: path.join(root, 'manifest.json'), packetPath: path.join(root, 'packet.json'),
    statePath: path.join(root, 'heartbeat.db'), referencePath: path.join(root, 'reference.json')};
  const now = await prepareFiles(output1, statePaths);
  await fs.writeFile(path.join(output2, 'request.json'), Buffer.from(JSON.stringify({intent: INTENT, params: {target: TARGET_TEXT}})), {flag: 'wx'});
  await fs.writeFile(path.join(output2, 'quote-headers.json'), `${JSON.stringify({'payment-required': quoteHeader}, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(output2, 'quote.json'), `${JSON.stringify(quote, null, 2)}\n`, {flag: 'wx'});
  const mock = mockFetch();
  const server1 = await openServer();
  const firstPromise = executeMission09PaidOnce({server: server1, fetchImpl: mock.fetchImpl, output: output1,
    baseUrl, quote, quoteHeader, manifestPath: statePaths.manifestPath, packetPath: statePaths.packetPath,
    statePath: statePaths.statePath, nowEpoch: now, ownerAuthorized: true, walletName: APPROVED_WALLET,
    referencePath: statePaths.referencePath, evaluateImpl: ({responsePath}) => dependencySecurityEvaluation({responsePath, referencePath: statePaths.referencePath}), rpcImpl});
  const firstResponse = await submit(server1);
  const first = await firstPromise;
  assert.equal(firstResponse.status, 200);
  assert.equal(first.resultSummary.intent, INTENT);
  assert.equal(first.resultSummary.schema, 'falsum.mission09.paid-result.v1');
  assert.equal(first.resultSummary.payment_attempted, true);
  assert.equal(first.resultSummary.authority_evaluation.status, 'FLAG_FOR_REVIEW');
  assert.equal(first.resultSummary.security_clearance, undefined);
  assert.equal(mock.calls.filter((call) => call.url === askUrl).length, 1);
  await closeServer(server1);

  const server2 = await openServer();
  const secondPromise = executeMission09PaidOnce({server: server2, fetchImpl: mock.fetchImpl, output: output2,
    baseUrl, quote, quoteHeader, manifestPath: statePaths.manifestPath, packetPath: statePaths.packetPath,
    statePath: statePaths.statePath, nowEpoch: now, ownerAuthorized: true, walletName: APPROVED_WALLET,
    referencePath: statePaths.referencePath, evaluateImpl: ({responsePath}) => dependencySecurityEvaluation({responsePath, referencePath: statePaths.referencePath}), rpcImpl});
  const secondResponse = await submit(server2);
  const second = await secondPromise;
  assert.equal(secondResponse.status, 500);
  assert.match(second.error, /DUPLICATE_PURCHASE_PREVENTED/);
  assert.equal(mock.calls.filter((call) => call.url === askUrl).length, 1);
  await closeServer(server2);
});

test('Mission 09 approval boundary records Rabby and exact cap without payment', () => {
  const boundary = ownerApprovalBoundary({quote, baseUrl});
  assert.equal(boundary.wallet, 'Rabby');
  assert.equal(boundary.amount_micro_test_usdc, '10000');
  assert.equal(boundary.no_payment_attempted, true);
});
