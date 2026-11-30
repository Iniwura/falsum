# Phase5EC — production-core replay of Phase5BO

## Purpose

Phase5BO froze 14 cases (12 additional cases relative to Phase5BN plus two prerelease regression cases) across PyPI and npm. Its separate improved candidate and frozen external reference both scored 14/14.

Phase5EC checks whether FALSUM's production `src/falsum/osv.py::version_status` resolver independently matches the same 14 frozen reference labels. It reuses Phase5BO's immutable local advisory and registry snapshots; the replay performs no live registry or advisory reads.

## Method and integrity

- Pins the Phase5BO protocol, result, candidate module and production `osv.py` Git blob IDs.
- Loads all six advisory snapshots and six registry snapshots through Phase5BO's existing SHA-256-verifying loader.
- Verifies every target version is present in its immutable registry snapshot.
- Calls the production `osv.version_status` resolver directly for all 14 cases.
- Compares against the frozen Phase5BO reference labels and preserves the historical Phase5BO result.

## Claim limits

This is a retrospective cross-implementation check on the same 14 cases already evaluated in Phase5BO. The 12 additional cases were unseen relative to Phase5BN but are not new to the Phase5BO evaluation. The reference labels are external version-applicability labels, not human AppSec gold. No new holdout, exploitability, security clearance, adoption, ranking or superiority claim is made.
