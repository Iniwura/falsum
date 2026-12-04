# FALSUM Mission #33 progress ledger

This ledger separates historical evidence dates from actual execution dates. It records bounded verification only; it does not establish organizer acceptance, customer adoption, security clearance, or model accuracy.

| Execution date (UTC) | Reference | Result | Boundary |
| --- | --- | --- | --- |
| 2026-12-01 evidence | Original historical Telegraph capture; response timestamp `2026-12-01T04:10:38.089837709Z`; SHA-256 `917f9b2a39469bd52b45fa65e8f80cf5492489ea9d7f06d2ef8c2ba98056ed5a` | Supplied to the SOC consumer as untrusted historical input | Not a fresh purchase; the consumer does not authenticate purchase custody |
| 2026-12-04 | PR #270 at `946395ace4944e1104fb3e873061eb96b89b5e3d` | Compatibility-corrected code fetched and regression gates passed | Frozen evaluator and evaluator source were not modified |
| 2026-12-04 | Local historical replay with the pinned Anchor advisory | Source-bound advisory validation passed; analyst queue produced 3 HIGH rows and 1 REVIEW row; overall status `REVIEW_REQUIRED` | No security clearance, root-cause confirmation, current-feed freshness, or customer-operation claim |
| 2026-12-04 | Hunyuan preflight | Initial checkpoint recorded no live request because `HUNYUAN_API_KEY` was not visible to that runner process | No key was logged or published |
| 2026-12-04 | Hunyuan live attempt at `2026-12-04T16:59:16.197759Z` | Exactly one international TokenHub request was sent for model `hy3`; provider returned HTTP 400, so no model order was accepted or verified | No retry; no raw response or key was published; queue remained `HIGH, HIGH, HIGH, REVIEW` and status remained `REVIEW_REQUIRED` |
| 2026-12-04 | Hunyuan diagnostic correction | Current Tencent docs match the committed request route, `hy3` Chat Completions model, Bearer authentication, `messages`, `stream`, and `max_tokens`; the handler now captures only a validated six-digit Tencent business error code from future HTTP JSON errors | The prior 400 body was discarded by the old handler, so its exact business code is unavailable. Model activation, key access scope, and key/site region remain unverified; no live retry was authorized |
| 2026-12-04 | Regression verification | Mission #33 focused suite: 15 passed. Repository-wide suite: 1,943 ran, 10 skipped, 20 environment errors | Full-suite errors were Windows symlink privilege failures and missing configured `semver@7.8.6`/`FALSUM_PHASE5BO_NODE_PATH`; no evaluator or frozen protocol was changed |

## Current state

- Historical Telegraph scope check: `HOLD_INCOMPLETE_OR_INVALID` because the supplied historical response has a non-integer vulnerability count. It remains preserved, not relabeled.
- Anchor advisory source binding: `PASS` for GHSA-c6rc-8jpp-2fgc / CVE-2026-45137, pinned Git blob `6330f908c7aedcfb1fb335aee605939e843cebc6`.
- Queue ordering: `HIGH, HIGH, HIGH, REVIEW`; only a future live model response may reorder within those fixed bands.
- Hunyuan live validation: one bounded attempt completed at the Singapore TokenHub international endpoint using model `hy3`; the provider returned HTTP 400 and the fail-closed adapter retained the local queue unchanged. Do not retry automatically.
- Hunyuan documentation comparison: `PASS` for the Singapore/Global endpoint, Chat Completions path, Bearer authentication, `hy3` identifier and request fields. Tencent documents model activation as a console prerequisite, region-specific API-key sites/scopes, and 402/401/403 families for activation, authentication and permission failures; actual console state remains `UNVERIFIED` because no follow-up API or console probe was authorized.
- Hunyuan diagnostic correction: the prior handler did not retain the HTTP error body. The new fail-closed handler retains only a six-digit business code, if present, and never exposes messages, request IDs, raw response content or credentials.

Sanitized checkpoint: [`mission33-2026-12-04-pre-live-verification.json`](../evidence/mission33-2026-12-04-pre-live-verification.json). Sanitized live result: [`mission33-2026-12-04-live-verification.json`](../evidence/mission33-2026-12-04-live-verification.json). Diagnostic record: [`mission33-2026-12-04-diagnostic-correction.json`](../evidence/mission33-2026-12-04-diagnostic-correction.json).
