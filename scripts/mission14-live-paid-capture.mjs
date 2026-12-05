#!/usr/bin/env node
/**
 * Mission 14 live paid x402 capture.
 *
 * This is the same owner-local injected-wallet flow used by the original
 * Mission 10 purchase: an injected EIP-1193 wallet, Base Sepolia, and an EIP-3009
 * TransferWithAuthorization signed with eth_signTypedData_v4. No private key
 * or keystore is read by this process. Exactly one paid POST is allowed.
 */
import crypto from 'node:crypto';
import http from 'node:http';
import {spawnSync} from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

export const DEFAULT_BASE_URL = 'https://devnode.telegraphprotocol.com';
export const INTENT = 'VULNERABILITY_TRIAGE_GENERAL';
export const ASK_PATH = '/engine/v1/ask';
export const EXPECTED_NETWORK = 'eip155:84532';
export const EXPECTED_CHAIN_ID_HEX = '0x14a34';
export const EXPECTED_ASSET = '0x036CbD53842c5426634e7929541eC2318f3dCF7e';
export const EXPECTED_PAY_TO = '0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e';
export const EXPECTED_AMOUNT_MICRO = '10000';
export const MAX_TIMEOUT_SECONDS = 60;
export const REFERENCE_PATH = 'data/mission14-cve-2023-25915-reference.json';
const MAX_BYTES = 4 * 1024 * 1024;
const CVE_ID = /^CVE-\d{4}-\d{4,19}$/;
const ADDRESS = /^0x[0-9a-f]{40}$/i;
const HASH = /^0x[0-9a-f]{64}$/i;
const SIGNATURE = /^0x[0-9a-f]{130}$/i;
const TRANSFER_TOPIC = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';

assert(EXPECTED_PAY_TO.length === 42, 'configured payee must be a 20-byte EVM address');

const sha256 = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
const lower = (value) => String(value ?? '').toLowerCase();
const utc = () => new Date().toISOString();
const monotonicNow = () => process.hrtime.bigint();
const monotonicMilliseconds = (started, ended) => Number(ended - started) / 1e6;
const jsonBytes = (value) => Buffer.from(JSON.stringify(value), 'utf8');
const prettyBytes = (value) => Buffer.from(JSON.stringify(value, null, 2) + '\n', 'utf8');

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function parseJson(raw, label) {
  try {
    return JSON.parse(raw.toString('utf8'));
  } catch {
    throw new Error(`${label} is not valid UTF-8 JSON`);
  }
}

function decodeHeader(value, label) {
  assert(typeof value === 'string' && value.length > 0, `${label} header missing`);
  try {
    return JSON.parse(Buffer.from(value, 'base64').toString('utf8'));
  } catch {
    throw new Error(`${label} header is not base64 JSON`);
  }
}

async function fetchBytes(fetchImpl, url, options = {}) {
  const response = await fetchImpl(url, {
    ...options,
    redirect: 'error',
    signal: AbortSignal.timeout(120000),
  });
  const raw = Buffer.from(await response.arrayBuffer());
  assert(raw.length <= MAX_BYTES, `response too large for ${url}`);
  return {response, raw};
}

async function createOutputDirectory(out) {
  const resolved = path.resolve(out);
  try {
    await fs.access(resolved);
    throw new Error('refusing to overwrite an existing capture directory');
  } catch (error) {
    if (error?.code !== 'ENOENT') throw error;
  }
  await fs.mkdir(resolved, {recursive: false});
  return resolved;
}

async function writeExclusive(out, name, bytes) {
  await fs.writeFile(path.join(out, name), bytes, {flag: 'wx'});
}

async function writeJson(out, name, value) {
  await writeExclusive(out, name, prettyBytes(value));
}

async function writeOrVerifyExclusive(out, name, bytes) {
  try {
    await writeExclusive(out, name, bytes);
    return 'written';
  } catch (error) {
    if (error?.code !== 'EEXIST') throw error;
    const existing = await fs.readFile(path.join(out, name));
    assert(existing.equals(bytes), `${name} already exists with different content`);
    return 'preserved';
  }
}

/**
 * Persist the paid-response boundary before any parsing, RPC read or evaluation.
 * The body and allowlisted headers are written as received; status and the
 * monotonic paid-request latency are written alongside them. A failure is
 * surfaced to the caller and no downstream processing should continue.
 */
