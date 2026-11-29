# Phase5DG: CVE triage source audit

Status: implementation staged for CI. The cohort was frozen in
`data/phase5dg-cve-triage-source-audit-protocol.json` before the parser and
workflow were added.

## Why this exists

The live Telegraph `VULNERABILITY_TRIAGE_GENERAL` readback records one input
(`cve_id`) and one numeric output (`cvss_base_score`). The schema does not
identify the CVSS source or expose the CISA Known Exploited Vulnerabilities
(KEV) status or asset criticality. Phase5DF established that this is the real
material boundary for the current vulnerability-triage mission.

This phase builds a read-only, reproducible adapter audit for that exact
contract. It keeps three different facts separate:

- NVD's own CVSS v3.1 primary score, when NVD has supplied one.
- CNA/ADP CVSS v3.1 scores, which are retained as separately attributed
  evidence and never silently substituted for an NVD primary score.
- CISA KEV membership and its catalog metadata, which indicate a known
  exploitation signal and are not a CVSS score.

NVD explicitly describes CVSS as a severity measure, not a measure of risk:
https://nvd.nist.gov/vuln/Vulnerability-Detail-Pages

## Frozen sources and cohort

The protocol pins the CISA KEV snapshot to
[CISAGov/kev-data commit
`2e72167134c741e68926dacbbb632ab543b28f13`](https://github.com/CISAGov/kev-data/commit/2e72167134c741e68926dacbbb632ab543b28f13).
The catalog reports version `2026.11.27`, 1,808 records, and a release time
of `2026-11-27T18:03:12.5733Z`. Its Git blob SHA-1 is
`605bab62c4453834e61965b3695e774f1ad7a898`. The upstream mirror documents
CC0 licensing: https://github.com/CISAGov/kev-data#licensing

CVE records are pinned to
[CVEProject/cvelistV5 commit
`1ce249afb15c70b9c583c447e65a4d371b5fbdec`](https://github.com/CVEProject/cvelistV5/commit/1ce249afb15c70b9c583c447e65a4d371b5fbdec).
Each of the 15 included CVE record blobs is individually pinned in the
protocol. The audit stores identifiers, hashes and limited metadata, not raw
CVE descriptions.

The frozen cohort contains 15 unique CVE IDs:

- 11 CISA KEV members, spanning April 22 through November 27, 2026.
- 4 controls absent from the pinned CISA catalog. Those four had NVD CVSS
  v3.1 primary scores visible at freeze time: 7.5, 7.5, 6.3 and 7.5.

Two additional entries present in the CISA snapshot,
`CVE-2026-120705` and `CVE-2026-129243`, were excluded before NVD lookup
because their CVEProject records were not present at the frozen CVE List
commit. They remain explicit exclusions in the protocol, not silent drops.

Before any NVD request, the workflow scans every tracked text file at the
immutable FALSUM base commit for exact occurrences of the 15 cohort IDs. Any
match fails the run. This establishes repository-file exact-ID disjointness
only. It does not prove a blind source-family holdout or exclude overlap with
private Anjoman data or model pretraining.

## Execution

The workflow uses only Python's standard library. It:

1. Verifies the exact CISA feed Git blob, catalog version, release timestamp,
   declared record count, unique CVE IDs and frozen membership/dateAdded.
2. Fetches each CVE record from the pinned CVE List commit and verifies its
   Git blob SHA-1, CVE ID, published state, publication date and assigner.
3. Queries the public NVD CVE API 2.0 once per CVE, without an API key, at a
   minimum 6-second interval in accordance with NVD's published unauthenticated
   rate limit:
   https://nvd.nist.gov/developers/start-here#RateLimits
4. Selects only `metrics.cvssMetricV31` entries where
   `source == "nvd@nist.gov"`, `type == "Primary"`, and the CVSS data version
   is `3.1`. Missing or ambiguous NVD primary scores remain missing.
5. Preserves CNA/ADP scores separately and reports source disagreements.
6. Projects an NVD primary score into the live Intent's
   `{cve_id, cvss_base_score}` reference shape only when that primary score
   exists. The projection is explicitly marked as a reference, never as a
   provider response.

The workflow uploads only a sanitized aggregate JSON report. It does not
upload the raw KEV feed, raw CVE descriptions or raw NVD API responses.

## What this can and cannot establish

This is a source-ingestion and contract-compatibility audit, not a paired
provider-response benchmark. It can establish that the public source records
are authentic at their pinned revisions, which records are in KEV, which
CVSS v3.1 scores NVD itself supplies, where CNA/ADP scores differ, and how
many cases can populate the live numeric response field.

It cannot estimate false acceptance, false rejection, coverage of a provider,
or FALSUM model improvement because no authentic same-input Telegraph
provider responses or independently adjudicated answer records are available
for this cohort. No Telegraph `/ask` request is made. No inference, payment,
wallet action, signature, external write or material upload occurs.

The live schema also lacks score-source provenance, KEV membership and asset
criticality. The source audit keeps those facts separate rather than pretending
that a CVSS number alone completes vulnerability triage.

## Score impact and next gate

Score impact is **none** until a separate matched-input provider benchmark,
independent reproduction or real Telegraph material-use confirmation supplies
new evidence. The fixed internal score remains 78/100; official Evaluators
scoring remains separate and unassigned. No demo below the 90/100 pre-demo
threshold.

Next gate: obtain genuine same-intent provider response records and defensible
reference answers under permitted data-use terms, or obtain a qualified
independent developer replay of the pinned source audit. The current run does
not claim either outcome.
