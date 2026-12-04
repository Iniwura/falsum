# Mission 14 live preflight — 2026-12-04

This preparation run starts from PR #271 commit `7ce2d7d0b9c3a92eb372d08d70c4f3a969abef6b` and uses the existing Mission #14 source-bound workflow. It does not call a provider for an answer and does not initiate payment.

## Proposed distinct target

`CVE-2023-25915` was selected from the frozen Phase5DO source-authenticated CVE cohort. Its pinned source record carries CVSS v3.1 base score `9.9` / `CRITICAL`, is CISA KEV dated 2026-11-25, and is disjoint from the historical Anchor `SECURITY_REVIEW_GENERAL` purchase. The authorization scope is public CVE triage only; no asset exposure, deployed program or exploitation claim is made.

Exact proposed request:

```json
{"intent":"VULNERABILITY_TRIAGE_GENERAL","params":{"cve_id":"CVE-2023-25915"}}
```

## Live checks

The current public node returned HTTP 200 for the canonical Intent and its detail endpoint. The request schema requires `cve_id: string`; the response exposes numeric `cvss_base_score` in the range 0–10. The miners endpoint returned 43 listed providers, matching the catalogue count. These are availability counts, not uptime, quality, ranking-use, acceptance or mission-completion evidence.

The unpaid POST challenge returned HTTP 402 / x402 v2 for the canonical `/engine/v1/ask` resource. Exactly one approved offer matched the bounded route:

| Field | Value |
|---|---|
| Scheme | `exact` |
| Network | Base Sepolia (`eip155:84532`) |
| Asset | USDC `0x036CbD53842c5426634e7929541eC2318f3dCF7e` |
| Payee | `0xC0A3FB6d3F1f4B54617d29ffbdA4663Af5F96e2e` |
| Cost | `10000` micro-TEST_USDC (`$0.01`) |
| Timeout | 60 seconds |

Two alternate quote routes were present (Solana exact and Sepolia escrow) and were not selected. The valid 42-character payee above was matched against the canonical strict expense-ledger value; stale malformed approval-packet constants were not used.

## Capture and readiness

The new `scripts/mission14-live-preflight.mjs` writer was tested with two focused tests before the live run. It created a fresh private capture with the exact request bytes, raw public schema/provider reads, the 402 quote, decoded quote, quote status/body hash, an allowlisted `payment-required` header, and a SHA-256 inventory. It has no wallet, keystore, signing, payment or retry path.

Readiness: **`READY_FOR_OWNER_APPROVAL_ONLY`**. No payment header, authorization header, credential, wallet or keystore was used; no answer request was made, no historical verification was repeated, and the evaluator was not modified. Execution remains blocked pending separate owner approval for this exact request and quote.

Machine-readable sanitized evidence: [mission14-live-preflight-2026-12-04.json](../evidence/mission14-live-preflight-2026-12-04.json). Raw capture files remain local and are not published.
