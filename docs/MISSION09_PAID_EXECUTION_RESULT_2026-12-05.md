# Mission 09 — live paid execution result

Executed from `b6ffa746864e6f1aa92c13d7577502b51d226f40` after explicit owner approval. The single approved task was `SECURITY_REVIEW_GENERAL` for `RubyGems:rack@3.2.5`.

## Quote and procurement boundary

A fresh unpaid preflight confirmed the canonical active Intent, its `target: string` request, the four response fields, current provider availability, and a new HTTP 402/x402 v2 quote. The selected exact offer was Rabby/Base Sepolia (`eip155:84532`), asset `0x036CbD53842c5426634e7929541eC2318f3dCF7e`, payee `0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e`, amount `10000` micro-TEST_USDC and 60-second timeout. Quote header SHA-256 was `30f80a2a14e8df94bbdf3dfa59c6e19c70f86db46eccc7a0d6b44f682a3d913a`; quote body SHA-256 was `513b9bea004b9d3f317e116237dd4175a3beb96d1dcb2a5df27ee4c39e34ce39`.

The heartbeat’s durable procurement row was confirmed before Rabby signing: task `mission09-rack-3-2-5`, packet digest `6c2406620b9a3ac07d5148070bc7ac99354b201065b4f875b02c76ed59d720f3`, budget and quote both `10000`, `attempts=1`, `payment_state=CLAIMED`. A later claim check, including after packet expiry, returned `DUPLICATE_PURCHASE_PREVENTED`. No retry or second payment was attempted.

## Capture and settlement

The paid response boundary persisted the original 4,384 response bytes, allowlisted response headers, HTTP status `200`, and monotonic latency before downstream parsing/evaluation. Response SHA-256 is `9433abc0192eda78305fcee7e0abd6f3fa0dc449285e359aa53930150f2d785c`; paid POST round-trip latency was `10237.6857 ms`.

Settlement verification passed with one matching ERC-20 transfer of exactly `10000` micro-TEST_USDC on Base Sepolia. Transaction: [`0x8574dfa489ae944cf83d5fc63484bc4bb2296eb6561cbe1b2cb3d2ca35406aa5`](https://sepolia.basescan.org/tx/0x8574dfa489ae944cf83d5fc63484bc4bb2296eb6561cbe1b2cb3d2ca35406aa5). Public signal: [`0x90eb473014baff64b6fe393496899fcd8cec2930e2aeb46ce71dca48ec0b25f5`](https://devnode.telegraphprotocol.com/engine/v1/signal/0x90eb473014baff64b6fe393496899fcd8cec2930e2aeb46ce71dca48ec0b25f5). The receipt, payment response, signal, transaction hash, payer, Base Sepolia chain ID, recipient, asset, amount and unique transfer all matched.

The first run reported a final inventory error because the live preflight directory did not contain three preparation-only files expected by the shared writer. This occurred after the paid response boundary, settlement verification and evaluator had completed. The original bytes and metadata were already persisted; the missing preparation artifacts and inventory were recovered locally without another paid POST. The recovery is explicitly recorded rather than treating the first error as permission to retry.

## Provider and independent reference evaluation

The provider returned `verdict: Secure` and a summary, but omitted `vulnerability_count` and `issues`. The corrected evaluator inspected the provider’s nested `result` envelope and returned `HOLD_SCHEMA_INCOMPLETE`; it did not invent zero or an empty issue list. The 130,243-byte frozen OSV snapshot has SHA-256 `5d12a9ea2488a44bf4e417491227286d686e64ae74382bc35a04e9d3cf77314b` and evaluated as 21 exact-version applicable advisories, 0 inapplicable and 1 unknown/ambiguous. OSV completeness remains false, provider freshness/custody remains unverified, and security clearance is false.

## Regression and safety result

Focused verification after the offline evaluator/guard corrections passed 18 Mission 09 Python tests and 10 Node tests, including the shared boundary, malformed response, disk/RPC failure, duplicate-submission and overlapping-body regressions. The live execution used Rabby only, with no private-key or keystore access. No PayBox, MetaMask requirement, Mission 14 CVE request, automatic retry, additional payment or repeated mission occurred.

This is a settlement-verified paid capture with an evaluator hold, not a security clearance or automatic-remediation authorization.
