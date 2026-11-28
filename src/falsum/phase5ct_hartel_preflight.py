"""Phase 5CT: bounded preflight for the MIT-licensed Härtel review dataset.

Only the ZIP central directory and its README are inspected. No review records,
source code, model output, or labels are extracted or uploaded in this phase.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROTOCOL = ROOT / "data" / "phase5ct-hartel-security-review-protocol.json"
DATA_SUFFIXES = {
    ".csv", ".tsv", ".json", ".jsonl", ".parquet", ".sqlite", ".db",
    ".zip", ".gz", ".xlsx", ".xls",
}
MAX_ENTRIES = 100_000
MAX_UNCOMPRESSED_BYTES = 30_000_000_000
MAX_README_BYTES = 2_000_000


class PreflightError(ValueError):
    """Unsafe, incomplete, or unexpected archive."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _validate_member(info: zipfile.ZipInfo) -> None:
    normalized = info.filename.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or ".." in path.parts or re.match(r"^[A-Za-z]:", normalized):
        raise PreflightError(f"unsafe archive member path: {info.filename!r}")
    mode = info.external_attr >> 16
    if stat.S_ISLNK(mode):
        raise PreflightError(f"symlink archive member is not allowed: {info.filename!r}")
    if info.flag_bits & 0x1:
        raise PreflightError(f"encrypted archive member is not allowed: {info.filename!r}")


def inspect_archive(
    archive_path: str | Path,
    readme_out: str | Path,
    *,
    protocol_path: str | Path = DEFAULT_PROTOCOL,
    minimum_archive_bytes: int = 50_000_000,
    maximum_archive_bytes: int = 2_000_000_000,
) -> dict[str, Any]:
    archive = Path(archive_path)
    readme_target = Path(readme_out)
    protocol_file = Path(protocol_path)

    if not archive.is_file() or archive.is_symlink():
        raise PreflightError("archive must be a regular local file")
    archive_bytes = archive.stat().st_size
    if not minimum_archive_bytes <= archive_bytes <= maximum_archive_bytes:
        raise PreflightError("archive size is outside the frozen 50 MB..2 GB safety bound")
    if not protocol_file.is_file():
        raise PreflightError("frozen Phase 5CT protocol is missing")

    protocol_raw = protocol_file.read_bytes()
    try:
        protocol = json.loads(protocol_raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PreflightError("frozen protocol is not valid UTF-8 JSON") from exc
    if protocol.get("phase") != "5CT" or protocol.get("candidate_inference_allowed") is not False:
        raise PreflightError("protocol phase or candidate-inference safety gate is invalid")

    try:
        with zipfile.ZipFile(archive) as zf:
            infos = zf.infolist()
            if not infos or len(infos) > MAX_ENTRIES:
                raise PreflightError("ZIP entry count is empty or exceeds the safety bound")

            names: set[str] = set()
            total_uncompressed = 0
            for info in infos:
                _validate_member(info)
                if info.filename in names:
                    raise PreflightError(f"duplicate ZIP member: {info.filename!r}")
                names.add(info.filename)
                total_uncompressed += info.file_size
            if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                raise PreflightError("declared uncompressed size exceeds the 30 GB safety bound")

            readmes = [
                info for info in infos
                if not info.is_dir()
                and PurePosixPath(info.filename.replace("\\", "/")).name.lower()
                in {"readme.md", "readme.txt"}
            ]
            if not readmes:
                raise PreflightError("archive has no README.md or README.txt")
            readme_info = min(readmes, key=lambda item: (item.file_size, item.filename))
            if readme_info.file_size > MAX_README_BYTES:
                raise PreflightError("README exceeds the 2 MB safety bound")
            readme_raw = zf.read(readme_info)
            readme_text = readme_raw.decode("utf-8-sig", errors="replace")

            candidates = [
                info for info in infos
                if not info.is_dir()
                and any(info.filename.lower().endswith(suffix) for suffix in DATA_SUFFIXES)
            ]
            if not candidates:
                raise PreflightError("archive contains no recognized data or nested-archive files")

    except zipfile.BadZipFile as exc:
        raise PreflightError("downloaded file is not a valid ZIP archive") from exc

    # Redact email addresses from the public README before placing it in an artifact.
    safe_readme = re.sub(
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
        "[redacted-email]",
        readme_text,
    )
    readme_target.parent.mkdir(parents=True, exist_ok=True)
    readme_target.write_text(safe_readme, encoding="utf-8")

    preview = [
        {
            "name": item.filename,
            "compressed_bytes": item.compress_size,
            "uncompressed_bytes": item.file_size,
        }
        for item in sorted(candidates, key=lambda item: item.filename)[:200]
    ]
    manifest = {
        "schema_version": 1,
        "phase": "5CT",
        "status": "ARCHIVE_PREFLIGHT_ONLY_NO_ROW_INGESTION",
        "dataset": protocol["dataset"],
        "paper_reported_counts": protocol["paper_reported_counts"],
        "archive": {
            "bytes": archive_bytes,
            "sha256": sha256_file(archive),
            "zip_entry_count": len(infos),
            "declared_uncompressed_bytes": total_uncompressed,
            "readme_entries": [item.filename for item in readmes],
            "readme_entry_used": readme_info.filename,
            "readme_original_bytes": len(readme_raw),
            "readme_sha256": hashlib.sha256(readme_raw).hexdigest(),
            "readme_mentions_1298": bool(re.search(r"1[, ]?298", readme_text)),
            "readme_mentions_246": bool(re.search(r"\b246\b", readme_text)),
            "data_candidate_count": len(candidates),
            "data_candidates": preview,
            "omitted_data_candidate_count": max(0, len(candidates) - len(preview)),
        },
        "protocol_sha256": hashlib.sha256(protocol_raw).hexdigest(),
        "candidate_inference_performed": False,
        "source_identities_frozen": False,
        "raw_review_text_extracted": False,
        "raw_dataset_uploaded": False,
        "accuracy_claim": None,
    }
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Inspect a pinned public dataset ZIP without extracting records")
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--readme-out", required=True, type=Path)
    parser.add_argument("--protocol", type=Path, default=DEFAULT_PROTOCOL)
    args = parser.parse_args(argv)
    try:
        manifest = inspect_archive(
            args.archive,
            args.readme_out,
            protocol_path=args.protocol,
        )
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({
            "status": manifest["status"],
            "archive_bytes": manifest["archive"]["bytes"],
            "archive_sha256": manifest["archive"]["sha256"],
            "zip_entry_count": manifest["archive"]["zip_entry_count"],
            "readme_entry": manifest["archive"]["readme_entry_used"],
            "data_candidate_count": manifest["archive"]["data_candidate_count"],
            "candidate_inference_performed": False,
        }, indent=2))
        return 0
    except (OSError, PreflightError, zipfile.BadZipFile) as exc:
        parser.exit(1, f"PHASE 5CT PREFLIGHT ERROR: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
