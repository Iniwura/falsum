# Phase5DX — Steady public Solana application replay

**Purpose:** a read-only, source-pinned compatibility check against a real Solana application and one transaction the app publicly reported as its first mainnet rescue. This is not a FALSUM accuracy benchmark, an independent AppSec gold set, or proof of Telegraph ranking impact.

## Frozen protocol

The selection and assertions were committed before the implementation in [the frozen protocol](../data/phase5dx-steady-solana-public-replay-protocol.json).

External application source is pinned to [jenzylove/steady commit d79cab1](https://github.com/jenzylove/steady/tree/d79cab14eda6dbfa0f68313e837a228211f0b2d5), which declares MIT. Relevant source blobs:

- src/api/server.ts: 43466607f8ac8129a9859e350202366c027b559d exposes read-only GET /ledger.
- src/memo/memo.ts: b7a4b05655b0a8b795c0359934ec77b8ef8b4c9b defines canonical JSON, SHA-256 and EIP-191 memo format.
- src/ledger/store.ts: 5399f77d9411d66a212cc4171639f63f33b4dae5 defines prediction, first-version and settlement linkage.

The single Solana fixture is the transaction published by Steady's author in [Mission 14 progress comment #7273098533](https://github.com/telegraphprotocol/bounties/issues/202#issuecomment-7273098533). The comment reports slot 475692597, a successful rescue, repayment of 2.9547 USDC, health changing from 1.188 to 1.288, and a separate CRYPTO_TRANSFER_VERIFY_GENERAL answer from Truvian node 8453.

## What the replay checks

1. Fetches the public Steady ledger once and keeps its raw bytes in memory only.
2. Recomputes every current and first-version memo's SHA-256 over the app's canonical JSON representation.
3. Verifies each EIP-191 signature against its self-reported signer using pinned viem 2.58.6.
4. Verifies each settlement signature and checks its predictionId, predictionDigest, and outcome linkage.
5. Fetches the one published rescue transaction from Solana mainnet with getTransaction(commitment=finalized).
6. Checks the exact published slot, successful transaction metadata, and signature identity.

The report contains only a raw-response digest, aggregate counts, the public transaction signature, slot/status and source pins. It does not persist raw memos, wallet addresses, claim text, or signature bytes.

## Reproduce

Requires Node 22 and network access to the public Steady ledger and Solana mainnet RPC. No key, wallet, paid API, Telegraph purchase, transaction, signature creation or external write is used.

~~~bash
mkdir -p /tmp/phase5dx-node
printf '{"private":true}\n' > /tmp/phase5dx-node/package.json
npm install --prefix /tmp/phase5dx-node \
  --no-save --package-lock=false --ignore-scripts --no-audit --no-fund \
  viem@2.58.6
PHASE5DX_VIEM_ROOT=/tmp/phase5dx-node \
PHASE5DX_REPORT_PATH=/tmp/phase5dx-node/report.json \
node scripts/phase5dx_steady_public_replay.mjs
~~~

The designated PR also invokes the live replay once from the existing Python 3.11 CI job. After merge, [the dedicated workflow](../.github/workflows/phase5dx-steady-public-replay.yml) runs on relevant main pushes and can be dispatched manually.

## Results

Results are intentionally left blank until the exact-head live run completes. Do not infer success from static tests or from the upstream app's own report.

## Limits

- Signature verification proves consistency with the signer each memo declares. The signer's identity is not independently anchored in this replay.
- The public ledger's prediction and settlement scores are app-authored. They are not independent security ground truth and do not measure FALSUM accuracy.
- The Solana check proves the transaction exists at the reported finalized slot and succeeded. It does not independently assert the repayment amount or health/debt changes.
- The public Mission 14 comment reports a separate Telegraph transfer-verification answer. The replay checks the underlying Solana transaction, not that miner's private response.
- This is an owner-run FALSUM compatibility replay. It is not independent developer reproduction, adoption, an official material upload, or a ranking result.
- No score increase is claimed from this work alone.
