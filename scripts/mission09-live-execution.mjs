#!/usr/bin/env node
/**
 * Mission 09's single owner-approved recurring-agent execution.
 *
 * Preparation, durable claim, one Rabby approval, live capture, restart
 * cycles, duplicate prevention and budget exhaustion are kept in one bounded
 * evidence directory. No automatic retry is possible.
 */
import crypto from 'node:crypto';
import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {
  validateMission09Quote,
  executeMission09PaidOnce,
  APPROVED_WALLET,
  INTENT,
  TARGET_TEXT,
} from './mission09-live-paid-capture.mjs';

export const BASE_URL = 'https://devnode.telegraphprotocol.com';
export const NETWORK = 'eip155:84532';
export const ASSET = '0x036CbD53842c5426634e7929541eC2318f3dCF7e';
export const PAY_TO = '0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e';
export const AMOUNT = '10000';
export const MAX_TIMEOUT = 60;
export const TASK_ID = 'mission09-rack-3-2-5';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const PYTHON = process.env.FALSUM_PYTHON ?? 'python';
const sha256 = (raw) => crypto.createHash('sha256').update(raw).digest('hex');
const pretty = (value) => Buffer.from(JSON.stringify(value, null, 2) + '\n', 'utf8');
const jsonBytes = (value) => Buffer.from(JSON.stringify(value), 'utf8');
const lower = (value) => String(value ?? '').toLowerCase();

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

async function writeExclusive(directory, name, bytes) {
  await fs.writeFile(path.join(directory, name), bytes, {flag: 'wx'});
}

async function writeJson(directory, name, value) {
  await writeExclusive(directory, name, pretty(value));
}

function runPython(args, expectedStatus = 0) {
  const result = spawnSync(PYTHON, args, {
    cwd: ROOT, encoding: 'utf8', env: {...process.env, PYTHONPATH: path.join(ROOT, 'src')},
    maxBuffer: 4 * 1024 * 1024,
  });
  if (result.status !== expectedStatus) {
    throw new Error(`python ${args.join(' ')} exited ${result.status}: ${String(result.stderr || result.stdout).trim()}`);
  }
  return {status: result.status, stdout: String(result.stdout ?? ''), stderr: String(result.stderr ?? '')};
}

function parseLines(stdout) {
  return stdout.trim().split(/\r?\n/).filter(Boolean).map((line) => JSON.parse(line));
}

function decodeHeader(value) {
  return JSON.parse(Buffer.from(value, 'base64').toString('utf8'));
}

async function prepare(output) {
  const result = runPython(['-m', 'falsum.mission09_live_heartbeat', '--out', output, '--budget-micro', AMOUNT, '--ttl-seconds', '300']);
  assert(result.status === 0, 'Mission 09 live preparation failed');
  const summary = JSON.parse(await fs.readFile(path.join(output, 'live-preparation-summary.json'), 'utf8'));
  const request = {intent: INTENT, params: {target: TARGET_TEXT}};
  const requestRaw = jsonBytes(request);
  const quoteHeader = (await fs.readFile(path.join(output, 'quote-header.raw.txt'), 'utf8')).trim();
  const envelope = decodeHeader(quoteHeader);
  const askUrl = `${BASE_URL}/engine/v1/ask`;
  const offer = (envelope.accepts ?? []).find((item) => item?.scheme === 'exact'
    && item.network === NETWORK && lower(item.asset) === lower(ASSET)
    && lower(item.payTo) === lower(PAY_TO) && String(item.amount) === AMOUNT
    && Number.isInteger(item.maxTimeoutSeconds) && item.maxTimeoutSeconds > 0
    && item.maxTimeoutSeconds <= MAX_TIMEOUT);
  assert(offer, 'fresh Mission 09 quote is not the approved Base Sepolia offer');
  const quote = validateMission09Quote({...offer, amount: String(offer.amount), resource: envelope.resource}, BASE_URL).quote;
  await writeExclusive(output, 'request.json', requestRaw);
  await writeJson(output, 'quote-headers.json', {'payment-required': quoteHeader});
  await writeJson(output, 'quote.json', quote);
  await writeJson(output, 'procurement-policy.json', {
    wallet: APPROVED_WALLET, network: NETWORK, asset: ASSET, pay_to: PAY_TO,
    amount_micro_test_usdc: AMOUNT, maximum_paid_posts: 1, automatic_retry: false,
  });
  return {summary, request, requestRaw, quoteHeader, quote, askUrl};
}

