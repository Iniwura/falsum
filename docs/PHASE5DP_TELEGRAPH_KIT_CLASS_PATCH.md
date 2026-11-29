# Phase5DP — full adapter-whitelist class alignment proposal

**Status: locally reproducible patch proposal; not upstream adopted.**  
**Internal score impact: none. Keep 78/100.**

## Finding

The pinned node-derived catalogue at
[telegraphprotocol/bounties@d0789fe](https://github.com/telegraphprotocol/bounties/commit/d0789fe004372341bf53121e9468ee66bd8bd0b2)
contains 134 on-network families: 124 Judgment, 4 Hybrid and 6 deterministic.

The pinned offline adapter kit at
[telegraph-wasm-baseline@a2f02cd](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5)
has a bounded 31-family adapter whitelist. Before this proposal, its compiled
map contained 11 Judgment and 20 Hybrid families. A complete source-pinned
comparison found 18 class mismatches, all node-Judgment families classified as
Hybrid by the offline kit. The other 13 whitelist families matched.

The exact 18-family mismatch roster was frozen at 2026-11-29 21:12:15 UTC,
before constructing the full patch. It supersedes the earlier two-family draft
in this PR, which was not merged.

## Proposed correction

[Patch](../patches/phase5dp-telegraph-kit-judgment-class.patch)  
[Protocol and frozen roster](../data/phase5dp-telegraph-kit-class-patch-protocol.json)

The patch moves all 18 mismatched families from compiled Hybrid to Judgment,
preserves the two correctly classified Hybrid families, and keeps the
31-family whitelist unchanged.

| Map | Before | Proposed |
|---|---:|---:|
| Adapter whitelist | 31 | 31 |
| Judgment | 11 | 29 |
| Hybrid | 20 | 2 |
| Class mismatches within whitelist | 18 | 0 |

The two Hybrid controls are `MALWARE_DETECTION` and
`THREAT_INTELLIGENCE`. The 18 corrected families each have one current
`_GENERAL` child Intent; the protocol pins the exact node class, request
parameters and answer fields for every one.

The patch also corrects stale kit comments: the 31-family map is a bounded
adapter whitelist, not a complete catalogue of every on-network Judgment or
Hybrid family. The 97 other on-network Judgment/Hybrid families remain outside
this kit whitelist. Their absence is not described as deterministic and this
patch does not add them.

The official `pkg/adapterbuild/class_test.go` is updated to test all 18
families and their `_GENERAL` children, plus the two Hybrid controls. FALSUM
adds separate tests for the catalog map and resolver.

Patch SHA-256:
`d5c8c1689c4219a4984cea0c212538a2fd4afaf6d7b87b2b755c8e086bfc7132`

Patch Git blob SHA-1:
`0530a32020ee309bf5b6ccffa0f95f92f664a37e`

## Reproduction

The `phase5dp-telegraph-kit-class-patch` job in the existing
[Foundation workflow](../.github/workflows/ci.yml) runs the
[validation script](../scripts/phase5dp_validate_telegraph_kit_patch.sh).

It:
1. verifies the exact node-catalogue and adapter-kit commits and blob IDs;
2. recomputes the full mismatch set and requires exact equality with the frozen
   18-family roster;
3. checks every node family/child class and request/answer schema;
4. applies the patch to exactly three pinned kit files;
5. verifies the resulting 31/29/2 map counts;
6. runs `go test ./pkg/scoring/catalog ./pkg/adapterbuild` with FALSUM
   regression tests injected into the temporary checkout; and
7. builds `cmd/adapterbuild`.

Local protocol check:

```sh
python -m unittest discover -s tests -p 'test_phase5dp_telegraph_kit_class_patch.py' -v
bash scripts/phase5dp_validate_telegraph_kit_patch.sh
```

The second command requires network access, Python, Go 1.25.7 and Git. The
Foundation workflow uploads only the aggregate summary, frozen protocol and
patch.

## Limits and next action

- The connected GitHub integration is read-only on the Telegraph repository;
  no upstream branch or PR was created.
- This proposal is not maintainer-confirmed or upstream merged.
- The patch does not create provider responses, repair the failed Phase5E
  dataset/model gates, export a FALSUM adapter package, establish Anjoman
  material acceptance, or prove ranking improvement.
- PRs [#192](https://github.com/Iniwura/falsum/pull/192) and
  [#193](https://github.com/Iniwura/falsum/pull/193) remain draft; their
  dataset/model gates are not overridden by this class-map patch.

No provider or paid calls, model training, package export, upload, registration,
wallet/signature action, official submission or external publication occurred.

**Next:** seek a maintainer-confirmed update to the official kit, then re-pin
both repositories and rerun the complete source audit before attempting any
adapter package build. Continue seeking licensed, source-disjoint,
same-intent provider-response evidence. Do not claim this patch as measured
improvement or external adoption.
