# Mission 02 financial-only reproduction
Read [settlement amendment](MISSION02_SETTLEMENT_AMENDMENT.md). No new purchase or wallet access.
Use original Dec 1 and settled Dec 4 capture directories containing exact request.json, response.json and response-headers.json. The frozen digests and IDs must match. Do not fabricate missing quote or status files or modify original captures.
Node >=22:
```powershell
node scripts/mission02-financial-settlement.mjs "$historicalCapture" "$freshCapture" 20000
node scripts/mission02-financial-settlement.mjs "$historicalCapture" "$freshCapture" 10000
```
If both reconcile, expected 20000 micro TEST_USDC, REVIEW_FINANCIAL_LEDGER at exact cap, BLOCK_BUDGET_EXCEEDED at lower cap. Exit 2 on block or hold. Retain actual output; any mismatch remains HOLD. Original strict response replay remains historical HOLD, not re-run. This is a bounded payment record, not original quote/HTTP status verification, full response equivalence, independent commitment recomputation, fleet accounting or official mission completion. Do not publish payer data or raw artifacts. No additional payment.
