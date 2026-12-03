# Phase5BH — Mission #08 purchased-report evaluator bridge

**Scope:** a bounded independent evaluator for the purchased Telegraph Security Review report used in Virtuals ACP Job 83120. This is not a general corporate due-diligence engine or a general-purpose semantic auditor.

## What Mission #08 asks us to demonstrate

The evaluator must determine whether a provider's purchased report is actually fulfilled by checking its claims, supporting evidence and completeness. It must distinguish:
- **ACCEPT** — the report is complete and its scoped claim is corroborated.
- **REJECT** — a material claim is contradicted by the pinned authoritative source.
- **HOLD** — required information or trusted evidence is missing or cannot be verified.

## Existing live transaction

Job 83120 is the real self-controlled ACP v2 execution already recorded in [Phase5BS](PHASE5BS_ACP_LIVE_JOB_83120.md):

- Buyer/evaluator: FALSUM Buyer, agent \`01a22f5e-2b30-7bcc-b355-ca48018a5625\`.
- Provider: FALSUM, agent \`01a21868-850b-7c91-80de-65e2add32087\`.
- Base Mainnet ACP chain: \`8453\`; job \`83120\`; offering \`verifySecurityReport\`.
- ACP budget/funding: \`0.01\` USDC.
- Telegraph purchase: \`0.01\` test USDC on Base Sepolia (\`84532\`).
- The buyer and provider are separately registered but under the same owner. This is **LIVE_SELF_CONTROLLED**, not independent customer adoption.

The submitted deliverable is already immutable in the completed job history. Do not rewrite it or create another paid job to produce the demonstration.

## Evaluator implementation

The new pure module is \`scripts/lib/mission08-report-evaluator.mjs\`. It is deliberately scoped to the pinned Anchor advisory \`GHSA-c6rc-8jpp-2fgc\` and its reviewed affected interval for \`crates.io/anchor-lang\` (\`>=1.0.0 <1.0.2\`).

The evaluator requires the caller to establish both:
1. the purchased Telegraph evidence is verified; and
2. the exact pinned GitHub-reviewed advisory source is verified.

Only after those checks does it inspect the report:
- requested intent and exact target;
- advisory reference and verdict;
- vulnerability count and report completeness;
- whether the explanation repeats the known false \`Instruction::deserialize\` root-cause claim;
- whether the supported root cause is stated and the fixed version is correct.

A known source contradiction is REJECT even if another field is also missing. A report with no explicit contradiction but missing required fields is HOLD. ACCEPT requires the complete structured report and the supported root-cause explanation.

The helper does not fetch Telegraph or RPC data itself. The existing \`scripts/verify-live-telegraph-anchor.mjs\` performs the live evidence checks first: x402 quote and receipt/payment-response consistency, public signal response, Base Sepolia transaction receipt and matching USDC transfer, and the pinned advisory Git blob. It then calls the new evaluator and asserts that the result matches the historical Job 83120 evaluation.

## Three-outcome demonstration

Running the live capture verifier now also writes \`mission08-three-outcome-replay.json\` alongside the original evidence. It does not modify \`live-evaluation.json\`, whose exact bytes are already bound to the historical ACP submission hash.

| Case | Input | Expected | Meaning |
|---|---|---|---|
| Correct | Constructed complete report with the pinned root cause, affected version, advisory reference and count | ACCEPT | Required claims and evidence agree |
| Incorrect | The actual supplied Telegraph report from the purchased capture | REJECT | It asserts the unsupported \`Instruction::deserialize\` root cause |
| Incomplete | Constructed otherwise-correct report with the vulnerability count omitted | HOLD | Required report field is missing |

The correct and incomplete rows are controlled counterfactuals derived from the same report schema. They are **not** additional live Telegraph purchases or ACP jobs. The incorrect row reuses the actual purchased report. No additional spend is required.

Run the deterministic unit replay:

\`\`\`sh
node scripts/test-mission08-report-evaluator.mjs
\`\`\`

Run the live evidence reconciliation against the original capture directory:

\`\`\`sh
node scripts/verify-live-telegraph-anchor.mjs <original-telegraph-capture-directory>
\`\`\`

Then run the historical ACP settlement verifier against the same directory after placing the original owner-supplied history at the expected path if required by the local workflow:

\`\`\`sh
node scripts/verify-acp-83120-settlement.mjs <original-telegraph-capture-directory>
\`\`\`

The settlement verifier now also requires the three-outcome replay artifact and checks its ACCEPT / REJECT / HOLD results before it proceeds with the read-only Base Mainnet event/receipt replay.

## Verification and limits

The Phase5BH GitHub Actions workflow runs the pure three-outcome replay and the existing Phase5BB, Phase5BC, Phase5BD, Phase5BE and Phase5BG regression suites on Python 3.11, 3.12 and 3.13, with Node 22 syntax checks.

Important boundaries:
- The live transaction is self-controlled; it does not prove third-party adoption.
- The three-case replay contains two constructed counterfactuals and one supplied live report; it is not three live ACP jobs.
- The evaluator is specific to one pinned advisory and known report claims. It is not a general-purpose semantic auditor for arbitrary due-diligence reports.
- The evaluator never authorizes ACP settlement, grants security clearance, or changes a completed job.
- The original Job 83120 deliverable and its recorded flags remain unchanged.
- The live verifier must still be run against the owner's original capture folder to regenerate the replay artifact and confirm byte-for-byte compatibility with the completed ACP submission.

No new wallet, signer, payment, Telegraph purchase, ACP job, or escrow funding is part of this phase.
