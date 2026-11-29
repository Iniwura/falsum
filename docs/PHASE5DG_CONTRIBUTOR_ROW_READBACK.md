# Phase 5DG — contributor row-state and provenance readback

**Purpose:** use the documented read-only per-contributor endpoint to inspect the current state and provenance class of the 20 `SECURITY_REVIEW_GENERAL` rows previously reported for the operator-shown Privy address. This closes a narrower evidence gap left by aggregate-only status checks. It does not upload or alter material.

## Official endpoint contract

The [Anjoman contribution guide](https://anjoman.ai/docs/scoring/contribute-evaluation-data) documents:

- `GET /api/evalpool/submissions/mine?submitter=<address>&intent_id=<INTENT>`
- Optional `limit` (default 500, maximum 5,000) and `offset` pagination.
- Returned row metadata includes `intent_id`, `row_hash`, `case_id`, `status`, `provenance_class`, `quality_rules_version`, `created_at`, and `updated_at`.
- Row content is never returned.
- `eligible` means a row is in a frozen snapshot.
- There is no public endpoint for per-row ranking-use records.

The implementation reuses the public address already recorded in the existing Phase 4N read-only checker. It does not repeat or print the address. The address is used only as a query parameter to the public Anjoman node. Redirects are blocked so the identifier cannot be forwarded to a different host.

## What is retained

The script validates the complete paginated response in memory and emits only:

- Total and eligible row counts.
- Counts by row state.
- Counts by `provenance_class`, including the eligible subset.
- Unique row-hash and case-ID counts, plus duplicate case-ID count.
- Page count and a timestamp.

It does not emit the address, row hashes, case IDs, prompts, answers, source URLs, identity digests, or raw HTTP bodies. The workflow has `contents: read`, disables checkout credentials, and makes GET requests only.

## Reproduce

Requires Python 3.11+ and network access to the public development node.

```bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5dg_contributor_row_readback.py' -v
PYTHONPATH=src python -m falsum.phase5dg_contributor_row_readback \
  --out /tmp/phase5dg-contributor-row-readback.json
```

The scoped [GitHub Actions workflow](../.github/workflows/phase5dg-contributor-row-readback.yml) runs the same tests and live GET readback, then uploads an aggregate-only artifact.

## Interpretation boundary

A row reported as `eligible` is in a frozen snapshot under the published state definitions. The per-contributor endpoint does not expose a row-to-snapshot identifier. Even if the aggregate endpoint reports that the latest snapshot is active, these endpoints cannot prove which individual rows are in that active snapshot. The public documentation also says there is no public per-row ranking-use endpoint.

This check therefore cannot establish:

- Current active-snapshot membership for a particular row.
- That any FALSUM row was used to rank a Provider.
- Maintainer acceptance or live evaluator registration.
- Independent expert correctness of any label.
- That the current 14-row generated candidate preview is the source of the 20 previously eligible rows. The preview and the historical contribution are not linked by a committed pre-upload identity map.

The previous 20/20 eligible readback remains a row-state observation, not proof of content quality or network ranking impact. Provenance class is the node's provenance classification, not independent AppSec adjudication. In particular, `unverified` does not mean rejected; it means the node has not attested the source under its published provenance rule.

## Score impact

No score increase is claimed. The live readback is evidence about contributor row state and provenance class only; it does not create a matched-input accuracy comparison, accepted new material, independent developer reproduction, or verified ranking use. Keep the fixed internal 78/100 score unless the evidence materially justifies a category change. Official Evaluators scoring remains separate; no organizer score is assigned.

No wallet signature, payment, provider purchase, upload, POST, transaction, external repository write, or account-setting change is part of this phase.
