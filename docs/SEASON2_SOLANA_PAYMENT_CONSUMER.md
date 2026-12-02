# Integrate FALSUM Solana payment evidence

Read-only native SOL transfer review, not an escrow or payment authorization service. Uses two fixed public mainnet RPCs, exact finalized transaction identity, sender, destination, lamports and slot, plus full balance/fee reconciliation. Supports only a single direct System Program transfer, optionally Compute Budget instructions. No SPL transfers, invoice ownership, replay prevention or automated release.

## Remote GitHub Actions quickstart

Use a trusted workflow in a Linux runner. Supply public transaction fields from your own trusted invoice/settlement configuration; never derive your expected recipient or amount from the transaction being tested. Do not put credentials or private data in workflow inputs. The action returns review-only decisions, not security clearance. A failed step, missing output or HOLD must never cause release.

```yaml
permissions:
  contents: read
jobs:
  review:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/setup-python@v5
        with:
          python-version: '3.13'
      - id: payment
        uses: Iniwura/falsum/.github/actions/falsum-solana-payment-review@4d5bb8fca84e09605d1926d16777a4c301390cbe
        with:
          genesis-hash: '5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d'
          signature: ${{ vars.EXPECTED_PUBLIC_SIGNATURE }}
          slot: ${{ vars.EXPECTED_FINALIZED_SLOT }}
          source: ${{ vars.EXPECTED_PUBLIC_SENDER }}
          destination: ${{ vars.EXPECTED_PUBLIC_RECIPIENT }}
          lamports: ${{ vars.EXPECTED_LAMPORTS }}
      - name: Display review-only status
        env:
          DECISION: ${{ steps.payment.outputs.decision }}
        run: printf '%s\\n' "Manual review required: $DECISION"
```

The action uses isolated Python and its own repository copy, not caller source code. Amount and slot use canonical positive decimal strings. Outcomes MATCHED_TRANSFER_EVIDENCE, REJECT_CLAIM_MISMATCH, HOLD_UNVERIFIED. Successful execution is not a matched payment; inspect decision explicitly. All outcomes set review-required true, payment-release-authorized false, security-clearance false, invoice-ownership-verified false, replay-prevention-performed false, telegraph-receipt-verified false and automated-action-allowed false. No raw RPC payloads or input text echoed by the action. No new transaction, credentials or paid request.

## Verified owner-run remote integration

Contract frozen at b8aec3c3825cbb27255c5a917150f03812c243c6. Immutable action ref 4d5bb8fca84e09605d1926d16777a4c301390cbe. Exact workflow head f4a9ff2782d0a2f0b0dc4ff02ab268957606ca70. [Run 46741397674](https://github.com/Iniwura/falsum/actions/runs/46741397674), job 142979237763, [artifact 15538186492](https://github.com/Iniwura/falsum/actions/runs/46741397674/artifacts/15538186492), ZIP SHA256 8de99f1ec7f18a705773dc4733854a37865514096c865d619e58f634957c6eeb. Four actual remote action calls from a caller workspace without FALSUM checkout: exact historical public transfer matches; one-lamport increase rejects; wrong cluster and scientific notation amount hold. All seven safety outputs per invocation verified. This is an owner-run integration, not independent adoption, representative benchmark, escrow release, complete Telegraph Mission 14, official scoring adapter or live paid Telegraph integration. The transfer Intent still lacks a callable schema. Earlier verified head and negative live-discovery attempts remain preserved. No score increase claimed.
