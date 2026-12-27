"""Phase 4 regression tests for mojo_re code-review findings."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from differential.re_diff_support import compare_cases

HERE = Path(__file__).resolve().parent
ORACLE_CLI = HERE / "differential" / "oracle_cli.py"
GENERATE_GOLDEN = HERE / "golden" / "generate_golden.py"
UNICODE_GENERATOR = HERE.parents[1] / "tools" / "gen_unicode_tables.py"


def _group_named_case(identifier: str, pattern: str, string: str, name: str) -> dict[str, Any]:
    return {
        "id": identifier,
        "category": "phase4_regression",
        "operation": "group_named",
        "api": "pattern",
        "pattern": pattern,
        "flags": 0,
        "string": string,
        "pos": 0,
        "endpos": -1,
        "maxsplit": 0,
        "count": 0,
        "repl": name,
        "group_index": 1,
    }


def test_group_named_empty_name_regression(re_cli: Path) -> None:
    cases = [
        _group_named_case("phase4_empty_unnamed", "(a)", "a", ""),
        _group_named_case("phase4_empty_mixed", "(?P<x>a)(b)", "ab", ""),
        _group_named_case("phase4_named_ok", "(?P<x>a)(b)", "ab", "x"),
        _group_named_case("phase4_unknown_name", "(?P<x>a)", "a", "nope"),
    ]
    total, mismatches = compare_cases(re_cli, cases)
    assert total == len(cases)
    assert mismatches == [], mismatches


@pytest.mark.skipif(
    sys.version_info[:3] == (3, 12, 3),
    reason="the pytest driver is the pinned oracle; this checks wrong-interpreter rejection",
)
def test_oracle_tools_reject_non_oracle_python(tmp_path: Path) -> None:
    output = tmp_path / "unicode_tables.mojo"
    commands = [
        [sys.executable, "-B", str(ORACLE_CLI)],
        [sys.executable, "-B", str(GENERATE_GOLDEN), "--check"],
        [sys.executable, "-B", str(UNICODE_GENERATOR), str(output)],
    ]
    for command in commands:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=60,
            cwd=HERE.parents[3],
        )
        assert result.returncode != 0, command
        combined = result.stdout + result.stderr
        assert "requires CPython 3.12.3" in combined, (command, combined)
        assert not output.exists()
