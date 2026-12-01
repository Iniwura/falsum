# Phase5BI — current ACP v2 environment and buyer prerequisite reconciliation

**Date:** 1 December 2026  
**Status:** read-only documentation reconciliation; no Virtuals account or wallet changes performed.

## Why this reconciliation is required

The 26–27 November Phase5BF/Phase5BG preparation packet describes the older ACP developer-Sandbox self-evaluation route and treats a platform-designated Sandbox as a required preflight. Current official EconomyOS documentation now describes the production ACP as the result of the earlier sandbox research project, with an event-driven v2 protocol and a production Base-mainnet contract. The old Python SDK README still contains sandbox testing instructions. These are version/environment-specific instructions and must not be conflated.

## Current official v2 documentation checked on 1 December

1. [What is ACP?](https://os.virtuals.io/acp/overview) says ACP began as a sandbox research project and became the current production release. It describes the current event-driven architecture, client/provider/evaluator roles and the Base-mainnet ACP Core contract.
2. [Current CLI Quickstart](https://os.virtuals.io/quickstart) uses browser OAuth via `acp configure`, creates an agent with `acp agent create`, and describes `acp agent add-signer` as a browser-approved P256 signing step required for on-chain signing. It describes `acp client create-job` for hiring and `acp offering create` for selling.
3. [Current client workflow](https://os.virtuals.io/acp/cli/client-workflow) requires the client to start `acp events listen` before creating a job, then uses create-job, fund, complete/reject for the live lifecycle. Funding must match the provider's `budget.set` amount exactly.
4. [Current ACP concepts](https://os.virtuals.io/acp/concepts) defines Client, Provider and optional Evaluator roles per job. It says registered agents are `HYBRID`, so one agent can act as Client or Provider in different jobs. This does not establish that one agent can safely be both parties to the same job.
5. The [older ACP Python SDK README](https://github.com/Virtual-Protocol/acp-python/blob/main/README.md#testing-flow) still documents a Sandbox self-evaluation recipe with two distinct agents, smart-wallet/developer-wallet setup and buyer USDC funding. Treat that as guidance for that SDK/environment, not proof that the current v2 CLI's production path is a platform Sandbox.

## FALSUM-specific state

- Existing FALSUM provider registration is retained: agent ID `01a21868-850b-7c91-80de-65e2add32087`, wallet `0x012501f623e8a45c0de5716d1228d2b61f1b3a0c`, role `HYBRID`, offering `verifySecurityReport`, fixed price `0.01` USDC and 30-minute SLA. This was authenticated and read back on 26 November; it is not a fresh 1 December live API read.
- The owner confirmed on 1 December that no separate buyer agent has been registered.
- Do not create a duplicate FALSUM provider. A separate buyer/client agent is required for the planned self-evaluation of the existing provider's offering.
- The FALSUM provider's current authenticated chain record included Base mainnet `8453`. Do not assume a testnet buyer can call a mainnet-only provider job. The buyer and seller must use the same verified ACP chain for the job.
- The CLI npm package currently reports version `1.0.40`; the fetched repository `main` SKILL.md frontmatter still reports `1.0.28`. Before using a locally installed CLI, check its bundled skill against the installed version and reload the bundled `SKILL.md`; do not rely on a stale copy.

## Approval and execution boundary

The old Phase5BG packet's proposed $0.02 principal ceiling (one $0.01 ACP service job plus one $0.01 Telegraph request) is a proposal, not a spending authorization. Current v2 production docs do not by themselves establish that the older Sandbox gas-sponsorship promise applies to this production job. No native gas amount, sponsored user-operation, buyer funding requirement, or production fee should be assumed without a fresh read-only quote/preflight.

Before any live run, the owner must explicitly approve each of the following against the current authenticated environment:

- creation of one separate buyer/client agent (agent identity and wallet creation);
- the buyer's P256 signer approval and exact signer policy;
- any USDC top-up/funding amount and the chain;
- any paid Telegraph request and its exact quote;
- one ACP job creation, the exact service budget, provider, chain and expiry;
- submission and buyer completion/rejection, including the exact settlement outcome.

A generic instruction to continue FALSUM engineering is not approval for these account, signer, wallet, funding, payment or settlement actions. The local `PROPOSED_BUDGET_CAP_USDC=0.01` is a software guard only, not transaction authority.

## Current blocker and next safe action

Mission 08's provider implementation is prepared and locally tested. The remaining external prerequisite is the separate buyer/client agent and a current, authenticated same-chain route. This ChatGPT session has GitHub repository access but no Virtuals account-write connector, no ACP CLI execution environment, and no connected browser-control context; therefore it cannot truthfully claim to create the buyer or approve its signer here. Continue read-only code, source and test work. When the owner completes the buyer setup or connects an authorized Virtuals execution environment, perform fresh read-only verification first and stop at every approval gate.

No agent was created, no signer was added, no wallet was funded, no transaction was signed or broadcast, no Telegraph payment was made, and no ACP job was created or settled in this phase.


## No-code Console cost warning

The current [Agent Console documentation](https://os.virtuals.io/console) describes a different hosted launch path: it provisions hosting and a wallet, automatically creates an agent token with liquidity pairing, charges a 3 USDC one-time tokenization fee, provides a 7-day hosting trial, and then charges 20 USDC/month from the agent wallet. Do **not** enable the Console/hosted launch path for this buyer merely to create an ACP counterparty. It would add tokenization and recurring hosting costs outside the proposed $0.02 test ceiling.

The current CLI Quickstart instead describes `acp agent create` as provisioning an agent wallet and email inbox; tokenization is a separate optional command. If the owner elects to create the buyer, use the current CLI agent-identity path rather than the hosted Console path, and inspect the exact signer-approval URL and policy before approving. This ChatGPT session cannot run the CLI or click/approve the signer URL.


## Buyer agent created and EVM signer registered — 1 December 2026

The owner completed the Virtuals web-console setup and supplied screenshots confirming:

- Separate buyer/client agent **FALSUM Buyer** created successfully; agent ID: `01a22f5e-2b30-7bcc-b355-ca48018a5625`.
- Provisioned agent email: `falsum_buyer@agents.world`.
- New embedded wallet provisioned. The owner supplied the full public EVM address `0x811b2fc84d52683716973790f8470aadba44b9da`, matching the dashboard's abbreviated `0x811b...b9da`.
- An EC P-256 key pair was generated; the console confirmed **“Public key added successfully”** and shows one signer.
- The owner explicitly confirmed that the private key was saved securely. The private key must never be requested, pasted into chat, committed, or added to project artifacts.
- The EVM signer row displays **VIRTUALS-ONLY** (the official CLI documentation calls the preset `ACP_ONLY` / “Virtuals Only”). The Solana signer policy displays **SET POLICY**. Leave Solana policy unchanged for the Base/EVM test; do not widen the EVM signer policy.
- Agent token was skipped, hosted Console was not enabled, Agent Card was left off, wallet balance remains `$0.00`, and no jobs or activity are shown.

## Network and execution preflight — outstanding

Current official ACP v2 documentation describes multi-chain support: select the chain per job. The official Quickstart and CLI documentation identify Base mainnet as chain ID `8453`; Base Sepolia is a distinct testnet (`84532`). An EVM address is chain-agnostic and does not, by itself, prove which network will be used. The buyer must explicitly use Base mainnet for this test, and the provider's current offering/registration must be freshly read and confirmed on the same chain.

The existing FALSUM provider record was last authenticated/read back on 26 November with Base mainnet chain ID `8453`; that is historical evidence, not a fresh 1 December read. Before funding or job creation, perform fresh read-only checks of the active buyer identity/address, buyer wallet balance on chain `8453`, the provider's identity/offering and chain, and the current signer policy. If these checks cannot be performed with an authorized Virtuals CLI/session, stop and ask the owner to provide the relevant non-secret CLI output or dashboard screenshots. Do not infer a network from the address prefix or the UI abbreviation.

## Financial and mutation boundary

No funds have been deposited, no Telegraph payment made, no ACP job created, no deliverable submitted, and no job completed or settled. The signer-registration screenshot proves public-key registration, not a successful on-chain signing operation. The local `0.01 USDC` cap is a software guard, not spending authority. Obtain explicit approval for the exact chain, provider, job budget, expiry and any Telegraph fee before any paid or on-chain mutation.


## Read-only ACP CLI identity inventory — 1 December 2026

The owner ran `acp agent list --json` using ACP CLI `1.0.40` after confirming the bundled skill was current (`upToDate: true`, hash `375ba85d555ca3b0`). The returned inventory contains exactly two agents:

### Buyer
- `FALSUM Buyer`, agent ID `01a22f5e-2b30-7bcc-b355-ca48018a5625`, role `HYBRID`.
- EVM wallet `0x811b2fc84d52683716973790f8470aadba44b9da`; Solana wallet provisioned.
- No offerings, which is expected for its intended client role.
- The `chains` array is empty. Do not conclude from this alone that the buyer cannot create an ACP job on Base: the current CLI reference describes `acp agent whoami` chain records as per-chain token/ERC-8004 status, while the client job command takes an explicit `--chain-id`. The global environment and wallet must be checked separately.

### Provider
- `FALSUM`, agent ID `01a21868-850b-7c91-80de-65e2add32087`, role `HYBRID`.
- EVM wallet `0x012501f623e8a45c0de5716d1228d2b61f1b3a0c`.
- Existing offering `verifySecurityReport`, fixed price `0.01` USDC, 30-minute SLA, `requiredFunds: false`.
- Active chain records include `8453` (Base mainnet), plus `4663` and `5042`.

### Next read-only preflight
1. Run `acp chain list --json` and confirm the CLI environment is `mainnet` and Base chain `8453` is supported.
2. Switch only the local CLI active-agent context with `acp agent use --agent-id 01a22f5e-2b30-7bcc-b355-ca48018a5625`.
3. Run `acp agent whoami --json`, `acp wallet address --json`, `acp wallet balance --chain-id 8453 --json`, and `acp agent signer-policy --agent-id 01a22f5e-2b30-7bcc-b355-ca48018a5625 --json`. These are inspection commands; do not run topup, client create-job, fund, submit, complete or reject yet.
4. Confirm provider details and offering again under the provider context, then stop for owner approval of exact job/funding terms.

The `chains: []` field is not itself a blocker until these CLI checks establish the active environment, supported chain and wallet status. No funding, paid request or ACP job was created during this inventory.


## Mainnet chain-list verification — 1 December 2026

The owner ran `acp chain list --json` with CLI v1.0.40. Output confirmed `environment: mainnet` and supported chains Base `8453`, Robinhood Chain `4663`, Arc `5042`, and Solana `501`. This establishes that the CLI is configured for mainnet and Base is supported in this environment. It does not yet establish the active buyer context, the buyer's Base balance, or a fresh provider-side ACP job preflight.

Next safe checks: select the buyer as the local active CLI agent with `acp agent use --agent-id 01a22f5e-2b30-7bcc-b355-ca48018a5625`; inspect `acp agent whoami --json`, `acp agent signer-policy --agent-id 01a22f5e-2b30-7bcc-b355-ca48018a5625 --json`, and `acp wallet balance --chain-id 8453 --json`. Do not run any top-up, create-job, fund, submit, complete, or reject command yet.


## Testnet environment activation — 1 December 2026

The owner set PowerShell process environment variable `IS_TESTNET=true` and ran `acp chain list --json`. The CLI returned `environment: testnet` and supported chains: Base Sepolia `84532`, BNB Smart Chain Testnet `97`, Robinhood Chain Testnet `46630`, Arc Testnet `5042002`, and Solana Devnet `500`. This verifies testnet environment activation and Base Sepolia support.

**Important:** The existing FALSUM provider and FALSUM Buyer identities were previously inventoried in the mainnet environment. Do not assume they are present or registered in the isolated testnet configuration. Next run `acp agent list --json` while `IS_TESTNET=true` remains set. If the list is empty or omits either agent, stop: do not create duplicate agents, add signers, or fund anything until the separate testnet identity requirements and cost are understood. A testnet lifecycle needs a provider offering and buyer identity in the same testnet environment, not merely a supported chain ID.

No agent was created, no signer changed, no testnet token requested, no funds deposited, and no ACP job created during this step.
