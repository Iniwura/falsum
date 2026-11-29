# Phase5DI — exact NVD response replay against VulnRank's Telegraph adapter

**Purpose:** re-fetch the exact NVD response bodies authenticated by Phase5DG, verify their frozen SHA-256 digests, and execute the pinned public VulnRank parser, selector and Telegraph adapter on the same 15 real source cases.

This is a source-bound compatibility audit. It is not a provider-response benchmark, not a live Telegraph response, and not a new blind holdout.

## Frozen before implementation

The first Phase5DI branch commit contains only the protocol:

- FALSUM base: `61851676e1559ecf162724a0521b15ca0d531ff3`
- Protocol commit: `837152fcbd4c12cd86435939f30087037c312bea`
- Prior Phase5DG source artifact: [run 46243692539](https://github.com/Iniwura/falsum/actions/runs/46243692539), [artifact 15302544801](https://github.com/Iniwura/falsum/actions/runs/46243692539/artifacts/15302544801)
- Phase5DG artifact ZIP SHA-256: `2f2bcc7c997f646ffdd32f9fde27063fab7d4202568120651c8f7278f2ce529e`
- Phase5DG report SHA-256: `393b3090c660840ebdc80720429430b6a4782a5bb4db37892786a1a2a3b5ab56`
- Frozen CVE List commit: `1ce249afb15c70b9c583c447e65a4d371b5fbdec`
- Frozen CISA KEV commit: `2e72167134c741e68926dacbbb632ab543b28f13`
- Frozen VulnRank commit: `eca43a1e4e260cd4a4bbb985b7606caaf97f6848`

The 15 CVE IDs, CVE record blob hashes, NVD response digests, expected NVD-primary counts/scores, secondary/CNA metric identities and KEV membership are copied from the authenticated Phase5DG aggregate. The protocol contains no raw NVD response body or CVE description.

The source cohort has 11 KEV members and four non-KEV controls. Five cases have an NVD-primary CVSS v3.1 metric; ten have no NVD-primary v3.1 metric but do have a secondary/CNA metric. This cohort was already used by Phase5DG and is not claimed as blind or independent of earlier repository work.

## Exact replay

The workflow:

1. Verifies the pinned CISA KEV blob, catalog version, release timestamp, record count and membership for all 15 cases.
2. Re-fetches all 15 CVE List records at the pinned commit and verifies each Git blob SHA-1 and published CVE identity.
3. Re-fetches the public NVD API response for each CVE at 6.2-second unauthenticated pacing, with no API key.
4. Requires the exact raw-response SHA-256 captured by Phase5DG. Any NVD source drift stops the replay before candidate code is interpreted.
5. Clones VulnRank at the frozen commit and verifies the README, manifest, NVD parser, triage source and adapter Git blob identities.
6. Executes the pinned `parse_nvd`, `select_cvss` and `to_telegraph_answer` function bodies against the actual re-fetched NVD response objects.
7. Compares the adapter's top-level `cvss_base_score` with a strict NVD-primary v3.1 projection from those same raw responses.

The manifest and README describe the scored `cvss_base_score` field as NVD-primary CVSS v3.1. The adapter also emits `cvss_is_nvd_primary`, but that boolean is not part of the manifest's scored-field mapping.

## Interpretation

A secondary/CNA value in `cvss_base_score` is a declared-field provenance mismatch for this manifest. It is **not** proof that the CNA value itself is wrong, and it is not a false-acceptance or false-rejection metric.

The report will retain only per-case CVE IDs, source hashes, metric provenance and aggregate counts. Raw NVD bodies, CVE descriptions and the KEV feed are processed in memory and not uploaded.

## External clarification attempt

A single focused issue was prepared for the VulnRank maintainer asking whether the scored field is intended to be strictly NVD-primary or may intentionally contain provisional secondary/CNA/CVEDB values. GitHub rejected issue creation with HTTP 403, `Resource not accessible by integration`. No issue was posted and no alternate identity was used.

## Reproduction

The scoped workflow installs only Python 3.11, clones the pinned public source, runs the protocol tests, then executes:

~~~bash
PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5di_vulnrank_nvd_replay.py' -v

PYTHONPATH=src python -m falsum.phase5di_vulnrank_nvd_replay \
  --protocol data/phase5di-vulnrank-nvd-response-protocol.json \
  --repository /path/to/pinned-vulnrank \
  --output /tmp/phase5di-vulnrank-nvd-response-replay.json
~~~

The script fails closed on any source hash mismatch. It never calls the VulnRank HTTP endpoint or Telegraph `/ask`, and makes no paid request, wallet action, signature, transaction or external write.

## Score boundary and next gate

No accuracy or model-improvement points are awarded. The audit is a reproducible compatibility result on authentic source records, not provider output. It does not establish external developer reproduction, maintainer acceptance, active-snapshot membership, ranking use, adoption or official Evaluators credit.

The next useful gate is maintainer clarification or an independent developer replay. The connected GitHub integration currently lacks write permission on the VulnRank repository. Do not claim upstream adoption or network impact from this FALSUM-owned workflow.
