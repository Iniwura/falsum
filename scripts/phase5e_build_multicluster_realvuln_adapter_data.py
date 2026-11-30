#!/usr/bin/env python3
"""Build the frozen multi-repository, source-owner-disjoint Phase5E cohort."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from falsum import phase5e_current_adapter_data as data  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", type=Path, default=ROOT / "data/phase5e-expanded-source-disjoint-protocol.json")
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    protocol_raw = args.protocol.read_bytes()
    protocol = json.loads(protocol_raw.decode("utf-8", "strict"))
    if protocol.get("status") != "FROZEN_BEFORE_EXPANDED_BUILDER_OR_MODEL_CHANGES":
        raise data.AdapterDataError("protocol is not in the frozen pre-change state")
    external = protocol.get("external", {})
    if external.get("repository") != data.REALVULN_REPOSITORY:
        raise data.AdapterDataError("protocol names a different RealVuln repository")
    if external.get("commit") != data.REALVULN_COMMIT:
        raise data.AdapterDataError("protocol names a different RealVuln commit")
    if external.get("ground_truth_content_hash") != "sha256:a5160afd5c02dbaf8185e64c322fec88552ffefd723e7b491d84e530bbafc754":
        raise data.AdapterDataError("protocol ground-truth hash is not the frozen v3.1.1 content hash")

    sources = protocol.get("repositories", [])
    repository_ids = [source["id"] for source in sources]
    if len(repository_ids) != 26 or len(set(repository_ids)) != 26:
        raise data.AdapterDataError("protocol must contain exactly 26 unique source repositories")
    expected_sources = {source["id"]: source for source in sources}
    if set(expected_sources) != set(repository_ids):
        raise data.AdapterDataError("protocol source identity map is incomplete")

    split_plan = protocol.get("split_plan")
    if not isinstance(split_plan, dict):
        raise data.AdapterDataError("protocol split plan is missing")
    planned = [repo_id for group in ("train", "validation", "holdout") for repo_id in split_plan.get(group, [])]
    if len(planned) != 26 or set(planned) != set(repository_ids):
        raise data.AdapterDataError("protocol split plan does not cover the exact frozen cohort")

    rows = data.build_rows(
        repository_ids,
        max_findings_per_repository=int(protocol["cohort_summary"]["max_findings_per_repository"]),
        expected_sources=expected_sources,
        expected_ground_truth_hash=external["ground_truth_content_hash"],
    )
    report = data.write_outputs(rows, args.out_dir, repository_ids, split_plan)
    audit = report["audit"]
    if not audit["source_owner_split_disjoint"]:
        raise data.AdapterDataError("source-owner split leakage detected")
    if set(audit["source_repositories"]) != set(repository_ids):
        raise data.AdapterDataError("one or more frozen repositories produced no preference pairs")
    if not audit["human_authored_cases"] or audit["human_authored_answers"] or audit["anjoman_eligible"]:
        raise data.AdapterDataError("corpus provenance claims are inconsistent")

    report["protocol"] = {
        "path": str(args.protocol.relative_to(ROOT)) if args.protocol.is_relative_to(ROOT) else args.protocol.name,
        "sha256": hashlib.sha256(protocol_raw).hexdigest(),
        "frozen_at_utc": protocol["frozen_at_utc"],
        "status": protocol["status"],
        "publisher_independent": False,
        "answer_surfaces_human_authored": False,
        "anjoman_eligible": False,
    }
    (args.out_dir / "manifest.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except data.AdapterDataError as exc:
        print(f"phase5e expanded corpus: {exc}", file=sys.stderr)
        raise SystemExit(2)
