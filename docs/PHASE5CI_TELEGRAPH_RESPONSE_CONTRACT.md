# Phase 5CI — Telegraph SECURITY_REVIEW response compatibility

**Status:** implemented and replayed on the exact PR head; see hosted result below. This phase is a
local, read-only adapter compatibility check. It does not register an
evaluator, submit material, call a miner, sign, pay, or write to Telegraph.

## Pinned live contract

The source is the public SECURITY_REVIEW_GENERAL Intent endpoint:

- [Live Intent endpoint](https://devnode.telegraphprotocol.com/engine/v1/intents/SECURITY_REVIEW_GENERAL)
- [Phase 5CG read-only contract audit](PHASE5CG_LIVE_INTENT_CONTRACT.md)
- [Exact-head schema read, run 46157461899](https://github.com/Iniwura/falsum/actions/runs/46157461899)
- Schema SHA-256: 5aa601520e854dafbf822e1fda4d227a699b55423a2c189e1a5d6ef64b1aadf0

| Layer | Field | Observed type/constraint |
|---|---|---|
| Request | target | required string |
| On-chain request | target | string, maximum 256 UTF-8 bytes |
| Off-chain response | verdict | string enum: Secure, Needs changes, Insecure |
| Off-chain response | vulnerability_count | number |
| Off-chain response | issues | list; nested item schema not published |
| Off-chain response | summary | string |
| On-chain response | verdict | same enum, maximum 256 UTF-8 bytes |
| On-chain response | vulnerability_count | number |

The live read did not expose response-field requiredness, a nested item schema
for issues, or an additionalProperties=false constraint. The validator
therefore distinguishes **valid present fields** from **complete local
responses**. Missing response fields are reported but do not become schema
violations. Unknown properties are reported but not rejected. It checks only
that issues is a list; it does not invent an item contract. JSON booleans
are not accepted as numbers, and non-finite Python numbers are rejected.

The on-chain projection includes only verdict and vulnerability_count. It
deliberately excludes issues and summary, which the live on-chain schema does
not expose.

## Truvian same-Intent replay

The existing seven-memo Phase 5CE replay reads published Truvian memo
purchases whose Intent is SECURITY_REVIEW_GENERAL. This phase validates the
actual memo purchase.fields against the pinned off-chain response shape and
derives a redacted on-chain projection. The aggregate report contains field
names, missing/invalid field names and counts only; it never copies raw
summaries, issue contents, target addresses or private evaluation answers.

This is a **same-Intent response-shape compatibility check**, not evidence
that Truvian is an Anjoman adapter, that FALSUM is registered, that the
responses are accepted by a live evaluator, or that their contents are
security-correct. The seven memo IDs are a frozen owner-selected public
sample, not an independent or blind holdout. Signature verification remains
the existing Truvian memo verification endpoint only.

## Reproduce

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ci_telegraph_response_contract.py' -v
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5ce_truvian_memo_replay.py' -v
PYTHONPATH=src python -m falsum.phase5ce_truvian_memo_replay --out /tmp/TRUVIAN-MEMO-REPLAY.json
```

The last command performs bounded public memo GETs and the documented memo
verification POST. It does not buy answers or mutate external state.

## Interpretation

A complete, valid memo response establishes compatibility with the observed
field shape only. It is not an accuracy result. A missing field is not
automatically invalid because the public schema omitted requiredness. The
contract hash must be re-read if the public Intent schema changes.


## Initial hosted result — 28 November 2026 (superseded by Phase 5CJ)

The exact-head [Phase 5CE/5CI run](https://github.com/Iniwura/falsum/actions/runs/46165391322) completed successfully on
`e74c4f0a961a58f9f61989978afbb82f072ae3d9`. Both offline suites passed:
14 live-contract tests and 16 existing Truvian replay tests. The replay fetched
all 7 frozen public memos and verified all 7 signatures, with zero fetch or
verification failures. The aggregate-only [artifact](https://github.com/Iniwura/falsum/actions/runs/46165391322/artifacts/15271163311) has ZIP
SHA-256 `b1607e6f103c0f0fa195b4559dbae712a43eb55d2eb3f8466f1550e584d6eed7`.

**Historical accounting only:** this first report counted three `ok: false`,
`fields: null` purchases as invalid responses. That conflated unavailable
purchases with malformed successful responses. The corrected 4-answered /
3-not-answered accounting is recorded in the Phase 5CJ section below and
supersedes the 5/7-invalid figure.

Against the pinned live schema hash:

- Off-chain response shape: **2/7 valid and complete; 5/7 invalid**.
- Invalid breakdown: 3 memo purchases had no response object; 2 had a
  non-array `issues` field; 1 had a non-number `vulnerability_count`.
- The three absent objects account for three missing occurrences of each of
  the four off-chain fields.
- The on-chain projection was complete for **3/7**. No invalid present values
  remained after projection; missing `verdict` and `vulnerability_count`
  occurrences are reported separately. The projection contains only those
  two fields.

This is a **negative compatibility result**, not a pass for the Truvian
provider or FALSUM adapter. The absent `purchase.fields` objects do not prove
that the upstream HTTP response itself violated the Intent schema. The two
present-field type mismatches are concrete incompatibilities in the memo
records. The replay preserves them instead of coercing nulls or inventing
defaults.

The live schema did not expose response requiredness or an item schema for
`issues`; missing fields therefore remain separate from invalid present
fields. This result does not establish evaluator registration, acceptance,
accuracy, ranking use, independent reproduction, or adoption. No score increase
is justified.

## Phase 5CJ correction — answer availability is not schema conformance

The first Phase 5CI aggregate treated every `purchase.fields` value as a
provider response. That conflated a failed purchase (`ok: false`,
`fields: null`) with a successful response whose payload violates the
observed shape. Truvian's public memo type explicitly allows `ok` to be
false and `fields` to be null. Those cases are an availability outcome, not
a malformed successful response.

This distinction follows the pinned Truvian `Purchase` interface in
[`src/shield/preflight.ts` at commit `117e90c6`](https://github.com/mrnetwork0001/Truvian/blob/117e90c6b9024e8f96c0406e4b6f66d59d641422/src/shield/preflight.ts)
(blob `3de968c428b2a305032d498627ce5858f9696111`), which declares `ok: boolean`
and `fields: Record<string, unknown> | null`.

Phase 5CJ corrects the accounting without changing the frozen seven-memo
roster or the live schema:

- `ok: false` and `fields: null` → `NOT_ANSWERED`; response and on-chain
  schema checks are not applicable.
- `ok: false` with fields → `FAILED_WITH_FIELDS`; preserved as a separate
  failure state, not counted as a successful provider response. FALSUM does
  not assess those partial fields as an answer and returns REVIEW.
- `ok: true` with a non-object payload → `ANSWERED_WITHOUT_OBJECT`; this is
  a malformed successful response and is checked as such.
- `ok: true` with an object → validate present off-chain fields and derive
  the on-chain projection.

The summary now reports purchase count, answered count, not-answered count,
failed-with-fields count, and schema validity only among answered purchases.
The on-chain projection count excludes purchases for which no answer object
exists. A passing projection still means only that its present projected
fields conform; completeness is reported separately.

This is an accounting correction, not a change to the provider, the live
Intent schema, FALSUM's security disposition, or the seven-memo results'
accuracy interpretation. It cannot increase the internal score by itself.

## Hosted Phase 5CJ correction result — 28 November 2026

[PR #148](https://github.com/Iniwura/falsum/pull/148) ran the unchanged
seven-memo roster on exact head
`2472fd53ec1976598bc20ad8dc10b675da0d51cd`. The dedicated read-only replay
[run 46169460773](https://github.com/Iniwura/falsum/actions/runs/46168614969)
passed, and all eight PR workflows passed. The aggregate-only
[artifact 15272796884](https://github.com/Iniwura/falsum/actions/runs/46168614969/artifacts/15272666074)
has ZIP SHA-256
`b7356864164cd4e94d863160e54e9506adb89dd3bdf57426b0fe6f21f3483b47`.

Corrected accounting:

| Outcome | Result |
|---|---:|
| Frozen / fetched / signature verified | 7 / 7 / 7 |
| Fetch or signature failures | 0 |
| Purchases with `ok: true` | 4/7 |
| Purchases with `ok: false`, no fields | 3/7 |
| Valid, complete off-chain responses among answered purchases | 2/4 |
| Invalid off-chain responses among answered purchases | 2/4 |
| Valid on-chain projections among answered objects | 4/4 |
| Complete on-chain projections | 3/4 |
| On-chain projection not applicable (no answer) | 3/7 |

The two answered invalid records are FKLfi2qT (non-array `issues`) and
63zSY25V (non-array `issues` and non-number `vulnerability_count`). The
three `ok: false` purchases are now reported as not answered, not malformed
provider responses. The 63zSY25V projection contains a valid verdict but
omits `vulnerability_count`, so it is valid-present-fields but incomplete.

The security-disposition comparison is unchanged: 4/7 exact
FALSUM/Truvian agreements, zero unsafe clean divergences and three
restrictive REVIEW divergences. This remains owner-run compatibility
evidence, not accuracy or adoption. The earlier 5/7-invalid aggregate is
superseded because it counted three failed purchases as malformed responses.
No score increase is justified.

