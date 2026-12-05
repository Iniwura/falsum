# Mission 10 — owner-local execution handoff (post-cutoff)
Do not restart the project. Existing implementation at fd2e22792c4d72e875b24a574440f41c6de04cf0, PR 271. Dedicated CI 47316272618 passed. The original capture and configured testnet payment environment are on the owner's PC; no wallet credentials should enter chat, Git, CI or logs.

## A. Historical verification (no payment)
Use repository branch docs/commercial-missions-execution-ledger-20261204. Fetch latest branch and check out without overwriting any dirty work; verify the implementation is present. Node >=22. Use original read-only capture:
```powershell
$capture = Join-Path $HOME 'falsum-telegraph-evidence-2026-12-01T04-09-16-145Z'
$out = Join-Path $HOME ("falsum-mission10-replay-" + (Get-Date -Format 'yyyyMMdd-HHmmss'))
node --test scripts/test-mission10-cost-accounting.mjs
node scripts/mission10-cost-per-verified-answer.mjs "$capture" "$out"
```
Record exact exit status and JSON. Expected only if genuine replay succeeds: one rejected underlying report, 10000 micro test-USDC paid, zero verified correct, null cost per correct, latency unknown. Do not count outer ACP ACCEPT as a correct Telegraph answer. If source bytes drift or RPC rate-limits, report HOLD; preserve original bytes. Do not weaken existing checks to obtain a pass.

## B. Freeze new task before observing answer
Target: Review anchor-lang 1.0.2 for GHSA-c6rc-8jpp-2fgc applicability.
Pinned reviewed source: https://github.com/github/advisory-database/blob/620ebeed9f80c494459e0d84d9a1d5bbd25c9796/advisories/github-reviewed/2026/05/GHSA-c6rc-8jpp-2fgc/GHSA-c6rc-8jpp-2fgc.json
Git blob 6330f908c7aedcfb1fb335aee605939e843cebc6. Affected interval [1.0.0,1.0.2). The exact 1.0.2 release is outside this historical advisory's affected range. This does not establish current vulnerability completeness, unrelated vulnerabilities, general security clearance or deployment approval. New task is not a same-input provider comparison.

## C. One fresh purchase, only after quote approval
Use prior owner-controlled x402 client and local configured Base Sepolia signer. Do not use ACP or mainnet. No new keys, credentials, wallet switching, or payment services. Check exact live Intent schema and ranked availability locally before paying; if unsupported, HOLD. Use canonical general ask route, exact request:
```json
{"intent":"SECURITY_REVIEW_GENERAL","params":{"target":"Review anchor-lang 1.0.2 for GHSA-c6rc-8jpp-2fgc applicability"}}
```
Consult official x402 documentation https://anjoman.ai/docs/using/x402-inference. Fetch unpaid challenge, check scheme exact, Base Sepolia chain 84532, official test USDC asset, resource URL, recipient from quote and amount <=10000 micro-USDC. Confirm actual quote with owner before signing; if balance/quote/schema/provider unavailable stop. One request, one capped testnet charge, no automatic repurchase. Use the approved local x402 flow, never expose or export keys, signatures, or signed payment payload. Capture original UTF-8 request/response, HTTP statuses, sanitized quote/payment-response/Telegraph receipt headers, measured end-to-end elapsed time (separate server duration if supplied), and public signal and RPC evidence. Keep raw files local. If request fails after payment, record actual charge separately and do not repurchase to conceal it.

## D. Verify and account
Do not reuse the historical verifier as if it accepted arbitrary new responses; its exact request, source and receipt IDs are intentionally pinned. Independently authenticate new receipt and payment response against actual quote, exact request/response and signal payload, recompute signal commitment using documented canonicalization where possible, and corroborate confirmed transfer logs, chain/token/payer/recipient/amount and transaction. Record any unresolved identity/custody issue as HOLD. Do not silently trust response flags or treat the quote as settlement. Keep independent reference outcome fixed.
Assess the scoped factual result: explicit correctly bound claim that GHSA-c6rc-8jpp-2fgc does not apply to anchor-lang 1.0.2, supported by cited source, complete and noncontradictory within requested scope => candidate ACCEPT; explicit claim that this advisory affects 1.0.2 => REJECT; ambiguous, contradictory or incomplete report, unsupported broad verdict, source/receipt mismatch => HOLD. Do not auto-accept arbitrary prose or broad security claim. Document exact evidence and why. Reproduce positive/negative/missing-evidence controls separately labeled constructed. No test fixture counts as paid outcome.
Combine only separately verified paid rows of same network and currency, count all verified charges including rejected/held, exact integer micro-USDC; report cost per verified correct as null when zero correct. Do not claim provider leaderboard from different targets or latency percentile from two observations. If transaction shared or accounting ambiguous, HOLD aggregation; account for failure charges separately instead of ignoring. Use existing accounting module only on rows from trusted verifier, never self-asserted fields. Publish sanitized evidence, actual amounts, timings, results, commit, run commands, limitations and chronology in PR 271; update progress ledger. No official submission, merge, or eligibility claim without owner approval and organizer clarification.