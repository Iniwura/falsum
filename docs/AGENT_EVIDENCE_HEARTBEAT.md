# Agent evidence heartbeat — optional evaluator integration

Base: `37affe9362a5030a8a38c61d89d606ec6ffc0d5a`. Pre-implementation contract: `3f08593def0d9d03ab8ecf7a48fecf2e684ef0bd`.

## Why this matters

The official [Personal Agent mission](https://hackathon.telegraphprotocol.com/missions/personal-agent) describes continuous purchases of fresh intelligence in an agent heartbeat. Its examples buy WEB_SEARCH, QUESTION_ANSWERING, WEATHER_CHECK and CRYPTO_PRICE, among other Intents. SECURITY_REVIEW_GENERAL is not established here as a required Intent for commercial use case #21. This contribution is a reusable local security-evidence review step for a potential existing builder, not a claim of mission completion.

OpenClaw [skills documentation](https://docs.openclaw.ai/tools/skills) and Hermes [skills documentation](https://hermes-agent.nousresearch.com/docs/user-guide/features/skills) support skill instructions. The portable draft skill is in `integrations/skills/falsum-evidence-review/SKILL.md`. No agent runtime installation or marketplace publishing has been performed.

## Interface

Input is a bounded JSON projection, not an original provider body, and contains exactly:

- intent: SECURITY_REVIEW_GENERAL
- target: ecosystem, package, version
- references: list of identifiers (maximum 100)
- response: verdict, vulnerability_count, issues, summary

An independently trusted caller supplies the exact-byte SHA-256. Digest equality checks local integrity only; it does not authenticate the producer, original request, receipt, projection completeness or freshness. The pinned Phase5AG source roster is small and historical. The Phase5AR integrity gate is structural, not semantic security review.

Run from repository root:

```sh
PYTHONPATH=src python -m falsum.agent_evidence_heartbeat --expected-sha256 "$EXPECTED_SHA256" < "$APPROVED_PACKET"
```

Only use trusted operator-controlled file paths and digest configuration. The constructed test fixtures are in the test module. Do not derive an expected digest from the incoming untrusted packet. A reviewer may derive it from their own known, locally authored fixture for a reproducibility test, not as origin proof.

The caller must treat all outcomes as review/hold, never clearance:

| Decision | Meaning |
|---|---|
| FLAG_FOR_REVIEW | Negative structured verdict or applicable frozen reference; escalate for review |
| REVIEW_REQUIRED | No such flag established; still incomplete |
| INVALID_INPUT (exit 2) | Invalid, oversized, mismatched or source-validation failure |

All outputs deny automated action and security clearance. No raw answer, target or reference text is returned. No network calls, writes, credentials, payments or child process are part of the gate.

## Verification and limits

`PYTHONPATH=src python -m unittest discover -s tests -p 'test_agent_evidence_heartbeat.py' -v`

This is a deterministic integration contract with constructed packets and the existing authenticated advisory roster; it does not create a holdout, score accuracy or prove independent developer adoption. Exact-head CI is required. No real OpenClaw/Hermes runtime, heartbeat schedule, fresh provider purchase, or external integration is verified by this work. The internal score remains 78/100 and the 90/100 demo gate is unmet. ACP remains suspended. No external outreach, submission or merge is authorized.

## Historical next action (November 2026)

A consenting external builder can review the skill and run it against their locally controlled projection in an existing heartbeat. Actual integration, receipt binding, and commercial mission requirements need separate evidence; do not publish or submit without owner approval.

## Pinned Hermes component replay

The separately committed protocol at `dc6d22fc6b561392998853e27c83b57a93c65c28` pins the official Hermes commit and the three imported module blob identities. The CI harness invokes the original discovery iterator and frontmatter parser with an isolated skill directory, checks normal safe YAML parsing and platform eligibility, and exercises the documented CLI on three constructed inputs. It executes only the authenticated component files, not the full agent, and uses no model, credentials or scheduler. Source: [Hermes skill utilities](https://github.com/NousResearch/hermes-agent/blob/cb4c3f9aa9f1f99314abd6b540c20edf8d64214c/agent/skill_utils.py). Exact-head CI passed for the pinned Hermes component on PR #212 head `9af3cc4497a8921dd0152e2408a89a0d7d355971`. OpenClaw remains untested at full runtime; no real paid or continuous workflow, adoption or score increase is claimed.

## Pinned OpenClaw shared-parser compatibility

Pre-implementation contract: `0fc06d92bbda7022d4be7e887de4f4a4c5aaaf07`. The original [OpenClaw shared frontmatter parser](https://github.com/openclaw/openclaw/blob/9e4e5fa6811cf2c47f3b3f4d08454f5643fc9519/packages/markdown-core/src/frontmatter.ts) and its original record guard are authenticated by Git blob ID at the pinned commit. The isolated CI bundles those unchanged modules using exact direct dependency versions, checks skill name/description, tests invalid and incomplete frontmatter controls, and invokes the local FALSUM CLI for applicable, unknown and digest-mismatch packets. The missing-description control checks absence in parsed output, not actual loader rejection. No skill discovery, full OpenClaw runtime, model calls, scheduling, purchases or adoption are verified by this test. Direct dependency versions are pinned but transitive installation is not lockfile-frozen. Pinned OpenClaw component checks passed on PR #212 exact head `9af3cc4497a8921dd0152e2408a89a0d7d355971`; this is shared-parser/component compatibility, not full OpenClaw runtime or discovery. No score increase or mission completion claimed.

## Reusable GitHub Actions consumer

The original OpenClaw shared-parser workflow [46393946464](https://github.com/Iniwura/falsum/actions/runs/46393946464) passed at exact head `e4cf177b0d45b6c09e70f4dc688211e5260029c7` (11/11 workflows). Its aggregate artifact was generated; full runtime and discovery remain unverified.

The CI consumer contract was frozen at `abcb5f9477face09a21dfe1051680e0f2678cfba`. A Linux caller can now invoke the composite action at `.github/actions/falsum-evidence-review` using a reviewed immutable FALSUM commit, Python 3.12 and packaging 26.4. Use a trusted checkout and caller-controlled path plus independently trusted exact-byte SHA-256; do not run untrusted PR code in a privileged workflow. The action uses isolated Python, bounded regular-file reads, no-follow directory traversal, rejects symlinks/hardlinks and does not echo input contents. Only fixed decision and safety fields are written to the Actions output channel. Invalid input returns nonzero; absent output, failure, or any result requires review/hold. Never condition a merge, deployment, transaction, remediation or security clearance on this action. The action itself makes no network call; installing dependencies and obtaining the action checkout are separate caller operations.

First-party workflow `.github/workflows/agent-ci-consumer.yml` invokes the actual composite action and consumes its outputs for two constructed controls and three rejection controls. This is a usable integration interface, not third-party adoption, independent accuracy, an official evaluator registration or a commercial mission completion. No independent third-party caller has executed it. The first-party GitHub Actions consumer passed on PR #212 exact head; this is owner-run integration evidence only. ACP remains suspended; score remains 78/100.

## Remote distribution and external developer quickstart

First-party composite-action execution [46395160109](https://github.com/Iniwura/falsum/actions/runs/46395160109) passed on `de97518000188bc67bd7aafff26897bd6d4c8b8a`; aggregate artifact [15366180154](https://github.com/Iniwura/falsum/actions/runs/46395160109/artifacts/15366180154) was generated. This remains author-run evidence.

The separate remote-distribution protocol `2425f50e105354477d8332b5bfb597bf6dcf4567` invokes the immutable action through GitHub's repository-based action resolution, without checking out FALSUM into the caller workspace. The test requires both expected review outcomes and rejects a hardlink, a symlinked parent directory and an oversized file (with the correct digest). It publishes only bounded aggregate evidence. The isolated remote-consumer workflow [46395941417](https://github.com/Iniwura/falsum/actions/runs/46395941417) passed on PR #212 exact head; aggregate artifact [15367765823](https://github.com/Iniwura/falsum/actions/runs/46395941417/artifacts/15367765823) was generated. This is an owner-controlled isolated caller workspace, not an independent third-party developer adoption.

Example for an independently controlled, Linux-based workflow (operator-owned packet file must already exist in the caller workspace; digest must come from trusted configuration):

```yaml
permissions:
  contents: read
jobs:
  review:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - run: python -m pip install 'packaging==26.4'
      - id: evidence
        uses: Iniwura/falsum/.github/actions/falsum-evidence-review@de97518000188bc67bd7aafff26897bd6d4c8b8a
        with:
          packet-path: approved-evidence.json
          expected-sha256: ${{ vars.APPROVED_EVIDENCE_SHA256 }}
      - name: Report bounded review result
        if: always()
        env:
          DECISION: ${{ steps.evidence.outputs.decision }}
        run: |
          case "$DECISION" in
            FLAG_FOR_REVIEW|REVIEW_REQUIRED) printf '%s\n' "$DECISION" ;;
            *) printf '%s\n' 'HOLD: invalid or unavailable decision'; exit 2 ;;
          esac
```

The example is not an authorization gate. All outcomes must remain held for human review. Do not run privileged workflows against untrusted code or grant write permissions; no automatic merge, remediation, deployment, signing, purchase or payment is supported. Use a reviewed immutable action commit; do not pin a mutable branch. The example is documented, not itself an independently executed third-party workflow.


## Final exact-head verification — 30 November 2026

PR [#212](https://github.com/Iniwura/falsum/pull/212) head `9af3cc4497a8921dd0152e2408a89a0d7d355971` completed **13/13 PR-triggered workflows successfully, zero failures**.

- Actual composite-action consumer workflow [46395941219](https://github.com/Iniwura/falsum/actions/runs/46395941219) passed.
- Isolated remote consumer workflow [46395941417](https://github.com/Iniwura/falsum/actions/runs/46395941417) passed; aggregate artifact [15367765823](https://github.com/Iniwura/falsum/actions/runs/46395941417/artifacts/15367765823), SHA-256 `ad0bfacf600443e564cceac463c4d517ed396ca4b34f9674b47eb5d7c9da3e9e`.
- Pinned Hermes skill component workflow [46395941535](https://github.com/Iniwura/falsum/actions/runs/46395941535) passed.
- Pinned OpenClaw shared-frontmatter-parser component workflow [46395941537](https://github.com/Iniwura/falsum/actions/runs/46395941537) passed.
- The offline agent-evidence heartbeat and Phase5AG source-contract workflows also passed.

All of these are owner-run GitHub Actions compatibility/reproducibility checks. They do **not** prove a full Hermes or OpenClaw runtime, scheduled heartbeat, real-time paid provider purchase, third-party caller, commercial use, independent adoption, evaluator registration, security clearance or score improvement. PR #212 was draft and unmerged at the November 30 checkpoint; it was archived without merging on December 7. The original internal assessment and suspension status were historical, not current project or competition claims.
