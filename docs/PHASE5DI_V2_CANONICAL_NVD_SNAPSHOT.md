# Phase5DI v2 — canonical NVD source snapshot capture

**Status:** capture protocol frozen and implementation prepared; 15-case source capture not yet executed. This is a new versioned source snapshot, not a repair or replay of Phase5DI v1.

## Why v2 exists

Phase5DI v1 pinned raw NVD response-body SHA-256 values copied from Phase5DG. The Phase5DG artifact did not retain the raw response bodies. A four-request diagnostic showed that NVD's top-level \`timestamp\` changes between requests: four raw body hashes differed, while the canonical full-payload hash was identical after removing only that top-level timestamp. The current NVD record also has later \`lastModified\` and \`vulnStatus\` values than Phase5DG, so the current source snapshot is not the historical Phase5DG snapshot.

The v1 protocol and failed result remain unchanged. V2 therefore captures a new NVD snapshot rather than claiming to reproduce the original raw bytes.

## Frozen capture protocol

The protocol is \`data/phase5di-nvd-v2-capture-protocol.json\`. It was committed before the v2 capture implementation.

- Same 15-case cohort and order as v1: 11 CISA KEV members and four non-KEV controls.
- Immutable CVE List records remain pinned to CVEProject commit \`1ce249afb15c70b9c583c447e65a4d371b5fbdec\`, each with its exact Git blob SHA-1.
- Immutable CISA KEV remains pinned to CISAGov/kev-data commit \`2e72167134c741e68926dacbbb632ab543b28f13\`, including the frozen catalog version, release date and file blob SHA-1.
- NVD API 2.0 is treated as a mutable source snapshot. Each CVE is fetched individually in cohort order with an unauthenticated GET, a 6.2-second minimum interval, 60-second timeout and one attempt per CVE.
- The snapshot identity is SHA-256 of the complete parsed NVD JSON object after removing only the top-level \`timestamp\`, then canonicalizing UTF-8 JSON with sorted keys and compact separators. All other JSON fields remain in the hash.
- The raw response-body SHA-256 is retained as diagnostic metadata only; it is not the v2 identity gate.
- Each response must return HTTP 200, exactly one result, the requested CVE ID, and non-empty \`published\`, \`lastModified\` and \`vulnStatus\` fields.
- The report separately records CVE List metadata and NVD API metadata. It does not substitute immutable CVE List values for mutable NVD values.
- No raw NVD body, CVE description or full CISA feed is persisted or uploaded.

## Capture implementation

\`src/falsum/phase5di_nvd_v2_snapshot_capture.py\`:
1. verifies the exact v1 protocol blob and exact 15-case cohort inheritance;
2. verifies the pinned CISA KEV Git blob, metadata and all 15 membership flags;
3. verifies each pinned CVE List Git blob and retains only IDs, dates, assigner and CVSS v3.1 metadata;
4. fetches the 15 NVD records at the frozen pacing;
5. emits a complete aggregate snapshot only when all 15 records authenticate.

A timeout, HTTP error, malformed response, identity mismatch or source hash mismatch stops the capture and emits an incomplete aggregate report. Partial safe metadata is retained for diagnosis, but an incomplete report cannot be used to create the replay protocol.

The manual-only workflow is \`.github/workflows/phase5di-v2-nvd-snapshot-capture.yml\`. It runs offline unit tests first and uploads only \`phase5di-nvd-v2-source-snapshot.json\`.

## Replay gate

No VulnRank code executes during capture. A separate Phase5DI v2 replay protocol must be frozen from a complete 15-case snapshot report before the provider is run. The replay must re-fetch each NVD response and require its canonical full-payload hash to match the frozen snapshot. Any changed NVD content fails closed.

V2 is a new current-source benchmark. It must not be described as exact reproduction of Phase5DG's original NVD raw response bodies or as a repair of v1's failed result.

No paid request, provider endpoint, Telegraph \`/ask\`, API key, wallet, signature, transaction, external write or maintainer contact occurs during source capture. No score increase is claimed.
