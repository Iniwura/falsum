#!/usr/bin/env python3
"""Run the frozen Phase5DQ VulnRank projection replay."""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from falsum.phase5dq_vulnrank_projection import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
