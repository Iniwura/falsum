from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

_REQUIRED_FILES = frozenset({"foundation.json", "tokenizer.json"})
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_GIT_BLOB_RE = re.compile(r"^[0-9a-f]{40}$")


def _safe_repo_path(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"{label} path is missing")
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or "\\" in value:
        raise ValueError(f"{label} path is invalid")
    return value


def _verify_git_blob(repo_root: Path, path: str, expected: str, label: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo_root), "rev-parse", f"HEAD:{path}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise ValueError(f"{label} Git blob cannot be resolved from HEAD")
    actual = result.stdout.strip()
    if actual != expected:
        raise ValueError(f"{label} Git blob differs from frozen release-lock provenance")
    return actual


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_release_lock(path: Path) -> tuple[dict[str, Any], str]:
    raw = path.read_bytes()
    lock = json.loads(raw.decode("utf-8", "strict"))
    if (
        not isinstance(lock, dict)
        or lock.get("schema_version") != 2
        or lock.get("amendment_version") != 1
    ):
        raise ValueError("unsupported Foundation release-lock protocol version")

    parent = lock.get("parent_protocol")
    if not isinstance(parent, dict):
        raise ValueError("release-lock parent protocol metadata is missing")
    _safe_repo_path(parent.get("path"), "parent protocol")
    if not isinstance(parent.get("git_blob_sha1"), str) or not _GIT_BLOB_RE.fullmatch(parent["git_blob_sha1"]):
        raise ValueError("release-lock parent protocol Git blob is invalid")

    amendment = lock.get("amendment")
    supersedes = amendment.get("supersedes") if isinstance(amendment, dict) else None
    if not isinstance(supersedes, dict):
        raise ValueError("release-lock amendment provenance is missing")
    _safe_repo_path(supersedes.get("path"), "superseded lock")
    if not isinstance(supersedes.get("git_blob_sha1"), str) or not _GIT_BLOB_RE.fullmatch(supersedes["git_blob_sha1"]):
        raise ValueError("superseded lock Git blob is invalid")

    release = lock.get("foundation_release")
    if not isinstance(release, dict):
        raise ValueError("Foundation release metadata is missing")
    repository = release.get("repository")
    tag = release.get("tag")
    download_base = release.get("download_base")
    if repository != "telegraphprotocol/telegraph-foundation":
        raise ValueError("Foundation release repository is not the pinned official repository")
    if not isinstance(tag, str) or not re.fullmatch(r"[A-Za-z0-9._-]+", tag):
        raise ValueError("Foundation release tag is invalid")
    expected_download_base = f"https://github.com/{repository}/releases/download/{tag}"
    if download_base != expected_download_base:
        raise ValueError("Foundation release download URL does not match its pinned repository and tag")
    expected = release.get("expected_sha256")
    if not isinstance(expected, dict) or set(expected) != _REQUIRED_FILES:
        raise ValueError("release lock must pin exactly foundation.json and tokenizer.json")
    for name, value in expected.items():
        if not isinstance(value, str) or not _SHA256_RE.fullmatch(value):
            raise ValueError(f"invalid frozen SHA-256 for {name}")

    return lock, hashlib.sha256(raw).hexdigest()


def verify_parent_protocol_blob(lock: dict[str, Any], repo_root: Path) -> str:
    parent = lock["parent_protocol"]
    return _verify_git_blob(
        repo_root,
        parent["path"],
        parent["git_blob_sha1"],
        "Parent Phase5DS protocol",
    )


def verify_superseded_lock_blob(lock: dict[str, Any], repo_root: Path) -> str:
    supersedes = lock["amendment"]["supersedes"]
    return _verify_git_blob(
        repo_root,
        supersedes["path"],
        supersedes["git_blob_sha1"],
        "Superseded Phase5DS release lock",
    )


def _parse_sha256sums(path: Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2:
            raise ValueError(f"malformed SHA256SUMS entry at line {line_number}")
        digest, raw_name = parts
        name = raw_name.lstrip("*")
        if (
            not name
            or name in {".", ".."}
            or "/" in name
            or "\\" in name
            or name in entries
        ):
            raise ValueError(f"invalid or duplicate SHA256SUMS filename at line {line_number}")
        digest = digest.lower()
        if not _SHA256_RE.fullmatch(digest):
            raise ValueError(f"invalid SHA256SUMS digest for {name}")
        entries[name] = digest
    if not _REQUIRED_FILES.issubset(entries):
        missing = sorted(_REQUIRED_FILES - set(entries))
        raise ValueError(f"SHA256SUMS is missing required entries: {','.join(missing)}")
    return entries


def verify_foundation_release_assets(
    lock: dict[str, Any],
    manifest_path: Path,
    tokenizer_path: Path,
    sums_path: Path,
) -> dict[str, Any]:
    expected = lock["foundation_release"]["expected_sha256"]
    sums = _parse_sha256sums(sums_path)
    for name in sorted(_REQUIRED_FILES):
        if sums[name] != expected[name]:
            raise ValueError(f"SHA256SUMS value differs from frozen release lock for {name}")

    actual = {
        "foundation.json": sha256_file(manifest_path),
        "tokenizer.json": sha256_file(tokenizer_path),
    }
    for name in sorted(_REQUIRED_FILES):
        if actual[name] != expected[name]:
            raise ValueError(f"Foundation release asset differs from frozen SHA-256 for {name}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("tokenizer_sha256") != expected["tokenizer.json"]:
        raise ValueError("foundation.json tokenizer_sha256 differs from frozen tokenizer digest")

    return {
        "status": "PASS",
        "expected_sha256": dict(expected),
        "actual_sha256": actual,
        "sha256sums_matches_frozen_lock": True,
        "manifest_tokenizer_digest_matches_frozen_lock": True,
        "additional_release_checksum_entries": len(sums) - len(_REQUIRED_FILES),
    }
