#!/usr/bin/env node
/**
 * Mission 09 paid-path adapter.
 *
 * It supplies the exact SECURITY_REVIEW_GENERAL request and the approved Base
 * Sepolia offer to the hardened shared capture boundary.  The owner gate is
 * closed by default.  When a later owner action opens it, the caller must
 * identify Rabby and the durable heartbeat claim runs immediately before the
 * shared boundary's first upstream paid POST.
 */
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {
  ASK_PATH,
  DEFAULT_BASE_URL,
  EXPECTED_ASSET,
  EXPECTED_AMOUNT_MICRO,
  EXPECTED_NETWORK,
  EXPECTED_PAY_TO,
  MAX_TIMEOUT_SECONDS,
  postPaidOnce,
} from './mission14-live-paid-capture.mjs';

export const INTENT = 'SECURITY_REVIEW_GENERAL';
export const TARGET_TEXT = 'RubyGems:rack@3.2.5';
export const TARGET = {ecosystem: 'RubyGems', package: 'rack', version: '3.2.5'};
export const TASK_ID = 'mission09-rack-3-2-5';
export const APPROVED_WALLET = 'Rabby';
export const RESULT_SCHEMA = 'falsum.mission09.paid-result.v1';
export const CAPTURE_SCHEMA = 'falsum.mission09.paid-capture.v1';
export const DEFAULT_REFERENCE_PATH = 'work/mission09-live-capture-20261205/reference-osv.raw.json';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const request = {intent: INTENT, params: {target: TARGET_TEXT}};
const requestRaw = Buffer.from(JSON.stringify(request), 'utf8');

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function runPython(args, label) {
  const result = spawnSync(process.env.FALSUM_PYTHON ?? 'python', args, {
    cwd: repoRoot,
    encoding: 'utf8',
    env: {...process.env, PYTHONPATH: path.join(repoRoot, 'src')},
    maxBuffer: 4 * 1024 * 1024,
  });
  if (result.status !== 0) {
    throw new Error(`${label} failed: ${String(result.stderr || result.stdout).trim()}`);
  }
  try {
    return JSON.parse(result.stdout);
  } catch {
    throw new Error(`${label} returned invalid JSON`);
  }
}

export function validateMission09Quote(quote, baseUrl = DEFAULT_BASE_URL) {
  const askUrl = `${baseUrl.replace(/\/$/, '')}${ASK_PATH}`;
  assert(quote && typeof quote === 'object', 'Mission 09 quote is required');
  assert(quote.scheme === 'exact', 'Mission 09 requires an exact x402 offer');
  assert(quote.network === EXPECTED_NETWORK, 'Mission 09 requires Base Sepolia');
  assert(String(quote.asset).toLowerCase() === EXPECTED_ASSET.toLowerCase(), 'Mission 09 asset changed');
  assert(String(quote.payTo).toLowerCase() === EXPECTED_PAY_TO.toLowerCase(), 'Mission 09 payee changed');
  assert(String(quote.amount) === EXPECTED_AMOUNT_MICRO, 'Mission 09 quote exceeds the approved cap');
  assert(Number.isInteger(quote.maxTimeoutSeconds) && quote.maxTimeoutSeconds > 0
    && quote.maxTimeoutSeconds <= MAX_TIMEOUT_SECONDS, 'Mission 09 quote timeout exceeds the cap');
  assert(quote.resource?.url === askUrl, 'Mission 09 quote resource does not bind to the ask endpoint');
  return {askUrl, quote: {...quote, amount: String(quote.amount)}};
}

export function claimProcurement({manifestPath, packetPath, statePath, nowEpoch,
  expectedQuoteMicro = Number(EXPECTED_AMOUNT_MICRO)}) {
  assert(manifestPath && packetPath && statePath, 'persistent heartbeat paths are required');
  const args = ['-m', 'falsum.mission09_heartbeat', '--claim-procurement',
    '--manifest', path.resolve(manifestPath), '--packet', path.resolve(packetPath),
    '--state', path.resolve(statePath), '--expected-quote-micro', String(expectedQuoteMicro)];
  if (nowEpoch !== undefined) args.push('--now', String(nowEpoch));
  const result = runPython(args, 'persistent procurement claim');
  if (result.claimed !== true) {
    const error = new Error(result.decision ?? 'PROCUREMENT_CLAIM_REFUSED');
    error.decision = result.decision;
    error.claim = result;
    throw error;
  }
  return result;
}

