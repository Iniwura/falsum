# Mission 14 paid result — 2026-12-04

The single owner-approved request was:

```json
{"intent":"VULNERABILITY_TRIAGE_GENERAL","params":{"cve_id":"CVE-2023-25915"}}
```

It returned HTTP 200 with `cvss_base_score: 8.8`. The live contract identifies the NVD primary score as the selected authority, so the frozen NVD reference matched. The authority-aware consumer returned:

- `VERIFIED_AUTHORITY_SCORE`
- `HIGH`
- `PRIORITIZE_IMMEDIATE_REVIEW`
- `IMMEDIATE_REVIEW_DUE_TO_KEV`

This is a useful severity-triage result only. It is not asset exposure proof, exploitability proof, security clearance or authorization for automatic remediation. If the authority were unspecified, the existing consumer would preserve the ambiguity between NVD `8.8` and DIVD CNA `9.9` rather than rejecting either record.

## Cost, latency and settlement

The approved exact quote was `10000` micro-TEST_USDC (`$0.01`) on Base Sepolia (`eip155:84532`) using the quoted USDC asset and payee. The provider response reported the same cost and `1697 ms` provider duration. Client end-to-end latency was not captured.

The public signal and read-only Base Sepolia RPC verified one successful matching ERC-20 transfer of exactly `10000` micro-TEST_USDC:

- Transaction: [Base Sepolia explorer](https://sepolia.basescan.org/tx/0x69b838d6cdebfa70896daffa58b50eb6d9dfa214764447673b29f38df23fb935)
- Public signal: [Telegraph signal](https://devnode.telegraphprotocol.com/engine/v1/signal/0xb4ffa16b9a75739891d47b92e702fc024bc179e7a70f4dc0e4d813e2af66b520)
- Receipt hash reported inside the paid response payment metadata: `0xc13776a0fa5f62f41127ad1ba14c30e1eab048308be9c979b39e06a428ffd4a4`

## Capture hold

The paid capture writer failed after the paid POST while attempting to create an already-existing `quote-headers.json`. The original paid response and settlement were recovered read-only, but these bytes were never written and cannot be reconstructed:

- original `response-headers.json`;
- original `x-telegraph-receipt` header;
- original `payment-response` header; and
- client end-to-end latency.

The receipt hash above is therefore explicitly sourced from the provider response payment metadata, not from the missing receipt header. The private capture inventory preserves the required files or explicit gap markers. The published status is `HOLD_CAPTURE_INCOMPLETE`; no repurchase is authorized or recommended for this gap.

No automatic retry, additional purchase, mainnet payment, private-key access, exposed-keystore reuse, evaluator modification, or repeated historical verification occurred.

Machine-readable result: [mission14-paid-result-2026-12-04.json](../evidence/mission14-paid-result-2026-12-04.json).
