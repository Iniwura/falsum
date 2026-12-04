# Mission 10 cost per verified correct answer — bounded historical replay
See [frozen protocol](MISSION10_COST_CONTRACT.md). This is a post-cutoff implementation, not a completed competition mission or new live purchase. It consumes the existing authenticated Anchor purchase verifier, not an arbitrary user's cost or verdict fields.
## Run
Node >=22. Original owner capture directory and separate new output directory required:
```powershell
node --test scripts/test-mission10-cost-accounting.mjs
node scripts/mission10-cost-per-verified-answer.mjs "$capture" "$freshOutput"
```
The CLI invokes the original read-only live verification of historical evidence, including public signal, RPC transfer receipt and pinned source. It accepts only the known historical identities and outcome, and outputs redacted cost, action, metrics, and limitations. The existing verifier checks the original raw payloads; an unavailable RPC, changed bytes or missing original capture produces HOLD, exit 2, null metrics, never zero paid cost. No new spend. Use a fresh output directory outside the original capture. Historical evidence and raw responses are not copied to Git.
Expected if replay succeeds: 10000 micro test-USDC paid, one rejected underlying report, zero verified correct answers, undefined/null cost per verified correct answer. The correct action is to reject the faulty answer and escalate patch review, not count the accepted outer ACP job as a correct Telegraph answer. Latency unknown. No current benchmark or multi-provider ranking. Tests of mixed outcomes and malicious substitutions use constructed inputs only.
Next: separately authorized new realistic paid input, verified result and receipt, measured cost and latency and a useful failure case. No official mission completion, customer adoption or eligibility claim until evidence supports it.