export function dependencySecurityEvaluation({responsePath, referencePath,
  target = TARGET}) {
  return runPython(['-m', 'falsum.mission09_dependency_evaluator',
    '--response', path.resolve(responsePath), '--reference', path.resolve(referencePath),
    '--target', JSON.stringify(target)], 'Mission 09 dependency-security evaluation');
}

export function mission09Request() {
  return {request: {...request, params: {...request.params}}, requestRaw: Buffer.from(requestRaw)};
}

export async function executeMission09PaidOnce({
  server,
  fetchImpl,
  output,
  baseUrl = DEFAULT_BASE_URL,
  quote,
  quoteHeader,
  providerCount = null,
  startedAt = new Date().toISOString(),
  manifestPath,
  packetPath,
  statePath,
  nowEpoch,
  referencePath: suppliedReferencePath,
  ownerAuthorized = false,
  walletName = APPROVED_WALLET,
  claimProcurementImpl = claimProcurement,
  evaluateImpl,
  rpcImpl,
}) {
  const validated = validateMission09Quote(quote, baseUrl);
  if (!ownerAuthorized) {
    return {
      schema: RESULT_SCHEMA,
      status: 'READY_FOR_OWNER_APPROVAL',
      intent: INTENT,
      target: TARGET,
      quote: {network: quote.network, amount_micro_test_usdc: String(quote.amount), resource_url: validated.askUrl},
      approved_wallet: APPROVED_WALLET,
      payment_attempted: false,
      payment_authorized: false,
      persistent_claim_created: false,
      owner_approval_required: true,
    };
  }
  assert(walletName === APPROVED_WALLET, 'Only the approved Rabby wallet may be used');
  assert(typeof claimProcurementImpl === 'function', 'persistent procurement claim is required');
  const referencePath = path.resolve(suppliedReferencePath ?? process.env.MISSION09_REFERENCE_PATH ?? DEFAULT_REFERENCE_PATH);
  const evaluator = evaluateImpl ?? (({responsePath}) => dependencySecurityEvaluation({responsePath, referencePath}));
  const {request: exactRequest, requestRaw: exactRequestRaw} = mission09Request();
  const result = await postPaidOnce({
    server,
    fetchImpl,
    requestRaw: exactRequestRaw,
    request: exactRequest,
    quote: validated.quote,
    output,
    baseUrl: baseUrl.replace(/\/$/, ''),
    schema: {responseField: {description: 'Live dependency-security response; completeness remains unverified.'}},
    providerCount,
    quoteHeader,
    startedAt,
    evaluateImpl: evaluator,
    scoreResponseImpl: (value) => value,
    rpcImpl,
    intentName: INTENT,
    resultSchema: RESULT_SCHEMA,
    captureSchema: CAPTURE_SCHEMA,
    referencePath,
    beforePaidPost: async () => claimProcurementImpl({
      manifestPath, packetPath, statePath, nowEpoch,
      expectedQuoteMicro: Number(EXPECTED_AMOUNT_MICRO),
    }),
  });
  return result;
}

export function ownerApprovalBoundary({quote, baseUrl = DEFAULT_BASE_URL}) {
  const validated = validateMission09Quote(quote, baseUrl);
  return {
    status: 'OWNER_APPROVAL_REQUIRED',
    wallet: APPROVED_WALLET,
    intent: INTENT,
    target: TARGET_TEXT,
    network: EXPECTED_NETWORK,
    resource_url: validated.askUrl,
    amount_micro_test_usdc: EXPECTED_AMOUNT_MICRO,
    max_timeout_seconds: MAX_TIMEOUT_SECONDS,
    no_payment_attempted: true,
  };
}