export async function persistPaidResponseBoundary({
  output,
  responseRaw,
  responseHeaders,
  status,
  latency,
  writeExclusiveImpl = writeExclusive,
}) {
  assert(Buffer.isBuffer(responseRaw), 'paid response bytes are required');
  assert(responseHeaders && typeof responseHeaders === 'object', 'paid response headers are required');
  assert(Number.isInteger(status), 'paid response status is required');
  assert(latency && typeof latency === 'object', 'paid response latency is required');
  await writeExclusiveImpl(output, 'response.json', responseRaw);
  await writeExclusiveImpl(output, 'response-headers.json', prettyBytes(responseHeaders));
  await writeExclusiveImpl(output, 'status.txt', Buffer.from(String(status), 'utf8'));
  await writeExclusiveImpl(output, 'latency.json', prettyBytes(latency));
  return {response: 'response.json', headers: 'response-headers.json', status: 'status.txt', latency: 'latency.json'};
}

function descriptors(value) {
  if (Array.isArray(value)) return value.filter((item) => item && typeof item === 'object');
  if (value && typeof value === 'object') return [value];
  return [];
}

function publicOffer(offer) {
  return {
    scheme: offer?.scheme ?? null,
    network: offer?.network ?? null,
    asset: offer?.asset ?? null,
    payTo: offer?.payTo ?? null,
    amount: offer?.amount ?? null,
    maxTimeoutSeconds: offer?.maxTimeoutSeconds ?? null,
    extra: offer?.extra && typeof offer.extra === 'object'
      ? {name: offer.extra.name ?? null, version: offer.extra.version ?? null,
        assetTransferMethod: offer.extra.assetTransferMethod ?? null}
      : null,
  };
}

function approvedOffer(offer, resourceUrl, askUrl) {
  if (!offer || typeof offer !== 'object') return false;
  return offer.scheme === 'exact'
    && offer.network === EXPECTED_NETWORK
    && lower(offer.asset) === lower(EXPECTED_ASSET)
    && lower(offer.payTo) === lower(EXPECTED_PAY_TO)
    && String(offer.amount) === EXPECTED_AMOUNT_MICRO
    && Number.isInteger(offer.maxTimeoutSeconds)
    && offer.maxTimeoutSeconds > 0
    && offer.maxTimeoutSeconds <= MAX_TIMEOUT_SECONDS
    && resourceUrl === askUrl;
}

function topic(address) {
  assert(ADDRESS.test(address), 'invalid EVM address');
  return `0x${address.slice(2).toLowerCase().padStart(64, '0')}`;
}

function safeResponseHeaders(headers) {
  const allow = ['content-type', 'content-length', 'x-telegraph-receipt', 'payment-response'];
  const result = {};
  for (const name of allow) {
    const value = headers.get(name);
    if (value !== null) result[name] = value;
  }
  return result;
}

async function inventory(out, names, schema = 'falsum.mission14.paid-capture-inventory.v1') {
  const capturedAt = utc();
  const files = [];
  for (const name of names) {
    const raw = await fs.readFile(path.join(out, name));
    const stat = await fs.stat(path.join(out, name));
    files.push({name, bytes: raw.length, sha256: sha256(raw), captured_at_utc: capturedAt, mtime_ms: stat.mtimeMs});
  }
  return {schema, files};
}

