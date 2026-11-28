# Phase 5CS — PR Guard Verity uncertain-response fail-closed patch

**Status:** proposed upstream patch and owner-run compatibility reproducer. No upstream write or adoption is claimed.

## Finding

The pinned PR Guard normalizer treats Telegraph Verity's historical `uncertain` response with an empty findings array as severity `none`. PR Guard's policy treats `none` as no caution. Replaying the published `5530-review-clean-diff-200-paid.json` fixture therefore produces **SAFE** even though the response itself says:

- verdict: `uncertain`
- findings: `[]`
- `static_security_review_only`
- `dependency_scan_not_performed`

The response also explicitly warns that no findings do not prove the system is secure. This is a fail-open interpretation of an indeterminate result.

## Proposed patch

[`patches/pr-guard-verity-uncertain-fail-closed.patch`](../patches/pr-guard-verity-uncertain-fail-closed.patch) changes only this case:

- Before: `uncertain + no findings -> severity none -> SAFE`
- After: `uncertain + no findings -> severity unknown -> CAUTION`

The patch updates the existing Verity test to assert CAUTION. It preserves the positive SQLi finding path and the existing unconfirmed-high policy.

## Reproduction

The harness clones PR Guard at commit `f9c9c3d109fb75c1e2e7fcd61a709867883666a0`, verifies pinned Git blob IDs for the relevant source and three actual paid response fixtures, and runs PR Guard's real `normalize.js` and `policy.js` before and after applying the patch.

```bash
git clone https://github.com/anvithagowda098/pr-guard.git /tmp/pr-guard
git -C /tmp/pr-guard checkout --detach f9c9c3d109fb75c1e2e7fcd61a709867883666a0
(cd /tmp/pr-guard && npm ci)
node scripts/phase5cs_pr_guard_compat.mjs /tmp/pr-guard before /tmp/phase5cs-before.json
git -C /tmp/pr-guard apply patches/pr-guard-verity-uncertain-fail-closed.patch
node scripts/phase5cs_pr_guard_compat.mjs /tmp/pr-guard after /tmp/phase5cs-after.json
(cd /tmp/pr-guard && npm test)
```

No new miner call, inference, payment, wallet, signature, or network write occurs. The historical fixtures already contain paid receipts; this replay is local.

## Additional fixture controls

- The actual Verity SQLi fixture has two HIGH findings. Both finding line numbers point to exact source-diff lines and exact evidence excerpts. The normalizer-only policy result is CAUTION; PR Guard's deterministic local rule can corroborate the SQL-injection finding and raise the final disposition to BLOCK.
- The actual CodeWire Solidity audit fixture contains reentrancy and access-control findings, but its own metadata says `finding_attribution: not_validated`, `finding_validation: not_performed`, and `source_verification: not_in_pinned_catalog`. PR Guard's policy keeps this critical/high-severity answer at CAUTION while unconfirmed.
- The two Verity fixtures live in a directory named `SECURITY_REVIEW_GENERAL`, but their captured request/result intent is `SECURITY_REVIEW`; their payment receipt intent is respectively `FACT_CHECK` and `FACT_CHECK_GENERAL`. This is recorded as a metadata discrepancy, not treated as proof of misbilling or a canonical-intent response.

## Limits and handoff

- This is an owner-run replay of published external fixtures and pinned public source, not independent reproduction.
- The connected GitHub account has read-only access to `anvithagowda098/pr-guard`; no upstream PR or issue was submitted.
- No adoption, ranking improvement, or security clearance is claimed.
- The proposed patch is ready for maintainer review, but the external write-permission boundary is the exact blocker to upstream submission.

The FALSUM compatibility harness is not a replacement for PR Guard's own local rules or policy. Its purpose is to preserve an indeterminate external answer as REVIEW/CAUTION rather than allowing it to become SAFE.
