# Mission 02 supplemental expense replay — December 5, 2026

Post-cutoff; eligibility unconfirmed. New bounded read-only case using the existing Mission 01 USDC supply purchase, not a repair or replacement of the frozen historical two-row HOLD. No new spend or authorization.

The verifier pins the published capture inventory SHA-256 and original artifact digests from the Mission 01 memo. It checks the complete inventory, original quote and HTTP status, receipt/payment header bindings, exact intent and request, original and fresh public signal result fields, and a unique matching finalized canonical Base Sepolia transfer. Missing or differing public response fields remain HOLD; endpoint commitment attestations are not independent Keccak or receipt-preimage verification. Supply correctness remains HOLD and is not a condition of accounting for the expense.

## Owner-local replay

Use the actual fresh successful Mission 01 capture folder containing capture-inventory.json (not the previous halted packet or sanitized Git evidence). From PR #271 branch, run:

```powershell
node --test scripts/test-mission02-supplemental-ledger.mjs scripts/test-mission02-expense-ledger.mjs scripts/test-mission02-financial-settlement.mjs
node scripts/mission02-supplemental-expense.mjs "<actual fresh Mission 01 capture directory>" 10000
node scripts/mission02-supplemental-expense.mjs "<actual fresh Mission 01 capture directory>" 9999
```

Expected only if actual evidence passes: REVIEW_SUPPLEMENTAL_LEDGER_RECONCILED, one verified 10000 micro test-USDC row, remaining budget zero; second command BLOCK_BUDGET_EXCEEDED (exit 2). Otherwise HOLD with the stage, known exposure preserved and no automatic retry. Do not rewrite original bytes, regenerate a quote or make another purchase. Publish only sanitized result and actual test counts, not raw capture, headers, payer data or signatures. The two historical rows retain their original strict HOLD; historical financial spend 20000 and new distinct reported expense 10000 are separate. No official acceptance, pooled semantic correctness, or complete production expense system claim.

Current state: implementation and constructed CI controls prepared; actual owner-local raw replay outstanding. Do not upgrade the progress ledger until actual replay succeeds.