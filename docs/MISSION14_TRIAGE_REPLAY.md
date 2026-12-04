# Mission 14 — runnable responsible vulnerability triage
Post-cutoff first slice. No new paid request or deployed-program verification.
See [frozen contract](MISSION14_TRIAGE_CONTRACT.md).
## Source-only reproduction
From repo root with Python 3.12+:
```powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -p 'test_mission14_patch_triage.py' -v
python -m falsum.mission14_patch_triage --ecosystem crates.io --package anchor-lang --reference GHSA-c6rc-8jpp-2fgc --installed-version 1.0.1 --candidate-version 1.0.2
```
Expected after actual pinned source retrieval: installed version blocked, candidate reviewed only; replacing candidate with 1.0.1 produces BLOCK_INSUFFICIENT_PATCH. This uses the actual frozen three Git blobs through Phase5AU and cites (does not rerun) historical Phase5AV upstream Rust regression.
## Optional historical purchase replay
Use the same arguments plus `--capture "$capture" --replay-out "$freshOutput"`, with Node >=22, the original owner-local Dec 1 capture and a fresh separate output directory. Invokes Mission 10 historical verifier directly. Source-only verdict and verified historical purchase state remain separate. The exact paid request targeted installed version 1.0.1 only; candidate review comes from the pinned advisory, not the purchased answer. The already counted 10000 micro test-USDC expense is not a second purchase. Failure to authenticate the capture yields HOLD for Telegraph evidence and nonzero exit, not security clearance.
The unit tests use mocks for success projections, invalid input and source failure cases. CI additionally invokes the actual public pinned-source replay. No new transaction, wallet operation, bounty claim, deployment or automated remediation. Fresh distinct paid milestone and actual useful outcome, cost/latency and organizer eligibility remain outstanding.
