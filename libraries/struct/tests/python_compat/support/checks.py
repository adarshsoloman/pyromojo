"""Helpers for comparing batched differential cases."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .mojo_runner import run_native
from .oracle import run_reference
from .serialization import PACK_INTO_OPS, Case, compare_case, native_category


def run_and_compare(binary: Path, cases: list[Case]) -> None:
    """Run CPython and native implementations and assert every case matches."""
    _, expected = run_reference(cases)
    actual = run_native(binary, cases)
    failures: list[str] = []
    for case, expected_result, actual_result in zip(cases, expected, actual, strict=True):
        try:
            compare_case(case, expected_result, actual_result)
        except AssertionError as exc:
            failures.append(str(exc))
    if failures:
        raise AssertionError(
            f"{len(failures)} differential mismatch(es):\n" + "\n\n".join(failures)
        )


def native_error_message(case: Case, result: dict[str, Any]) -> str | None:
    """Return the native error message for an ordinary or pack_into result."""
    if case.op in PACK_INTO_OPS:
        if not result.get("ok"):
            return str(result.get("error_message", ""))
        error = result["value"]["error"]
        if error is None:
            return None
        return str(error.get("message", ""))
    if result.get("ok"):
        return None
    return str(result.get("error_message", ""))


def assert_native_error_category(
    binary: Path, cases: list[Case], expected_categories: list[str]
) -> None:
    """Run native-only cases and assert each error's category prefix."""
    actual = run_native(binary, cases)
    problems: list[str] = []
    for case, expected_category, result in zip(cases, expected_categories, actual, strict=True):
        message = native_error_message(case, result)
        if message is None:
            problems.append(
                f"expected {expected_category!r} error but operation succeeded\n" + case.describe()
            )
            continue
        category = native_category(message)
        if category != expected_category:
            problems.append(
                f"expected {expected_category!r} error, got {category!r}: "
                f"{message!r}\n" + case.describe()
            )
    if problems:
        raise AssertionError("\n\n".join(problems))
