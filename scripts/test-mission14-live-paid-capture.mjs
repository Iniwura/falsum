import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {writePaidCaptureArtifacts} from './mission14-live-paid-capture.mjs';

const encoded = (value) => Buffer.from(JSON.stringify(value), 'utf8').toString('base64');

test('paid capture writer preserves required files and sanitizes headers', async () => {
  const output = await fs.mkdtemp(path.join(os.tmpdir(), 'mission14-paid-writer-'));
  const requestRaw = Buffer.from('{"intent":"VULNERABILITY_TRIAGE_GENERAL","params":{"cve_id":"CVE-2023-25915"}}');
  const quoteHeader = encoded({x402Version: 2, resource: {url: 'https://example.test/ask'}, accepts: []});
  const responseRaw = Buffer.from('{"cvss_base_score":8.8}');
  await writePaidCaptureArtifacts({
    output,
    requestRaw,
    quoteHeader,
    quote: {scheme: 'exact', network: 'eip155:84532', asset: '0xasset', payTo: '0xpayee', amount: '10000'},
    responseRaw,
    responseHeaders: {'content-type': 'application/json', 'x-telegraph-receipt': encoded({tx_hash: '0xtx'}), 'payment-response': encoded({success: true})},
    status: 200,
    receipt: {tx_hash: '0xtx'},
    paymentResponse: {success: true},
    publicSignal: {signal_hash: '0xsignal'},
    transactionReceipt: {status: '0x1'},
    chainId: {result: '0x14a34'},
    transactionVerification: {verified: true},
    authorityEvaluation: {status: 'VERIFIED_AUTHORITY_SCORE', score: 8.8},
    latency: {end_to_end_ms: 42},
    result: {status: 'PAID_RESPONSE_AND_TRANSACTION_VERIFIED'},
  });
  const required = [
    'quote-headers.json', 'status.txt', 'request.json', 'response.json', 'response-headers.json',
    'receipt.json', 'public-signal.json', 'transaction-receipt.json', 'transaction-verification.json',
    'capture-inventory.json',
  ];
  for (const name of required) await fs.access(path.join(output, name));
  const quoteHeaders = JSON.parse(await fs.readFile(path.join(output, 'quote-headers.json'), 'utf8'));
  assert.deepEqual(Object.keys(quoteHeaders), ['payment-required']);
  const responseHeaders = JSON.parse(await fs.readFile(path.join(output, 'response-headers.json'), 'utf8'));
  assert.equal(responseHeaders.authorization, undefined);
  assert.equal(responseHeaders.cookie, undefined);
  const inventory = JSON.parse(await fs.readFile(path.join(output, 'capture-inventory.json'), 'utf8'));
  assert.equal(inventory.files.length >= required.length, true);
});