export async function writePaidCaptureArtifacts({
  output,
  requestRaw,
  quoteHeader,
  quote,
  responseRaw,
  responseHeaders,
  status,
  receipt,
  paymentResponse,
  publicSignal,
  transactionReceipt,
  chainId,
  transactionVerification,
  authorityEvaluation,
  latency,
  result,
  captureSchema = 'falsum.mission14.paid-capture.v1',
  now = utc,
}) {
  assert(Buffer.isBuffer(requestRaw), 'request bytes are required');
  assert(typeof quoteHeader === 'string' && quoteHeader.length > 0, 'quote header is required');
  assert(Buffer.isBuffer(responseRaw), 'response bytes are required');
  await writeOrVerifyExclusive(output, 'request.json', requestRaw);
  await writeOrVerifyExclusive(output, 'quote-headers.json', prettyBytes({'payment-required': quoteHeader}));
  await writeOrVerifyExclusive(output, 'quote.json', prettyBytes(quote));
  await writeExclusive(output, 'status.txt', Buffer.from(String(status), 'utf8'));
  await writeExclusive(output, 'response.json', responseRaw);
  await writeJson(output, 'response-headers.json', responseHeaders);
  await writeJson(output, 'receipt.json', receipt);
  await writeJson(output, 'payment-response.json', paymentResponse);
  await writeJson(output, 'public-signal.json', publicSignal);
  await writeJson(output, 'transaction-receipt.json', transactionReceipt);
  await writeJson(output, 'chain-id.json', chainId);
  await writeJson(output, 'transaction-verification.json', transactionVerification);
  await writeJson(output, 'authority-evaluation.json', authorityEvaluation);
  await writeJson(output, 'latency.json', latency);
  await writeJson(output, 'paid-result.json', result);
  const names = [
    'request.json', 'quote-headers.json', 'quote.json', 'status.txt', 'response.json',
    'response-headers.json', 'receipt.json', 'payment-response.json', 'public-signal.json',
    'transaction-receipt.json', 'chain-id.json', 'transaction-verification.json',
    'authority-evaluation.json', 'latency.json', 'paid-result.json',
  ];
  await writeJson(output, 'capture-inventory.json', await inventory(output, names,
    captureSchema.replace(/\.paid-capture\./, '.paid-capture-inventory.')));
  return {schema: captureSchema, written_files: [...names, 'capture-inventory.json'], captured_at_utc: now()};
}

function pythonEvaluation({responsePath, description, referencePath}) {
  const code = [
    'import json, sys',
    'from falsum.mission14_severity_triage import load_reference, resolve_authority, evaluate_response',
    'ref = load_reference(sys.argv[1])',
    'response = json.load(open(sys.argv[2], encoding="utf-8"))',
    'authority = resolve_authority(sys.argv[3])',
    'print(json.dumps(evaluate_response(response, authority=authority, reference=ref), sort_keys=True))',
  ].join('; ');
  const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const env = {...process.env, PYTHONPATH: path.join(repoRoot, 'src')};
  const result = spawnSync(process.env.FALSUM_PYTHON ?? 'python', ['-c', code, referencePath, responsePath, description], {
    cwd: repoRoot,
    encoding: 'utf8',
    env,
    maxBuffer: 1024 * 1024,
  });
  if (result.status !== 0) throw new Error(`authority evaluation failed: ${String(result.stderr).trim()}`);
  return JSON.parse(result.stdout);
}

async function rpc(fetchImpl, method, params = []) {
  const body = JSON.stringify({jsonrpc: '2.0', id: 1, method, params});
  const {response, raw} = await fetchBytes(fetchImpl, 'https://sepolia.base.org', {
    method: 'POST', headers: {'content-type': 'application/json'}, body,
  });
  assert(response.status === 200, `RPC HTTP ${response.status}`);
  const json = parseJson(raw, `RPC ${method}`);
  assert(json.jsonrpc === '2.0' && json.id === 1 && !json.error, `RPC ${method} failed`);
  return {json, raw};
}

function scoreResponse(report) {
  if (report && typeof report === 'object' && !Array.isArray(report)) {
    if (Object.hasOwn(report, 'cvss_base_score')) return report;
    for (const key of ['result', 'response', 'output']) {
      if (report[key] && typeof report[key] === 'object' && !Array.isArray(report[key]) && Object.hasOwn(report[key], 'cvss_base_score')) {
        return report[key];
      }
    }
  }
  return {};
}

function buildTransactionVerification({receipt, paymentResponse, signal, rpcReceipt, chainId, offer}) {
  const payer = receipt?.payer;
  const txHash = receipt?.tx_hash;
  const matches = Array.isArray(rpcReceipt?.logs)
    ? rpcReceipt.logs.filter((log) => lower(log?.address) === lower(offer.asset)
      && log?.removed === false
      && lower(log?.transactionHash) === lower(txHash)
      && Array.isArray(log?.topics)
      && log.topics.length === 3
      && lower(log.topics[0]) === TRANSFER_TOPIC
      && lower(log.topics[1]) === topic(payer)
      && lower(log.topics[2]) === topic(offer.payTo)
      && BigInt(log.data) === BigInt(offer.amount))
    : [];
  const checks = {
    chain_id_base_sepolia: chainId?.result === EXPECTED_CHAIN_ID_HEX,
    receipt_success: rpcReceipt?.status === '0x1',
    receipt_transaction_matches_payment: lower(rpcReceipt?.transactionHash) === lower(txHash),
    receipt_header_onchain: receipt?.settlement === 'onchain',
    payment_response_success: paymentResponse?.success === true,
    payment_response_transaction_matches: lower(paymentResponse?.transaction) === lower(txHash),
    signal_transaction_matches: lower(signal?.signal?.tx_hash) === lower(txHash),
    signal_payer_matches: lower(signal?.signal?.wallet_address) === lower(payer),
    unique_matching_transfer: matches.length === 1,
  };
  return {
    schema: 'falsum.mission14.transaction-verification.v1',
    verified: Object.values(checks).every(Boolean),
    payer: typeof payer === 'string' ? payer.toLowerCase() : null,
    transaction_hash: typeof txHash === 'string' ? txHash.toLowerCase() : null,
    recipient: offer.payTo.toLowerCase(),
    asset: offer.asset.toLowerCase(),
    amount_micro_test_usdc: String(offer.amount),
    matching_transfer_count: matches.length,
    checks,
  };
}

