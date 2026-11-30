import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { mkdirSync, writeFileSync } from "node:fs";

const PROOF_PAGE_URL = "https://steady.jdollar.site/proof";
const MAX_HTML_BYTES = 5 * 1024 * 1024;
const MAX_SCRIPT_COUNT = 40;
const MAX_SCRIPT_BYTES = 4 * 1024 * 1024;
const MAX_TOTAL_SCRIPT_BYTES = 20 * 1024 * 1024;
const MAX_LEDGER_BYTES = 10 * 1024 * 1024;
const EXCLUDED_API_HOSTS = new Set(["steady-miner-production.up.railway.app", "steady-bot-production.up.railway.app"]);
const SOLANA_RPC_URL = "https://api.mainnet-beta.solana.com";
const TX_SIGNATURE = "2Nkmhw9Hsn3yvEtJnKC4uPKg9UGh42XhgVdmSA3UCZ6W9PpARTYHjFx1ZoXq2CQjvfMWiTJEUeZNHtWLqbg3yhH3";
const EXPECTED_SLOT = 475692597;
const MAX_LEDGER_BYTES = 10 * 1024 * 1024;

export class ReplayError extends Error {
  constructor(code) { super(code); this.code = code; }

}

export function extractScriptUrls(html, pageUrl = PROOF_PAGE_URL) {
  const base = new URL(pageUrl);
  const urls = new Set();
  const tags = html.matchAll(/<script\b[^>]*\bsrc\s*=\s*(["'])(.*?)\1[^>]*>/gis);
  for (const match of tags) {
    const raw = match[2].replace(/&amp;/g, "&").trim();
    if (!raw) continue;
    let url;
    try { url = new URL(raw, base); } catch { continue; }
    if (url.protocol !== "https:" || url.origin !== base.origin ||
        !url.pathname.startsWith("/_next/static/") || !url.pathname.endsWith(".js")) continue;
    url.hash = "";
    urls.add(url.href);
  }
  if (urls.size === 0) throw new ReplayError("STEADY_STATIC_SCRIPT_ASSETS_NOT_FOUND");
  if (urls.size > MAX_SCRIPT_COUNT) throw new ReplayError("STEADY_STATIC_SCRIPT_ASSET_LIMIT");
  return [...urls].sort();
}

export function hasLedgerRoute(scriptTexts) {
  return scriptTexts.some((source) => source.includes("/ledger"));
}

export function selectSteadyApiHost(scriptTexts) {
  const candidates = new Set();
  for (const source of scriptTexts) {
    const normalized = source.replaceAll("\\/", "/");
    const matches = normalized.matchAll(/https?:\/\/([a-z0-9.-]*steady[a-z0-9.-]*\.up\.railway\.app)(?=[:/?#"' \s)]|$)/gi);
    for (const match of matches) {
      const host = match[1].toLowerCase();
      if (!EXCLUDED_API_HOSTS.has(host)) candidates.add(host);
    }
  }
  if (candidates.size === 0) throw new ReplayError("STEADY_API_HOST_NOT_FOUND");
  if (candidates.size !== 1) throw new ReplayError("STEADY_API_HOST_AMBIGUOUS");
  return [...candidates][0];
}

async function readBytes(url, options, maxBytes, code) {
  let response;
  try {
    response = await fetch(url, { redirect: "error", ...options, signal: AbortSignal.timeout(30_000) });
  } catch {
    throw new ReplayError(code + "_NETWORK");
  }
  if (!response.ok) throw new ReplayError(code + "_HTTP_" + response.status);
  const length = Number(response.headers.get("content-length") ?? 0);
  if (Number.isFinite(length) && length > maxBytes) throw new ReplayError(code + "_TOO_LARGE");
  let bytes;
  try { bytes = Buffer.from(await response.arrayBuffer()); } catch {
    throw new ReplayError(code + "_READ");
  }
  if (bytes.length > maxBytes) throw new ReplayError(code + "_TOO_LARGE");
  return bytes;
}

async function readText(url, options, maxBytes, code) {
  const bytes = await readBytes(url, options, maxBytes, code);
  let text;
  try { text = new TextDecoder("utf-8", { fatal: true }).decode(bytes); } catch {
    throw new ReplayError(code + "_INVALID_UTF8");
  }
  return { text, bytes: bytes.length };
}

async function discoverLedgerEndpoint() {
  const page = await readText(PROOF_PAGE_URL, {
    method: "GET",
    headers: { accept: "text/html" },
  }, MAX_HTML_BYTES, "STEADY_PROOF_PAGE");
  const scriptUrls = extractScriptUrls(page.text, PROOF_PAGE_URL);
  const scriptTexts = [];
  let totalScriptBytes = 0;
  for (const url of scriptUrls) {
    const script = await readText(url, {
      method: "GET",
      headers: { accept: "application/javascript,text/javascript,*/*;q=0.1" },
    }, MAX_SCRIPT_BYTES, "STEADY_STATIC_SCRIPT");
    totalScriptBytes += script.bytes;
    if (totalScriptBytes > MAX_TOTAL_SCRIPT_BYTES) {
      throw new ReplayError("STEADY_STATIC_SCRIPT_TOTAL_LIMIT");
    }
    scriptTexts.push(script.text);
  }
  if (!hasLedgerRoute(scriptTexts)) throw new ReplayError("STEADY_LEDGER_ROUTE_NOT_FOUND");
  const host = selectSteadyApiHost(scriptTexts);
  return {
    url: "https://" + host + "/ledger",
    host,
    script_count: scriptUrls.length,
    script_bytes_total: totalScriptBytes,
    ledger_route_found: true,
  };
}

function canonical(value) {
  if (value === undefined) throw new ReplayError("UNDEFINED_CANONICAL_VALUE");
  if (value === null || typeof value !== "object") return JSON.stringify(value);
  if (Array.isArray(value)) return `[${value.map(canonical).join(",")}]`;
  const object = value;
  return `{${Object.keys(object).filter((key) => object[key] !== undefined).sort()
    .map((key) => `${JSON.stringify(key)}:${canonical(object[key])}`).join(",")}}`;
}

function digest(body) {
  return createHash("sha256").update(canonical(body), "utf8").digest("hex");
}

async function loadViem() {
  const root = process.env.PHASE5DX_VIEM_ROOT;
  if (!root) return import("viem");
  const require = createRequire(path.join(root, "package.json"));
  return import(pathToFileURL(require.resolve("viem")).href);
}

async function readJson(url, options, maxBytes, code) {
  let response;
  try {
    response = await fetch(url, { redirect: "error", ...options, signal: AbortSignal.timeout(30_000) });
  } catch {
    throw new ReplayError(`${code}_NETWORK`);
  }
  if (!response.ok) throw new ReplayError(`${code}_HTTP_${response.status}`);
  const length = Number(response.headers.get("content-length") ?? 0);
  if (length > maxBytes) throw new ReplayError(`${code}_TOO_LARGE`);
  let bytes;
  try { bytes = Buffer.from(await response.arrayBuffer()); } catch {
    throw new ReplayError(`${code}_READ`);
  }
  if (bytes.length > maxBytes) throw new ReplayError(`${code}_TOO_LARGE`);
  let value;
  try { value = JSON.parse(bytes.toString("utf8")); } catch {
    throw new ReplayError(`${code}_INVALID_JSON`);
  }
  return { value, sha256: createHash("sha256").update(bytes).digest("hex") };
}

async function verifyMemo(memo, verifyMessage) {
  if (!memo || typeof memo !== "object" || !memo.body || typeof memo.body !== "object") return false;
  if (typeof memo.digest !== "string" || !/^[a-f0-9]{64}$/.test(memo.digest)) return false;
  if (typeof memo.signer !== "string" || !/^0x[0-9a-fA-F]{40}$/.test(memo.signer)) return false;
  if (typeof memo.signature !== "string" || !/^0x[0-9a-fA-F]{130}$/.test(memo.signature)) return false;
  let computed;
  try { computed = digest(memo.body); } catch { return false; }
  if (computed !== memo.digest) return false;
  try {
    return await verifyMessage({
      address: memo.signer,
      message: `Steady memo sha256:${memo.digest}`,
      signature: memo.signature,
    });
  } catch {
    return false;
  }
}

async function verifyLedger(ledger, verifyMessage) {
  if (!ledger || !Array.isArray(ledger.entries) || ledger.entries.length === 0) {
    throw new ReplayError("LEDGER_EMPTY_OR_INVALID");
  }
  if (!Array.isArray(ledger.anchors)) throw new ReplayError("LEDGER_ANCHORS_INVALID");

  let currentValid = 0;
  let firstValid = 0;
  let settlementValid = 0;
  let settlementLinksValid = 0;
  let settled = 0;
  let open = 0;
  let steadyScored = 0;
  let steadyHits = 0;
  let frontierScored = 0;
  let frontierHits = 0;
  let linkageFailures = 0;
  const signers = new Set();

  for (const entry of ledger.entries) {
    if (!entry || !entry.prediction || typeof entry.prediction !== "object" ||
        Array.isArray(entry.prediction) || !entry.memo || !entry.firstMemo ||
        !entry.memo.body || typeof entry.memo.body !== "object" ||
        Array.isArray(entry.memo.body)) {
      throw new ReplayError("LEDGER_ENTRY_SHAPE");
    }
    for (const memo of [entry.memo, entry.firstMemo, entry.settlement]) {
      if (memo?.signer) signers.add(String(memo.signer).toLowerCase());
    }
    if (await verifyMemo(entry.memo, verifyMessage)) currentValid++;
    if (await verifyMemo(entry.firstMemo, verifyMessage)) firstValid++;

    const predictionBody = { ...entry.prediction };
    delete predictionBody.outcome;
    if (typeof entry.prediction.id !== "string" ||
        typeof entry.memo.body.id !== "string" ||
        entry.prediction.id !== entry.memo.body.id ||
        canonical(predictionBody) !== canonical(entry.memo.body)) {
      linkageFailures++;
    }

    if (entry.settlement) {
      settled++;
      if (await verifyMemo(entry.settlement, verifyMessage)) settlementValid++;
      const body = entry.settlement.body;
      const linked = body?.predictionId === entry.prediction.id &&
        body?.predictionDigest === entry.memo.digest &&
        body?.outcome !== undefined &&
        entry.prediction.outcome !== undefined &&
        canonical(body.outcome) === canonical(entry.prediction.outcome);
      if (linked) settlementLinksValid++;
      else linkageFailures++;

      const steadyHit = body?.score?.steady?.hit;
      if (typeof steadyHit === "boolean") {
        steadyScored++;
        if (steadyHit) steadyHits++;
      } else linkageFailures++;

      const frontier = body?.score?.frontier;
      if (frontier !== undefined) {
        if (typeof frontier.hit !== "boolean") linkageFailures++;
        else {
          frontierScored++;
          if (frontier.hit) frontierHits++;
        }
      }
    } else {
      open++;
      if (entry.prediction.outcome !== undefined) linkageFailures++;
    }
  }

  const signatureFailures = ledger.entries.length - currentValid +
    (ledger.entries.length - firstValid) + (settled - settlementValid);
  if (signatureFailures !== 0) throw new ReplayError("LEDGER_SIGNATURE_FAILURE");
  if (linkageFailures !== 0 || settlementLinksValid !== settled) {
    throw new ReplayError("LEDGER_LINKAGE_FAILURE");
  }

  return {
    entries: ledger.entries.length,
    settled,
    open,
    anchors: ledger.anchors.length,
    current_memos_verified: currentValid,
    first_memos_verified: firstValid,
    settlement_memos_verified: settlementValid,
    settlement_links_verified: settlementLinksValid,
    signature_failures: signatureFailures,
    linkage_failures: linkageFailures,
    distinct_self_reported_signers: signers.size,
    application_reported_scores: {
      steady: { hits: steadyHits, scored: steadyScored },
      frontier: { hits: frontierHits, scored: frontierScored },
    },
  };
}

async function verifySolanaTransaction() {
  const { value } = await readJson(SOLANA_RPC_URL, {
    method: "POST",
    headers: { "content-type": "application/json", accept: "application/json" },
    body: JSON.stringify({
      jsonrpc: "2.0",
      id: 1,
      method: "getTransaction",
      params: [TX_SIGNATURE, {
        commitment: "finalized",
        encoding: "json",
        maxSupportedTransactionVersion: 0,
      }],
    }),
  }, 2 * 1024 * 1024, "SOLANA_RPC");

  if (value.error) throw new ReplayError("SOLANA_RPC_ERROR");
  const result = value.result;
  if (!result || !result.transaction || !result.meta) {
    throw new ReplayError("SOLANA_TRANSACTION_NOT_FOUND");
  }
  const signatures = result.transaction.signatures;
  const signaturePresent = Array.isArray(signatures) && signatures.includes(TX_SIGNATURE);
  const slotMatches = result.slot === EXPECTED_SLOT;
  const successful = result.meta.err === null;
  if (!signaturePresent) throw new ReplayError("SOLANA_SIGNATURE_MISMATCH");
  if (!slotMatches) throw new ReplayError("SOLANA_SLOT_MISMATCH");
  if (!successful) throw new ReplayError("SOLANA_TRANSACTION_FAILED");

  return {
    signature: TX_SIGNATURE,
    slot: result.slot,
    expected_slot: EXPECTED_SLOT,
    slot_matches: slotMatches,
    finalized: true,
    meta_err_null: successful,
    transaction_signature_present: signaturePresent,
  };
}

async function main() {
  const { verifyMessage } = await loadViem();
  if (typeof verifyMessage !== "function") throw new ReplayError("VIEM_VERIFY_UNAVAILABLE");

  const discovery = await discoverLedgerEndpoint();
  const fetched = await readJson(discovery.url, {
    method: "GET",
    headers: { accept: "application/json" },
  }, MAX_LEDGER_BYTES, "STEADY_LEDGER");

  const ledgerSummary = await verifyLedger(fetched.value, verifyMessage);
  const solana = await verifySolanaTransaction();

  const report = {
    phase: "Phase5DX",
    status: "PASS",
    observed_at_utc: new Date().toISOString(),
    endpoint_discovery: {
      proof_page: PROOF_PAGE_URL,
      api_host: discovery.host,
      ledger_path: "/ledger",
      script_count: discovery.script_count,
      script_bytes_total: discovery.script_bytes_total,
      ledger_route_found: discovery.ledger_route_found,
    },
    sources: {
      steady_repository: "https://github.com/jenzylove/steady/tree/d79cab14eda6dbfa0f68313e837a228211f0b2d5",
      steady_api_host: discovery.host,
      steady_public_ledger_sha256: fetched.sha256,
      mission14_fixture: "https://github.com/telegraphprotocol/bounties/issues/202#issuecomment-7273098533",
      solana_rpc: SOLANA_RPC_URL,
    },
    ledger: ledgerSummary,
    solana,
    interpretation: {
      memo_signatures: "Self-consistency verified against each memo's self-reported signer; signer identity is not independently anchored.",
      application_scores: "Application-reported ledger outcomes, not independent security ground truth or FALSUM accuracy.",
      transaction: "Finalized chain execution and slot verified; repayment amount and health/debt deltas are not independently asserted.",
      adoption: "Owner-run FALSUM compatibility replay only; no external developer reproduction or adoption claimed.",
      telegraph: "The public Mission 14 comment reports a separate CRYPTO_TRANSFER_VERIFY_GENERAL answer; this replay independently checks the underlying Solana transaction, not that private miner response.",
    },
    privacy: {
      raw_html_persisted: false,
      raw_javascript_persisted: false,
      raw_ledger_persisted: false,
      raw_memos_persisted: false,
      wallet_addresses_or_claim_text_logged: false,
    },
  };

  const reportPath = process.env.PHASE5DX_REPORT_PATH ?? "out/phase5dx-steady-public-replay.json";
  mkdirSync(path.dirname(reportPath), { recursive: true });
  writeFileSync(reportPath, JSON.stringify(report, null, 2) + "\n", { mode: 0o600 });
  process.stdout.write(JSON.stringify(report, null, 2) + "\n");
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  main().catch((error) => {
    const code = error instanceof ReplayError ? error.code : "UNEXPECTED_FAILURE";
    process.stderr.write(`PHASE5DX_FAILED ${code}\n`);
    process.exitCode = 1;
  });
}
