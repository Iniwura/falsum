# Season II evaluator qualification — 1 December 2026

Status: preparation only; no official entry, new upload, payment, registration or external contact performed. Owner's internal 90/100 pre-demo gate remains in force (current 78/100). Official judging is separate. Deadline 2026-12-01 23:59 UTC.

## Prioritize existing material, not an unqualified adapter

[Official rules](https://hackathon.telegraphprotocol.com/rules), section 1, permits evaluation material, an adapter, or both. Section 5 requires a valid contribution, real integration and independently testable results. Section 8 requires project details, reviewer access, 2–5 minute demo or accessible equivalent, reproduction, evidence, public summary and showcase permissions. An internal score does not establish eligibility or an award.

- FALSUM's existing SECURITY_REVIEW_GENERAL contribution: [28 November contributor-specific readback](https://github.com/Iniwura/falsum/blob/da02ec00ee50a5e31a7bbecbbfc65909262a68ff/docs/PHASE5CF_ANJOMAN_CURRENT_READBACK_2026-11-28.md), [run 44311491808](https://github.com/Iniwura/falsum/actions/runs/44311491808), [aggregate artifact](https://github.com/Iniwura/falsum/actions/runs/44311491808/artifacts/15265244534). 20/20 eligible under operator-reported Privy address, 0 under distinct historical bounty address. No cryptographic ownership verification, active-snapshot membership per row, ranking use, human adjudication or organizer acceptance established.
- [Official contribution guide](https://anjoman.ai/docs/scoring/contribute-evaluation-data) defines eligible as in a frozen snapshot and distinguishes Testing from Ranking; actual per-row ranking use has no public endpoint. Do not conflate eligible with use.
- No open work:evaluator issue was returned in the current connected repository search. Bounty #96 closed with work migrated to [#189](https://github.com/telegraphprotocol/bounties/issues/189), [#198](https://github.com/telegraphprotocol/bounties/issues/198), [#202](https://github.com/telegraphprotocol/bounties/issues/202). No acceptance inferred from closure.
- Verify current signed-in Anjoman contributor status at https://anjoman.ai/dashboard/eval, capture aggregate-only proof; do not publish prompts, answers, row identifiers, account secrets or signatures. Ask organizer whether the existing eligible contribution qualifies and what reviewer-only evidence is required. No duplicate material upload.

## Exact adapter blocker and upstream handoff

Latest upstream kit commit still a2f02cd52bff4e2969d5db01658806a2daa22cf5 in connected recent-commit readback. Prior node read and catalogue show Judgment; compiled kit says Hybrid. [Patch report](https://github.com/Iniwura/falsum/blob/b1488cf2b6fc8ff7bce942d5073b493718ffc745/docs/PHASE5DP_TELEGRAPH_KIT_CLASS_PATCH.md), [patch](https://github.com/Iniwura/falsum/blob/b1488cf2b6fc8ff7bce942d5073b493718ffc745/patches/phase5dp-telegraph-kit-judgment-class.patch): 18/31 class mismatches corrected locally; 97 other Judgment/Hybrid families out of scope. Current public docs require matching class, shared MiniCheck foundation, compatible adapter and runnable endpoint; network evaluates on hidden material. [Official adapter docs](https://anjoman.ai/docs/scoring/build-a-scoring-module). No upstream merge, package or network acceptance established.

Proposed external message (draft; not sent; owner to approve/send via official existing discussion or appropriate issue form):

> FALSUM found a reproducible class mismatch in the current offline participant kit at a2f02cd. The pinned node-derived catalogue and live SECURITY_REVIEW_GENERAL readback report Judgment, but ResolveClass in the offline kit returns Hybrid. Our pinned comparison found 18 such conflicts within the 31-family whitelist. The three-file patch and reproduction instructions are available at https://github.com/Iniwura/falsum/blob/b1488cf2b6fc8ff7bce942d5073b493718ffc745/docs/PHASE5DP_TELEGRAPH_KIT_CLASS_PATCH.md. Could a maintainer confirm the intended class and review the proposed correction? Separately, our existing SECURITY_REVIEW_GENERAL contribution was independently machine-read from the public endpoint on Nov 28 as 20 eligible rows under the operator's current Privy address. Can the existing material be reviewed as the material-only Evaluators entry, and what protected evidence should we provide? We are not claiming adapter registration, ranking impact or independent customer use.

The external connector is read-only; prior attempted comment returned 403. Do not retry using alternate identities. No outreach without owner approval.

## Judge package routing (draft, not submitted)

- Entry track: Evaluators; Intent SECURITY_REVIEW_GENERAL, parent SECURITY_REVIEW. Material-only route conditional on organizer review and owner gate.
- Core contribution: previously eligible evaluation material and reproducible source-bound advisory checks. [Judge guide](https://github.com/Iniwura/falsum/blob/main/docs/H2_EVALUATORS_JUDGE_PACK.md), historical claims must be read with dated corrections.
- Evidence of external critique: [Femtech-web Axios version-boundary counterexample](https://github.com/Iniwura/falsum/issues/113#issuecomment-7278465789), [PR #219](https://github.com/Iniwura/falsum/pull/219). This is one independent technical critique, not adoption or a gold corpus.
- Bounded comparative improvement: [PR #247 cohort run](https://github.com/Iniwura/falsum/actions/runs/46616586078), 188/188 reference matches vs 13/188 baseline, 175 more determinate decisions, zero conflicts; retrospective interval checks, not semantic accuracy or human gold.
- Keep failed model gate 1/8 (#192), surface-probe failure 66.7% vs 65% (#193), negative source-sensitive/model studies and unverified row ranking use visible.
- App/ACP evidence is separate supporting work, not evaluator registration or independent demand. Solana local runtime verification is not independent adoption.
- Owner must confirm registration/star, submission track, showcase permission, reviewer access, demo and gate. Do not submit automatically or treat 78 as official score.

## Priority next steps

1. Owner/operator obtains current row readback and organizer material acceptance requirements. No new spend or uploads.
2. Send only approved compatibility/material inquiry, not repeated outreach.
3. Obtain qualified independent adjudication and compare same frozen cases with a competent baseline; retain negative results and abstentions.
4. Assemble actual 2–5 minute demonstration and protected proof only under owner approval; preserve 90-point gate until owner explicitly changes it. Official deadline is unchanged.

No new synthetic regression cycle was undertaken in this batch. No points awarded.

## 1 December — fresh owner dashboard confirmation

The owner supplied a screenshot of the signed-in Anjoman Evaluators dashboard at anjoman.ai/dashboard/eval on 1 December 2026. It displays SECURITY_REVIEW_GENERAL, masked contributor address 0xD2F5…E4E6, aggregate `Eligible · 20`, ten visible eligible entries and `Showing the newest 10 of 20`. This is current owner-provided UI evidence corroborating the 28 November network readback, not an independent fresh API query. Screenshot retained by owner/in conversation; raw account screenshot and private evaluation contents not uploaded. No duplicate material is required. Organizer confirmation of qualification, actual per-row Ranking use and independent adjudication remain outstanding. Next: obtain organizer confirmation via authorized channel. No external write, new submission, payment, score increase or registration.
