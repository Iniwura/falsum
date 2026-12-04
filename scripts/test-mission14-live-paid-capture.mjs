import assert from 'node:assert/strict';
import http from 'node:http';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {
  EXPECTED_AMOUNT_MICRO,
  EXPECTED_ASSET,
  EXPECTED_PAY_TO,
  postPaidOnce,
  writePaidCaptureArtifacts,
} from './mission14-live-paid-capture.mjs';

const encoded = (value) => Buffer.from(JSON.stringify(value), 'utf8').toString('base64');
const requestRaw = Buffer.from('{"intent":"VULNERABILITY_TRIAGE_GENERAL","params":{"cve_id":"CVE-2023-25915"}}');
const request = {intent: 'VULNERABILITY_TRIAGE_GENERAL', params: {cve_id: 'CVE-2023-25915'}};
const quote = {
  scheme: 'exact',
  network: 'eip155:84532',
  asset: EXPECTED_ASSET,
  payTo: EXPECTED_PAY_TO,
  amount: EXPECTED_AMOUNT_MICRO,
  maxTimeoutSeconds: 60,
  extra: {name: 'USDC', version: '2'},
  resource: {url: 'https://example.test/engine/v1/ask'},
};
const quoteHeader = encoded({x402Version: 2, resource: quote.resource, accepts: [quote]});
const schema = {responseField: {description: 'The NVD primary score.'}};
const from = `0x${'11'.repeat(20)}`;
const txHash = `0x${'ab'.repeat(32)}`;
const signalHash = `0x${'cd'.repeat(32)}`;
const signature = `0x${'12'.repeat(65)}`;

function authorization() {
  const now = Math.floor(Date.now() / 1000);
  return {
    from,
    to: EXPECTED_PAY_TO,
    value: EXPECTED_AMOUNT_MICRO,
    validAfter: String(now - 10),
    validBefore: String(now + 30),
    nonce: `0x${'34'.repeat(32)}`,
  };
}

async function openSubmitServer() {
  const httpServer = http.createServer();
  await new Promise((resolve) => httpServer.listen(0, 'localhost', resolve));
  const address = httpServer.address();
  return {httpServer, port: address.port, path: '/submit', html: ''};
}

async function closeSubmitServer(server) {
  await new Promise((resolve) => server.httpServer.close(resolve));
}

async function submit(server) {
  return fetch(`http://localhost:${server.port}${server.path}`, {
    method: 'POST',
    headers: {
      origin: `http://localhost:${server.port}`,
      'content-type': 'application/json',
    },
    body: JSON.stringify({authorization: authorization(), signature}),
  });
}

function mockFetch({body = '{"result":{"cvss_base_score":8.8}}', status = 200, headers = {}} = {}) {
  const calls = [];
  const fetchImpl = async (url, options = {}) => {
    calls.push({url, options});
    if (url === 'https://example.test/engine/v1/ask') {
      return new Response(body, {status, headers});
    }
    if (url.includes('/engine/v1/signal/')) {
      return new Response(JSON.stringify({signal: {tx_hash: txHash, wallet_address: from}}), {
        status: 200,
        headers: {'content-type': 'application/json'},
      });
    }
    throw new Error(`unexpected mocked fetch: ${url}`);
  };
  return {fetchImpl, calls};
}

function paidHeaders({withSettlement = false} = {}) {
  if (!withSettlement) return {'content-type': 'application/json', 'x-secret': 'must-not-persist'};
  return {
    'content-type': 'application/json',
    'x-telegraph-receipt': encoded({
      tx_hash: txHash,
      payer: from,
      amount_uusdc: EXPECTED_AMOUNT_MICRO,
      settlement: 'onchain',
      receipt_hash: `0x${'ef'.repeat(32)}`,
    }),
    'payment-response': encoded({success: true, transaction: txHash, amount_uusdc: EXPECTED_AMOUNT_MICRO}),
    'x-secret': 'must-not-persist',
  };
}

function commonArgs(server, output, fetchImpl, overrides = {}) {
  return {
    server,
    fetchImpl,
    requestRaw,
    request,
    quote,
    quoteHeader,
    output,
    baseUrl: 'https://example.test',
    schema,
    providerCount: 1,
    startedAt: new Date().toISOString(),
    evaluateImpl: async () => ({status: 'MOCK_EVALUATION'}),
    ...overrides,
  };
}

