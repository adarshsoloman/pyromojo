"""Run the Phase 3 ipaddress differential test suite."""

from __future__ import annotations

import sys
from pathlib import Path

DIFFERENTIAL_DIR = Path(__file__).resolve().parents[1] / "tests/python/differential"
sys.path.insert(0, str(DIFFERENTIAL_DIR))

from run_differential import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
