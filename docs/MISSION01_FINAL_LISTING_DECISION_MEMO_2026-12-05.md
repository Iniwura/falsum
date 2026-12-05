# Mission 01 final listing decision memo — paid evidence hold

Decision: `REVIEW`. Reason: `HOLD_TEMPORAL_OR_SCOPE_DIFFERENCE`.
This memo is tamper-evident and explicitly does not grant listing clearance,
security clearance or mission completion.

## Scope and fresh preparation

- Execution source commit: `102cefe1b6082b1d9886d80dcab28658c0932445`.
- Candidate: USDC on Solana mainnet, mint
  `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v`.
- Canonical active Intent: `TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL`.
- Provider availability: 32 listed and 32 mapped-compatible routes. This is
  availability evidence only, not provider quality or listing approval.
- Fresh unpaid quote: HTTP 402, exact Base Sepolia offer, payee bound to the
  captured quote, 10,000 micro-TEST_USDC, 60-second timeout. Quote body SHA-256
  `513b9bea004b9d3f317e116237dd4175a3beb96d1dcb2a5df27ee4c39e34ce39`;
  payment-required header SHA-256
  `30f80a2a14e8df94bbdf3dfa59c6e19c70f86db46eccc7a0d6b44f682a3d913a`.
- Preparation inventory: 18 entries, inventory SHA-256
  `226a814bca1a5b41fa57b7630a5de839c5f9ff709dd054b921b77e71d0e5b852`.
  Packet SHA-256 is
  `f00a5873f689ecbcd04686f78069540400cff5be3c8b2f448fbe86b468a513b7`.
- Independent Solana evidence matched stable mint fields and supply across
  the primary RPC and PublicNode. The frozen supply is
  `8,099,726,186.334103` whole USDC at slot `477703568`; temporal uncertainty
  is preserved.

## Prior authorization and fresh procurement guard

The previous claim for packet
`14306a0decfafb534038944a81d15202ff1dba80386725cbcd8778c1e845033a` remains
preserved as consumed. Its 300-second authorization window expired unused;
the old capture directory contains no paid response, receipt or settlement
artifacts, and its duplicate recheck returned
`DUPLICATE_PURCHASE_PREVENTED`. It was not reused.

For this fresh packet, the persistent claim was created before the Rabby page:
`PROCUREMENT_CLAIMED`, one attempt, Rabby only, Base Sepolia, and the exact
10,000-micro-TEST_USDC cap. The corrected runner was tested end-to-end with a
mocked payment before opening Rabby: first submission HTTP 200, duplicate
submission HTTP 409, one mocked upstream paid POST, and missing-fetch claim
count zero. Focused regressions passed 13 Python tests and 7 Node tests,
including conflicting evidence, unavailable sources, inventory mismatch,
missing fetch, and duplicate submission controls.

## Single live payment and preserved capture

Exactly one authorized live request was submitted through Rabby on Base
Sepolia. The provider returned HTTP 200 at a cost of 10,000 micro-TEST_USDC
(`$0.01`). Automatic retries were disabled; there was no additional payment,
PayBox call or private-key access.

The complete original response boundary was preserved before evaluation:
response SHA-256
`1a4975268d06ab801386da0831d397585a7fc3e68d942619a3dd4636e29d5e2f`,
response-header file SHA-256
`534a0da512c0954ee791923125a078b05c471a62a6a06d16e7387b6f94ee0de1`,
HTTP status file, latency, receipt, payment response, public signal,
transaction receipt, chain ID, verification and capture inventory are all
present in the owner-local capture. The paid request round trip was
`7558.9894 ms`.

Settlement evidence is on-chain on Base Sepolia: receipt hash
`0xf57187f0db6e3a1f100e9ba104635a7faee2a4f9b969a53534ded82db4c17657`,
transaction
[`0x8c815ddcbdc3a7e8dc9d7a0c4ade354de49b978cb65cc94c19bd40e8e82478bc`](https://sepolia.basescan.org/tx/0x8c815ddcbdc3a7e8dc9d7a0c4ade354de49b978cb65cc94c19bd40e8e82478bc),
and public signal
[`0x855649f7332205062f2f576cf9b9c5e0cd7abd772c0abae064a3dc19b0f38ad0`](https://devnode.telegraphprotocol.com/engine/v1/signal/0x855649f7332205062f2f576cf9b9c5e0cd7abd772c0abae064a3dc19b0f38ad0).
The read-only Base Sepolia receipt verification found one exact matching
ERC-20 transfer and all verification checks true.

## Provider result and corrected comparator

The paid provider answer was from TxLens (subnet `6121`) and reported
`8,099,725,654.600494` whole USDC from Solana `getTokenSupply`, with
`as_of=2026-12-05T08:09:56.829Z`, `block=latest` and confidence `0.95`.

The corrected comparator returned
`HOLD_TEMPORAL_OR_SCOPE_DIFFERENCE`: the provider value differs from the
frozen reference by `-531.733609` whole tokens, and `same_slot_verified=false`.
The provider result does not bind a Solana slot or prove current supply at the
frozen observation. Even an exact numeric match would only mean agreement
with a time-varying frozen observation, not listing clearance.

Treasury ownership, contract authenticity/audit, sanctions and counterparty
screening, market integrity, provider quality and exchange eligibility remain
unresolved. Final flags are `listing_authorized=false`,
`security_clearance=false`, and `mission_complete=false`.

The sanitized machine-readable evidence is published at
`evidence/mission01-final-listing-decision-memo-2026-12-05.json`. Raw owner-
local bytes are excluded from Git; hashes make the captured boundaries
tamper-evident without publishing wallet secrets or the typed-data signature.
