# Contributing to FALSUM

FALSUM is an MIT-licensed, source-grounded security intelligence evaluation project. Contributions are welcome through GitHub issues and pull requests, particularly reproducible counterexamples, evidence integrity fixes, documentation corrections and integration improvements.

## Development setup

Python 3.11 or newer is required. Python 3.13 is recommended.

```bash
git clone https://github.com/Iniwura/falsum.git
cd falsum
python -m venv .venv
# Activate .venv using the command appropriate to the operating system.
python -m pip install -e .
falsum --help
python -m unittest discover -s tests -p test_answer_claims.py -v
```

For exact evaluator reproduction, use the immutable checkout and instructions in [README.md](README.md) and the [evidence index](docs/COMPETITION_EVIDENCE.md). Some original-source replays require public network access. Never use live paid requests to run ordinary tests.

## Contribution standards

- Open a focused issue or pull request describing the observed problem, exact source revision, reproduction commands, expected and actual outcomes.
- Preserve original source bytes, fixture hashes, benchmark cohorts, provenance, negative results and abstentions. A green test alone is not proof of accuracy or adoption.
- Add regression tests for code changes. Keep proposed new measurements separate from frozen evaluation snapshots; define cohorts and scoring before inspecting outcomes.
- Run the relevant offline tests and review GitHub Actions results. Include exact dependency versions and known limitations. Do not weaken evidence gates or alter pinned files merely to pass a test.
- Keep commits focused and avoid generated caches, private captures, tokens, keys, credentials, personal data and non-public evaluation prompts.
- Respect source licenses and upstream attribution. Do not publish private receipts or findings without permission.

## Responsible review

No unauthorized security testing, purchases, signing, payout, remediation or deployment is required. Report suspected vulnerabilities privately as described in [SECURITY.md](SECURITY.md). FALSUM outputs are evidence-bound review decisions, not security certification.

Changes to the competition evidence, evaluator source, or published results must preserve the original record and be clearly dated. See [release provenance](docs/COMPETITION_EVIDENCE.md).
