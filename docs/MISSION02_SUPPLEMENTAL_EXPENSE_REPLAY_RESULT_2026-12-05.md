# Mission 02 supplemental expense replay — 2026-12-05

The existing successful Mission #01 paid capture was replayed read-only through the supplemental Mission #02 expense ledger. The result is a verified bounded expense-ledger workflow with historical evidence limitations. It is not a full Mission #02 completion or a Mission #01 semantic correctness result.

## Actual result

| Budget | Result | Reported spend | Reconciled spend | Rows | Exit |
|---:|---|---:|---:|---:|---:|
| 10,000 micro TEST_USDC | `REVIEW_SUPPLEMENTAL_LEDGER_RECONCILED` | 10,000 | 10,000 | 1 | 0 |
| 9,999 micro TEST_USDC | `BLOCK_BUDGET_EXCEEDED` | 10,000 | 10,000 | 1 | 2 |

The raw capture inventory, required artifact bytes and pinned per-file digests passed. The replay also passed exact quote and HTTP-status checks, receipt/payment bindings, original and current public signal bindings, canonical finalized Base Sepolia transfer verification, and the unique-transfer predicate. No payer data or raw capture content is published.

The 10,000-unit case consumes the budget exactly and leaves zero. The 9,999-unit case rejects the same verified 10,000-unit expense. Duplicate, substituted, missing or changed evidence remains fail-closed.

## Compatibility defects corrected

Two verifier compatibility defects were found and corrected without relaxing evidence requirements:

1. The supplemental verifier contained a truncated 48-character inventory pin. The raw `capture-inventory.json` and published Mission #01 memo agree on the full 64-character SHA-256, which is now pinned.
2. The Mission #01 schema and paid response represent `total_supply` as a number, while Telegraph’s public signal projection represents the same decimal value as a string. The verifier now normalizes only this documented numeric field using a canonical decimal-string check and exact numeric equality. Other fields remain exact, and missing/changed values still fail.

The three requested regression suites pass 32/32 tests after the correction.

## Holds preserved

The original two-row Mission #02 strict replay remains `HISTORICAL_HOLD_UNRECONCILED_NOT_RERUN`; its 20,000 micro TEST_USDC reported exposure and 20,000 micro bounded financial reconciliation remain separate. Mission #01 remains `HOLD_TEMPORAL_OR_SCOPE_DIFFERENCE`; no semantic correctness was regraded. No security clearance, official acceptance, competition eligibility or full mission completion is claimed.

No new payment, wallet signature, private-key access, PayBox use, automatic purchase or CI rerun occurred.