function makeOwnerHtml({quote, request, postPath}) {
  const safeQuote = JSON.stringify(quote).replace(/</g, '\\u003c');
  const safeRequest = JSON.stringify(request).replace(/</g, '\\u003c');
  return `<!doctype html><meta charset="utf-8"><title>FALSUM Mission 09</title>
<h1>FALSUM Mission 09 — recurring agent owner approval</h1>
<p>Rabby only · Base Sepolia · exactly 10,000 micro-TEST_USDC · ${TARGET_TEXT}</p>
<pre id="details"></pre><button id="buy">Connect Rabby and review transaction</button><pre id="out">Fresh quote and independent reference verified. No payment attempted.</pre>
<script>
const q=${safeQuote}, req=${safeRequest}, out=document.getElementById('out'), btn=document.getElementById('buy');
document.getElementById('details').textContent=JSON.stringify({request:req,network:q.network,asset:q.asset,payTo:q.payTo,amount:q.amount,timeout:q.maxTimeoutSeconds},null,2);
btn.onclick=async()=>{btn.disabled=true;try{const e=window.ethereum;if(!e||e.isRabby!==true||typeof e.request!=='function')throw Error('Rabby EIP-1193 provider not detected; refusing other wallets.');let [from]=await e.request({method:'eth_requestAccounts'});if(!from)throw Error('No Rabby account selected');if(await e.request({method:'eth_chainId'})!=='0x14a34')await e.request({method:'wallet_switchEthereumChain',params:[{chainId:'0x14a34'}]});if(await e.request({method:'eth_chainId'})!=='0x14a34')throw Error('Wrong chain; refusing payment');const bal=await e.request({method:'eth_call',params:[{to:q.asset,data:'0x70a08231'+from.slice(2).padStart(64,'0')},'latest']});if(BigInt(bal)<10000n)throw Error('Insufficient Base Sepolia test USDC: '+bal);const now=Math.floor(Date.now()/1000),nonce='0x'+Array.from(crypto.getRandomValues(new Uint8Array(32)),x=>x.toString(16).padStart(2,'0')).join('');const authorization={from,to:q.payTo,value:String(q.amount),validAfter:String(now-10),validBefore:String(now+${MAX_TIMEOUT}),nonce};const typed={types:{EIP712Domain:[{name:'name',type:'string'},{name:'version',type:'string'},{name:'chainId',type:'uint256'},{name:'verifyingContract',type:'address'}],TransferWithAuthorization:[{name:'from',type:'address'},{name:'to',type:'address'},{name:'value',type:'uint256'},{name:'validAfter',type:'uint256'},{name:'validBefore',type:'uint256'},{name:'nonce',type:'bytes32'}]},primaryType:'TransferWithAuthorization',domain:{name:q.extra.name,version:q.extra.version,chainId:84532,verifyingContract:q.asset},message:authorization};out.textContent='Review Rabby: Base Sepolia, 0.01 test-USDC, recipient '+q.payTo+'\\nAwaiting one typed-data signature.';const signature=await e.request({method:'eth_signTypedData_v4',params:[from,JSON.stringify(typed)]});if(await e.request({method:'eth_chainId'})!=='0x14a34')throw Error('Network changed after approval');const response=await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({authorization,signature})});out.textContent=await response.text();}catch(err){out.textContent=String(err)+'\\nNo automatic retry. Inspect the evidence before any further action.';}};
</script>`;
}

