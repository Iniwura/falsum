# Mission 01 live unpaid preparation — 2026-12-05

Status: `UNPAID_PREPARATION_COMPLETE`. This is a listing review preparation
record, not a listing approval, security clearance, provider-quality result or
mission completion.

## Candidate and live capability

The selected realistic public candidate is Circle USDC on Solana mainnet:

- mint: `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`
- operator-declared treasury input/proxy: `BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG`
- request text: `USDC on Solana at mint EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`

The exchange-specific `SMART_CONTRACT_AUDIT_GENERAL` entry was not used: its
live response returned a registered entry with a null request/response schema.
The exact usable live capability was instead selected from the published
starting families: `TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL`.

At the read time it was canonical, active and judgment-class with a required
`token: string` request parameter and scored `total_supply: number` response
field. The provider route returned 32 listed miners and 32 mapped-compatible
routes. Availability is not quality, selection, adoption or a completed paid
answer. Catalogue/detail/provider body hashes are retained in the machine
evidence and private preparation inventory.

## Independent on-chain reference freeze

Three public JSON-RPC reads were retained privately and represented by hashes:

1. Solana public RPC `getTokenSupply` at finalized slot `477594174`:
   `8,119,028,473.777636` whole USDC, six decimals.
2. Solana public RPC `getAccountInfo` at slot `477594177`: initialized 82-byte
   SPL Token mint, owner `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`, six
   decimals.
3. PublicNode Solana RPC `getAccountInfo` at slot `477594178`: the same stable
   mint fields as the primary account read.

The primary mint-account supply and `getTokenSupply` observation matched at
the captured slots. Mint authority
`BJE5MMbqXjVwjAF7oxwPYXnTXDyspzZyt4vwenNw5ruG` and freeze authority
`7dGbd2QZcCKcTndnHcTL8q7SMVXAkp688NTQYwrRCrar` were present. Authority
presence is a control fact requiring issuer explanation, not a fraud finding.
Supply is time-varying; these observations are not a permanent supply claim.

## Procurement boundary and decision

The canonical request was sent once without a payment header and returned HTTP
402. The selected exact offer was 10,000 micro-TEST_USDC on Base Sepolia
(`eip155:84532`), 60 seconds, payable through the existing Rabby-only adapter.
Actual paid requests: `0`; actual paid cost: `0` micro-TEST_USDC. The durable
procurement manifest was created with budget `0`, quote `10000`, and
`NOT_ATTEMPTED`; no claim, wallet access, signature, paid POST or transaction
occurred.

The memo decision is `REVIEW` with reason
`LIVE_PROVIDER_RESULT_NOT_PURCHASED`. The result deliberately leaves open:

- provider answer quality and a listing-specific useful action;
- treasury ownership, balances and counterparty identity;
- contract authenticity/code audit, sanctions and market-integrity screening;
- supply freshness beyond the frozen observation; and
- any listing authorization or security clearance.

The memo is locally tamper-evident: canonical memo SHA-256 is
`4af54026789c8d6f726a3debdb1b45b61abc4b0a9f261e64fb325348fa76e5cc`.
This is an integrity digest, not a signature or external timestamp anchor.

## Verification

- `PYTHONPATH=src python -m unittest discover -s tests -p 'test_mission01*.py' -v` — 12 passed.
- `node --test scripts/test-mission01-live-paid-capture.mjs` — 3 passed.
- Real read-only preparation — canonical live Intent/provider read, two-source
  mint-account comparison, supply observation and unpaid quote; no payment.
- Mocked paid path — Rabby gate, shared hardened capture boundary, durable
  procurement claim, one mocked paid POST, conflicting/unavailable source
  holds, and duplicate restart with zero second paid POST.

The existing hardened implementation remains the execution boundary:
`scripts/mission14-live-paid-capture.mjs::postPaidOnce`, wrapped by
`scripts/mission01-live-paid-capture.mjs` and the persistent
`mission09_heartbeat.claim_procurement` guard. Raw public response bytes stay
out of Git; only hashes, bounded findings, inventory and uncertainty are
published.
