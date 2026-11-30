# Phase5EP v2: audit the auxiliary VulnSage source table

The v1 inspection established that the 154 MB LFS database contains 593 historical vulnerability rows and ten researcher-run model tables. Its SQLite schema also lists a separate \`new_vulnerabilities\` table. The table name was observed, but its row count, columns and contents were not queried in v1.

The v2 protocol freezes a metadata-only audit of that table before reading its contents. It compares aggregate CVE/commit intersections with the historical base table and the already-frozen nine-record Phase5EO source cohort. It also checks whether any of the ten model tables contain outputs for the auxiliary records.

The audit emits only counts and schema names. It does not export CVE IDs, commit SHAs, code, prompts, answers or reasoning text.

## Reproduction

The Phase5EP workflow downloads the same pinned LFS object once, verifies its SHA-256 and size, and runs both the v1 inspector and this v2 audit. The v2 protocol is \`data/phase5ep/vulnsage-new-table-audit-v2.json\`.

## Interpretation limits

A zero overlap with the 593-row base table would establish identifier separation only. It would not establish a blind holdout, human answer labels, same-intent provider responses, or FALSUM accuracy. Model-table coverage is reported separately. If no model table covers the auxiliary rows, the nine-record source cohort has no paired model outputs in this database and cannot support a matched-input benchmark.

No score increase is permitted from this audit.

## Verified result — 30 November 2026

Exact-head Phase5EP workflow: [46473407900](https://github.com/Iniwura/falsum/actions/runs/46473407900). Metadata-only artifact: [15404107852](https://github.com/Iniwura/falsum/actions/runs/46473407900/artifacts/15404107852). The workflow ran on head `ed511a64faa9a6c793ecf603ec4f19904cd97063`.

- The 154,038,272-byte LFS object matched its pinned SHA-256; SQLite `quick_check` returned `ok`.
- The auxiliary table has 9 rows and only three columns: `COMMIT_HASH`, `VULNERABILITY_CVE`, `VULNERABILITY_CWE`.
- All 9 CVEs, all 9 commit hashes and all 9 exact CVE/commit pairs match the frozen Phase5EO source protocol. Its Git blob SHA-1 was verified before comparison.
- The 9 identifiers have zero overlap with the historical 593-row base table. This is identifier-disjoint input coverage, not a blind holdout.
- None of the ten model-output tables contains any of these 9 commits. Model-output coverage is 0/9.
- The table contains 4 CWE categories: CWE-129 (1), CWE-190 (2), CWE-476 (5), CWE-770 (1).

**Result:** an independently sourced, identifier-disjoint nine-record input cohort exists, but it has no paired model outputs, no human answer/reference labels and no same-intent Telegraph provider responses. It cannot support the requested matched-input benchmark. This is the precise corpus blocker, not a negative FALSUM accuracy result.

No candidate comparison, accuracy, false-accept, false-reject or Telegraph ranking metric was computed. The internal score remains unchanged.
