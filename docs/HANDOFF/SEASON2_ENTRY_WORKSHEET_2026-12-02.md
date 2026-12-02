# FALSUM | Season II entry worksheet — December 2, 2026

DRAFT FOR OWNER REVIEW. Not submitted or authorized as a completed final demo. Internal estimate 86/100; 90/100 owner pre-demo gate remains unmet. Public rules still list December 1 23:59 UTC; organizer extension to December 3 23:59 UTC was relayed by owner, not independently authenticated. Verify the signed-in submission window immediately. Official requirements: https://anjoman.ai/dashboard/hackathon/season-2/rules . Do not mistake a GitHub comment for entry submission.

## Project details
- Name: FALSUM — Evidence-bound security intelligence evaluation.
- Track: Evaluators (evaluation material; no registered scoring adapter).
- Intent: SECURITY_REVIEW_GENERAL, SECURITY_REVIEW judgment family.
- Repository: https://github.com/Iniwura/falsum
- Exact merged release: https://github.com/Iniwura/falsum/commit/b3b22c1f395e51536401053ac1f599645ec5d859
- Public application: https://falsum-evidence-lab.vercel.app/applications/ ; evidence workbench: https://falsum-evidence-lab.vercel.app/witness/
- Team/contact and GitHub username that starred bounties repository: owner to confirm. Do not invent star, consent, eligibility or account details.

## Public summary (draft)
FALSUM helps developers evaluate AI-generated security intelligence against exact dependency versions, authenticated sources and request/receipt evidence. It preserves uncertainty instead of treating a plausible verdict as security clearance. Our material-only contribution previously showed 20 eligible SECURITY_REVIEW_GENERAL evaluation rows in Anjoman. The merged release incorporates reproducible advisory checks, read-only Solana payment verification, local invoice replay protection and dependency source review. A retrospective 188-case Rust interval comparison improved reference agreement from 13 to 188; a separate 21-case historical Solana dependency source comparison improved from 17 to 21 on identical fresh observations. These are scoped comparisons, not general semantic accuracy or ranking gains. A self-controlled ACP job and a separate Telegraph testnet purchase have independently recomputed/corroborated public settlement evidence. Developers can reproduce the pinned release without credentials or new purchases, and report counterexamples. No registered adapter, independent deployment adoption, or automatic payment/installation approval is claimed.

## How to run / reviewer access
https://github.com/Iniwura/falsum/blob/084acc7c80bb7719201ef36bc9974af3a2ca57ab/docs/HANDOFF/INDEPENDENT_REVIEW_QUICKSTART_2026-12-02.md

Use Git and Python 3.13, exact release b3b22c1f395e51536401053ac1f599645ec5d859. Deterministic tests need no external accounts; optional historical replays use public endpoints only. No new payments required; historical ACP funded 0.010 USDC on Base mainnet, distinct Telegraph purchase on Base Sepolia used test USDC. Solana transfer replay uses historical mainnet native SOL transfer, not a real invoice or new purchase. All decisions are review-only. Local replay prevention assumes a trusted persistent database, not a distributed ledger of invoice ownership.

## Evidence field — exact combined-candidate outputs
Tested candidate 2497d861caf40c2ffca2a5fab774183cc60c6e70, merged release b3b22c1f395e51536401053ac1f599645ec5d859, 13/13 PR-triggered workflows success; no file differences. GitHub Vercel combined status success; direct production alias inspection blocked by account permissions, public web fetch unavailable. No manual deployment initiated.

- Dependency review: https://github.com/Iniwura/falsum/actions/runs/46787745357 ; job 143141994436 ; artifact https://github.com/Iniwura/falsum/actions/runs/46787745357/artifacts/15559094554 ; ZIP SHA256 49301fbc13fb9b5391dff6d690601a7932230d1536379dc9879421446abcf2b3 . Actual replay 21/21, prior paired policy 17/21; historical listing 8, ranked 6, checked-reask 20. No false alarm, affected classified clean or unknown confident decision. Previously observed small cohort, source-only vs historical paid routes, OSV shared with reference; not blind or matched-input evaluator superiority.
- Invoice replay: https://github.com/Iniwura/falsum/actions/runs/46787745514 ; job 143142229751 ; artifact https://github.com/Iniwura/falsum/actions/runs/46787745514/artifacts/15559408536 ; ZIP SHA256 970fd8ac57bb836c652b00be0eb3b89aeec8d875ec6fcacecf5746ff31489964 . RECORDED_FOR_REVIEW, ALREADY_RECORDED_FOR_REVIEW, REJECT_TRANSACTION_REUSE; one persisted binding. Synthetic invoices, temporary test DB, no payment authorization.
- Remote developer consumer: https://github.com/Iniwura/falsum/actions/runs/46787745557 ; job 143141995870 ; artifact https://github.com/Iniwura/falsum/actions/runs/46787745557/artifacts/15560253785 ; ZIP SHA256 ade8f42e938d0e68d17c42dcf9a4b456fa77e7bdb26a6b8e986c86f67a772263 . Owner-run isolated remote caller, not independent adoption.
- Public browser inspection: https://github.com/Iniwura/falsum/actions/runs/46787745790 ; job 143141996057 ; artifact https://github.com/Iniwura/falsum/actions/runs/46787745790/artifacts/15560465502 ; ZIP SHA256 494f4c3d620fef989cb7f1d7d7e8b634c463c06c7d22cca5ad64f0343c88fb46 . Four route/viewport checks, zero automated axe violations, four actual screenshots. This inspection predates merged commit deployment and does not prove current alias or full accessibility.
- Rust comparison: https://github.com/Iniwura/falsum/actions/runs/46629140614 .
- Telegraph testnet cryptographic signal/settlement: https://github.com/Iniwura/falsum/actions/runs/46740454008 .
- ACP mainnet public settlement: https://github.com/Iniwura/falsum/actions/runs/46639002959 .
- Independent public critique: https://github.com/Iniwura/falsum/issues/113#issuecomment-7278465789 ; corrected release https://github.com/Iniwura/falsum/pull/250 . Do not claim new reviewer reproduction/adoption.
- Full evidence and negative results: https://github.com/Iniwura/falsum/blob/d6ab9bd61970b1deff483fb86e57fd2057a52210/docs/HANDOFF/FINAL_SUBMISSION_HANDOFF_2026-12-02.md .

## Owner-only fields and outstanding gates
1. Confirm current submission form and organizer extension. Verify registration, repo star, signed-in eligibility and required private review access.
2. Provide real demo recording or permitted accessible equivalent. Existing browser screenshots and written evidence guide can support preparation, but are not a completed recording. Preserve owner 90/100 pre-demo gate unless owner explicitly changes it. No 90 claim.
3. Choose showcase/public-sharing and buyer-introduction permissions personally; do not expose private material.
4. Verify the production deployment alias/runtime in the Vercel dashboard if claiming latest release live.
5. Submit using authorized account and record confirmation. Official evaluation score, ranking use and acceptance remain unknown.

No new feature development, external outreach, payments, registration or submission performed in this step.
