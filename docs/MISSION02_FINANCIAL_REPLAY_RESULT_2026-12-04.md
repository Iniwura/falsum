# Mission 02 financial replay result — 2026-12-04

The independent financial replay reconciled both original payment captures without initiating a payment. The result is limited to bounded settlement accounting; it does not upgrade the original strict Mission #02 response replay.

## Actual replay

Using the original Dec 1 and settled Dec 4 `request.json`, `response.json`, and `response-headers.json` files:

| Budget | Result | Reported exposure | Reconciled spend | Rows | Remaining budget |
|---:|---|---:|---:|---:|---:|
| 20,000 micro TEST_USDC | `REVIEW_FINANCIAL_LEDGER` | 20,000 | 20,000 | 2 | 0 |
| 10,000 micro TEST_USDC | `BLOCK_BUDGET_EXCEEDED` | 20,000 | 20,000 | 2 | not applicable |

Each row was `SETTLEMENT_RECONCILED` at 10,000 micro TEST_USDC. The verifier bound the pinned request/response digests, payment and Telegraph receipt transaction identifiers, current signal request/payment/execution bindings, canonical finalized Base Sepolia receipts, and exactly one matching TEST_USDC transfer per row. No payer data or raw capture content is published here.

The 10,000-cap run rejected the combined 20,000-unit verified spend. The exact-cap run consumed the budget exactly and left zero remaining budget. Duplicate or substituted rows cannot increase accepted spend: the verifier requires one unique matching transfer per row and the ledger rejects duplicate identities or mismatches.

## Why the Dec 4 quote and status artifacts are absent

Inspection of the original December 4 capture writer explains the omission. `mission10-x402-one-shot.local.cjs` decoded and validated the `PAYMENT-REQUIRED` header, but wrote `quote-http.json` with only the HTTP status, the `content-type` header, and the decoded body. It never wrote `quote-headers.json`. The launcher `execute-mission10.local.ps1` wrote `execution-status.local.json` containing `exit_code` and `finished_at_utc`; it never wrote `status.txt`.

Therefore the missing files were not recovered artifacts that were later lost in this replay. The available `quote.json`, `quote-http.json`, and `execution-status.local.json` remain non-equivalent substitutes and were not promoted into the strict evidence set.

## Strict HOLD remains separate

The original strict response replay remains `HISTORICAL_HOLD_UNRECONCILED_NOT_RERUN`, with zero accepted strict rows and 20,000 micro TEST_USDC reported exposure. This financial layer does not verify the original quote or HTTP status, full intelligence-response equivalence, receipt preimages, independent signal Keccak, semantic correctness, security clearance, mission completion, or competition eligibility.

No new paid request, wallet credential access, keystore reuse, or CI rerun occurred.

