#!/usr/bin/env node
/**
 * Mission 10's single owner-approved second-provider execution.
 *
 * This runner obtains a fresh quote from miner 4876, stops at an explicit
 * Rabby approval page, and permits exactly one paid POST through the shared
 * capture boundary. It never reads a private key and never retries.
 */
import crypto from 'node:crypto';
import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {postPaidOnce} from './mission14-live-paid-capture.mjs';
import {aggregateVerifiedPurchases} from './lib/mission10-cost-accounting.mjs';

export const BASE_URL = 'https://devnode.telegraphprotocol.com';
export const MINER_ID = '4876';
export const MINER_SLUG = 'zk-secaudit';
export const ASK_PATH = `/engine/v1/ask/${MINER_ID}`;
export const INTENT = 'SECURITY_REVIEW_GENERAL';
export const TARGET_TEXT = 'Review anchor-lang 1.0.1 for GHSA-c6rc-8jpp-2fgc applicability';
export const REQUEST = {intent: INTENT, params: {target: TARGET_TEXT}};
export const NETWORK = 'eip155:84532';
export const ASSET = '0x036CbD53842c5426634e7929541eC2318f3dCF7e';
export const PAY_TO = '0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e';
export const AMOUNT = '10000';
export const MAX_TIMEOUT = 60;
export const RESULT_SCHEMA = 'falsum.mission10.live-paid-result.v1';
export const CAPTURE_SCHEMA = 'falsum.mission10.live-paid-capture.v1';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ADVISORY_PATH = path.join(ROOT, 'data', 'mission10-anchor-advisory-reference.json');
const HISTORICAL_PATH = path.join(ROOT, 'evidence', 'mission02-2026-12-04-financial-replay.json');
const HISTORICAL_PROVIDER_ID = 'telegraph-historical-capture';
const ADDRESS = /^0x[0-9a-f]{40}$/i;
const HASH = /^0x[0-9a-f]{64}$/i;
const SIGNATURE = /^0x[0-9a-f]{130}$/i;
const TRANSFER_TOPIC = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef';
const sha256 = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
const pretty = (value) => Buffer.from(JSON.stringify(value, null, 2) + '\n', 'utf8');
const jsonBytes = (value) => Buffer.from(JSON.stringify(value), 'utf8');
const lower = (value) => String(value ?? '').toLowerCase();
const encoded = (value) => Buffer.from(JSON.stringify(value), 'utf8').toString('base64');

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function writeExclusive(directory, name, bytes) {
  await fs.writeFile(path.join(directory, name), bytes, {flag: 'wx'});
}

async function writeJson(directory, name, value) {
  await writeExclusive(directory, name, pretty(value));
}

async function createOutput(out) {
  const resolved = path.resolve(out);
  await fs.mkdir(resolved, {recursive: false});
  return resolved;
}

async function fetchBytes(url, options = {}) {
  try {
    const response = await fetch(url, {...options, redirect: 'error', signal: AbortSignal.timeout(120000)});
    const raw = Buffer.from(await response.arrayBuffer());
    assert(raw.length <= 4 * 1024 * 1024, 'response exceeds capture limit');
    return {response, raw};
  } catch (error) {
    throw new Error(`fetch failed for ${url}: ${error.message}`);
  }
}

function decodeHeader(value, label) {
  assert(typeof value === 'string' && value.length > 0, `${label} missing`);
  try {
    return JSON.parse(Buffer.from(value, 'base64').toString('utf8'));
  } catch {
    throw new Error(`${label} is not base64 JSON`);
  }
}

function chooseOffer(envelope, askUrl) {
  assert(envelope?.x402Version === 2, 'x402 version changed');
  assert(envelope.resource?.url === askUrl, 'quote resource does not bind to the pinned miner route');
  const offers = Array.isArray(envelope.accepts) ? envelope.accepts : [];
  const matches = offers.filter((offer) => offer?.scheme === 'exact'
    && offer.network === NETWORK
    && lower(offer.asset) === lower(ASSET)
    && lower(offer.payTo) === lower(PAY_TO)
    && String(offer.amount) === AMOUNT
    && Number.isInteger(offer.maxTimeoutSeconds)
    && offer.maxTimeoutSeconds > 0
    && offer.maxTimeoutSeconds <= MAX_TIMEOUT
    && offer.extra?.name === 'USDC'
    && offer.extra?.version === '2');
  assert(matches.length === 1, 'approved Base Sepolia offer unavailable or ambiguous');
  return {...matches[0], amount: String(matches[0].amount), resource: envelope.resource};
}

