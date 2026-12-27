"""Live CPython 3.12.3 differential API validation tests."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from differential.api_cases import EXPECTED_OPERATIONS, build_api_cases
from differential.re_diff_support import compare_cases


def run_differential_suite(cli: Path) -> dict[str, Any]:
    cases = build_api_cases()
    operations = {case["operation"] for case in cases}
    missing = sorted(EXPECTED_OPERATIONS - operations)
    if missing:
        raise AssertionError(f"differential suite missing operations: {missing}")
    total, mismatches = compare_cases(cli, cases)
    by_operation = Counter(case["operation"] for case in cases)
    passed_by_operation = Counter(case["operation"] for case in cases)
    for mismatch in mismatches:
        passed_by_operation[mismatch["case"]["operation"]] -= 1
    return {
        "suite": "differential_api",
        "cases": total,
        "passed": total - len(mismatches),
        "failed": len(mismatches),
        "oracle_operations": total,
        "by_operation": {
            op: {
                "cases": by_operation[op],
                "passed": passed_by_operation[op],
                "failed": by_operation[op] - passed_by_operation[op],
            }
            for op in sorted(by_operation)
        },
        "mismatches": mismatches[:50],
        "mismatch_count": len(mismatches),
    }


def test_differential_api_live_oracle(re_cli: Path) -> None:
    stats = run_differential_suite(re_cli)
    assert stats["cases"] > 0
    assert stats["failed"] == 0, (
        f"{stats['failed']} differential mismatches; first: {stats['mismatches'][:5]}"
    )
