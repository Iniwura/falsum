# Phase 5DF — live Telegraph mission Intent readback

**Purpose:** resolve the explicit Phase 5DE blocker before creating or relabelling any Mission 14 evaluation material.

Mission [#202](https://github.com/telegraphprotocol/bounties/issues/202) requires contributors to inspect the live canonical Intent list, exact request/response schemas, and ranked Providers before building. The pinned catalogue snapshot is not a substitute for the live node.

## What the probe does

The read-only probe calls the public development node:

- `GET /engine/v1/intents`
- `GET /engine/v1/intents/{exact-node-returned-intent_name}`
- `GET /engine/v1/intents/{exact-node-returned-intent_name}/miners`

It filters the returned catalogue to the four mission families:

- `SMART_CONTRACT_AUDIT`
- `VULNERABILITY_TRIAGE`
- `SECURITY_REVIEW`
- `CODE_PATCH_VERIFY`

It only requests detail for names actually returned by the node. It never synthesizes `_GENERAL` or any other suffix. For each exact name it records the published request params, response fields, on-chain schema, canonical flag, catalogue miner count, and a privacy-minimized provider summary. Provider endpoint URLs are intentionally omitted from the artifact.

## Safety boundary

- GET requests only.
- No `/engine/v1/ask` call.
- No payment signature, API key, wallet, signature, escrow, transaction, or purchase.
- No third-party application code is executed.
- No external repository is modified.

The workflow has read-only repository permissions. Its artifact is a time-stamped public-node snapshot, not a permanent truth claim; node state can change.

## Reproduce locally

Requires Python 3.11+ and network access to `https://devnode.telegraphprotocol.com`.

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5df_live_intent_probe.py' -v
PYTHONPATH=src python -m falsum.phase5df_live_intent_probe \
  --output /tmp/phase5df-live-intent-readback.json
```

The GitHub Actions workflow runs the same tests and probe, then uploads the aggregate JSON artifact. A missing Intent, null schema, zero provider count, or HTTP failure is recorded as a blocker; it is not converted into a pass.

## Interpretation

A schema is considered complete only when the detail endpoint returns HTTP 200, the returned `intent_name` exactly matches the requested name, and both `request.params` and `response.fields` are published arrays.

A provider is counted only from the live catalogue's `miner_count` or a list returned by the documented miners endpoint. This is not a quality or uptime measurement.

Even if `VULNERABILITY_TRIAGE_GENERAL` is present with providers, that alone does not establish the mission's broader CVSS, active-exploitation, and asset-criticality requirements. A licensed, source-disjoint reference corpus and a valid task/response mapping are still required.

## Decision gate

Do not create new triage evaluation material until the artifact answers all of these:

1. Does the live node publish the exact canonical Intent name?
2. Does its live request schema accept the intended vulnerability identifier and context?
3. Does its response schema expose the fields required by the mission?
4. Are there currently published Providers?
5. Can authentic, licensed, source-disjoint reference records support the fields being scored?

If any answer is no or unknown, preserve the precise blocker and do not relabel existing `SECURITY_REVIEW_GENERAL` rows as triage material.

**Score impact:** none by itself. A read-only schema probe is integration groundwork, not measured improvement, accepted evaluation material, independent reproduction, or adoption.
