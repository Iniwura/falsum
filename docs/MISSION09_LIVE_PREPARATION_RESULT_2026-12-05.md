# Mission 09 — live unpaid heartbeat preparation

Post-cutoff owner-local preparation, captured 2026-12-04 23:14:35Z. This is not a mission-completion or eligibility claim.

## Result

The distinct task was a personal-agent dependency review for `RubyGems:rack@3.2.5`, using the live canonical `SECURITY_REVIEW_GENERAL` Intent. The node returned HTTP 200 for the catalogue and detail endpoints; the Intent was canonical, active, and judgment-class. The request schema required `target` as a string. The response schema exposed `verdict` (enum), `vulnerability_count` (number), `issues` (list), and `summary` (string).

The provider endpoint returned 38 listed miners, including 20 mapped-compatible routes. This proves current published availability only; it does not prove quality, ranking, adoption, or a provider answer.

An independent OSV exact-version query returned HTTP 200 with 22 advisory IDs. The retained raw response was 130243 bytes with SHA-256 `74c36f59bd7b9baba1f0844d955a82e72515305c1fd8ed3bbc2c00f80b05623b`. The published evidence lists bounded identifiers only and explicitly does not claim current-feed completeness or use the snapshot as a Telegraph answer.

The exact request was sent once without payment headers. Telegraph returned an unpaid HTTP 402/x402 v2 quote. The selected Rabby-compatible offer was Base Sepolia (`eip155:84532`), exact USDC asset `0x036CbD53842c5426634e7929541eC2318f3dCF7e`, payee `0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e`, `10000` micro-TEST_USDC and a 60-second timeout. No wallet, signature, payment header, paid POST, automatic retry, or transaction was used.

## Heartbeat controls

The quote was bound to the existing heartbeat with budget `0`, quote `10000`, TTL 300 seconds and `NOT_ATTEMPTED`. Three ticks produced:

| Tick | Age | Decision | Procurement | Reused | Payment authorized |
|---:|---:|---|---|---|---|
| 1 | 1s | `FLAG_FOR_REVIEW` | `HOLD_INSUFFICIENT_BUDGET` | no | no |
| 2 | 2s | `FLAG_FOR_REVIEW` | `HOLD_INSUFFICIENT_BUDGET` | yes | no |
| 3 | 3s | `FLAG_FOR_REVIEW` | `HOLD_INSUFFICIENT_BUDGET` | yes | no |

The third tick used a second SQLite connection and reused the stored review, demonstrating persistence and duplicate-review suppression. Existing heartbeat tests held future timestamps and TTL expiry; the live-preparation tests also reject timestamp rebinds. Every result denies external action and security clearance.

## Paid-path boundary

Any later separately authorized payment must use the Mission 09 adapter [`scripts/mission09-live-paid-capture.mjs`](../scripts/mission09-live-paid-capture.mjs), which delegates the paid response boundary and synchronous single-attempt guard to [`scripts/mission14-live-paid-capture.mjs`](../scripts/mission14-live-paid-capture.mjs). It binds the exact request to Rabby/Base Sepolia and claims persistent heartbeat procurement immediately before the first upstream paid POST. The no-approval path remains closed. The paid path was tested only with mocked payment responses; no live wallet or paid POST was invoked.

Focused results: 13 Mission 09 Python tests passed and 7 shared paid-capture Node tests passed. See the [machine-readable evidence](../evidence/mission09-live-preparation-2026-12-05.json). Raw live response, quote and reference bytes remain private and are not published.
