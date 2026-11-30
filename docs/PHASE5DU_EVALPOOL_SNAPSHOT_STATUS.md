# Phase5DU — public EvalPool snapshot status

## Purpose

Read the public aggregate status for `SECURITY_REVIEW_GENERAL` from the documented Anjoman endpoint:

`GET https://devnode.telegraphprotocol.com/api/evalpool/status?intent_id=SECURITY_REVIEW_GENERAL`

The check uses no submitter address, credentials, payment, model inference, wallet, signature or write endpoint. It records the latest snapshot, the active snapshot, current epoch and aggregate contributor counts.

## Interpretation

- `snapshot` is the most recently frozen snapshot.
- `active_snapshot` is the snapshot the current epoch uses.
- If their corpus versions differ, the latest snapshot is waiting for activation.
- `eligible_submitter_minimum_met` compares the public eligible-submitter count with the documented minimum.
- `per_row_usage_proven` is always false. The public endpoint does not expose a per-row miner-use record. Aggregate activation does not prove that any particular FALSUM row affected a miner score.

This check does not query `/api/evalpool/submissions/mine`, because that requires a submitter address and still does not expose per-row scoring use. It does not change or submit evaluation material.

## Reproduction

```bash
python scripts/phase5du_evalpool_snapshot_status.py --out /tmp/phase5du-evalpool-status.json
```

The hosted workflow is [phase5du-evalpool-snapshot.yml](../.github/workflows/phase5du-evalpool-snapshot.yml). It stores only an aggregate, allow-listed JSON report and its SHA-256 response digest. A DNS/network failure is reported as `NETWORK_UNAVAILABLE`, not converted to zero rows or a successful activation claim.

## Score and next gate

The fixed internal score remains **78/100**. A global active snapshot can strengthen ecosystem-state evidence but cannot prove that FALSUM's individual rows were used. Per-row use still requires an authorized, verifiable miner/validator record or maintainer confirmation. No official organizer score is assigned.


## Exact-head result — 30 November 2026

The read-only workflow reached the documented endpoint successfully:

