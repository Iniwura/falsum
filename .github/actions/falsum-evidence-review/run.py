"""Linux GitHub Actions boundary for FALSUM's bounded evidence review."""
import os
from pathlib import Path
import stat
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))
from falsum.agent_evidence_heartbeat import assess_packet, MAX_BYTES

DECISIONS = {"FLAG_FOR_REVIEW", "REVIEW_REQUIRED", "INVALID_INPUT"}


def read_packet(workspace, relative):
    if not relative or "\\" in relative or "\x00" in relative:
        raise ValueError("invalid path")
    parts = relative.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("invalid path")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    directory = os.open(workspace, flags)
    try:
        for part in parts[:-1]:
            child = os.open(part, flags, dir_fd=directory)
            os.close(directory)
            directory = child
        fd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                     dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > MAX_BYTES:
                raise ValueError("invalid packet file")
            raw = stream.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("oversized packet")
            return raw
    finally:
        os.close(directory)


def main():
    decision = "INVALID_INPUT"
    try:
        raw = read_packet(os.environ["GITHUB_WORKSPACE"], os.environ["FALSUM_PACKET_PATH"])
        report = assess_packet(raw, os.environ["FALSUM_EXPECTED_SHA256"])
        if (report.get("decision") in DECISIONS
                and report.get("security_clearance") is False
                and report.get("automated_action_allowed") is False
                and report.get("freshness_verified") is False
                and report.get("receipt_verified") is False
                and report.get("independent_adoption") is False):
            decision = report["decision"]
    except Exception:
        # Never print exception text, paths, packet content or digest.
        pass
    try:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
            stream.write(f"decision={decision}\nreview_required=true\nsecurity_clearance=false\nautomated_action_allowed=false\n")
    except (OSError, KeyError):
        print("FALSUM evidence review: output unavailable; hold.", file=sys.stderr)
        return 2
    print("FALSUM evidence review: " + decision)
    return 2 if decision == "INVALID_INPUT" else 0


if __name__ == "__main__":
    raise SystemExit(main())
