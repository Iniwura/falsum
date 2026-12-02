# Final release retest — owner-relayed report received December 2, 2026

**Evidence classification:** Owner-relayed independent retest report. Reported revision matches current merged main, independently checked by repository readback. Reviewer identity, independence, permission to attribute, original command output and direct publication not yet verified. As of intake, [issue #113](https://github.com/Iniwura/falsum/issues/113#issuecomment-7344409333) has no direct reply to the final-release request. Do not attribute this report to Femtech-web without confirmation. The earlier public Axios critique is distinct. No claim of external production adoption, expert gold, independent comparative accuracy or official scoring impact. Preserve provisional 86/100 pending attribution and reassessment; no automatic double-credit for prior retest.

## Report received (owner-relayed)

- Revision: b3b22c1f395e51536401053ac1f599645ec5d859
- OS: Windows PowerShell
- Python: 3.13.14
- Credentials/payment: none (reported)

| Case | Reported result |
|---|---|
| Answer names requests while target is axios | unknown; target binding missing/ambiguous |
| Version claim plus confirmed remotely exploitable RCE | unknown; separate review required |
| NPM / lowercase rubygems ecosystem input | Correctly classified as applicable |
| No command injection was found. | No positive finding; CLEAN control; FALSUM HOLD_FOR_REVIEW |
| The code is not secure: command injection is possible. | Positive finding and FLAG; FALSUM HOLD_FOR_REVIEW |
| confirms a SQL injection vulnerability | unknown |
| confirms XSS | unknown |
| critical vulnerability | unknown |

Reported regression results:
- test_answer_claims.py: 23/23
- test_phase5ag_reviewed_reference_evaluator.py: 12/12
- test_phase5bp_public_answer_quality.py: 16/16
- Original Phase 5AB receipt tests: 18/18
- Receipt replay: 12/12 authenticated, unchanged 2 / 2 / 6 / 2 partition
- Reviewed advisory bundle: 6/6 authenticated
- Constructed lodash filter: 5 displayed, 1 suppressed
- Original version audit: 10 applicable, 2 inapplicable
- Public answer-quality audit: 18/24 checks, 2 BLOCK_OR_REMEDIATE, 4 HOLD_FOR_REVIEW

Report concludes prior findings resolved, no additional issue in bounded replay. 69/69 reported unit tests across four named suites; do not add artifact checks to test count. Correct abstentions on compound unsupported prose do not demonstrate general semantic correctness. Audit 18/24 is unchanged, not a perfect pass.

## Confirmation required
Ask the actual reviewer to post their own result on issue #113, with exact revision, commands/exit status, redacted original output (or link), and consent for public attribution. If direct publication is unavailable, obtain a reviewer-authored attributable report and permission to cite; do not fabricate identity or logs. Retain failures and caveats. No credentials or hidden evaluation data. No requirement to retest unrelated commercial modules; this report covers named tests only.

No code changes, new payment, deployment or competition submission performed.
