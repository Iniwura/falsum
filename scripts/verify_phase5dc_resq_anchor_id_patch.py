#!/usr/bin/env python3
"""Verify a local, non-submitted Anchor.toml correction against pinned ResQ source."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tomllib
from pathlib import Path

EXPECTED_COMMIT = "76ac2d3765b7d5defa403c1b141e898782b4c923"
EXPECTED_BLOBS = {
    "Anchor.toml": "cb1fabc6461f2d2e440569cfeb16f92a657a9bb8",
    "resq-airspace/src/lib.rs": "c12f50a6e601adee057383a9a7f4d4852ddbf9a5",
    "resq-delivery/src/lib.rs": "317aef920f0a53f307c8407273cf5ff580c6e0b9",
    "resq-gating/src/lib.rs": "6e8e763840803aa73e8da0e3927e41cebf7b73d3",
    "AGENTS.md": "f0eb2fe9cf53ddc65e8f0af9cb16b88a135a36eb",
}
PATCHED_AIRSPACE_ID = "A1rSpAcE111111111111111111111111111111111111"
ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def run(args: list[str], cwd: Path) -> str:
    result = subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def blob_sha(repo: Path, path: str) -> str:
    return run(["git", "rev-parse", f"HEAD:{path}"], repo)


def decoded_base58_length(value: str) -> int:
    number = 0
    for char in value:
        if char not in ALPHABET:
            raise ValueError(f"invalid Base58 character in {value!r}")
        number = number * 58 + ALPHABET.index(char)
    return (number.bit_length() + 7) // 8 + len(value) - len(value.lstrip("1"))


def parse_source_id(path: Path) -> str:
    matches = re.findall(r'declare_id!\("([^"]+)"\)', path.read_text(encoding="utf-8"))
    if len(matches) != 1:
        raise ValueError(f"{path}: expected exactly one declare_id!, got {len(matches)}")
    return matches[0]


def parse_airspace_delivery_id(path: Path) -> str:
    matches = re.findall(
        r'AIRSPACE_PROGRAM_ID\s*:\s*Pubkey\s*=\s*pubkey!\("([^"]+)"\)',
        path.read_text(encoding="utf-8"),
    )
    if len(matches) != 1:
        raise ValueError(f"{path}: expected exactly one AIRSPACE_PROGRAM_ID, got {len(matches)}")
    return matches[0]


def read_anchor(path: Path) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))["programs"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="Disposable local clone at the pinned ResQ commit")
    parser.add_argument("--patch", type=Path, required=True, help="FALSUM proposal patch")
    parser.add_argument("--output", type=Path, required=True, help="Aggregate JSON output")
    args = parser.parse_args()

    repo = args.repo.resolve(strict=True)
    patch = args.patch.resolve(strict=True)
    if run(["git", "rev-parse", "HEAD"], repo) != EXPECTED_COMMIT:
        raise ValueError("ResQ clone is not at the frozen commit")
    for path, expected in EXPECTED_BLOBS.items():
        actual = blob_sha(repo, path)
        if actual != expected:
            raise ValueError(f"pinned blob mismatch for {path}: {actual}")

    source_ids = {
        "resq_airspace": parse_source_id(repo / "resq-airspace/src/lib.rs"),
        "resq_delivery": parse_source_id(repo / "resq-delivery/src/lib.rs"),
        "resq_gating": parse_source_id(repo / "resq-gating/src/lib.rs"),
    }
    delivery_airspace_id = parse_airspace_delivery_id(repo / "resq-delivery/src/lib.rs")
    if delivery_airspace_id != source_ids["resq_airspace"]:
        raise ValueError("delivery's AIRSPACE_PROGRAM_ID does not corroborate resq-airspace declare_id!")

    before = read_anchor(repo / "Anchor.toml")
    expected_bad = before["localnet"]["resq_airspace"]
    if expected_bad != before["devnet"]["resq_airspace"]:
        raise ValueError("localnet and devnet airspace IDs differ before patch")
    if expected_bad == source_ids["resq_airspace"]:
        raise ValueError("pinned source no longer contains the expected mismatch")
    if decoded_base58_length(expected_bad) != 33:
        raise ValueError("expected 33-byte pre-patch Anchor ID was not reproduced")
    if decoded_base58_length(source_ids["resq_airspace"]) != 32:
        raise ValueError("source declare_id! is not a 32-byte Solana public key")
    if source_ids["resq_airspace"] != PATCHED_AIRSPACE_ID:
        raise ValueError("patch target does not match the corroborated source ID")

    patch_bytes = patch.read_bytes()
    subprocess.run(["git", "apply", "--check", str(patch)], cwd=repo, check=True)
    subprocess.run(["git", "apply", str(patch)], cwd=repo, check=True)
    subprocess.run(["git", "diff", "--check"], cwd=repo, check=True)

    changed = run(["git", "diff", "--name-only"], repo).splitlines()
    if changed != ["Anchor.toml"]:
        raise ValueError(f"proposal changed unexpected paths: {changed}")
    numstat = run(["git", "diff", "--numstat"], repo)
    if numstat != "2\t2\tAnchor.toml":
        raise ValueError(f"proposal must change exactly two lines: {numstat!r}")

    after = read_anchor(repo / "Anchor.toml")
    for cluster in ("localnet", "devnet"):
        for program, source_id in source_ids.items():
            configured = after[cluster][program]
            if configured != source_id:
                raise ValueError(f"{cluster}.{program} still differs from declare_id!")
            if decoded_base58_length(configured) != 32:
                raise ValueError(f"{cluster}.{program} does not decode to 32 bytes")

    summary = {
        "status": "PHASE5DC_RESQ_ANCHOR_ID_PATCH_PROPOSAL_VERIFIED",
        "external_repository": "resq-software/programs",
        "pinned_commit": EXPECTED_COMMIT,
        "external_repository_modified": False,
        "external_write_attempted": False,
        "patch_sha256": hashlib.sha256(patch_bytes).hexdigest(),
        "patch_changed_paths": changed,
        "patch_numstat": numstat,
        "before": {
            "resq_airspace_anchor_localnet": expected_bad,
            "resq_airspace_anchor_devnet": before["devnet"]["resq_airspace"],
            "resq_airspace_anchor_decoded_bytes": decoded_base58_length(expected_bad),
            "resq_airspace_declare_id": source_ids["resq_airspace"],
            "resq_airspace_declare_id_decoded_bytes": decoded_base58_length(source_ids["resq_airspace"]),
            "delivery_constant_matches_airspace_declare_id": delivery_airspace_id == source_ids["resq_airspace"],
        },
        "after": {
            "all_three_program_ids_match_in_localnet_and_devnet": True,
            "all_configured_ids_decode_to_32_bytes": True,
            "resq_airspace_localnet_and_devnet_match_declare_id": True,
        },
        "limitations": [
            "This verifies a proposed one-file patch on a disposable local clone only.",
            "No Anchor CLI build, deployment, transaction or runtime test was run.",
            "No ResQ maintainer has confirmed or adopted the correction.",
            "No security vulnerability or production outage is claimed.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
