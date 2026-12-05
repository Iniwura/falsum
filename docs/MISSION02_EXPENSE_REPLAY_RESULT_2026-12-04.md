# Mission 02 expense replay — 2026-12-04

Source revision: `bf0361b0b4013d998f4cb40a3d17008cf85d0ddc`.

## Result

The read-only reconciler returned `HOLD_UNRECONCILED` for both illustrative caps:

- cap `20000` micro TEST_USDC: reported exposure `20000`, reconciled spend `0`, unresolved exposure `20000`;
- cap `10000` micro TEST_USDC: reported exposure exceeds the cap, but the result remains `HOLD_UNRECONCILED` because no row passed the complete evidence gate.

The result is not a zero-expense finding. Local payment/receipt/RPC observations show one successful, finalized, unique `10000` micro TEST_USDC transfer for each reported row. The strict ledger accepts neither row because the current public signal payload omits `vulnerability_count` and `issues`, both present in the captured reports. The fresh Dec 4 folder also lacks the exact `quote-headers.json` and `status.txt` files required by the frozen contract; its decoded quote and run summary were not substituted.

## Controls

The unchanged Mission 02 test file passed all 12 tests. It covers receipt/quote/target/asset/network substitution, failed or missing evidence, chain/finality/reverted receipts, unique transfer matching, duplicate identities, exact-cap accounting, under-cap overspending, partial evidence exposure, zero-correct denominator, and payment denial. No CI workflow was rerun.

No new request or payment was made. Wallet credentials and the exposed keystore were not accessed or reused. Mainnet ACP, native SOL, gas, the unpaid HTTP 402 attempt, raw headers, payer data, and raw provider answers remain excluded.

This is a bounded post-cutoff accounting replay, not a completed official mission or eligibility claim. Next gate: recover the exact original Dec 4 quote/status bytes and resolve the public response-schema mismatch, without making another purchase.