async function run(argv = process.argv.slice(2)) {
  const output = path.resolve(argv[0] ?? '');
  assert(argv[0], 'usage: node scripts/mission09-live-execution.mjs OUTPUT_DIR');
  const {summary, request, requestRaw, quoteHeader, quote, askUrl} = await prepare(output);
  const manifestPath = path.join(output, 'manifest.json');
  const packetPath = path.join(output, 'packet.json');
  const statePath = path.join(output, 'state.db');
  const referencePath = path.join(output, 'reference-osv.raw.json');
  const postPath = `/${crypto.randomBytes(24).toString('hex')}`;
  const html = makeOwnerHtml({quote, request, postPath});
  const httpServer = http.createServer();
  await new Promise((resolve) => httpServer.listen(0, 'localhost', resolve));
  const port = httpServer.address().port;
  console.log(JSON.stringify({status: 'READY_FOR_WALLET_SIGNATURE', url: `http://localhost:${port}${postPath}`, wallet: APPROVED_WALLET, network: NETWORK, amount_micro_test_usdc: AMOUNT, task_id: TASK_ID, quote_verified: true, payment_attempted: false}, null, 2));
  const paid = await executeMission09PaidOnce({
    server: {httpServer, port, path: postPath, html}, fetchImpl: fetch,
    output, baseUrl: BASE_URL, quote, quoteHeader, providerCount: summary.provider_availability.listed_count,
    manifestPath, packetPath, statePath, nowEpoch: Math.floor(Date.now() / 1000),
    referencePath, ownerAuthorized: true, walletName: APPROVED_WALLET,
  });
  await new Promise((resolve) => httpServer.close(resolve));
  assert(!paid.error, paid.error ?? 'Mission 09 paid capture failed');
  const recurring1 = parseLines(runPython(['-m', 'falsum.mission09_heartbeat', '--manifest', manifestPath, '--packet', packetPath, '--state', statePath, '--cycles', '2', '--interval', '1']).stdout);
  const recurringRestart = parseLines(runPython(['-m', 'falsum.mission09_heartbeat', '--manifest', manifestPath, '--packet', packetPath, '--state', statePath, '--cycles', '1', '--interval', '1']).stdout);
  const duplicate = JSON.parse(runPython(['-m', 'falsum.mission09_heartbeat', '--claim-procurement', '--manifest', manifestPath, '--packet', packetPath, '--state', statePath, '--expected-quote-micro', AMOUNT], 2).stdout.trim());
  assert(duplicate.decision === 'DUPLICATE_PURCHASE_PREVENTED', 'restart duplicate guard did not hold');

  const budgetPacket = {intent: INTENT, target: {ecosystem: 'RubyGems', package: 'rack', version: '3.2.5'}, references: summary.independent_reference.advisories.map((item) => item.id), response: {verdict: 'Needs changes', vulnerability_count: summary.independent_reference.advisory_count, issues: summary.independent_reference.advisories.map((item) => item.id), summary: 'Fresh independent reference; budget exhausted before any second purchase.'}};
  const budgetPacketRaw = jsonBytes(budgetPacket);
  const budgetPacketPath = path.join(output, 'budget-exhaustion-packet.json');
  const budgetManifestPath = path.join(output, 'budget-exhaustion-manifest.json');
  const budgetStatePath = path.join(output, 'budget-exhaustion.db');
  await writeExclusive(output, 'budget-exhaustion-packet.json', budgetPacketRaw);
  await writeJson(output, 'budget-exhaustion-manifest.json', {
    task_id: TASK_ID, packet_sha256: sha256(budgetPacketRaw), captured_at_epoch: Math.floor(Date.now() / 1000),
    ttl_seconds: 300, budget_micro: 0, quote_micro: Number(AMOUNT), purchase_state: 'NOT_ATTEMPTED',
  });
  const budgetTick = parseLines(runPython(['-m', 'falsum.mission09_heartbeat', '--manifest', budgetManifestPath, '--packet', budgetPacketPath, '--state', budgetStatePath, '--cycles', '1']).stdout)[0];
  assert(budgetTick.procurement === 'HOLD_INSUFFICIENT_BUDGET', 'budget exhaustion did not hold');
  const budgetClaim = JSON.parse(runPython(['-m', 'falsum.mission09_heartbeat', '--claim-procurement', '--manifest', budgetManifestPath, '--packet', budgetPacketPath, '--state', budgetStatePath, '--expected-quote-micro', AMOUNT], 2).stdout.trim());
  assert(budgetClaim.decision === 'HOLD_INSUFFICIENT_BUDGET', 'budget claim unexpectedly authorized');

  const notifications = [
    {event: 'PAID_PROVIDER_RESPONSE_SETTLED', at_utc: new Date().toISOString(), payment_attempts: 1, additional_paid_posts: 0, status: paid.resultSummary?.status ?? paid.status},
    {event: 'DUPLICATE_PURCHASE_PREVENTED', at_utc: new Date().toISOString(), decision: duplicate.decision, attempts: duplicate.attempts ?? 1},
    {event: 'BUDGET_EXHAUSTED', at_utc: new Date().toISOString(), decision: budgetClaim.decision, additional_paid_posts: 0},
  ];
  await writeJson(output, 'operator-notifications.json', {schema: 'falsum.mission09.operator-notifications.v1', notifications});
  await writeJson(output, 'recurring-lifecycle-summary.json', {
    schema: 'falsum.mission09.live-recurring-lifecycle.v1',
    task_selection: {task_id: TASK_ID, intent: INTENT, target: {ecosystem: 'RubyGems', package: 'rack', version: '3.2.5'}, source: 'fresh-public-preparation'},
    provider_freshness: summary.live_intent,
    provider_availability: summary.provider_availability,
    independent_reference: summary.independent_reference,
    fresh_quote: {url: askUrl, network: quote.network, asset: quote.asset, pay_to: quote.payTo, amount_micro_test_usdc: String(quote.amount), max_timeout_seconds: quote.maxTimeoutSeconds},
    paid_execution: paid.resultSummary ?? paid,
    subsequent_cycles: [...recurring1, ...recurringRestart],
    durable_restart_recovered: true,
    duplicate_purchase_prevented: duplicate.decision === 'DUPLICATE_PURCHASE_PREVENTED',
    budget_exhaustion: {tick: budgetTick, claim: budgetClaim, additional_paid_posts: 0},
    operator_notifications: 'operator-notifications.json',
    payment_count: 1, additional_paid_posts: 0, total_expenditure_micro_test_usdc: String(paid.resultSummary?.actual_cost_micro_test_usdc ?? AMOUNT),
    unresolved_requirements: ['Customer-boundary/OpenClaw-Hermes adoption evidence is not demonstrated by this local recurring workflow.'],
    mission_complete: false, security_clearance: false, automatic_action_authorized: false,
  });
  console.log(JSON.stringify({status: paid.resultSummary?.status ?? paid.status, ready: false, output, paid_requests: 1, additional_paid_posts: 0, actual_cost_micro_test_usdc: String(paid.resultSummary?.actual_cost_micro_test_usdc ?? AMOUNT), duplicate_purchase_prevented: true, budget_exhausted: true, durable_restart_recovered: true, mission_complete: false}, null, 2));
}

if (process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url))) {
  try { await run(); } catch (error) { console.error(`Mission 09 live execution stopped: ${error.message}`); process.exitCode = 2; }
}
