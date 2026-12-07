#!/usr/bin/env node
/**
 * Mission 01 paid-path adapter.
 *
 * The adapter is intentionally closed by default.  If a later owner action
 * authorizes one testnet purchase, it reuses the hardened shared Rabby/x402
 * boundary and the durable Mission 09 procurement claim.  This file does not
 * access a wallet or make a payment during preparation.
 */
import fs from 'node:fs/promises';
import crypto from 'node:crypto';
import {spawnSync} from 'node:child_process';
import fsSync from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
import {
  ASK_PATH,
  DEFAULT_BASE_URL,
  EXPECTED_ASSET,
  EXPECTED_AMOUNT_MICRO,
  EXPECTED_NETWORK,
  MAX_TIMEOUT_SECONDS,
  postPaidOnce,
} from './mission14-live-paid-capture.mjs';
import {claimProcurement} from './mission09-live-paid-capture.mjs';

export const INTENT = 'TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL';
export const TARGET_TEXT = 'USDC on Solana at mint EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v';
export const TARGET = {
  name: 'USDC', symbol: 'USDC', network: 'solana-mainnet',
  mint: 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v',
};
export const TASK_ID = 'mission01-usdc-solana-token-supply';
export const APPROVED_WALLET = 'Rabby';
export const RESULT_SCHEMA = 'falsum.mission01.paid-result.v1';
export const CAPTURE_SCHEMA = 'falsum.mission01.paid-capture.v1';
export const PREPARATION_INVENTORY = 'preparation-inventory.json';

const repoRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const request = {intent: INTENT, params: {token: TARGET_TEXT}};
const requestRaw = Buffer.from(JSON.stringify(request), 'utf8');

function assert(condition, message) {
  if (!condition) throw new Error(message);
}

function lower(value) { return String(value ?? '').toLowerCase(); }

export function validateMission01Quote(quote, baseUrl = DEFAULT_BASE_URL) {
  const askUrl = `${baseUrl.replace(/\/$/, '')}${ASK_PATH}`;
  assert(quote && typeof quote === 'object', 'Mission 01 quote is required');
  assert(quote.scheme === 'exact', 'Mission 01 requires an exact x402 offer');
  assert(quote.network === EXPECTED_NETWORK, 'Mission 01 requires Base Sepolia');
  assert(lower(quote.asset) === lower(EXPECTED_ASSET), 'Mission 01 asset changed');
  assert(lower(quote.payTo) === '0xc0a3fb6d3f1f4b54617d29ffbda4663af5f96e2e', 'Mission 01 payee changed');
  assert(String(quote.amount) === EXPECTED_AMOUNT_MICRO, 'Mission 01 quote exceeds the approved cap');
  assert(Number.isInteger(quote.maxTimeoutSeconds) && quote.maxTimeoutSeconds > 0
    && quote.maxTimeoutSeconds <= MAX_TIMEOUT_SECONDS, 'Mission 01 quote timeout exceeds the cap');
  assert(quote.resource?.url === askUrl, 'Mission 01 quote resource does not bind to the ask endpoint');
  return {askUrl, quote: {...quote, amount: String(quote.amount)}};
}

/** Verify every immutable inventory entry; the SQLite database is intentionally mutable. */
function validatePreparationInventorySync(output, quoteHeader) {
  const inventory = JSON.parse(fsSync.readFileSync(path.join(output, PREPARATION_INVENTORY), 'utf8'));
  assert(inventory.schema === 'falsum.mission01.preparation-file-inventory.v1', 'Mission 01 preparation inventory schema mismatch');
  assert(Array.isArray(inventory.files) && inventory.files.length > 0, 'Mission 01 preparation inventory is empty');
  const names = new Set();
  for (const row of inventory.files) {
    assert(typeof row.name === 'string' && /^[A-Za-z0-9_.-]+$/.test(row.name) && row.name !== '.' && row.name !== '..' && !names.has(row.name), 'Invalid preparation inventory entry');
    names.add(row.name);
    const file = path.join(output, row.name);
    assert(fsSync.lstatSync(file).isFile(), 'Preparation entry is not a regular file');
    if (row.name === 'state.db') continue;
    const raw = fsSync.readFileSync(file);
    assert(raw.length === row.bytes && crypto.createHash('sha256').update(raw).digest('hex') === row.sha256, 'Preparation artifact mismatch: '+row.name);
  }
  for (const required of ['request.json','quote-headers.json','quote.json','quote-summary.json','manifest.json','packet.json','state.db']) {
    assert(names.has(required), 'Mission 01 preparation inventory missing '+required);
  }
  assert(fsSync.readFileSync(path.join(output,'request.json')).equals(requestRaw), 'Exact request mismatch');
  if (quoteHeader !== undefined) {
    const captured = JSON.parse(fsSync.readFileSync(path.join(output,'quote-headers.json'),'utf8'));
    assert(captured['payment-required'] === quoteHeader, 'Quote header mismatch');
  }
  return inventory;
}
export async function validatePreparationInventory(output) {
  return validatePreparationInventorySync(output);
}

