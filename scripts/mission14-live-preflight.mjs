#!/usr/bin/env node
/**
 * Mission 14 live integration preflight.
 *
 * This writer performs public GET reads and one unpaid POST challenge only.
 * It never reads a wallet, keystore, credential, signer, payment header or
 * payment client. A successful run is ready for owner approval only.
 */
import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

export const DEFAULT_BASE_URL = 'https://devnode.telegraphprotocol.com';
export const INTENT = 'VULNERABILITY_TRIAGE_GENERAL';
export const ASK_PATH = '/engine/v1/ask';
export const EXPECTED_NETWORK = 'eip155:84532';
export const EXPECTED_ASSET = '0x036CbD53842c5426634e7929541eC2318f3dCF7e';
// Canonical valid EVM address from scripts/lib/mission02-expense-ledger.mjs.
// Older approval-packet constants contain an extra nibble and are rejected.
export const EXPECTED_PAY_TO = '0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e';
export const MAX_AMOUNT_MICRO = 10000n;
export const MAX_TIMEOUT_SECONDS = 60;
const MAX_BYTES = 4 * 1024 * 1024;
const CVE_ID = /^CVE-\d{4}-\d{4,19}$/;

assert(EXPECTED_PAY_TO.length === 42, 'configured payee must be a 20-byte EVM address');

const sha256 = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
const lower = (value) => String(value ?? '').toLowerCase();
const utc = () => new Date().toISOString();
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

function decodePaymentRequired(value) {
  assert(typeof value === 'string' && value.length > 0, 'PAYMENT-REQUIRED header missing');
  let decoded;
  try {
    decoded = Buffer.from(value, 'base64').toString('utf8');
    return JSON.parse(decoded);
  } catch {
    throw new Error('PAYMENT-REQUIRED is not base64 JSON');
  }
}

