# Phase5EP v2: audit the auxiliary VulnSage source table

The v1 inspection established that the 154 MB LFS database contains 593 historical vulnerability rows and ten researcher-run model tables. Its SQLite schema also lists a separate \`new_vulnerabilities\` table. The table name was observed, but its row count, columns and contents were not queried in v1.

The v2 protocol freezes a metadata-only audit of that table before reading its contents. It compares aggregate CVE/commit intersections with the historical base table and the already-frozen nine-record Phase5EO source cohort. It also checks whether any of the ten model tables contain outputs for the auxiliary records.

The audit emits only counts and schema names. It does not export CVE IDs, commit SHAs, code, prompts, answers or reasoning text.

## Reproduction

The Phase5EP workflow downloads the same pinned LFS object once, verifies its SHA-256 and size, and runs both the v1 inspector and this v2 audit. The v2 protocol is \`data/phase5ep/vulnsage-new-table-audit-v2.json\`.

## Interpretation limits

A zero overlap with the 593-row base table would establish identifier separation only. It would not establish a blind holdout, human answer labels, same-intent provider responses, or FALSUM accuracy. Model-table coverage is reported separately. If no model table covers the auxiliary rows, the nine-record source cohort has no paired model outputs in this database and cannot support a matched-input benchmark.

No score increase is permitted from this audit.