function evaluateSupply(output, responsePath) {
  const result = spawnSync(process.env.FALSUM_PYTHON ?? 'python',
    ['-m','falsum.mission01_supply_evaluator','--response',responsePath,'--preparation',path.resolve(output)],
    {cwd:repoRoot,encoding:'utf8',env:{...process.env,PYTHONPATH:path.join(repoRoot,'src')},maxBuffer:4*1024*1024});
  assert(result.status === 0, 'Mission 01 supply evaluator failed');
  return JSON.parse(result.stdout);
}

export async function executeMission01PaidOnce({
  server,
  fetchImpl,
  output,
  baseUrl = DEFAULT_BASE_URL,
  quote,
  quoteHeader,
  providerCount = null,
  startedAt = new Date().toISOString(),
  manifestPath = path.join(output, 'manifest.json'),
  packetPath = path.join(output, 'packet.json'),
  statePath = path.join(output, 'state.db'),
  nowEpoch,
  ownerAuthorized = false,
  walletName = APPROVED_WALLET,
  claimProcurementImpl = claimProcurement,
  preSigningClaimImpl,
  evaluateImpl,
  rpcImpl,
}) {
  const validated = validateMission01Quote(quote, baseUrl);
  // Keep this synchronous so the single-attempt HTTP handler is installed
  // before a caller can submit a wallet authorization.
  validatePreparationInventorySync(output, quoteHeader);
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
  assert(typeof fetchImpl === 'function', 'Mission 01 fetch implementation missing before procurement claim');
  assert(walletName === APPROVED_WALLET, 'Only the approved Rabby wallet may be used');
  assert(typeof claimProcurementImpl === 'function', 'persistent procurement claim is required');
  let preSigningClaim = null;
  if (preSigningClaimImpl !== undefined) {
    assert(typeof preSigningClaimImpl === 'function', 'pre-signing procurement claim is required');
    preSigningClaim = await preSigningClaimImpl({
      manifestPath, packetPath, statePath, nowEpoch,
      expectedQuoteMicro: Number(EXPECTED_AMOUNT_MICRO),
    });
    assert(preSigningClaim?.claimed === true, 'pre-signing procurement claim was not created');
  }
  const result = await postPaidOnce({
    server,
    fetchImpl,
    requestRaw: Buffer.from(requestRaw),
    request,
    quote: validated.quote,
    output,
    baseUrl: baseUrl.replace(/\/$/, ''),
    schema: {responseField: {description: 'Current total supply in whole tokens; reference remains independent.'}},
    providerCount,
    quoteHeader,
    startedAt,
    evaluateImpl: evaluateImpl ?? (({responsePath}) => evaluateSupply(output,responsePath)),
    rpcImpl,
    intentName: INTENT,
    resultSchema: RESULT_SCHEMA,
    captureSchema: CAPTURE_SCHEMA,
    scoreResponseImpl: (value) => value,
    beforePaidPost: async () => preSigningClaim ?? claimProcurementImpl({
      manifestPath, packetPath, statePath, nowEpoch,
      expectedQuoteMicro: Number(EXPECTED_AMOUNT_MICRO),
    }),
  });
  return result;
}

export function ownerApprovalBoundary({quote, baseUrl = DEFAULT_BASE_URL}) {
  const validated = validateMission01Quote(quote, baseUrl);
  return {
    status: 'OWNER_APPROVAL_REQUIRED', wallet: APPROVED_WALLET,
    intent: INTENT, target: TARGET_TEXT, network: EXPECTED_NETWORK,
    resource_url: validated.askUrl, amount_micro_test_usdc: EXPECTED_AMOUNT_MICRO,
    max_timeout_seconds: MAX_TIMEOUT_SECONDS, no_payment_attempted: true,
  };
}
