# Phase 5CE — Truvian public memo compatibility replay

## Purpose

FALSUM already has a dependency-free response-integrity gate and a historical
Truvian fixture replay (Phase 5AR). That replay parses the published
test-preflight.ts declarations. The Truvian maintainer independently checked
two of those parsed records against stored memos, but the earlier replay did
not retrieve or verify the public memo envelope.

Phase 5CE adds a read-only adapter for Truvian's documented public API:

- GET /api/memo/{id} retrieves an existing signed memo.
- POST /api/memo/verify recomputes the digest and recovers the existing
  signer. Truvian documents this endpoint as free and as making no Telegraph
  request.
- FALSUM recomputes the canonical SHA-256 locally, checks the remote
  verification result, extracts the SECURITY_REVIEW_GENERAL purchase, and
  compares FALSUM's bounded disposition with Truvian's recorded security
  findings.

No preflight, miner, payment, wallet, or transaction endpoint is called.
No memo is created, changed, or deleted. The verification POST is a
non-mutating signature check, not a signing action.

## Frozen inputs

The seven memo IDs and selection rules were committed before the adapter:

- Frozen protocol: data/phase5ce-truvian-memo-replay-protocol.json
- Truvian source commit:
  117e90c6b9024e8f96c0406e4b6f66d59d641422
- Two fixtures (FKLfi2qT, WOYbyG3x) were already checked by the Truvian
  maintainer and are calibration, not independent holdout.
- The remaining IDs are published compatibility fixtures. They are not
  expert labels, blind holdout, or independent reproductions.

The public memo store is bounded. A missing or expired frozen ID is reported
as an external availability failure; the roster is not silently replaced.

## Run

    PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ce_truvian_memo_replay.py' -v
    PYTHONPATH=src python -m falsum.phase5ce_truvian_memo_replay --out phase5ce-report.json

The command performs only the frozen GET and the documented verification
POST. It writes an aggregate-only JSON report. It omits raw answers, token
addresses, and full memo contents.

## Interpretation

The comparison is between two response-handling policies on the same
published application memos:

- CLEAN_CANDIDATE: explicit clean verdict, exact zero count, no reported
  issues, and target identity.
- SCAN_CANDIDATE: no verdict, but complete target-bound scan facts that are
  all below the frozen conservative thresholds.
- REVIEW: missing evidence, target identity, issue, incomplete scan facts,
  unknown honeypot status, or elevated risk.
- FLAG: an explicit blocking verdict, honeypot, or extreme tax in the
  bounded scan facts.

These are routing dispositions, not vulnerability labels or security
clearance. A REVIEW divergence may be more conservative than Truvian's own
finding; it is not automatically a false rejection. An unsafe clean
divergence is recorded when FALSUM proposes a clean/scan candidate while
Truvian's security findings require review or flagging.

## Limits

- The two maintainer-confirmed fixtures are retrospective calibration.
- Truvian's own recorded findings are a compatibility reference, not expert
  ground truth.
- No blind accuracy, false-acceptance rate, false-rejection rate, or
  model-ranking improvement is measured.
- The replay is owner-run; it does not establish Truvian adoption, a
  maintainer-approved patch, or Telegraph network improvement.
- A valid memo signature authenticates the memo envelope, not the truth of
  the miner's security claims.
- CLEAN_CANDIDATE and SCAN_CANDIDATE never grant security clearance or
  authorize a transaction.

## Asset identity gate

Scan facts describe a result; they do not identify the asset that was scanned. FALSUM therefore requires the response summary/issues to contain the exact token address or a non-generic symbol/name from the memo's chain reads. Complete numeric scan facts without that explicit identity remain `REVIEW`. A clean-looking set of percentages must never become a target-bound candidate on its own.

## Hosted replay result — 28 November 2026

[Exact-head workflow run 46149592385](https://github.com/Iniwura/falsum/actions/runs/46149592385) passed the Phase 5CE replay and all eight repository workflow checks. The Phase 5CE job ran 16 unit tests, fetched all 7 frozen public memos, verified all 7 memo signatures, and recorded 0 fetch/integrity failures. Aggregate artifact: [15265340862](https://github.com/Iniwura/falsum/actions/runs/46149592385/artifacts/15265340862), SHA-256 `15b84c95d9808699fee5e2d45d79928072b6f9a3c877d6bd88ae71aa50ce12a7`.

| Measure | Result |
| --- | ---: |
| Exact FALSUM / Truvian security-finding agreement | 4/7 |
| Unsafe clean/scan divergence | 0 |
| Restrictive REVIEW divergence | 3 |
| FALSUM dispositions | 7 REVIEW |
| Truvian security-finding dispositions | 3 CLEAN_CANDIDATE, 4 REVIEW |

Two restrictive divergences are the previously maintainer-confirmed missing-code calibration memos. The third is the published WETH HOLD control: the Truvian security findings include an informational holder-concentration finding and a `security.secure` pass, while FALSUM retains REVIEW because the recorded vulnerability count is not exactly zero. This third difference is unresolved and is not counted as a false rejection.

The comparison remains owner-run compatibility evidence. It is not an accuracy benchmark, independent reproduction, adoption, or Telegraph network improvement. The PR's Vercel check is rate-limited by the free-tier daily deployment cap; no paid upgrade was attempted. No UI changes are included.
