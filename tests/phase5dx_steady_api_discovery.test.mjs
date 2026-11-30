import test from "node:test";
import assert from "node:assert/strict";
import {
  ReplayError,
  extractScriptUrls,
  hasLedgerRoute,
  selectSteadyApiHost,
} from "../scripts/phase5dx_steady_public_replay.mjs";

function code(expected) {
  return (error) => error instanceof ReplayError && error.code === expected;
}

test("only same-origin Next.js static JavaScript assets are selected", () => {
  const html = [
    '<script src="/_next/static/chunks/app.js"></script>',
    '<script src="https://cdn.example.net/third-party.js"></script>',
    '<script src="/public/not-a-bundle.js"></script>',
    '<script src="/_next/static/chunks/app.js?build=1&amp;x=2"></script>',
  ].join("");
  assert.deepEqual(extractScriptUrls(html), [
    "https://steady.jdollar.site/_next/static/chunks/app.js",
    "https://steady.jdollar.site/_next/static/chunks/app.js?build=1&x=2",
  ]);
});

test("missing bundles and excessive bundle counts fail closed", () => {
  assert.throws(() => extractScriptUrls("<html></html>"), code("STEADY_STATIC_SCRIPT_ASSETS_NOT_FOUND"));
  const tags = Array.from({ length: 41 }, (_, i) =>
    '<script src="/_next/static/chunks/' + i + '.js"></script>').join("");
  assert.throws(() => extractScriptUrls(tags), code("STEADY_STATIC_SCRIPT_ASSET_LIMIT"));
});

test("the API host must be the single non-excluded Steady Railway host", () => {
  const source = 'const API="https://steady-api-production.up.railway.app"; fetch(API+"/ledger")';
  assert.equal(selectSteadyApiHost([source]), "steady-api-production.up.railway.app");
});

test("escaped URL slashes are recognized without widening the host pattern", () => {
  const source = String.raw`const API="https:\/\/steady-api-production.up.railway.app";`;
  assert.equal(selectSteadyApiHost([source]), "steady-api-production.up.railway.app");
});

test("known miner and bot hosts are excluded", () => {
  assert.throws(() => selectSteadyApiHost([
    '"https://steady-miner-production.up.railway.app"',
    '"https://steady-bot-production.up.railway.app"',
  ]), code("STEADY_API_HOST_NOT_FOUND"));
});

test("zero or multiple candidate API hosts fail closed", () => {
  assert.throws(() => selectSteadyApiHost(["const API = 'https://example.com'"]), code("STEADY_API_HOST_NOT_FOUND"));
  assert.throws(() => selectSteadyApiHost([
    '"https://steady-api-a.up.railway.app"',
    '"https://steady-api-b.up.railway.app"',
  ]), code("STEADY_API_HOST_AMBIGUOUS"));
});

test("the compiled page assets must expose the ledger route", () => {
  assert.equal(hasLedgerRoute(['const path="/ledger"']), true);
  assert.equal(hasLedgerRoute(['const path="/api/health"']), false);
});