export async function postPaidOnce({
  server,
  fetchImpl,
  requestRaw,
  quote,
  output,
  baseUrl,
  request,
  schema,
  providerCount,
  quoteHeader,
  startedAt,
  writeExclusiveImpl = writeExclusive,
  writeJsonImpl = writeJson,
  evaluateImpl = pythonEvaluation,
  rpcImpl = rpc,
  beforePaidPost = async () => {},
  scoreResponseImpl = scoreResponse,
  intentName = request?.intent ?? INTENT,
  resultSchema = 'falsum.mission14.paid-result.v1',
  captureSchema = 'falsum.mission14.paid-capture.v1',
  referencePath = path.resolve(REFERENCE_PATH),
  askPath = ASK_PATH,
}) {
  let used = false;
  const askUrl = `${baseUrl}${askPath}`;
  const paidResult = await new Promise((resolve) => {
    const send = (res, code, text) => {
      res.writeHead(code, {'content-type': 'text/plain; charset=utf-8', 'cache-control': 'no-store'});
      res.end(text);
    };
    const handler = async (req, res) => {
      if (req.url !== server.path) return send(res, 404, 'Not found');
      if (req.method === 'GET') {
        res.writeHead(200, {
          'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-store',
          'content-security-policy': "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'",
        });
        return res.end(server.html);
      }
      if (req.method !== 'POST' || req.headers.origin !== `http://localhost:${server.port}`) return send(res, 403, 'Forbidden');
      if (used) return send(res, 409, 'Already submitted; inspect evidence before any retry.');
      // Claim synchronously before the first await: concurrent POSTs cannot both pay.
      used = true;
      let raw = '';
      try {
        for await (const chunk of req) {
          raw += chunk;
          if (raw.length > 16000) throw new Error('Submission too large');
        }
        const submitted = JSON.parse(raw);
        const authorization = submitted?.authorization;
        const signature = submitted?.signature;
        const nowSeconds = Math.floor(Date.now() / 1000);
        assert(authorization && ADDRESS.test(authorization.from), 'invalid authorization sender');
        assert(lower(authorization.to) === lower(quote.payTo), 'authorization recipient mismatch');
        assert(String(authorization.value) === String(quote.amount), 'authorization amount mismatch');
        assert(/^0x[0-9a-f]{64}$/i.test(authorization.nonce), 'invalid authorization nonce');
        assert(SIGNATURE.test(signature), 'invalid typed-data signature');
        assert(/^\d+$/.test(String(authorization.validAfter)) && /^\d+$/.test(String(authorization.validBefore)), 'invalid authorization window');
        assert(Number(authorization.validAfter) <= nowSeconds, 'authorization not active');
        assert(Number(authorization.validBefore) > nowSeconds && Number(authorization.validBefore) <= nowSeconds + MAX_TIMEOUT_SECONDS, 'authorization window exceeds quote');
        used = true;
        const {resource: _resource, ...acceptedOffer} = quote;
        const payload = {
          x402Version: 2,
          resource: {url: askUrl, ...quote.resource},
          accepted: acceptedOffer,
          payload: {authorization, signature},
        };
        const paymentSignature = Buffer.from(JSON.stringify(payload), 'utf8').toString('base64');
        // The caller may durably claim procurement here.  This hook runs only
        // after authorization validation and before the first upstream paid
        // POST; a thrown claim error leaves the single-attempt guard engaged.
        await beforePaidPost({authorization, quote, requestRaw, request});
        const paidStartedMonotonic = monotonicNow();
        const paidStartedAt = utc();
        const result = await fetchBytes(fetchImpl, askUrl, {
          method: 'POST',
          headers: {'content-type': 'application/json', 'PAYMENT-SIGNATURE': paymentSignature},
          body: requestRaw,
        });
        const responseReceivedAt = utc();
        const responseReceivedMonotonic = monotonicNow();
        const responseHeaders = safeResponseHeaders(result.response.headers);
        const latency = {
          schema: 'falsum.mission14.latency.v1',
          monotonic_clock: 'process.hrtime.bigint',
          request_sent_at_utc: startedAt,
          paid_request_sent_at_utc: paidStartedAt,
          response_received_at_utc: responseReceivedAt,
          paid_post_round_trip_ms: monotonicMilliseconds(paidStartedMonotonic, responseReceivedMonotonic),
          server_duration_ms: result.response.headers.has('x-telegraph-duration-ms') && Number.isFinite(Number(result.response.headers.get('x-telegraph-duration-ms')))
            ? Number(result.response.headers.get('x-telegraph-duration-ms')) : null,
        };
        await persistPaidResponseBoundary({
          output,
          responseRaw: result.raw,
          responseHeaders,
          status: result.response.status,
          latency,
          writeExclusiveImpl,
        });
        const report = parseJson(result.raw, 'paid response');
        const receipt = result.response.headers.has('x-telegraph-receipt')
          ? decodeHeader(result.response.headers.get('x-telegraph-receipt'), 'x-telegraph-receipt') : {missing: true};
        const paymentResponse = result.response.headers.has('payment-response')
          ? decodeHeader(result.response.headers.get('payment-response'), 'payment-response') : {missing: true};
        let publicSignal = {not_fetched: true};
        let transactionReceipt = {not_fetched: true};
        let chainId = {not_fetched: true};
        let transactionVerification = {schema: 'falsum.mission14.transaction-verification.v1', verified: false, reason: 'PAID_RESPONSE_NOT_VERIFIABLE'};
        const signalHash = report?.signal_hash;
        if (result.response.status === 200 && HASH.test(signalHash) && HASH.test(receipt?.tx_hash)) {
          const signalResult = await fetchBytes(fetchImpl, `${baseUrl}/engine/v1/signal/${signalHash}`, {method: 'GET', headers: {accept: 'application/json'}});
          publicSignal = parseJson(signalResult.raw, 'public signal');
          const [rpcReceiptResult, chainResult] = await Promise.all([
            rpcImpl(fetchImpl, 'eth_getTransactionReceipt', [receipt.tx_hash]),
            rpcImpl(fetchImpl, 'eth_chainId'),
          ]);
          transactionReceipt = rpcReceiptResult.json.result;
          chainId = chainResult.json;
          transactionVerification = buildTransactionVerification({
            receipt, paymentResponse, signal: publicSignal, rpcReceipt: transactionReceipt,
            chainId, offer: quote,
          });
          transactionVerification.rpc_receipt_sha256 = sha256(rpcReceiptResult.raw);
          transactionVerification.chain_id_response_sha256 = sha256(chainResult.raw);
          transactionVerification.public_signal_sha256 = sha256(signalResult.raw);
        }
        const evaluationInput = scoreResponseImpl(report);
        const evaluationPath = path.join(output, 'provider-score.json');
        await writeJsonImpl(output, 'provider-score.json', evaluationInput);
        let authorityEvaluation;
        try {
          authorityEvaluation = await evaluateImpl({
            responsePath: evaluationPath,
            description: schema?.responseField?.description,
            referencePath,
          });
        } catch (error) {
          authorityEvaluation = {
            schema: 'falsum.mission14.severity-triage.v1', status: 'HOLD_EVALUATION_ERROR',
            decision: 'HOLD_MANUAL_SCORE_REVIEW', security_clearance: false,
            error: error.message,
          };
        }
        const resultSummary = {
          schema: resultSchema,
          status: result.response.status === 200 && transactionVerification.verified ? 'PAID_RESPONSE_AND_TRANSACTION_VERIFIED' : 'HOLD_PAID_RESPONSE_VERIFICATION',
          intent: intentName,
          request,
          provider_count: providerCount,
          quote: {
            http_status: 402, x402_version: 2, resource_url: askUrl,
            network: quote.network, asset: quote.asset, pay_to: quote.payTo,
            amount_micro_test_usdc: String(quote.amount), max_timeout_seconds: quote.maxTimeoutSeconds,
          },
          paid_http_status: result.response.status,
          actual_cost_micro_test_usdc: receipt?.amount_uusdc ?? paymentResponse?.amount_uusdc ?? String(quote.amount),
          actual_cost_usd: '0.01',
          response_sha256: sha256(result.raw),
          signal_hash: signalHash ?? null,
          transaction_hash: receipt?.tx_hash ?? null,
          receipt_hash: receipt?.receipt_hash ?? null,
          authority_evaluation: authorityEvaluation,
          transaction_verified: transactionVerification.verified === true,
          payment_attempted: true,
          automatic_retry: false,
          mainnet_payment: false,
        };
        await writeJsonImpl(output, 'receipt.json', receipt);
        await writeJsonImpl(output, 'payment-response.json', paymentResponse);
        await writeJsonImpl(output, 'public-signal.json', publicSignal);
        await writeJsonImpl(output, 'transaction-receipt.json', transactionReceipt);
        await writeJsonImpl(output, 'chain-id.json', chainId);
        await writeJsonImpl(output, 'transaction-verification.json', transactionVerification);
        await writeJsonImpl(output, 'authority-evaluation.json', authorityEvaluation);
        await writeJsonImpl(output, 'paid-result.json', resultSummary);
        const names = [
          'request.json', 'quote-headers.json', 'quote.json', 'status.txt', 'response.json',
          'response-headers.json', 'receipt.json', 'payment-response.json', 'public-signal.json',
          'transaction-receipt.json', 'chain-id.json', 'transaction-verification.json',
          'provider-score.json', 'authority-evaluation.json', 'latency.json', 'paid-result.json',
        ];
        await writeJsonImpl(output, 'capture-inventory.json', await inventory(output, names,
          captureSchema.replace(/\.paid-capture\./, '.paid-capture-inventory.')));
        resolve({resultSummary, responseHeaders});
        return send(res, 200, `HTTP ${result.response.status}\nEvidence saved locally.\nDo not retry automatically.`);
      } catch (error) {
        used = true;
        resolve({error: error.message});
        return send(res, 500, `Request failed: ${error.message}; payment state may be unknown. Do not retry automatically.`);
      }
    };
    server.httpServer.on('request', handler);
  });
  return paidResult;
}

