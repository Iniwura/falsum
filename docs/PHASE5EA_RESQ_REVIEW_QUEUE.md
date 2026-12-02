# Phase5EA — ResQ independent source review queue

This prepares the human review of all 39 historical unadjudicated SolSec findings from Phase5DC: 30 integer overflow, 8 missing signer check, 1 unchecked account. The pinned source is resq-software/programs@76ac2d3765b7d5defa403c1b141e898782b4c923 and scanner is SolSec@98df9dda6f5c1572c0cb785b3e2048b6a1be52da. It uses the original scanner, not a new label generator. The workflow reauthenticates the 20-file roster, validates the original report through the source-bound adapter, checks historical counts, rejects duplicate findings and emits only source URLs, source blob IDs, rules and stable finding IDs. No snippets, raw source or raw scanner/provider responses are published in the artifact. Equal aggregate counts do not by themselves prove exact historical signature equivalence.

## Reviewer instructions

Download the review-queue artifact from the workflow and independently inspect each pinned file and relevant surrounding control flow. Use the linked file at its exact revision, not current main. Reproduce the original scanner if the rule description is necessary; the queue itself is not ground truth. Record each finding as supported, contradicted or insufficient_evidence, with source evidence and a rationale. Reviewers should disclose any authorship, affiliation, previous knowledge of our decisions, and limitations separately. Do not infer exploitability from a rule name or a passing integration test. Report dissent rather than forcing agreement.

Submission JSON shape (illustrative, not an actual adjudication):

```json
{
  "queue_sha256": "<exact digest from queue>",
  "decisions": [
    {
      "finding_id": "<exact finding ID>",
      "decision": "insufficient_evidence",
      "rationale": "<reviewer's own explanation>",
      "source_evidence": "<pinned source path and lines>"
    }
  ]
}
```

Local accounting: import build/validate_review from scripts.phase5ea_resq_review_queue. validate_review returns coverage and missing count; it does not verify the reviewer's qualifications, independence or semantic correctness. No automated TP/FP or recall claim is generated; the queue is scanner-positive-only, so a review cannot estimate recall without independent negative/missed-finding sampling.

No reviewer has been contacted or completed this queue merely because the workflow runs. This is not Telegraph-paid intelligence, provider adoption, deployment, a security audit, adapter registration or an improvement in score. Keep draft until actual evidence and owner approval.
