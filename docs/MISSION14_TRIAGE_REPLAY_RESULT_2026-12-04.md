# Mission 14 combined replay result — 2026-12-04

This is a sanitized owner-local replay from PR #271 commit `4fbfdff9cbed14b303884ee0bb3787d71493bb09`. It does not copy the original capture or raw verifier output into Git.

## Source-triage result

The authenticated pinned-source review classified `anchor-lang` `1.0.1` as affected by `GHSA-c6rc-8jpp-2fgc` in the fixed interval `[1.0.0, 1.0.2)`. The installed version is `BLOCK_AFFECTED_VERSION`. Candidate `1.0.2` is outside the interval and is `REVIEW_PATCH_CANDIDATE`; it is not approved or cleared.

The source-only insufficient-patch control used candidate `1.0.1` and returned `BLOCK_INSUFFICIENT_PATCH`. That control kept Telegraph evidence at `HOLD_NOT_VERIFIED`, demonstrating that source provenance and purchase evidence remain separate.

## Historical Telegraph evidence

The original owner-local Dec 1 capture authenticated as the existing historical `SECURITY_REVIEW_GENERAL` request for `anchor-lang 1.0.1 / GHSA-c6rc-8jpp-2fgc`. The read-only replay verified one rejected report on Base Sepolia (`eip155:84532`) for `10000` micro-`TEST_USDC`, with zero additional cost. The candidate review was not purchased, and the historical runtime was referenced rather than reexecuted.

## Safety boundary

`security_clearance`, automatic remediation, deployment, payout, authenticated deployed inventory and mission completion all remain false. No new payment, transaction, signer operation, deployment, exploitation, bounty claim or automatic remediation occurred. A distinct fresh paid milestone and organizer eligibility remain outstanding; this post-cutoff replay is `POST_CUTOFF_UNCONFIRMED`.

Machine-readable sanitized evidence: [mission14-2026-12-04-triage-replay.json](../evidence/mission14-2026-12-04-triage-replay.json).

Commands used, with private capture/output paths intentionally omitted:

```text
python -m falsum.mission14_patch_triage --ecosystem crates.io --package anchor-lang --reference GHSA-c6rc-8jpp-2fgc --installed-version 1.0.1 --candidate-version 1.0.2 --capture <original-owner-local-capture> --replay-out <fresh-separate-output>
python -m falsum.mission14_patch_triage --ecosystem crates.io --package anchor-lang --reference GHSA-c6rc-8jpp-2fgc --installed-version 1.0.1 --candidate-version 1.0.1
```

Environment: Python 3.13.14, Node 22.23.1.
