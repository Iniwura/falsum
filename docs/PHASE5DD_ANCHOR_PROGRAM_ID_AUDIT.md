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

[Final exact-head Phase5DD run 46231199019](https://github.com/Iniwura/falsum/actions/runs/46231199019) passed on PR head `9efe7d54a01d0bb8e7eb848e60cd4fd3b2f89bf8`. Its 13 focused tests include three new Rust comment/string parser regressions. All 18 PR workflows passed on this head. The aggregate-only artifact is [15298066761](https://github.com/Iniwura/falsum/actions/runs/46231199019/artifacts/15298066761), ZIP SHA-256 `70ab7313f30b7987379b592eeec51f7e3cb97f24663b267348a773f84f6a920d`. Earlier exact-head source runs [46230073645](https://github.com/Iniwura/falsum/actions/runs/46230073645) and [46230292699](https://github.com/Iniwura/falsum/actions/runs/46230292699) also passed.

| Workspace | Programs | Cluster entries | Matches | Mismatches |
|---|---:|---:|---:|---:|
| ResQ | 3 | 6 | 4 | 2 |
| RoundFinancial | 4 | 8 | 8 | 0 |
| **Total** | **7** | **14** | **12** | **2** |

The two mismatches are the same `resq_airspace` program ID in ResQ's localnet and devnet tables. Both Anchor.toml values are 45 Base58 characters / 33 decoded bytes; the pinned Rust `declare_id!` at `resq-airspace/src/lib.rs:35` is 44 characters / 32 bytes. The exact config lines are 21 and 26. The delivery and gating programs match in both clusters. All four RoundFinancial program IDs match both cluster tables and their pinned Rust declarations.

The adapter projection contains one program-level `Needs changes` finding with both config lines as related evidence. The response passed the live off-chain and bounded on-chain shape validators. It never emits `Secure` or `Insecure`. The workflow also passed all parser/contract unit tests and asserted the frozen aggregate result.

The final PR head also hardens Rust declaration extraction. A small lexical scanner ignores line comments, nested block comments, ordinary/raw strings, and byte/C string literals before locating `declare_id!`; it requires exactly one plain, unescaped string-literal argument. Three added regressions cover fake invocations in comments and strings, comment-only source, and non-literal/escaped arguments. This scanner is not a full Rust parser and does not expand macros; the pinned source audit remains a static configuration check.

This is owner-run CI and source-identity reproduction. The RoundFinancial control is not independent developer reproduction, and the mismatch is not an independently adjudicated vulnerability or confirmed deployment outage.

## Limits and score impact

- A mismatch is a static configuration inconsistency, not an independently adjudicated vulnerability.
- The ResQ mismatch is not a confirmed production outage. No Anchor CLI build, deployment, RPC or runtime test is performed.
- The RoundFinancial control is a real separate repository, but not an independent developer reproduction of FALSUM.
- No external repository was modified. No maintainer confirmation or adoption is claimed.
- This does not establish scanner accuracy, precision, recall, false-acceptance or false-rejection rates.
- No Telegraph material acceptance, active ranking use, or official organizer score is inferred.

**Score impact: none pending independent validation or actual ecosystem use.** The fixed internal score remains 78/100 (19 technical, 17 evaluation coverage/originality, 13 measured improvement, 18 evidence/reproducibility, 11 ecosystem impact/adoption). Official Evaluators scoring remains separate and unassigned. No demo below the user's 90/100 gate.
