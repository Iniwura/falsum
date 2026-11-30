# Phase5DX — Steady public Solana application replay

**Purpose:** a read-only, source-pinned compatibility check against a real Solana application and one transaction the app publicly reported as its first mainnet rescue. This is not a FALSUM accuracy benchmark, an independent AppSec gold set, or proof of Telegraph ranking impact.

## Frozen source and assertions

- The original transaction and memo assertions were frozen in [protocol v1](../data/phase5dx-steady-solana-public-replay-protocol.json).
- The API-origin discovery procedure was frozen separately in [protocol v2](../data/phase5dx-steady-api-discovery-protocol-v2.json), before implementing discovery. It records the failed v1 observation (`https://steady.jdollar.site/ledger` returned HTTP 404) rather than silently replacing it.
- External application source is pinned to [jenzylove/steady commit d79cab1](https://github.com/jenzylove/steady/tree/d79cab14eda6dbfa0f68313e837a228211f0b2d5), which declares MIT. The pinned frontend config sets `NEXT_PUBLIC_API_URL`; the proof page calls that API's `/ledger` route.
- The single Solana fixture is the transaction published by Steady's author in [Mission 14 progress comment #7273098533](https://github.com/telegraphprotocol/bounties/issues/202#issuecomment-7273098533). The comment reports slot 475692597, a successful rescue, repayment of 2.9547 USDC, health changing from 1.188 to 1.288, and a separate CRYPTO_TRANSFER_VERIFY_GENERAL answer from Truvian node 8453.

## Bounded API-origin discovery

1. GET the public proof page at `https://steady.jdollar.site/proof`.
2. Extract only same-origin `/_next/static/*.js` assets referenced by that page.
3. Enforce the frozen limits: 5 MiB HTML, 40 scripts, 4 MiB per script, 20 MiB aggregate script bytes, and 30-second per-request timeout.
4. Require a visible `/ledger` route in the fetched compiled assets.
5. Select exactly one hostname matching the frozen Steady Railway host pattern. Exclude `steady-miner-production.up.railway.app` and `steady-bot-production.up.railway.app`.
6. Fail closed on zero or multiple candidates. Do not probe guessed hosts, arbitrary paths, external scripts, or redirects.
7. GET only `https://<discovered-host>/ledger`, then run the frozen memo/linkage checks.

The HTML and JavaScript are held in memory only. The sanitized report retains the API hostname, route, script counts/byte total, ledger response digest and aggregate verification counts. It does not persist page HTML, JavaScript, raw ledger entries, memo bodies, signatures or wallet addresses.

## What the replay checks

1. Recomputes every current and first-version memo SHA-256 using the app's canonical JSON rule.
2. Verifies each EIP-191 signature against the memo's self-reported signer using pinned `viem@2.58.6`.
3. Checks prediction/settlement digest, ID and outcome linkage.
4. Fetches the one published Solana transaction from mainnet using `getTransaction(commitment=finalized)`.
5. Checks the exact published slot, successful transaction metadata and signature identity.

## Reproduce

Requires Node 22 and network access to the public proof page, same-origin static assets, the discovered public ledger host and Solana mainnet RPC. No key, wallet, paid API, Telegraph purchase, transaction, signature creation or external write is used.

~~~bash
mkdir -p /tmp/phase5dx-node
printf '{"private":true}\n' > /tmp/phase5dx-node/package.json
npm install --prefix /tmp/phase5dx-node \
  --no-save --package-lock=false --ignore-scripts --no-audit --no-fund \
  viem@2.58.6
node --test tests/phase5dx_steady_api_discovery.test.mjs
PHASE5DX_VIEM_ROOT=/tmp/phase5dx-node \
PHASE5DX_REPORT_PATH=/tmp/phase5dx-node/report.json \
node scripts/phase5dx_steady_public_replay.mjs
~~~

The designated PR also invokes the live replay once from the existing Python 3.11 CI job. After merge, [the dedicated workflow](../.github/workflows/phase5dx-steady-public-replay.yml) runs on relevant main pushes and can be dispatched manually.

## Results

The v1 live attempt failed closed: [workflow 46401287116](https://github.com/Iniwura/falsum/actions/runs/46401287116) returned \`STEADY_LEDGER_HTTP_404\` for the frontend host. The v2 procedure was frozen before the endpoint-discovery implementation.

The v2 replay passed on exact code head \`ae40fe4778e3c49bd3da7f7119a310767b2e6771\` in [workflow 46403729493](https://github.com/Iniwura/falsum/actions/runs/46403729493). Its sanitized [artifact](https://github.com/Iniwura/falsum/actions/runs/46403729493/artifacts/15371522191) records:

- Discovered API host: \`steady-api-production-df2c081e.up.railway.app\`; 13 same-origin static bundles, 969,870 aggregate bytes, and a visible \`/ledger\` route.
- 115 ledger entries: 115/115 current memo signatures and 115/115 first-version memo signatures verified.
- 84/84 settlement memo signatures and 84/84 settlement links verified; zero signature or linkage failures.
- One distinct self-reported signer. This is not an independently anchored signer identity.
- The published Solana transaction was finalized at slot 475692597, with \`meta.err === null\` and the exact published signature present.
- The ledger's app-authored scores were 75/84 Steady hits and 84/84 Frontier hits. They are not independent ground truth.

The [exact-head Foundation push run](https://github.com/Iniwura/falsum/actions/runs/46403718848) also passed. All nine PR-triggered GitHub Actions workflows passed on this head, as did both push checks. The Vercel preview status failed because the connected free tier had reached its build-rate limit; no payment or upgrade was attempted.

## Limits

- Signature verification proves consistency with the signer each memo declares. The signer's identity is not independently anchored in this replay.
- The public ledger's prediction and settlement scores are app-authored. They are not independent security ground truth and do not measure FALSUM accuracy.
- The Solana check proves the transaction exists at the reported finalized slot and succeeded. It does not independently assert the repayment amount or health/debt changes.
- The public Mission 14 comment reports a separate Telegraph transfer-verification answer. The replay checks the underlying Solana transaction, not that miner's private response.
- This is an owner-run FALSUM compatibility replay. It is not independent developer reproduction, adoption, an official material upload, or a ranking result.
- No score increase is claimed from this work alone.