test('paid execution captures the boundary before evaluation and preserves existing quote files', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-path-'));
  await fs.writeFile(path.join(output, 'request.json'), requestRaw, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote-headers.json'), `${JSON.stringify({'payment-required': quoteHeader}, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote.json'), `${JSON.stringify(quote, null, 2)}\n`, {flag: 'wx'});
  const originalQuoteHeaders = await fs.readFile(path.join(output, 'quote-headers.json'));
  const originalQuote = await fs.readFile(path.join(output, 'quote.json'));
  const mock = mockFetch({headers: paidHeaders()});
  const server = await openSubmitServer();
  let boundaryVisibleToEvaluation = false;
  const resultPromise = postPaidOnce(commonArgs(server, output, mock.fetchImpl, {
    evaluateImpl: async () => {
      await fs.access(path.join(output, 'response.json'));
      await fs.access(path.join(output, 'response-headers.json'));
      await fs.access(path.join(output, 'status.txt'));
      await fs.access(path.join(output, 'latency.json'));
      boundaryVisibleToEvaluation = true;
      return {status: 'MOCK_EVALUATION'};
    },
  }));
  const response = await submit(server);
  const result = await resultPromise;
  assert.equal(response.status, 200);
  assert.equal(result.resultSummary.paid_http_status, 200);
  assert.equal(boundaryVisibleToEvaluation, true);
  assert.equal(mock.calls.filter((call) => call.url.endsWith('/ask')).length, 1);
  assert.deepEqual(await fs.readFile(path.join(output, 'quote-headers.json')), originalQuoteHeaders);
  assert.deepEqual(await fs.readFile(path.join(output, 'quote.json')), originalQuote);
  assert.deepEqual(JSON.parse(await fs.readFile(path.join(output, 'response.json'), 'utf8')), {result: {cvss_base_score: 8.8}});
  assert.equal(await fs.readFile(path.join(output, 'status.txt'), 'utf8'), '200');
  const latency = JSON.parse(await fs.readFile(path.join(output, 'latency.json'), 'utf8'));
  assert.equal(latency.monotonic_clock, 'process.hrtime.bigint');
  assert.equal(typeof latency.paid_post_round_trip_ms, 'number');
  assert.equal(latency.paid_post_round_trip_ms >= 0, true);
  const responseHeaders = JSON.parse(await fs.readFile(path.join(output, 'response-headers.json'), 'utf8'));
  assert.equal(responseHeaders['x-secret'], undefined);
  await closeSubmitServer(server);
});

test('shared final writer accepts identical existing quote files without overwriting them', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-final-writer-'));
  await fs.writeFile(path.join(output, 'request.json'), requestRaw, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote-headers.json'), `${JSON.stringify({'payment-required': quoteHeader}, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote.json'), `${JSON.stringify(quote, null, 2)}\n`, {flag: 'wx'});
  await writePaidCaptureArtifacts({
    output,
    requestRaw,
    quoteHeader,
    quote,
    responseRaw: Buffer.from('{"cvss_base_score":8.8}'),
    responseHeaders: {'content-type': 'application/json'},
    status: 200,
    receipt: {tx_hash: txHash},
    paymentResponse: {success: true},
    publicSignal: {signal_hash: signalHash},
    transactionReceipt: {status: '0x1'},
    chainId: {result: '0x14a34'},
    transactionVerification: {verified: true},
    authorityEvaluation: {status: 'VERIFIED_AUTHORITY_SCORE'},
    latency: {paid_post_round_trip_ms: 1},
    result: {status: 'PAID_RESPONSE_AND_TRANSACTION_VERIFIED'},
  });
  assert.equal(await fs.readFile(path.join(output, 'status.txt'), 'utf8'), '200');
});

test('malformed paid responses retain the raw boundary and never reach evaluation', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-malformed-'));
  const mock = mockFetch({body: 'not-json', headers: paidHeaders()});
  const server = await openSubmitServer();
  let evaluated = false;
  const resultPromise = postPaidOnce(commonArgs(server, output, mock.fetchImpl, {
    evaluateImpl: async () => { evaluated = true; return {status: 'unexpected'}; },
  }));
  const response = await submit(server);
  const result = await resultPromise;
  assert.equal(response.status, 500);
  assert.match(result.error, /not valid UTF-8 JSON/);
  assert.equal(evaluated, false);
  assert.equal(await fs.readFile(path.join(output, 'response.json'), 'utf8'), 'not-json');
  assert.equal(await fs.readFile(path.join(output, 'status.txt'), 'utf8'), '200');
  await fs.access(path.join(output, 'response-headers.json'));
  await fs.access(path.join(output, 'latency.json'));
  assert.equal(mock.calls.filter((call) => call.url.endsWith('/ask')).length, 1);
  await closeSubmitServer(server);
});

