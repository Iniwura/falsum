# Mission 14 score-authority freeze — 2026-12-04

Before any Mission #14 payment or provider execution, the independent reference evidence for `CVE-2023-25915` was frozen from two authoritative records.

| Authority | Metric | Score | Severity | Vector |
|---|---|---:|---|---|
| NVD primary (`nvd@nist.gov`) | CVSS v3.1 | 8.8 | HIGH | `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H` |
| DIVD CNA | CVSS v3.1 | 9.9 | CRITICAL | `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:C/C:H/I:H/A:H` |

The live `VULNERABILITY_TRIAGE_GENERAL` response-field description explicitly says “NVD primary score,” so this integration resolves the provider contract to `NVD_PRIMARY`. If that live authority description is absent or changes to an unspecified form, the consumer returns `HOLD_AUTHORITY_AMBIGUITY` and does not reject either authoritative score.

The target is CISA KEV-listed, so a verified score produces the bounded action `IMMEDIATE_REVIEW_DUE_TO_KEV`; this is a severity-triage decision, not exploitability proof, asset exposure, security clearance or automatic remediation.

## Response controls

The authority-aware consumer and eight focused tests cover:

- NVD-authoritative `8.8`: verified, HIGH, immediate KEV review.
- NVD-authoritative `7.5`: score mismatch, manual-review hold.
- `9.9` with unspecified authority: ambiguity hold, not rejection of DIVD’s authoritative score.
- Missing response: missing-score hold; zero is never invented.
- Invalid/non-finite/out-of-range responses: invalid-score hold.

Machine-readable reference freeze: [mission14-cve-2023-25915-reference.json](../data/mission14-cve-2023-25915-reference.json).

Updated preflight evidence: [mission14-live-preflight-2026-12-04.json](../evidence/mission14-live-preflight-2026-12-04.json).

No payment, answer request, historical verification, signer or evaluator action occurred.
