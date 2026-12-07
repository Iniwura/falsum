# Security policy

## Scope

FALSUM evaluates security-intelligence claims against recorded evidence. It is a research and developer-review tool, not a security certification service or an automatic authorization mechanism. Missing, contradictory or unsupported evidence must fail closed.

The pinned evaluator and supplemental competition records are immutable historical snapshots. No guaranteed support window, SLA or production-grade assurance is asserted.

## Reporting a vulnerability

If a finding could expose credentials, bypass an evidence gate or enable unauthorized actions, do not publish sensitive details in a public issue. Use GitHub's private vulnerability reporting feature under the repository's Security tab if available. If it is unavailable, open a minimal issue requesting a private reporting channel without exploit details or secret material.

Include affected component and revision, reproducible steps using safe local fixtures, expected and observed behavior, impact, and a proposed fix if available. Redact keys, tokens, signatures, payment details, private response bodies and personal information. Do not test third-party systems or paid endpoints without explicit permission.

Public, non-sensitive reproducibility and documentation issues may be reported using the repository issue templates. No bounty, guaranteed response time or permission to exploit is implied.
