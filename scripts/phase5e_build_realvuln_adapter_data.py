#!/usr/bin/env python3
"""CLI wrapper for the current SECURITY_REVIEW corpus builder."""
from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from falsum.phase5e_current_adapter_data import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
