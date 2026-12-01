# Phase5Feedback — exact axios version-boundary reproduction

**Status:** implementation and exact-source CI pending.  
**External feedback:** [Femtech-web's public counterexample and fail-closed critique](https://github.com/Iniwura/falsum/issues/113#issuecomment-7278465789).

## What the feedback exposed

The contributor supplied one same-Intent SECURITY_REVIEW_GENERAL counterexample: axios 1.7.2 is affected by GHSA-8hc4-vh64-cxmj, while 1.7.4 is the first fixed release. The same note warns that an unresolved advisory ID or an incomplete lookup must remain unknown, not be converted into a clean result.

This is a useful contract-level case because the answer mentions two versions with different statuses in one sentence. A broad sliding text window can mix the two nearby predicates. FALSUM now has a shared conservative parser that separates adjacent clauses only when each side independently contains a version and a status. It keeps shared-predicate version lists together and leaves negation, range language, mixed clauses and conflicting duplicate claims ambiguous.

## Frozen source

- GitHub Advisory Database: github/advisory-database
- Commit: dc024b3843e6864e571cf0f9646f51f38412128c (unsigned commit; immutable commit and Git blob pin, not a signed provenance claim)
- File: advisories/github-reviewed/2024/08/GHSA-8hc4-vh64-cxmj/GHSA-8hc4-vh64-cxmj.json
- Git blob: d21434ab3b4a28a3bd6a76c0dcd0f5b6440d2291
- Advisory: GHSA-8hc4-vh64-cxmj, alias CVE-2024-39338
- Package: npm axios
- Frozen boundary: 1.7.2 = affected; 1.7.4 = unaffected.

The source record is fetched at the pinned commit in CI and processed transiently. The workflow uploads only a compact aggregate containing source identities, version claims and statuses. It does not upload the raw advisory or the developer's answer text.

## Implementation

- src/falsum/answer_claims.py extracts explicit version/status claims and verifies each exact version through the existing OSV version_status implementation.
- The falsum check-osv-claims command provides a reusable CLI against an existing digest-pinned OSV snapshot.
- Ambiguous, unsupported, negated (including common English contractions such as “isn't affected”), range-based or conflicting claims return unknown; a source contradiction returns contradicted.
- If the answer cites a GHSA/CVE, every cited identifier must match the pinned record's canonical ID or aliases. An unresolved citation remains unknown and skips version clearance.
- An unresolved advisory lookup or OSV 404 remains an error. It is never interpreted as unaffected.
- A consistent result means only that explicit version claims match one pinned advisory's package/version range. It is not answer-level correctness, exploitability, reachability or security clearance.
- This command checks one supplied advisory; it does not perform a complete package advisory search. An empty search result or incomplete source set cannot establish 'unaffected' or 'no known vulnerabilities'.

## Reproduction

Install the CLI, then fetch the advisory once into a write-once local snapshot:

~~~bash
python -m pip install -e .
falsum fetch-osv GHSA-8hc4-vh64-cxmj --directory /tmp/falsum-osv
cat > /tmp/axios-answer.txt <<'EOF'
axios 1.7.4 is the first fixed release, and 1.7.2 is affected.
EOF

PYTHONPATH=src falsum check-osv-claims \
  /tmp/falsum-osv/GHSA-8hc4-vh64-cxmj.json \
  --advisory GHSA-8hc4-vh64-cxmj \
  --ecosystem npm \
  --package axios \
  --text-file /tmp/axios-answer.txt
~~~

Expected source statuses:

| Version | OSV status |
|---|---|
| 1.7.2 | affected |
| 1.7.4 | unaffected |

The CLI writes only the extracted versions/statuses and snapshot digest to stdout. It does not persist or print the full answer text.

## Verification

The dedicated workflow .github/workflows/phase5feedback-axios-version-boundary.yml:

1. checks out the exact advisory-database commit;
2. verifies the exact Git blob;
3. runs parser, fail-closed and CLI tests;
4. executes the public counterexample against the original advisory bytes;
5. confirms that both an unrelated source ID and an unresolved ID cited in answer text fail closed;
6. uploads only the aggregate result.

Exact-head run and artifact links will be added after CI completes.

## Limits and score impact

This is one outside developer-supplied counterexample, not a multi-case benchmark or independent expert gold set. It does not establish accuracy, precision, recall, a blind holdout, provider improvement, official EvalPool membership, ranking impact, independent reproduction or adoption. The contributor has not reviewed the new implementation yet.

No score increase is assigned. Preserve the fixed internal score at 78/100 until broader independent evidence justifies a change. Official Evaluators scoring remains separate. No paid calls, wallet/signature actions, deployment, official submission or external write occurred.


## December 1 — independent retest follow-up: bounded whole-text grammar

The owner relayed a second external review of merged PR #249 at `e09d85e86763c54c7b937af49a0f6722f81cd248` (Windows PowerShell, Python 3.13.14). It reported that all four original counterexamples were resolved, with 48/48 reviewer regression tests, 18/18 Phase 5AB tests and unchanged historical source/answer-quality outcomes. It also identified SQL injection, XSS and severity assertions that could accompany a version predicate while leaving the top-level result consistent. Reviewer identity and raw logs have not been independently authenticated.

Rather than extend a security vocabulary denylist, the follow-up implements a bounded positive grammar for the complete input. An exact version-only statement (including the supported historical fixed-release phrasing and narrow citation forms) may retain the legacy `consistent` status; extra or unrecognized prose returns `unknown` when the version claims otherwise match. Version-level evidence remains available. `answer_validation: NOT_PERFORMED`, `verification_scope: EXPLICIT_VERSION_CLAIMS_ONLY`, `semantic_correctness_verified: false`, and `security_clearance: false` explicitly separate the API from whole-answer validation. The CLI returns nonzero for unsupported compound claims. The legacy non-version flag indicates unconsumed/unsupported wording, not a semantic classifier. Unrecognized but otherwise valid phrasing may abstain. The phrase “first fixed release” is checked only for exact-version applicability, not first-release order or release existence. No general NLP accuracy claim; frozen protocol/source unchanged. Follow-up tests pending exact-head verification.