async function fetchBytes(fetchImpl, url, options = {}) {
  const response = await fetchImpl(url, {
    ...options,
    redirect: 'error',
    signal: AbortSignal.timeout(30000),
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
  await fs.mkdir(resolved);
  return resolved;
}

async function writeExclusive(out, name, bytes) {
  await fs.writeFile(path.join(out, name), bytes, {flag: 'wx'});
}

async function writeJson(out, name, value) {
  await writeExclusive(out, name, prettyBytes(value));
}

function descriptors(value) {
  if (Array.isArray(value)) return value.filter((item) => item && typeof item === 'object');
  if (value && typeof value === 'object') return [value];
  return [];
}

function publicOffer(offer) {
  if (!offer || typeof offer !== 'object') return null;
  return {
    scheme: offer.scheme ?? null,
    network: offer.network ?? null,
    asset: offer.asset ?? null,
    payTo: offer.payTo ?? null,
    amount: offer.amount ?? null,
    maxTimeoutSeconds: offer.maxTimeoutSeconds ?? null,
    extra: offer.extra && typeof offer.extra === 'object'
      ? {name: offer.extra.name ?? null, version: offer.extra.version ?? null}
      : null,
  };
}

function approvedOffer(offer, resourceUrl, askUrl) {
  if (!offer || typeof offer !== 'object') return false;
  let amount;
  try {
    amount = BigInt(String(offer.amount));
  } catch {
    return false;
  }
  return offer.scheme === 'exact'
    && offer.network === EXPECTED_NETWORK
    && lower(offer.asset) === lower(EXPECTED_ASSET)
    && lower(offer.payTo) === lower(EXPECTED_PAY_TO)
    && amount > 0n
    && amount <= MAX_AMOUNT_MICRO
    && Number.isInteger(offer.maxTimeoutSeconds)
    && offer.maxTimeoutSeconds > 0
    && offer.maxTimeoutSeconds <= MAX_TIMEOUT_SECONDS
    && resourceUrl === askUrl;
}

async function inventory(out, names) {
  const capturedAt = utc();
  const files = [];
  for (const name of names) {
    const raw = await fs.readFile(path.join(out, name));
    const stat = await fs.stat(path.join(out, name));
    files.push({name, bytes: raw.length, sha256: sha256(raw), captured_at_utc: capturedAt, mtime_ms: stat.mtimeMs});
  }
  return {schema: 'falsum.mission14.capture-inventory.v1', files};
}

export async function runPreflight({
  baseUrl = DEFAULT_BASE_URL,
  cveId,
  out,
  fetchImpl = fetch,
  now = utc,
} = {}) {
  assert(CVE_ID.test(cveId ?? ''), 'cve-id must be a CVE identifier');
  assert(typeof out === 'string' && out.length > 0, 'out is required');
  const base = baseUrl.replace(/\/$/, '');
  const askUrl = `${base}${ASK_PATH}`;
  const intentUrl = `${base}/engine/v1/intents/${INTENT}`;
  const minersUrl = `${intentUrl}/miners`;
  const catalogueUrl = `${base}/engine/v1/intents`;
  const request = {intent: INTENT, params: {cve_id: cveId}};
  const requestRaw = jsonBytes(request);
  const started = now();
  const output = await createOutputDirectory(out);

  const [catalogueResult, intentResult, minersResult] = await Promise.all([
    fetchBytes(fetchImpl, catalogueUrl, {method: 'GET', headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission14-preflight/1.0'}}),
    fetchBytes(fetchImpl, intentUrl, {method: 'GET', headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission14-preflight/1.0'}}),
    fetchBytes(fetchImpl, minersUrl, {method: 'GET', headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission14-preflight/1.0'}}),
  ]);
  const catalogue = parseJson(catalogueResult.raw, 'Intent catalogue');
  const intent = parseJson(intentResult.raw, 'Intent detail');
  const miners = parseJson(minersResult.raw, 'Intent miners');

  const catalogueEntry = Array.isArray(catalogue?.intents)
    ? catalogue.intents.find((item) => item?.intent_name === INTENT)
    : null;
  const requestParams = descriptors(intent?.request?.params);
  const responseFields = descriptors(intent?.response?.fields);
  const cveParam = requestParams.find((item) => item.name === 'cve_id');
  const cvssField = responseFields.find((item) => item.name === 'cvss_base_score');
  const providerList = Array.isArray(miners?.miners) ? miners.miners : [];
  const liveSchemaVerified = intentResult.response.status === 200
    && intent?.intent_name === INTENT
    && catalogueEntry?.canonical !== false
    && Boolean(cveParam && cveParam.type === 'string' && cveParam.required === true)
    && Boolean(cvssField && cvssField.type === 'number');
  const providerAvailable = minersResult.response.status === 200 && providerList.length > 0;

  await writeExclusive(output, 'request.json', requestRaw);
  await writeExclusive(output, 'intent-catalogue.json', catalogueResult.raw);
  await writeExclusive(output, 'intent-schema.json', intentResult.raw);
  await writeExclusive(output, 'miner-availability-raw.json', minersResult.raw);
  await writeJson(output, 'provider-availability.json', {
    schema: 'falsum.mission14.provider-availability.v1',
    intent: INTENT,
    http_status: minersResult.response.status,
    listed_count: providerList.length,
    catalogue_miner_count: catalogueEntry?.miner_count ?? null,
    checked_at_utc: now(),
    provider_ids: providerList.map((item) => ({id: item.id ?? null, slug: item.slug ?? null})),
  });

  // This is deliberately the only POST. No payment or authorization headers are sent.
  const quoteResult = await fetchBytes(fetchImpl, askUrl, {
    method: 'POST',
    headers: {
      accept: 'application/json',
      'content-type': 'application/json',
      'user-agent': 'FALSUM-Mission14-preflight/1.0',
    },
    body: requestRaw,
  });
  const paymentRequired = quoteResult.response.headers.get('payment-required');
  const quoteHeaders = {'payment-required': paymentRequired};
  await writeJson(output, 'quote-headers.json', quoteHeaders);
  await writeJson(output, 'quote-http.json', {
    status: quoteResult.response.status,
    body_bytes: quoteResult.raw.length,
    body_sha256: sha256(quoteResult.raw),
    content_type: quoteResult.response.headers.get('content-type'),
    checked_at_utc: now(),
  });
  await writeExclusive(output, 'quote-response-body.bin', quoteResult.raw);

  let quote = null;
  let quoteError = null;
  try {
    quote = decodePaymentRequired(paymentRequired);
  } catch (error) {
    quoteError = error.message;
  }
  if (quote) await writeJson(output, 'quote.json', quote);
  else await writeJson(output, 'quote.json', {decode_error: quoteError});

  const offers = Array.isArray(quote?.accepts) ? quote.accepts : [];
  const resourceUrl = quote?.resource?.url ?? null;
  const matchingOffers = offers.filter((offer) => approvedOffer(offer, resourceUrl, askUrl));
  const quoteVerified = quoteResult.response.status === 402
    && quote?.x402Version === 2
    && resourceUrl === askUrl
    && matchingOffers.length === 1;
  const readiness = liveSchemaVerified && providerAvailable && quoteVerified
    ? 'READY_FOR_OWNER_APPROVAL_ONLY'
    : 'HOLD_LIVE_PREFLIGHT';
  const reasons = [];
  if (!liveSchemaVerified) reasons.push('LIVE_INTENT_OR_REQUEST_SCHEMA_UNVERIFIED');
  if (!providerAvailable) reasons.push('NO_LIVE_PROVIDER_LISTED');
  if (!quoteVerified) reasons.push(quoteError ?? 'UNPAID_QUOTE_UNSUPPORTED_OR_MISSING');

  const quoteSummary = {
    schema: 'falsum.mission14.unpaid-quote-summary.v1',
    http_status: quoteResult.response.status,
    x402_version: quote?.x402Version ?? null,
    resource_url: resourceUrl,
    offers: offers.map(publicOffer).filter(Boolean),
    approved_offer_count: matchingOffers.length,
    exact_cost_micro_test_usdc: matchingOffers.length === 1 ? String(matchingOffers[0].amount) : null,
    network: matchingOffers.length === 1 ? matchingOffers[0].network : null,
    asset: matchingOffers.length === 1 ? matchingOffers[0].asset : null,
    pay_to: matchingOffers.length === 1 ? matchingOffers[0].payTo : null,
    max_timeout_seconds: matchingOffers.length === 1 ? matchingOffers[0].maxTimeoutSeconds : null,
    checked_at_utc: now(),
  };
  await writeJson(output, 'quote-summary.json', quoteSummary);

  const result = {
    schema: 'falsum.mission14.live-preflight.v1',
    status: readiness,
    target: {
      cve_id: cveId,
      authorization_scope: 'public_CVE_triage_only',
      distinct_from_historical_anchor_request: true,
      no_asset_exposure_or_exploitation_claim: true,
    },
    live_intent: {
      name: INTENT,
      catalogue_http_status: catalogueResult.response.status,
      detail_http_status: intentResult.response.status,
      canonical: catalogueEntry?.canonical ?? null,
      request_param: cveParam ? {name: cveParam.name, type: cveParam.type, required: cveParam.required} : null,
      response_field: cvssField ? {name: cvssField.name, type: cvssField.type, range: cvssField.range ?? null} : null,
      schema_verified: liveSchemaVerified,
    },
    provider_availability: {
      miners_http_status: minersResult.response.status,
      listed_count: providerList.length,
      catalogue_miner_count: catalogueEntry?.miner_count ?? null,
      verified: providerAvailable,
    },
    unpaid_quote: quoteSummary,
    evidence: {
      request_sha256: sha256(requestRaw),
      quote_body_sha256: sha256(quoteResult.raw),
      quote_headers_allowlist: ['payment-required'],
      raw_evidence_local_only: true,
      started_at_utc: started,
      completed_at_utc: now(),
    },
    safety: {
      unpaid_quote_only: true,
      payment_attempted: false,
      payment_headers_sent: false,
      authorization_headers_sent: false,
      credentials_used: false,
      wallet_or_keystore_accessed: false,
      signer_accessed: false,
      retry_performed: false,
      deployed_program_contacted: false,
      evaluator_modified: false,
    },
    readiness_reasons: reasons,
  };
  await writeJson(output, 'preflight-result.json', result);
  const names = [
    'request.json', 'intent-catalogue.json', 'intent-schema.json', 'miner-availability-raw.json',
    'provider-availability.json', 'quote-headers.json', 'quote-http.json', 'quote-response-body.bin',
    'quote.json', 'quote-summary.json', 'preflight-result.json',
  ];
  await writeJson(output, 'capture-inventory.json', await inventory(output, names));
  return result;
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
    const result = await runPreflight({baseUrl: cli['base-url'] ?? DEFAULT_BASE_URL, cveId: cli['cve-id'], out: cli.out});
    console.log(JSON.stringify({
      status: result.status,
      cve_id: result.target.cve_id,
      intent: result.live_intent.name,
      providers: result.provider_availability.listed_count,
      exact_cost_micro_test_usdc: result.unpaid_quote.exact_cost_micro_test_usdc,
      network: result.unpaid_quote.network,
      payment_attempted: result.safety.payment_attempted,
      output: path.resolve(cli.out),
    }, null, 2));
    process.exitCode = result.status === 'READY_FOR_OWNER_APPROVAL_ONLY' ? 0 : 2;
  } catch (error) {
    console.error(`Mission 14 live preflight failed closed: ${error.message}`);
    process.exitCode = 2;
  }
}
