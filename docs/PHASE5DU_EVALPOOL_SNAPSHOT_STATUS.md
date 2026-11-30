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