export async function runPaidCapture({
  baseUrl = DEFAULT_BASE_URL,
  cveId,
  out,
  fetchImpl = fetch,
} = {}) {
  assert(CVE_ID.test(cveId ?? ''), 'cve-id must be a CVE identifier');
  assert(typeof out === 'string' && out.length > 0, 'out is required');
  const output = await createOutputDirectory(out);
  const base = baseUrl.replace(/\/$/, '');
  const askUrl = `${base}${ASK_PATH}`;
  const intentUrl = `${base}/engine/v1/intents/${INTENT}`;
  const minersUrl = `${intentUrl}/miners`;
  const catalogueUrl = `${base}/engine/v1/intents`;
  const request = {intent: INTENT, params: {cve_id: cveId}};
  const requestRaw = jsonBytes(request);
  const startedAt = utc();

  const [catalogueResult, intentResult, minersResult] = await Promise.all([
    fetchBytes(fetchImpl, catalogueUrl, {method: 'GET', headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission14-paid/1.0'}}),
    fetchBytes(fetchImpl, intentUrl, {method: 'GET', headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission14-paid/1.0'}}),
    fetchBytes(fetchImpl, minersUrl, {method: 'GET', headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission14-paid/1.0'}}),
  ]);
  const catalogue = parseJson(catalogueResult.raw, 'Intent catalogue');
  const schemaRaw = parseJson(intentResult.raw, 'Intent detail');
  const miners = parseJson(minersResult.raw, 'Intent miners');
  const catalogueEntry = Array.isArray(catalogue?.intents) ? catalogue.intents.find((item) => item?.intent_name === INTENT) : null;
  const cveParam = descriptors(schemaRaw?.request?.params).find((item) => item.name === 'cve_id');
  const cvssField = descriptors(schemaRaw?.response?.fields).find((item) => item.name === 'cvss_base_score');
  const providerList = Array.isArray(miners?.miners) ? miners.miners : [];
  assert(catalogueResult.response.status === 200 && intentResult.response.status === 200 && minersResult.response.status === 200, 'live Intent/provider read failed');
  assert(schemaRaw?.intent_name === INTENT && catalogueEntry?.canonical !== false, 'live Intent identity changed');
  assert(cveParam?.type === 'string' && cveParam.required === true, 'live request schema changed');
  assert(cvssField?.type === 'number' && typeof cvssField.description === 'string', 'live response schema changed');
  assert(providerList.length > 0, 'no live provider listed');
  assert(cvssField.description.includes('NVD primary score'), 'live scoring authority changed or became ambiguous');

  const quoteResult = await fetchBytes(fetchImpl, askUrl, {
    method: 'POST',
    headers: {'accept': 'application/json', 'content-type': 'application/json', 'user-agent': 'FALSUM-Mission14-paid/1.0'},
    body: requestRaw,
  });
  assert(quoteResult.response.status === 402, `expected 402 quote, got ${quoteResult.response.status}`);
  const quoteHeader = quoteResult.response.headers.get('payment-required');
  const quoteEnvelope = decodeHeader(quoteHeader, 'payment-required');
  assert(quoteEnvelope.x402Version === 2 && quoteEnvelope.resource?.url === askUrl, 'live x402 quote changed');
  const offers = Array.isArray(quoteEnvelope.accepts) ? quoteEnvelope.accepts : [];
  const quoteMatches = offers.filter((offer) => approvedOffer(offer, quoteEnvelope.resource.url, askUrl));
  assert(quoteMatches.length === 1, 'approved Mission 14 quote is unavailable or changed');
  const quote = {...quoteMatches[0], resource: quoteEnvelope.resource};
  assert(quote.extra?.name === 'USDC' && quote.extra?.version === '2', 'quote USDC domain changed');
  if (quote.extra?.assetTransferMethod) assert(quote.extra.assetTransferMethod === 'eip3009', 'quote transfer method changed');
  const schema = {
    intent: INTENT,
    requestParam: {name: cveParam.name, type: cveParam.type, required: cveParam.required},
    responseField: {name: cvssField.name, type: cvssField.type, description: cvssField.description, range: cvssField.range ?? null},
  };
  await writeExclusive(output, 'request.json', requestRaw);
  await writeExclusive(output, 'intent-catalogue.json', catalogueResult.raw);
  await writeExclusive(output, 'intent-schema.json', intentResult.raw);
  await writeExclusive(output, 'miner-availability-raw.json', minersResult.raw);
  await writeJson(output, 'provider-availability.json', {
    schema: 'falsum.mission14.provider-availability.v1', intent: INTENT,
    http_status: minersResult.response.status, listed_count: providerList.length,
    catalogue_miner_count: catalogueEntry?.miner_count ?? null, checked_at_utc: utc(),
    provider_ids: providerList.map((item) => ({id: item.id ?? null, slug: item.slug ?? null})),
  });
  await writeJson(output, 'quote-headers.json', {'payment-required': quoteHeader});
  await writeExclusive(output, 'quote-response-body.bin', quoteResult.raw);
  await writeJson(output, 'quote.json', quoteEnvelope);
  await writeJson(output, 'quote-summary.json', {
    schema: 'falsum.mission14.paid-quote-confirmation.v1', http_status: 402,
    x402_version: quoteEnvelope.x402Version, resource_url: askUrl, offer: publicOffer(quote),
    authority: 'NVD_PRIMARY', authority_description_sha256: sha256(Buffer.from(cvssField.description, 'utf8')),
    quote_body_sha256: sha256(quoteResult.raw), checked_at_utc: utc(),
  });

  const noncePath = `/${crypto.randomBytes(24).toString('hex')}`;
  const html = `<!doctype html><html><head><meta charset="utf-8"><title>FALSUM Mission 14</title></head><body><h1>FALSUM Mission 14</h1><p>One ${EXPECTED_AMOUNT_MICRO} micro-TEST_USDC payment on Base Sepolia for CVE-2023-25915.</p><button id="buy">Connect owner-approved Rabby wallet</button><pre id="out">Ready.</pre><script>
const q=${JSON.stringify(quote).replace(/</g, '\\u003c')};
const out=document.getElementById('out'),btn=document.getElementById('buy');
btn.onclick=async()=>{btn.disabled=true;try{const e=window.ethereum;if(!e||e.isRabby!==true||typeof e.request!=='function')throw Error('Rabby EIP-1193 provider not detected; refusing other wallets.');let [from]=await e.request({method:'eth_requestAccounts'});if(!from)throw Error('No Rabby account selected');if(await e.request({method:'eth_chainId'})!=='${EXPECTED_CHAIN_ID_HEX}')await e.request({method:'wallet_switchEthereumChain',params:[{chainId:'${EXPECTED_CHAIN_ID_HEX}'}]});const chain=await e.request({method:'eth_chainId'});if(chain!=='${EXPECTED_CHAIN_ID_HEX}')throw Error('Wrong chain: '+chain);const bal=await e.request({method:'eth_call',params:[{to:q.asset,data:'0x70a08231'+from.slice(2).padStart(64,'0')},'latest']});if(BigInt(bal)<10000n)throw Error('Insufficient Base Sepolia test USDC: '+bal);out.textContent='Rabby account: '+from+'\\nBase Sepolia chain ID: 84532\\nTEST_USDC balance: '+bal+' micro-units\\nQuote: 10000 micro-units to '+q.payTo+'\\nProvider supports EIP-1193 request; the next call tests eth_signTypedData_v4.';const now=Math.floor(Date.now()/1000);const nonce='0x'+Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('');const authorization={from,to:q.payTo,value:'${EXPECTED_AMOUNT_MICRO}',validAfter:String(now-10),validBefore:String(now+${MAX_TIMEOUT_SECONDS}),nonce};const typed={types:{EIP712Domain:[{name:'name',type:'string'},{name:'version',type:'string'},{name:'chainId',type:'uint256'},{name:'verifyingContract',type:'address'}],TransferWithAuthorization:[{name:'from',type:'address'},{name:'to',type:'address'},{name:'value',type:'uint256'},{name:'validAfter',type:'uint256'},{name:'validBefore',type:'uint256'},{name:'nonce',type:'bytes32'}]},primaryType:'TransferWithAuthorization',domain:{name:q.extra.name,version:q.extra.version,chainId:84532,verifyingContract:q.asset},message:authorization};out.textContent+='\\nReview Rabby: Base Sepolia, 0.01 test-USDC, recipient '+q.payTo;const signature=await e.request({method:'eth_signTypedData_v4',params:[from,JSON.stringify(typed)]});if(await e.request({method:'eth_chainId'})!=='${EXPECTED_CHAIN_ID_HEX}')throw Error('Network changed');const r=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({authorization,signature})});out.textContent=await r.text();}catch(err){out.textContent=String(err)+'\\nNo automatic retry. Inspect the terminal before any further action.';}};
</script></body></html>`;
  const httpServer = http.createServer();
  await new Promise((resolve) => httpServer.listen(0, 'localhost', resolve));
  const port = httpServer.address().port;
  const server = {httpServer, port, path: noncePath, html};
  console.log(JSON.stringify({status: 'READY_FOR_WALLET_SIGNATURE', url: `http://localhost:${port}${noncePath}`, intent: INTENT, cve_id: cveId, amount_micro_test_usdc: EXPECTED_AMOUNT_MICRO, network: EXPECTED_NETWORK, scoring_authority: 'NVD_PRIMARY', providers: providerList.length, output}, null, 2));
  const result = await postPaidOnce({server, fetchImpl, requestRaw, quote, output, baseUrl: base, request, schema, providerCount: providerList.length, quoteHeader, startedAt});
  await new Promise((resolve) => httpServer.close(resolve));
  if (result.error) throw new Error(result.error);
  return result.resultSummary;
}

function args(argv) {
  const parsed = {};
  for (let i = 0; i < argv.length; i += 1) {
    const key = argv[i];
    if (!key.startsWith('--') || i + 1 >= argv.length) throw new Error('usage: --cve-id CVE-... --out DIR [--base-url URL]');
    parsed[key.slice(2)] = argv[++i];
  }
  return parsed;
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url))) {
  try {
    const cli = args(process.argv.slice(2));
    const result = await runPaidCapture({baseUrl: cli['base-url'] ?? DEFAULT_BASE_URL, cveId: cli['cve-id'], out: cli.out});
    console.log(JSON.stringify(result, null, 2));
    process.exitCode = result.status === 'PAID_RESPONSE_AND_TRANSACTION_VERIFIED' ? 0 : 2;
  } catch (error) {
    console.error(`Mission 14 paid capture stopped: ${error.message}`);
    process.exitCode = 2;
  }
}
