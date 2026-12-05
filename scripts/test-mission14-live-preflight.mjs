import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {INTENT, ASK_PATH, EXPECTED_ASSET, EXPECTED_NETWORK, EXPECTED_PAY_TO, runPreflight} from './mission14-live-preflight.mjs';

const cve = 'CVE-2023-25915';
function quoteHeader(host) {
  return Buffer.from(JSON.stringify({
    x402Version: 2,
    resource: {url: `http://${host}${ASK_PATH}`},
    accepts: [{scheme: 'exact', network: EXPECTED_NETWORK, asset: EXPECTED_ASSET, payTo: EXPECTED_PAY_TO, amount: '10000', maxTimeoutSeconds: 60}],
  }), 'utf8').toString('base64');
}

function server() {
  let askHeaders;
  let askBody;
  const instance = createServer((req, res) => {
    const chunks = [];
    req.on('data', (chunk) => chunks.push(chunk));
    req.on('end', () => {
      const body = Buffer.concat(chunks).toString('utf8');
      if (req.url === '/engine/v1/intents') {
        res.writeHead(200, {'content-type': 'application/json'});
        res.end(JSON.stringify({intents: [{intent_name: INTENT, canonical: true, miner_count: 1}]}));
      } else if (req.url === `/engine/v1/intents/${INTENT}`) {
        res.writeHead(200, {'content-type': 'application/json'});
        res.end(JSON.stringify({intent_name: INTENT, request: {params: [{name: 'cve_id', type: 'string', required: true}]}, response: {fields: [{name: 'cvss_base_score', type: 'number', range: [0, 10]}]}}));
      } else if (req.url === `/engine/v1/intents/${INTENT}/miners`) {
        res.writeHead(200, {'content-type': 'application/json'});
        res.end(JSON.stringify({miners: [{id: 'fixture-id', slug: 'fixture-provider'}]}));
      } else if (req.url === ASK_PATH) {
        askHeaders = {...req.headers};
        askBody = body;
        res.writeHead(402, {'content-type': 'application/json', 'payment-required': quoteHeader(req.headers.host)});
        res.end(JSON.stringify({error: 'payment required'}));
      } else {
        res.writeHead(404);
        res.end();
      }
    });
  });
  return {instance, getAsk: () => ({headers: askHeaders, body: askBody})};
}

test('actual capture writer records unpaid quote with allowlisted headers and no signer artifacts', async (t) => {
  const fixture = server();
  await new Promise((resolve) => fixture.instance.listen(0, '127.0.0.1', resolve));
  t.after(() => fixture.instance.close());
  const address = fixture.instance.address();
  const root = await mkdtemp(path.join(os.tmpdir(), 'falsum-m14-preflight-'));
  t.after(() => rm(root, {recursive: true, force: true}));
  const out = path.join(root, 'capture');
  const baseUrl = `http://127.0.0.1:${address.port}`;

  const result = await runPreflight({baseUrl, cveId: cve, out});
  assert.equal(result.status, 'READY_FOR_OWNER_APPROVAL_ONLY');
  assert.equal(result.unpaid_quote.exact_cost_micro_test_usdc, '10000');
  assert.equal(result.safety.payment_attempted, false);
  assert.equal(result.safety.wallet_or_keystore_accessed, false);
  assert.deepEqual(JSON.parse(await readFile(path.join(out, 'request.json'), 'utf8')), {intent: INTENT, params: {cve_id: cve}});
  const capturedQuoteHeader = JSON.parse(await readFile(path.join(out, 'quote-headers.json'), 'utf8'))['payment-required'];
  assert.equal(JSON.parse(Buffer.from(capturedQuoteHeader, 'base64').toString('utf8')).resource.url, `${baseUrl}${ASK_PATH}`);
  assert.equal(JSON.parse(await readFile(path.join(out, 'quote-http.json'), 'utf8')).status, 402);
  assert.equal((await readFile(path.join(out, 'preflight-result.json'), 'utf8')).includes('private'), false);
  assert.equal(fixture.getAsk().body, JSON.stringify({intent: INTENT, params: {cve_id: cve}}));
  assert.equal('payment-signature' in fixture.getAsk().headers, false);
  assert.equal('authorization' in fixture.getAsk().headers, false);
  assert.equal('cookie' in fixture.getAsk().headers, false);
});

test('capture writer refuses to overwrite an existing directory', async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), 'falsum-m14-preflight-overwrite-'));
  const out = path.join(root, 'capture');
  const fixture = server();
  await new Promise((resolve) => fixture.instance.listen(0, '127.0.0.1', resolve));
  const address = fixture.instance.address();
  try {
    await runPreflight({baseUrl: `http://127.0.0.1:${address.port}`, cveId: cve, out});
    await assert.rejects(() => runPreflight({baseUrl: `http://127.0.0.1:${address.port}`, cveId: cve, out}), /overwrite/);
  } finally {
    fixture.instance.close();
    await rm(root, {recursive: true, force: true});
  }
});
