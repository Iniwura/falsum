# Phase 5DD — source-bound Anchor program-ID consistency audit

**Status:** protocol frozen before implementation; exact-head real-source replay pending.

## Why this check exists

Solana's official deployment guidance says an Anchor workspace's program address must match in both the root `Anchor.toml` cluster table and the Rust `declare_id!` invocation. A stale or malformed address can cause clients to target the wrong program or fail runtime ID checks: [Solana deployment assets](https://solana.com/docs/tools/deployment-assets).

Phase5DC found this exact class of discrepancy in the pinned ResQ workspace. The existing two-line correction proposal is local-only and has not been submitted to ResQ. Phase5DD turns the check into a reusable, source-bound audit and adds a second real Anchor application as a clean control.

## Frozen source roster

The protocol is [data/phase5dd-anchor-program-id-audit-protocol.json](../data/phase5dd-anchor-program-id-audit-protocol.json). It was committed before the audit implementation.

| Workspace | Exact commit | License | Programs | Cluster tables |
|---|---|---|---:|---:|
| [ResQ Programs](https://github.com/resq-software/programs) | `76ac2d3765b7d5defa403c1b141e898782b4c923` | Apache-2.0 | 3 | localnet, devnet |
| [RoundFinancial](https://github.com/alrimarleskovar/RoundFinancial) | `bdb6c08a80ec545e9a9947fbe16ac844dce61f9c` | Apache-2.0 | 4 | localnet, devnet |

The manifest pins the Git blob SHA-1 for each `Anchor.toml`, LICENSE and program `src/lib.rs`. The audit rejects any commit or blob mismatch before parsing. Program-to-source paths are explicit in the frozen manifest; it does not guess crate paths from names.

## Method

For each of the seven programs in each of the two cluster tables, the audit:

1. Authenticates the exact repository commit and every pinned file blob.
2. Parses `Anchor.toml` and requires the frozen cluster/program roster exactly.
3. Requires exactly one `declare_id!` invocation in each pinned Rust source file.
4. Compares the configured Base58 string with the source declaration byte-for-byte.
5. Independently decodes both strings and requires 32 bytes.
6. Groups multiple cluster mismatches for the same program into one program-level finding.
7. Projects a mismatch into the live `SECURITY_REVIEW_GENERAL` response contract as `Needs changes`, never `Secure` or `Insecure`, and validates both off-chain and bounded on-chain shapes.

The RoundFinancial repository is a separate source-disjoint application control, not an AppSec gold set. The check is a deterministic configuration invariant, not a detection-accuracy benchmark. It does not execute third-party code or tests.

## Reproduction

Requires Git and Python 3.11+. From the FALSUM repository root:

```bash
git clone https://github.com/resq-software/programs.git /tmp/phase5dd-resq
git -C /tmp/phase5dd-resq checkout --detach 76ac2d3765b7d5defa403c1b141e898782b4c923

git clone https://github.com/alrimarleskovar/RoundFinancial.git /tmp/phase5dd-roundfinancial
git -C /tmp/phase5dd-roundfinancial checkout --detach bdb6c08a80ec545e9a9947fbe16ac844dce61f9c

PYTHONPATH=src python -m unittest discover -s tests -p 'test_phase5dd_anchor_program_id_audit.py' -v

PYTHONPATH=src python -m falsum.phase5dd_anchor_program_id_audit \
  --manifest data/phase5dd-anchor-program-id-audit-protocol.json \
  --root resq=/tmp/phase5dd-resq \
  --root roundfinancial=/tmp/phase5dd-roundfinancial \
  --output /tmp/phase5dd-anchor-program-id-audit.json
```

Hosted replay: [Phase 5DD workflow](../.github/workflows/phase5dd-anchor-program-id-audit.yml). The workflow uploads only the aggregate report and its source identifiers, not full source files.

## Exact-head result

Pending. The result section will be updated only from the completed workflow on the final PR head. The expected protocol result is 14 program/cluster comparisons across seven programs: 12 matching entries and two mismatching entries for one ResQ program across localnet/devnet; all eight RoundFinancial entries should match. These are frozen expectations, not reported observations.

## Limits and score impact

- A mismatch is a static configuration inconsistency, not an independently adjudicated vulnerability.
- The ResQ mismatch is not a confirmed production outage. No Anchor CLI build, deployment, RPC or runtime test is performed.
- The RoundFinancial control is a real separate repository, but not an independent developer reproduction of FALSUM.
- No external repository was modified. No maintainer confirmation or adoption is claimed.
- This does not establish scanner accuracy, precision, recall, false-acceptance or false-rejection rates.
- No Telegraph material acceptance, active ranking use, or official organizer score is inferred.

**Score impact: none pending independent validation or actual ecosystem use.** The fixed internal score remains 78/100 (19 technical, 17 evaluation coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). Official Evaluators scoring remains separate and unassigned. No demo below the user's 90/100 gate.
