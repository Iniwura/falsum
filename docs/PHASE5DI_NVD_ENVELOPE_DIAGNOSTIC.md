# Phase5DI — NVD raw-response envelope diagnostic

**Status:** four-request NVD envelope observation completed on 30 November 2026; two earlier runs were incomplete due timeouts. The 15-case v2 snapshot has not been captured. This is a separate diagnostic branch and does not modify Phase5DI v1 or PR #184.

## Question

Phase5DI v1 failed closed on its first NVD response. The expected raw-body SHA-256 from Phase5DG was:

\`ff6aefe0fe857dab805495f9dff1633476c70ca66960a81cf299ad42638a3ca3\`

Phase5DI's re-fetch produced:

\`3e2a6729af62e992bd1e40c76a57f11bc1b2eba5860f2e7e4c94d70e6a5cddf3\`

The Phase5DG artifact was downloaded and inspected. Its ZIP SHA-256 matches the frozen protocol, and the archive contains one aggregate JSON report only. That report retains the NVD raw-body hash and selected parsed metadata, but no raw NVD response body, response headers or top-level NVD timestamp. The exact original raw response bytes therefore cannot be reconstructed from the saved artifact.

## Source-code comparison

The pinned Phase5DG and Phase5DI implementations both:
1. issue an unauthenticated GET to NVD's CVE API with \`Accept: application/json\`;
2. call \`urllib.request.urlopen(...).read()\` to obtain the response body bytes;
3. calculate SHA-256 over those bytes before parsing JSON.

HTTP response headers are not included in the digest. The User-Agent differs:
- Phase5DG: \`FALSUM-Phase5DG/1.0 (+https://github.com/Iniwura/falsum)\`
- Phase5DI: \`FALSUM-Phase5DI/1.0 (+https://github.com/Iniwura/falsum)\`

A volatile top-level NVD \`timestamp\` is a plausible explanation, but it is not assumed to be the cause. The diagnostic must observe it.

## Frozen diagnostic method

The protocol is \`data/phase5di-nvd-response-envelope-diagnostic-protocol.json\`. It was committed before this diagnostic implementation.

For only \`CVE-2026-136716\`, the workflow performs four sequential unauthenticated GET requests:
1. Phase5DG User-Agent.
2. Phase5DI User-Agent.
3. Phase5DG User-Agent.
4. Phase5DI User-Agent.

Requests are separated by at least 6.2 seconds. No API key is used. No retries are made; a failed request is recorded and stops the sequence.

For each successful response, the report retains:
- HTTP status and selected response headers;
- response-body byte length and raw-body SHA-256;
- NVD top-level \`timestamp\`;
- SHA-256 of the full parsed JSON object after removing only the top-level \`timestamp\` and canonicalizing JSON key order/whitespace;
- a narrow CVE projection: CVE ID, publication/modified timestamps, vulnerability status and all CVSS v3.1 metric source/type/score/vector/severity fields;
- field-by-field comparison of that projection with the Phase5DG aggregate metadata.

No raw response body or CVE description is written to disk or uploaded. The full canonical payload is hashed in memory; only its digest is retained.

## Interpretation rules

- If raw hashes differ but canonical full-payload hashes match after removing only the top-level timestamp, the parsed JSON payloads are identical apart from that timestamp. Remaining raw-byte differences may include whitespace or object-key serialization order.
- If canonical hashes differ but the saved CVE fields still match, some other response content changed; this does not establish a CVSS metric change.
- If the CVE metadata or CVSS v3.1 metrics differ from Phase5DG's retained values, record source/content drift for those fields.
- Four observations cannot prove a universal NVD API serialization contract or establish causation from User-Agent variation.

**Important:** even if the diagnostic identifies a likely volatile envelope field, it does not recover the original raw bytes. The Phase5DI v1 exact raw-body replay remains unreproducible from the retained Phase5DG artifact. Do not alter v1 hashes, substitute today's bytes into v1, or claim the original 15-case replay passed.

## Next gate

Only after reviewing the diagnostic may a separately versioned Phase5DI v2 protocol be considered. It must preserve v1's failed result, distinguish immutable CVE List records from mutable NVD API snapshots, freeze a new cohort/source observation before candidate execution, and define a defensible content identity. The v2 replay must not be described as reproducing the original Phase5DG raw response bodies.

No VulnRank code is executed in this diagnostic. No provider endpoint, Telegraph \`/ask\`, paid inference, wallet, signature, transaction, external issue or external write is used. No score increase is claimed.


## Results — 30 November 2026

The diagnostic protocol tests passed (10/10) on both exact-head runs. The external observation did not complete all four requests in either run, so both workflow reports correctly remain \`DIAGNOSTIC_INCOMPLETE\`.

### First observation run

[Run 46433843024](https://github.com/Iniwura/falsum/actions/runs/46433843024), code head \`0338f62cd30169e056c0165cc86257409c305276\), uploaded [aggregate artifact 15385282639](https://github.com/Iniwura/falsum/actions/runs/46433843024/artifacts/15385282639). The ZIP SHA-256 was recomputed locally and matches GitHub metadata: \`dfa429513d18bb2ed168a6f6e9b095721d6f0c97f6957a5fa6352e578618db4d\`.

Three of four NVD requests returned HTTP 200. The fourth timed out with no HTTP status. The three successful observations showed:

| Request | Profile | Raw body SHA-256 | NVD top-level timestamp |
|---:|---|---|---|
| 1 | Phase5DG | \`1e82eb83f46e8d8d92d33cca4c2303254c9a14f42dad01e52ac77a6dac3bcc2c\` | \`2026-11-30T13:58:25.433\` |
| 2 | Phase5DI | \`59cfed5ffcd55e3aeccc9932b67724aa23d9554ddb5348691012ebfd0692257c\` | \`2026-11-30T13:58:31.741\` |
| 3 | Phase5DG | \`2ccc0e9a90750da7e8d60177a8789493ef8fcdf9cc0fbf8b5542bdc1a6e4eb1f\` | \`2026-11-30T13:58:38.087\` |

All three responses were 3,583 bytes. Their full parsed-payload SHA-256 after removing only the top-level timestamp was identical:

\`b4cbf6e5db848a64682f0059a7cff1a47cfea3351619161146175a9f0a8759e8\`

This confirms that the raw response bytes were not stable between requests even though the parsed JSON payload, after excluding the volatile top-level timestamp, was identical across these three observations. The two User-Agent profiles did not produce an observed difference in that canonical payload.

### Comparison with the retained Phase5DG fields

The current NVD response projection differed from the earlier Phase5DG report in two fields:

| Field | Phase5DG retained value | Current three responses |
|---|---|---|
| \`lastModified\` | \`2026-11-28T05:17:40.107\` | \`2026-11-30T13:13:17.500\` |
| \`vulnStatus\` | \`Modified\` | \`Analyzed\` |

The following retained fields still matched:
- \`published\`: \`2026-11-26T01:17:10.517\`.
- NVD-primary CVSS v3.1 count: 0; primary score: null.
- Secondary CVSS v3.1 metric: 9.8, same source UUID, type and vector.

This is actual NVD record-metadata drift since Phase5DG, while the inspected CVSS v3.1 metric remained unchanged. Because the original raw Phase5DG body was not retained, the old raw digest cannot be decomposed to prove how much of its mismatch came from the top-level timestamp, serialization, or the later CVE metadata update.

### Complete four-request observation run

[Run 46434986490](https://github.com/Iniwura/falsum/actions/runs/46434986490), tested code head `acf1e2d0ca86721b4d9db3683185e5240cb7044a`, completed all four requests successfully. The ten offline tests passed, the live diagnostic returned `DIAGNOSTIC_COMPLETE`, and [artifact 15387461142](https://github.com/Iniwura/falsum/actions/runs/46434986490/artifacts/15387461142) was uploaded. Its ZIP SHA-256 was recomputed locally and matches GitHub metadata: `9540fcbd07ac034d231a3d4f072c19e6926bc4848e271cda32b469eea08aea17`. The archive contains one aggregate JSON report only.

| Request | Profile | Raw body SHA-256 | NVD top-level timestamp |
|---:|---|---|---|
| 1 | Phase5DG | `f30bfcd3fe3992c4dab2bc99cf94e4b3432261036ce68713e31c2ecb58f81608` | `2026-11-30T14:05:33.196` |
| 2 | Phase5DI | `364aa0269b275ba43387842b0b6112d20f0bab0707cf2d3505ce3ef2f52deecf` | `2026-11-30T14:05:39.485` |
| 3 | Phase5DG | `e0961afe4b1f0bab7169cefae2005be00525cb77dc0f42004b5760b6eb873590` | `2026-11-30T14:05:45.810` |
| 4 | Phase5DI | `af2112aa8f4d46f87283ec5a7602808a0d9ab737b8b2646236f7cb597fd3807d` | `2026-11-30T14:05:52.162` |

All four bodies were 3,583 bytes and returned HTTP 200. All four raw SHA-256 values differ; none matches the original Phase5DG digest. All four canonical full-payload hashes after removing only the top-level timestamp are identical:

`b4cbf6e5db848a64682f0059a7cff1a47cfea3351619161146175a9f0a8759e8`

The four NVD timestamps and HTTP Date headers advance together. The canonical payload is identical across both User-Agent profiles. This is strong direct evidence that the NVD response body is not byte-stable between requests because the top-level timestamp changes (and possibly because of serialization). It does not establish the exact original Phase5DG body because those bytes were not retained.

The current NVD record fields remain consistent with the previous three-response run: `lastModified=2026-11-30T13:13:17.500`, `vulnStatus=Analyzed`, published timestamp unchanged, no NVD-primary v3.1 metric, and one unchanged secondary 9.8 metric.

### Second observation run

[Run 46433901771](https://github.com/Iniwura/falsum/actions/runs/46433901771), code head \`496607fd39e50ae759e542fe496cb82fe5301664\`, uploaded [aggregate artifact 15385941903](https://github.com/Iniwura/falsum/actions/runs/46433901771/artifacts/15385941903). Its ZIP SHA-256 was recomputed locally and matches GitHub metadata: \`8b2a455cd33f68181ef71fa54700f887160c9de700b8e02218eac39db53f8a95\`.

The first request timed out with no HTTP status, so no source observation was added by this run. Both artifacts contain only the aggregate JSON diagnostic report.

### Decision

1. The exact Phase5DI v1 raw-body replay remains **not reproducible from the saved Phase5DG artifact**. Its original 15-case run remains failed closed: zero of 15 NVD response hashes authenticated and zero VulnRank comparisons ran.
2. A volatile NVD top-level timestamp is confirmed as a source of byte-level response variation across repeated current requests. The canonical payload was stable across the three successful observations when only that top-level field was removed.
3. NVD's CVE metadata also changed since Phase5DG (\`lastModified\` and \`vulnStatus\`), while the first case's observed CVSS v3.1 secondary metric remained unchanged.
4. Do not modify the v1 expected digests or substitute current response bytes. Do not claim that the original 15-case replay passed.
5. A separately versioned v2 may use a canonical full-payload digest that excludes only the top-level timestamp, but it must freeze a new NVD snapshot and explicitly label NVD API data as mutable. It must not claim to reproduce Phase5DG's original response bodies. One complete four-request observation now exists, but two earlier runs timed out. If a 15-case v2 capture is attempted, freeze its capture protocol first, preserve the 6.2-second pacing, and fail closed on any incomplete response. Do not execute VulnRank until all 15 current NVD snapshots are authenticated and the new replay protocol is frozen.
6. No score increase is justified. Internal score remains **78/100**.


## Exact CVE identity binding — 30 November 2026

A code review found that the diagnostic projection recorded the returned CVE ID but did not compare it with the frozen query ID when deciding whether the retained Phase5DG fields matched. The NVD endpoint is queried with a pinned CVE ID, so the response must be bound back to that same identifier rather than relying on the request URL alone.

The diagnostic now rejects a response whose single returned CVE ID differs from the frozen query ID, classifying the observation as incomplete rather than accepting a different CVE. It also includes `cve_id` in the Phase5DG stable-projection comparison and adds a regression test for a mismatched returned CVE ID.

This is a conservative source-identity correction to the diagnostic only. It does not alter Phase5DI v1 hashes, reconstruct the missing original response bodies, execute VulnRank or change the score. Exact-head CI for the amended branch is pending.
