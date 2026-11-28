# Phase 5CF — current Anjoman readback

**Observed: 28 November 2026, 14:01–14:02 UTC.** This phase re-ran two existing read-only checks against the public Anjoman node. No wallet signature, upload, registration, payment, transaction, or network write occurred.

## Contributor-specific readback

[GitHub Actions run 44311491808](https://github.com/Iniwura/falsum/actions/runs/44311491808) completed successfully.

| Public address role | Total rows | Eligible |
|---|---:|---:|
| Operator-shown signed-in Privy address | 20 | 20 |
| Distinct historical bounty-comment address | 0 | 0 |

The aggregate-only artifact is [15265244534](https://github.com/Iniwura/falsum/actions/runs/44311491808/artifacts/15265244534), SHA-256 `4e91b695ad7fd9905451a4f1441af87214fb5e13dd4c35fe62f6e6c83a50d1f9`.

The workflow stores row counts, state counts, timestamps and SHA-256 fingerprints of public addresses. It does not store row IDs, prompts, answers, signatures or credentials. The association between the operator and the Privy address remains based on the account panel the operator previously supplied; cryptographic wallet ownership is not verified.

## Aggregate active-pool readback

[GitHub Actions run 46119192105](https://github.com/Iniwura/falsum/actions/runs/46119192105) completed successfully.

| Field | Live result |
|---|---:|
| Eligible rows | 1,379 |
| Rejected rows | 44 |
| Total submitters | 11 |
| Eligible submitters | 11 |
| Node-configured minimum | 3 |
| Current epoch | 72 |
| Active snapshot | 1,379 rows / 11 submitters |
| Latest snapshot equals active | Yes |

The aggregate-only artifact is [15265324330](https://github.com/Iniwura/falsum/actions/runs/46119192105/artifacts/15265324330), SHA-256 `a7b6f2a1b929d654d7034e0f60773cc28467256932033effbf52945ae388ee90`.

## Protocol interpretation and limits

The [published contribution guide](https://anjoman.ai/docs/scoring/contribute-evaluation-data) states that judgment questions are used once at least five contributors have contributed. The live node response reports a configurable minimum of three. This documentation/runtime discrepancy is preserved. The observed 11 eligible contributors exceed both values, so the aggregate pool is active under either threshold.

The two endpoints do not expose the same information:

- The contributor endpoint confirms that the operator-shown Privy address currently has 20 eligible rows. It does not identify the snapshot associated with each row.
- The aggregate endpoint confirms that the latest snapshot is active and contains 1,379 rows from 11 submitters. It does not identify contributors or row hashes.
- The public docs say there is no public per-row ranking-use endpoint.

Therefore the evidence supports **20/20 currently eligible rows** and **an active aggregate judgment pool**, but it does not prove that FALSUM's 20 rows are in the active snapshot or were used to rank miners. Maintainer acceptance and canonical SECURITY_REVIEW adapter registration are also unverified.

## Bounty migration

[Bounty #96](https://github.com/telegraphprotocol/bounties/issues/96) closed on 15 November because the Intent work moved into [Mission 01 — Exchange #189](https://github.com/telegraphprotocol/bounties/issues/189), [Mission 10 — Model Economy #198](https://github.com/telegraphprotocol/bounties/issues/198), and [Mission 14 — Web3 Native & DeFi #202](https://github.com/telegraphprotocol/bounties/issues/202). Its closure was not an acceptance or rejection of FALSUM's earlier `/submit`. Mission #202 is the closest coordination thread for the ResQ Solana compatibility work; [FALSUM issue #113](https://github.com/Iniwura/falsum/issues/113) remains the existing independent-reproduction request.

## Score and next actions

The fixed internal score remains **78/100**:

- Technical quality: 19/20
- Evaluation coverage/originality: 17/20
- Measured improvement: 13/20
- Evidence/reproducibility: 18/20
- Ecosystem impact/adoption: 11/20

No score increase is justified by row status or aggregate pool readiness alone. Next: obtain maintainer confirmation of FALSUM row inclusion/use if such confirmation can be provided through an authorized public channel; seek an independent ResQ replay; and continue pursuing a genuinely independent, licensed paired security corpus. Do not sign, upload, pay, register, or claim network ranking impact.