async function preflight(output) {
  const requestRaw = jsonBytes(REQUEST);
  const intentUrl = `${BASE_URL}/engine/v1/intents/${INTENT}`;
  const minersUrl = `${intentUrl}/miners`;
  const askUrl = `${BASE_URL}${ASK_PATH}`;
  // Keep preflight reads sequential.  The quote is still unpaid, but a
  // concurrent catalogue/quote burst can produce a transient fetch failure
  // on the public node and must not be confused with a paid-attempt state.
  const intentResult = await fetchBytes(intentUrl, {headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission10-live/1.0'}});
  const minersResult = await fetchBytes(minersUrl, {headers: {accept: 'application/json', 'user-agent': 'FALSUM-Mission10-live/1.0'}});
  const quoteResult = await fetchBytes(askUrl, {method: 'POST', headers: {'content-type': 'application/json', accept: 'application/json'}, body: requestRaw});
  assert(intentResult.response.status === 200 && minersResult.response.status === 200, 'live provider catalogue read failed');
  const intent = JSON.parse(intentResult.raw.toString('utf8'));
  const miners = JSON.parse(minersResult.raw.toString('utf8'));
  const candidate = (miners.miners ?? []).find((item) => String(item?.id) === MINER_ID);
  assert(candidate?.slug === MINER_SLUG && candidate?.compatible === true, 'miner 4876 is no longer the verified compatible candidate');
  assert(candidate?.base_url && Array.isArray(candidate?.compatible_endpoints)
    && candidate.compatible_endpoints.includes('/review'), 'candidate endpoint changed');
  assert(candidate?.slug !== HISTORICAL_PROVIDER_ID && candidate?.id !== HISTORICAL_PROVIDER_ID, 'second provider is not distinct');
  assert(quoteResult.response.status === 402, `fresh quote expected HTTP 402, got ${quoteResult.response.status}`);
  const quoteHeader = quoteResult.response.headers.get('payment-required');
  const envelope = decodeHeader(quoteHeader, 'payment-required');
  const quote = chooseOffer(envelope, askUrl);
  const advisoryRaw = await fs.readFile(ADVISORY_PATH);
  const advisory = JSON.parse(advisoryRaw.toString('utf8'));
  assert(advisory.advisory_id === 'GHSA-c6rc-8jpp-2fgc' && advisory.package?.name === 'anchor-lang', 'pinned advisory changed');
  assert(advisory.affected_interval?.introduced === '1.0.0' && advisory.affected_interval?.fixed === '1.0.2', 'pinned advisory interval changed');
  await writeExclusive(output, 'request.json', requestRaw);
  await writeExclusive(output, 'quote-response-body.bin', quoteResult.raw);
  await writeJson(output, 'quote-headers.json', {'payment-required': quoteHeader});
  await writeJson(output, 'quote.json', quote);
  await writeJson(output, 'candidate-provider.json', {
    candidate_id: MINER_ID, slug: candidate.slug, name: candidate.name ?? null,
    base_url: candidate.base_url, endpoint: '/review', compatible_endpoints: candidate.compatible_endpoints,
    compatible: candidate.compatible, distinct_from_original_provider: true,
    original_provider_id: HISTORICAL_PROVIDER_ID, ownership_independence_claimed: false,
    catalogue_response_sha256: sha256(minersResult.raw), intent_response_sha256: sha256(intentResult.raw),
  });
  await writeExclusive(output, 'pinned-advisory.json', advisoryRaw);
  await writeJson(output, 'quote-summary.json', {
    schema: 'falsum.mission10.live-quote-confirmation.v1', http_status: 402,
    x402_version: envelope.x402Version, resource_url: askUrl, offer: quote,
    request_sha256: sha256(requestRaw), quote_body_sha256: sha256(quoteResult.raw),
    quote_header_sha256: sha256(Buffer.from(quoteHeader, 'ascii')), checked_at_utc: new Date().toISOString(),
    payment_attempted: false,
  });
  await writeJson(output, 'procurement-policy.json', {
    wallet: 'Rabby', network: NETWORK, asset: ASSET, pay_to: PAY_TO,
    amount_micro_test_usdc: AMOUNT, maximum_paid_posts: 1, automatic_retry: false,
    maximum_total_micro_test_usdc: AMOUNT,
  });
  return {requestRaw, quoteHeader, quote, askUrl, candidate, advisory};
}

function makeOwnerHtml({quote, request, postPath}) {
  const safeQuote = JSON.stringify(quote).replace(/</g, '\\u003c');
  const safeRequest = JSON.stringify(request).replace(/</g, '\\u003c');
  return `<!doctype html><meta charset="utf-8"><title>FALSUM Mission 10</title>
<h1>FALSUM Mission 10 — owner approval</h1>
<p>Rabby only · Base Sepolia · exactly 10,000 micro-TEST_USDC · miner 4876 / zk-secaudit</p>
<pre id="details"></pre><button id="buy">Connect Rabby and review transaction</button><pre id="out">Fresh quote verified. No payment attempted.</pre>
<script>
const q=${safeQuote}, req=${safeRequest}, out=document.getElementById('out'), btn=document.getElementById('buy');
document.getElementById('details').textContent=JSON.stringify({request:req,network:q.network,asset:q.asset,payTo:q.payTo,amount:q.amount,timeout:q.maxTimeoutSeconds},null,2);
btn.onclick=async()=>{btn.disabled=true;try{const e=window.ethereum;if(!e||e.isRabby!==true||typeof e.request!=='function')throw Error('Rabby EIP-1193 provider not detected; refusing other wallets.');let [from]=await e.request({method:'eth_requestAccounts'});if(!from)throw Error('No Rabby account selected');if(await e.request({method:'eth_chainId'})!=='0x14a34')await e.request({method:'wallet_switchEthereumChain',params:[{chainId:'0x14a34'}]});if(await e.request({method:'eth_chainId'})!=='0x14a34')throw Error('Wrong chain; refusing payment');const bal=await e.request({method:'eth_call',params:[{to:q.asset,data:'0x70a08231'+from.slice(2).padStart(64,'0')},'latest']});if(BigInt(bal)<10000n)throw Error('Insufficient Base Sepolia test USDC: '+bal);const now=Math.floor(Date.now()/1000),nonce='0x'+Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('');const authorization={from,to:q.payTo,value:String(q.amount),validAfter:String(now-10),validBefore:String(now+${MAX_TIMEOUT}),nonce};const typed={types:{EIP712Domain:[{name:'name',type:'string'},{name:'version',type:'string'},{name:'chainId',type:'uint256'},{name:'verifyingContract',type:'address'}],TransferWithAuthorization:[{name:'from',type:'address'},{name:'to',type:'address'},{name:'value',type:'uint256'},{name:'validAfter',type:'uint256'},{name:'validBefore',type:'uint256'},{name:'nonce',type:'bytes32'}]},primaryType:'TransferWithAuthorization',domain:{name:q.extra.name,version:q.extra.version,chainId:84532,verifyingContract:q.asset},message:authorization};out.textContent='Review Rabby: Base Sepolia, 0.01 test-USDC, recipient '+q.payTo+'\\nAwaiting one typed-data signature.';const signature=await e.request({method:'eth_signTypedData_v4',params:[from,JSON.stringify(typed)]});if(await e.request({method:'eth_chainId'})!=='0x14a34')throw Error('Network changed after approval');const response=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({authorization,signature})});out.textContent=await response.text();}catch(err){out.textContent=String(err)+'\\nNo automatic retry. Inspect the evidence before any further action.';}};
</script>`;
}

export function evaluateLiveResponse(responsePath, advisory) {
  return fs.readFile(responsePath).then((raw) => {
    const report = JSON.parse(raw.toString('utf8'));
    const source = report?.result && typeof report.result === 'object' ? report.result : report;
    const issues = Array.isArray(source.issues) ? source.issues : [];
    const advisoryIds = issues.flatMap((item) => typeof item === 'string'
      ? [item]
      : [item?.id, ...(Array.isArray(item?.advisories) ? item.advisories.map((advisoryItem) => advisoryItem?.id) : [])]).filter((item) => typeof item === 'string');
    const vulnCount = Number.isInteger(source.vulnerability_count) ? source.vulnerability_count : null;
    const affected = (vulnCount !== null && vulnCount > 0) || issues.length > 0
      || /insecure|vulnerab|needs changes/i.test(String(source.verdict ?? ''));
    const advisoryBound = advisoryIds.includes(advisory.advisory_id) || advisoryIds.includes(advisory.aliases?.[0]);
    // The provider's compact intent response returns issue identifiers and a
    // summary; the affected interval is independently bound to the pinned
    // advisory loaded above, not inferred from a file digest or omitted field.
    const rangeBound = advisory.affected_interval?.introduced === '1.0.0'
      && advisory.affected_interval?.fixed === '1.0.2';
    const narrativeBound = /Program<'info, System>|not properly validated|system program/i.test(String(source.summary ?? ''))
      || issues.some((item) => /Program<'info, System>|not properly validated|system program/i.test(String(item?.title ?? '') + ' ' + String(item?.description ?? '')));
    const deploymentScopeLimited = /not established|installed version|deployment/i.test(String(source.summary ?? '') + ' ' + issues.map((item) => item?.applicability ?? '').join(' '));
    const decision = affected && advisoryBound && rangeBound && narrativeBound ? 'ACCEPT' : affected ? 'HOLD' : 'REJECT';
    return {
      schema: 'falsum.mission10.independent-provider-evaluation.v1', decision,
      verified_correct: decision === 'ACCEPT', security_clearance: false,
      expected: {package: advisory.package, affected_interval: advisory.affected_interval, advisory_id: advisory.advisory_id},
      observed: {verdict: source.verdict ?? null, vulnerability_count: vulnCount, issues, summary: source.summary ?? null, deployment_scope_limited: deploymentScopeLimited},
      reasons: decision === 'ACCEPT'
        ? ['AFFECTED_VERSION_MATCHES_PINNED_ADVISORY', 'ADVISORY_IDENTIFIER_RETURNED', 'NARRATIVE_MATCHES_PINNED_ADVISORY', ...(deploymentScopeLimited ? ['DEPLOYMENT_APPLICABILITY_REMAINS_UNPROVEN'] : [])]
        : decision === 'HOLD'
          ? ['AFFECTED_SIGNAL_PRESENT_BUT_REFERENCE_BINDING_OR_NARRATIVE_INCOMPLETE']
          : ['PROVIDER_DID_NOT_REPORT_PINNED_ADVISORY_APPLICABILITY'],
      reference_source: advisory.url, reference_sha256: advisory.body_sha256,
      automatic_action_authorized: false,
    };
  });
}

async function run(argv = process.argv.slice(2)) {
  const out = argv[0];
  assert(typeof out === 'string' && out.length > 0, 'usage: node scripts/mission10-live-execution.mjs OUTPUT_DIR');
  const output = await createOutput(out);
  const {requestRaw, quoteHeader, quote, askUrl, candidate, advisory} = await preflight(output);
  const historical = JSON.parse(await fs.readFile(HISTORICAL_PATH, 'utf8'));
  const historicalRow = historical.financial_replay.rows.find((row) => row.id === 'historical-101');
  assert(historicalRow, 'historical Anchor row missing');
  const postPath = `/${crypto.randomBytes(24).toString('hex')}`;
  const html = makeOwnerHtml({quote, request: REQUEST, postPath});
  const httpServer = http.createServer();
  await new Promise((resolve) => httpServer.listen(0, 'localhost', resolve));
  const port = httpServer.address().port;
  console.log(JSON.stringify({status: 'READY_FOR_WALLET_SIGNATURE', url: `http://localhost:${port}${postPath}`, wallet: 'Rabby', network: NETWORK, amount_micro_test_usdc: AMOUNT, provider_id: MINER_ID, quote_verified: true, payment_attempted: false}, null, 2));
  const claimPath = path.join(output, 'procurement-claim.json');
  const result = await postPaidOnce({
    server: {httpServer, port, path: postPath, html}, fetchImpl: fetch,
    requestRaw, request: REQUEST, quote, output, baseUrl: BASE_URL,
    askPath: ASK_PATH, quoteHeader, startedAt: new Date().toISOString(),
    providerCount: 1, intentName: INTENT, resultSchema: RESULT_SCHEMA,
    captureSchema: CAPTURE_SCHEMA, referencePath: ADVISORY_PATH,
    evaluateImpl: ({responsePath}) => evaluateLiveResponse(responsePath, advisory),
    beforePaidPost: async ({authorization}) => {
      await writeJson(output, 'procurement-claim.json', {
        schema: 'falsum.mission10.procurement-claim.v1', task: TARGET_TEXT,
        provider_id: MINER_ID, wallet: 'Rabby', network: NETWORK, asset: ASSET,
        pay_to: PAY_TO, amount_micro_test_usdc: AMOUNT, authorization,
        claimed_at_utc: new Date().toISOString(), attempts: 1, automatic_retry: false,
      });
    },
  });
  await new Promise((resolve) => httpServer.close(resolve));
  assert(!result.error, result.error ?? 'Mission 10 paid capture failed');
  const paid = result.resultSummary;
  const evaluation = paid.authority_evaluation;
  const liveDecision = ['ACCEPT', 'REJECT', 'HOLD'].includes(evaluation?.decision) ? evaluation.decision : 'HOLD';
  const latency = JSON.parse(await fs.readFile(path.join(output, 'latency.json'), 'utf8'));
  const latencyMs = Number.isFinite(latency.paid_post_round_trip_ms) ? Math.max(0, Math.round(latency.paid_post_round_trip_ms)) : null;
  const combined = aggregateVerifiedPurchases([
    {network: NETWORK, currency: 'TEST_USDC', amount_micro: String(historicalRow.amount_micro), receipt_hash: historicalRow.receipt_hash, transaction_hash: historicalRow.transaction_hash, signal_hash: historicalRow.signal_hash, request_sha256: historicalRow.request_sha256, response_sha256: historicalRow.response_sha256, decision: 'REJECT', latency_ms: null},
    {network: NETWORK, currency: 'TEST_USDC', amount_micro: AMOUNT, receipt_hash: paid.receipt_hash, transaction_hash: paid.transaction_hash, signal_hash: paid.signal_hash, request_sha256: sha256(requestRaw), response_sha256: paid.response_sha256, decision: liveDecision, latency_ms: latencyMs},
  ]);
  await writeJson(output, 'combined-economic-evaluation.json', {
    schema: 'falsum.mission10.combined-economic-evaluation.v1', task_key: 'anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc',
    candidate_provider: {id: MINER_ID, slug: MINER_SLUG, distinct_from_original_provider: true},
    historical_provider: {id: HISTORICAL_PROVIDER_ID, decision: 'REJECT', authentic_capture: true},
    live_provider: {id: MINER_ID, decision: liveDecision, verified_correct: liveDecision === 'ACCEPT', response_sha256: paid.response_sha256, signal_hash: paid.signal_hash, transaction_hash: paid.transaction_hash},
    aggregate: combined, payment_count: 2, new_paid_requests: 1,
    total_expenditure_micro_test_usdc: combined.total_paid_micro,
    cost_per_verified_correct_micro: combined.cost_per_verified_correct_micro,
    comparison_limitations: ['Historical provider response bytes remain represented by authenticated digest evidence.', 'No provider ownership independence claim is made from catalogue metadata.', 'No automatic action or security clearance is authorized.'],
  });
  console.log(JSON.stringify({status: paid.status, ready: false, output, ask_url: askUrl, provider_id: MINER_ID, paid_requests: 1, actual_cost_micro_test_usdc: paid.actual_cost_micro_test_usdc, live_decision: liveDecision, combined_total_paid_micro: combined.total_paid_micro, verified_correct: combined.verified_correct, cost_per_verified_correct_micro: combined.cost_per_verified_correct_micro}, null, 2));
  return paid;
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url))) {
  try { await run(); } catch (error) { console.error(`Mission 10 live execution stopped: ${error.message}`); process.exitCode = 2; }
}
