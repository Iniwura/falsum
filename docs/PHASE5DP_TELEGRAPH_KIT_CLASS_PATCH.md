# Phase5DP — target-family class correction proposal for the official Telegraph adapter kit

**Status: locally reproducible proposal; not upstream adopted.**  
**Internal score impact: none. Keep 78/100.**

## Why this patch exists

The source-pinned node-derived catalogue at
[telegraphprotocol/bounties@d0789fe](https://github.com/telegraphprotocol/bounties/commit/d0789fe004372341bf53121e9468ee66bd8bd0b2)
marks both target families and their current `_GENERAL` Intents as `judgment`:

| Family / Intent | Node family class | Node Intent class | Request params | Answer fields |
|---|---|---|---|---|
| `SECURITY_REVIEW` / `SECURITY_REVIEW_GENERAL` | judgment | judgment | `target` | `verdict, vulnerability_count, issues, summary` |
| `VULNERABILITY_TRIAGE` / `VULNERABILITY_TRIAGE_GENERAL` | judgment | judgment | `cve_id` | `cvss_base_score` |

The pinned offline kit at
[telegraph-wasm-baseline@a2f02cd](https://github.com/telegraphprotocol/telegraph-wasm-baseline/commit/a2f02cd52bff4e2969d5db01658806a2daa22cf5)
places both families in `compiledHybrid`. Its `ResolveClass` trims the `_GENERAL`
suffix and uses the compiled family class when no DB class is loaded. An explicit
`--class judgment` is therefore rejected for these two target families by the
pinned offline resolver.

The kit's existing `pkg/adapterbuild/class_test.go` also hard-codes
`VULNERABILITY_TRIAGE` as hybrid. The patch updates that regression test and adds
explicit resolver cases for both families and both `_GENERAL` children. This is
important: the patch must pass the real upstream tests, not only a FALSUM-added
test that asserts the proposed behavior.

The node catalogue is generated from the node and is the stated source of the
kind the network scores. The adapter kit's own resolver says a package built for
the wrong class is refused by nodes at install time. A locally successful
`adapterbuild` using the stale class would not establish network compatibility.

## Frozen patch

[Patch file](../patches/phase5dp-telegraph-kit-judgment-class.patch)  
[Protocol](../data/phase5dp-telegraph-kit-class-patch-protocol.json)

The proposal moves only `SECURITY_REVIEW` and `VULNERABILITY_TRIAGE` from
`compiledHybrid` to the Judgment section of `judgmentOrHybrid`. It preserves
the adapter whitelist membership and updates the official resolver regression
test. It does not change any other family.

- Whitelist size remains 31.
- Compiled Judgment count changes 11 → 13.
- Compiled Hybrid count changes 20 → 18.
- Patch SHA-256:
  `9e7d6eadfb26597497bd2ccac35db201bb3b771eb553214d0b50eda0eea9d202`.

**This is deliberately target-specific, not a global class-map reconciliation.**
The preceding audit found 18 class mismatches among the 31 adapter-whitelist
families. This proposal addresses two; 16 remain. It does not claim the other
families are correct.

## Reproduction and validation

The `phase5dp-telegraph-kit-class-patch` job in the existing
[Foundation workflow](../.github/workflows/ci.yml) runs the reusable
[validation script](../scripts/phase5dp_validate_telegraph_kit_patch.sh). It
checks out both official repositories at their exact pinned commits, verifies
the source Git blob IDs, parses the node catalogue's family and child classes,
applies the frozen patch, and executes the actual official Go resolver tests
with FALSUM's additional regression cases injected into the temporary kit
checkout.

It then runs:

- `go test ./pkg/scoring/catalog ./pkg/adapterbuild`
- `go build ./cmd/adapterbuild`

The workflow does not modify either upstream repository. The injected tests
cover both family names and their `_GENERAL` children, explicit Judgment
acceptance, explicit Hybrid rejection, and representative unchanged Judgment
and Hybrid controls. The official `TestResolveClass` expectations are updated
inside the patch itself.

Local protocol check:

```sh
python -m unittest discover -s tests -p 'test_phase5dp_telegraph_kit_class_patch.py' -v
bash scripts/phase5dp_validate_telegraph_kit_patch.sh
```

The second command requires network access, Python, Go 1.25.7 and Git. The
Foundation workflow job runs it on the PR head and uploads only the aggregate
summary, frozen protocol and patch.

## Limits and next action

- The connected GitHub integration has read-only permission on
  `telegraphprotocol/telegraph-wasm-baseline`; no upstream PR or branch was
  created.
- The patch is not maintainer-confirmed or upstream merged.
- Sixteen other audited class conflicts remain outside this target patch.
- This does not repair the failed Phase5E dataset/model gates, create provider
  responses, validate an adapter package, establish Anjoman material acceptance,
  or prove ranking improvement.
- PRs [#192](https://github.com/Iniwura/falsum/pull/192) and
  [#193](https://github.com/Iniwura/falsum/pull/193) remain draft; their failed
  data/model gates are not overridden by this resolver patch.

No provider or paid calls, model training, package export, upload, registration,
wallet/signature action, official submission, or external publication occurred.

**Next:** obtain a maintainer-confirmed class reconciliation or updated official
kit source. Then re-pin both sources and rerun the complete class audit before
any adapter package build. Continue seeking a licensed, source-disjoint,
same-intent provider-response corpus; do not claim this patch as measured
improvement or external adoption.