- Exact-head run: [46338250883](https://github.com/Iniwura/falsum/actions/runs/46338250883)
- Aggregate artifact: [15340768021](https://github.com/Iniwura/falsum/actions/runs/46338250883/artifacts/15340768021)
- Artifact JSON SHA-256: `63dc29f430fe0af9d7e2434379bdf21690742d67b715065885bd9484cca0a299`
- Retrieval: `2026-11-30T02:01:02Z`
- HTTP: `200`
- Current epoch: `83`
- Eligible rows: `1,379`
- Rejected rows: `44`, all reported as `near_duplicate`
- Submitters / eligible submitters / minimum: `11 / 11 / 3`
- Latest snapshot and active snapshot have the same corpus version: `e08f9e9d3077c4f3939a7f9c6267d3fcf512078063fd111892656bcec86efb9c`
- Both report `1,379` rows, `11` submitters, activation epoch `11`.

**Interpretation:** the public endpoint confirms that a global `SECURITY_REVIEW_GENERAL` snapshot is active in epoch 83 and that the latest snapshot is the active one. It does **not** expose row-level membership or miner-use records. This run does not prove that any of FALSUM's previously reported 20 eligible rows were included in that snapshot or used in a miner score. The internal score remains unchanged.


## Follow-up review finding — 30 November 2026

A subsequent code review reproduced a transport-integrity edge case with a real http.client.HTTPResponse: when a server declared a Content-Length larger than the bytes it actually sent, read1() returned the short body at EOF without raising. A valid-looking JSON body could therefore have reached the aggregate parser despite being incomplete.

The probe now compares the received byte count with the declared Content-Length after EOF. A mismatch produces INCOMPLETE_RESPONSE with only the declared and received byte counts; the body is not parsed or treated as snapshot evidence. Responses without a Content-Length header remain supported.

Regression coverage uses a socket-pair-backed real HTTPResponse/addinfourl, not a fabricated response object:
- a valid JSON body with a declared length 100 bytes too large must fail closed as INCOMPLETE_RESPONSE;
- a complete body with an exact declared length remains accepted by the fetch layer;
- a complete body without Content-Length remains supported.

Implementation commits: 89a53a140908a5235ebc5fabfbe800656361fb23 and a1ecbe89f5660aed0f73271228d15fcc87037e9f. Regression-test commits: 8d57f36b7cb7cf5a7c9acdb743721c69ca6726b9 and b92626b6c45388d7be1b6139a0a9d0fbf2b524bf.

The final documented PR head for this follow-up is 5fa1e2e6347ab37c70d5943d57d1afd81603758d.

Exact-head hosted verification:
- [Phase5DU workflow 46343807778](https://github.com/Iniwura/falsum/actions/runs/46343807778) completed successfully on this exact head. The live GET returned HTTP 200 and ACTIVE_SNAPSHOT_CONFIRMED at epoch 83; the run executed all 8 focused tests, including the real HTTPResponse truncated-body regression, exact-length control and no-Content-Length control. [Aggregate artifact 15342773526](https://github.com/Iniwura/falsum/actions/runs/46343807778/artifacts/15342773526), ZIP SHA-256 `20f9460e2dba5ca1dc40786546ba48a1c653be3382351e66920d3a2638ac2136`.
- [Foundation matrix and shared protocol run 46343807804](https://github.com/Iniwura/falsum/actions/runs/46343807804) completed successfully across Python 3.11, 3.12 and 3.13; the Phase5CO ingestion and Phase5DP source-pinned patch replay jobs also passed.
- The exact-head Actions listing contained 13 runs: 12 completed successfully and the unrelated Phase5DG source audit remained in progress at the last check.
- The Vercel preview check failed because the free-tier daily deployment quota was exhausted. No upgrade or payment was attempted.

The transport correction is now verified by the dedicated hosted workflow and the repository test matrix. PR #204 remains open pending final review and completion of the remaining workflow; do not treat the Vercel quota failure as a code-test failure or bypass it with an upgrade.


## Second transport review finding — incomplete chunked framing

A subsequent review reproduced a distinct failure mode: a chunked response can deliver a complete-looking JSON chunk but omit the terminating zero-length chunk. Python's real HTTPResponse then raises http.client.IncompleteRead on the next read. Without explicit handling, that exception escaped the report builder and prevented the sanitized failure artifact from being written.

The fetch layer now catches IncompleteRead separately and returns INCOMPLETE_RESPONSE with bounded metadata: framing type, expected byte count only when the runtime supplies an integer, and bytes already received. It does not include partial response bytes or attempt JSON parsing. The framing label is derived from the response rather than assuming every IncompleteRead is chunked.

Regression tests use real socket-pair-backed HTTPResponse objects:
- truncated chunked JSON without the terminal zero chunk must produce a sanitized INCOMPLETE_RESPONSE report;
- a correctly terminated chunked response remains accepted;
- the earlier Content-Length truncation, exact-length, and absent-length controls remain in the suite.

[Exact-head Phase5DU workflow 46344727440](https://github.com/Iniwura/falsum/actions/runs/46344727440) passed all 10 focused tests and completed a fresh public aggregate read at 2026-11-30 03:04:26 UTC. The response reported HTTP 200, epoch 83, 11 eligible submitters against a minimum of 3, and per_row_usage_proven=false. [Aggregate artifact 15343013353](https://github.com/Iniwura/falsum/actions/runs/46344727440/artifacts/15343013353).

The current code head for this verification was c6c9bf685a7b2a915a8131e3592e9cd5bcfafb40. The Vercel status remained failed due to the free-tier daily deployment quota; no upgrade/payment was attempted. Other broad repository workflows were still running at the last check. The internal score remains unchanged.


## Full review closure and cross-version regression — 30 November 2026

Seven automated review findings were addressed: redirect following, elapsed-time enforcement, missing-vs-null snapshot fields, sanitized transport/validation failure reports, short Content-Length bodies, incomplete chunked bodies, and other HTTP protocol/framing exceptions. The implementation now catches http.client.IncompleteRead separately and other http.client.HTTPException subclasses generically, reporting only bounded metadata and exception type. It never includes partial body bytes or response-derived exception messages.

The focused suite now has 16 tests, including real socket-pair-backed HTTPResponse cases for:
- redirects and off-endpoint final URLs;
- slow-trickle elapsed-time expiry;
- missing snapshot keys versus explicit null;
- Content-Length truncation, exact length, no Content-Length and declared oversize;
- incomplete and complete chunked bodies;
- overlong chunk-size lines (LineTooLong);
- BadStatusLine during open;
- sanitized failure report persistence.

[Foundation workflow 46345520525](https://github.com/Iniwura/falsum/actions/runs/46345520525) passed the complete 1,782-test repository suite on Python 3.11, 3.12 and 3.13. All 16 Phase5DU tests passed in each version. The exact test head was 39ea5d35ad2c6ba6464cb6132e3e71174632b697. The earlier [dedicated live Phase5DU run 46345306436](https://github.com/Iniwura/falsum/actions/runs/46345306436) passed 14 tests and read the public aggregate endpoint at epoch 83; [artifact 15344081148](https://github.com/Iniwura/falsum/actions/runs/46345306436/artifacts/15344081148).

All seven inline review threads were answered and marked resolved. A re-review was requested; no additional inline finding was visible at the last check.

The Vercel status remains failed due to the free-tier daily deployment quota. The GitHub integration returned 403 for branch-protection settings, so whether Vercel is a required check could not be established. PR #204 remains open; do not bypass a failed status or merge until the exact expected head, remaining checks and required-check policy are confirmed.

No score increase is justified. The probe establishes only global aggregate snapshot state, not FALSUM row membership or miner use.
