# Mission 01 — exchange listing dependency-risk preflight
Frozen December 4, 2026, post-cutoff. Official [Mission 01 issue 189](https://github.com/telegraphprotocol/bounties/issues/189), route 1. Customer hypothesis: exchange listings analyst screening a Solana candidate before committing further due-diligence budget; alternative manually review disclosed dependencies. No actual customer or willingness-to-pay established.
Scope: input operator-declared Solana mainnet candidate contract and treasury addresses (canonical base58 32-byte public keys, not authenticated ownership), declared anchor-lang version and advisory. Authenticate original pinned advisory/source blobs via existing Mission 14 triage. If declared dependency in affected interval, REJECT_DECLARED_DEPENDENCY_PRECHECK (reject preflight, not proven deployed vulnerability). Otherwise REVIEW, never LIST. Unsupported or malformed case, source unavailable, conflict or missing evidence -> REVIEW, never safe. Operator supplied declaration is not verified deployment inventory; no chain reads, no sanctions screening, token supply, contract authenticity, market integrity or treasury verification. Do not infer legitimacy from a fixed dependency. Record all outstanding domains explicitly and no external actions.
Produce deterministic JSON memo with SHA256 of canonical memo bytes, intended for externally anchored comparison, not signature, independent authenticity or tamper-proof storage. Cost of this preflight: zero new paid requests; external due diligence cost unknown; do not attribute past paid Anchor report to an actual listed token. No new payment, no wallet, no core change. Live canonical Intent list, schema guide and ranked provider pages attempted but inaccessible; no guessed live request. New realistic paid listing-specific task, evidence coverage, receipt, cost/latency, useful decision and real customer workflow remain outstanding. Tests: constructed affected and outside-interval cases, malformed address/version, missing or conflicting declaration, tampered/unavailable source, deterministic digest and input substitution, deny LIST and all external actions. Exact-head CI should run real pinned-source replay for affected and outside-interval controls with explicitly synthetic candidate keys; no claim of legitimate/risky real token.

## Live unpaid preparation extension (December 5, 2026)

`src/falsum/mission01_live_listing.py` adds a read-only composition layer for
one realistic public candidate (Solana USDC). It verifies the exact live
canonical `TOKEN_TOTAL_SUPPLY_VERIFY_GENERAL` Intent and its request/response
schema, records provider availability, obtains only the HTTP 402 quote, and
freezes bounded mint/supply evidence from the Solana public RPC and PublicNode.
The exchange-specific `SMART_CONTRACT_AUDIT_GENERAL` entry is held when its
live schema is null; no family name is guessed into a request.

The resulting `REVIEW` memo is locally tamper-evident and records paid cost
`0`, the next-step quote, source hashes, findings and uncertainty. It never
authorizes LIST, payment or security clearance. The optional future paid path
in `scripts/mission01-live-paid-capture.mjs` reuses Rabby-only validation,
`postPaidOnce`, and the persistent `claim_procurement` guard. Preparation writes
both raw and canonical quote filenames required by that shared writer and
validates the exact preparation inventory before any submission.
