"""Unicode generated-table integrity and provenance validation (Phase 3)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
ORACLE_PYTHON = Path("/usr/bin/python3.12")
GENERATOR = ROOT / "libraries/re/tools/gen_unicode_tables.py"
CHECKED_IN = ROOT / "libraries/re/mojo/mojo_re/unicode_tables.mojo"
EXPECTED_ORACLE_VERSION = "3.12.3"
EXPECTED_UNICODE_VERSION = "15.0.0"
TABLE_NAMES = [
    "WORD_RANGES",
    "DIGIT_RANGES",
    "SPACE_RANGES",
    "LINEBREAK_RANGES",
    "LOWER_PAIRS",
    "PREIMAGE_PAIRS",
    "EXTRA_FWD_PAIRS",
    "EXTRA_INV_PAIRS",
    "XID_START_RANGES",
    "XID_CONTINUE_RANGES",
]


def run_unicode_table_check() -> dict[str, Any]:
    problems: list[str] = []
    generated_bytes = 0
    with tempfile.TemporaryDirectory(prefix="mojo-re-unicode-check-") as temp:
        first = Path(temp) / "first.mojo"
        second = Path(temp) / "second.mojo"
        for target in (first, second):
            result = subprocess.run(
                [str(ORACLE_PYTHON), str(GENERATOR), str(target)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode != 0:
                problems.append(f"generator failed ({result.returncode}): {result.stderr.strip()}")
        if not problems:
            first_bytes = first.read_bytes()
            second_bytes = second.read_bytes()
            checked_bytes = CHECKED_IN.read_bytes()
            generated_bytes = len(first_bytes)
            if first_bytes != second_bytes:
                problems.append("generator is not deterministic across two runs")
            if first_bytes != checked_bytes:
                problems.append("checked-in unicode_tables.mojo differs from generator output")
            text = first_bytes.decode("utf-8")
            if f'comptime CPYTHON_ORACLE_VERSION: String = "{EXPECTED_ORACLE_VERSION}"' not in text:
                problems.append("CPython oracle version metadata mismatch")
            if f'comptime UNICODE_VERSION: String = "{EXPECTED_UNICODE_VERSION}"' not in text:
                problems.append("Unicode version metadata mismatch")
            if "comptime TABLE_SOURCE: String =" not in text:
                problems.append("TABLE_SOURCE provenance metadata missing")
            for name in TABLE_NAMES:
                if f"comptime {name}: StaticTuple[" not in text:
                    problems.append(f"missing generated table: {name}")
    return {
        "suite": "unicode_tables",
        "generated_bytes": generated_bytes,
        "tables": len(TABLE_NAMES),
        "unicode_version": EXPECTED_UNICODE_VERSION,
        "cpython_oracle_version": EXPECTED_ORACLE_VERSION,
        "problems": problems,
        "passed": len(problems) == 0,
    }


def test_unicode_table_integrity() -> None:
    result = run_unicode_table_check()
    assert result["passed"], result["problems"]
    assert result["generated_bytes"] > 0
