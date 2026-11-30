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