test('paid-response disk failure stops before parsing and does not retry', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-disk-failure-'));
  const mock = mockFetch({headers: paidHeaders()});
  const server = await openSubmitServer();
  let evaluated = false;
  const failingWriter = async (directory, name, bytes) => {
    if (name === 'response-headers.json') {
      const error = new Error('mock disk full');
      error.code = 'ENOSPC';
      throw error;
    }
    await fs.writeFile(path.join(directory, name), bytes, {flag: 'wx'});
  };
  const resultPromise = postPaidOnce(commonArgs(server, output, mock.fetchImpl, {
    writeExclusiveImpl: failingWriter,
    evaluateImpl: async () => { evaluated = true; return {status: 'unexpected'}; },
  }));
  const response = await submit(server);
  const result = await resultPromise;
  assert.equal(response.status, 500);
  assert.match(result.error, /mock disk full/);
  assert.equal(evaluated, false);
  await fs.access(path.join(output, 'response.json'));
  await assert.rejects(fs.access(path.join(output, 'response-headers.json')));
  assert.equal(mock.calls.filter((call) => call.url.endsWith('/ask')).length, 1);
  await closeSubmitServer(server);
});

test('RPC failure preserves the paid boundary and does not submit a second payment', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-rpc-failure-'));
  const mock = mockFetch({
    body: JSON.stringify({result: {cvss_base_score: 8.8}, signal_hash: signalHash}),
    headers: paidHeaders({withSettlement: true}),
  });
  const server = await openSubmitServer();
  let evaluated = false;
  const resultPromise = postPaidOnce(commonArgs(server, output, mock.fetchImpl, {
    rpcImpl: async () => { throw new Error('mock RPC unavailable'); },
    evaluateImpl: async () => { evaluated = true; return {status: 'unexpected'}; },
  }));
  const response = await submit(server);
  const result = await resultPromise;
  assert.equal(response.status, 500);
  assert.match(result.error, /mock RPC unavailable/);
  assert.equal(evaluated, false);
  assert.equal(mock.calls.filter((call) => call.url.endsWith('/ask')).length, 1);
  assert.equal(await fs.readFile(path.join(output, 'status.txt'), 'utf8'), '200');
  await fs.access(path.join(output, 'response.json'));
  await fs.access(path.join(output, 'response-headers.json'));
  await fs.access(path.join(output, 'latency.json'));
  await closeSubmitServer(server);
});

test('duplicate submissions are rejected without a second paid request', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-duplicate-'));
  await fs.writeFile(path.join(output, 'request.json'), requestRaw, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote-headers.json'), `${JSON.stringify({'payment-required': quoteHeader}, null, 2)}\n`, {flag: 'wx'});
  await fs.writeFile(path.join(output, 'quote.json'), `${JSON.stringify(quote, null, 2)}\n`, {flag: 'wx'});
  const mock = mockFetch({headers: paidHeaders()});
  const server = await openSubmitServer();
  const resultPromise = postPaidOnce(commonArgs(server, output, mock.fetchImpl));
  const first = await submit(server);
  const result = await resultPromise;
  const second = await submit(server);
  assert.equal(first.status, 200);
  assert.equal(result.resultSummary.paid_http_status, 200);
  assert.equal(second.status, 409);
  assert.match(await second.text(), /Already submitted/);
  assert.equal(mock.calls.filter((call) => call.url.endsWith('/ask')).length, 1);
  await closeSubmitServer(server);
});

test('overlapping POST bodies cannot bypass the single-attempt guard', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-concurrent-'));
  await fs.writeFile(path.join(output,'request.json'),requestRaw);
  await fs.writeFile(path.join(output,'quote-headers.json'),JSON.stringify({'payment-required':quoteHeader},null,2)+'\n');
  await fs.writeFile(path.join(output,'quote.json'),JSON.stringify(quote,null,2)+'\n');
  const mock = mockFetch({headers:paidHeaders()});
  const server = await openSubmitServer();
  try {
    const resultPromise = postPaidOnce(commonArgs(server,output,mock.fetchImpl));
    const body = JSON.stringify({authorization:authorization(),signature});
    let release;
    const first = new Promise((resolve,reject) => {
      const req = http.request({hostname:'localhost',port:server.port,path:server.path,method:'POST',headers:{origin:'http://localhost:'+server.port,'content-type':'application/json','content-length':Buffer.byteLength(body)}},res=>{res.resume();res.on('end',()=>resolve(res.statusCode))});
      req.on('error',reject);
      req.write(body.slice(0,1));
      release=()=>req.end(body.slice(1));
    });
    // Wait until the first request is dispatched and suspended reading the body.
    await new Promise((resolve,reject)=>{
      const timer=setTimeout(()=>reject(Error('first request not dispatched')),5000);
      server.httpServer.once('request',()=>{clearTimeout(timer);resolve()});
    });
    let second;
    try { second=await submit(server); } finally { release(); }
    assert.equal(second.status,409);
    assert.equal(await first,200);
    await resultPromise;
    assert.equal(mock.calls.filter(c=>c.url.endsWith('/ask')).length,1);
    const latency=JSON.parse(await fs.readFile(path.join(output,'latency.json'),'utf8'));
    assert.equal(latency.server_duration_ms,null);
  } finally { await closeSubmitServer(server); await fs.rm(output,{recursive:true,force:true}); }
});
