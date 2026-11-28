# Phase 5CI — Telegraph SECURITY_REVIEW response compatibility

**Status:** implementation and hosted replay pending review. This phase is a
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
