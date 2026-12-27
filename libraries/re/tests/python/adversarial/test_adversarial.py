"""Adversarial security, resource-limit, and malformed-input tests (Phase 3).

Primary correctness criterion: deterministic limit/error behavior, no
unbounded execution, and distinguishability of limit errors from ordinary
no-match results. Wall-clock time is not used as the security assertion.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from differential.re_diff_support import (
    OP_BUDGET_SEARCH,
    OP_COMPILE,
    OP_EXPAND,
    OP_GROUP_INDEX,
    OP_GROUP_NAMED,
    OP_OUTPUT_GUARD,
    OP_SEARCH,
    OP_SUB,
    encode_request,
    run_mojo_batch,
)

MAX_PATTERN_CODEPOINTS = 1048576
MAX_GROUPS = 65535
MAX_NESTING_DEPTH = 256
MAX_OUTPUT_BYTES = 1073741824


def _check_compile_groups(expected_groups: int) -> Callable[[Any], str | None]:
    def _check(value: Any) -> str | None:
        if not isinstance(value, dict) or value.get("groups") != expected_groups:
            return f"expected groups={expected_groups}, got {value!r}"
        return None

    return _check


def _check_match_span(expected: list[int]) -> Callable[[Any], str | None]:
    def _check(value: Any) -> str | None:
        if not isinstance(value, dict):
            return f"expected match object, got {value!r}"
        if value.get("span") != expected:
            return f"expected span={expected}, got {value!r}"
        return None

    return _check


def _check_budget_result(
    matched: bool, span: list[int] | None = None
) -> Callable[[Any], str | None]:
    def _check(value: Any) -> str | None:
        if not isinstance(value, dict) or value.get("matched") is not matched:
            return f"expected matched={matched}, got {value!r}"
        if matched and span is not None and value.get("span") != span:
            return f"expected span={span}, got {value!r}"
        return None

    return _check


def _check_output_bytes(expected: int) -> Callable[[Any], str | None]:
    def _check(value: Any) -> str | None:
        if not isinstance(value, dict) or value.get("bytes") != expected:
            return f"expected bytes={expected}, got {value!r}"
        return None

    return _check


def run_adversarial_suite(cli: Path) -> dict[str, Any]:
    items: list[dict[str, Any]] = []

    def add(
        name: str,
        frame: bytes,
        *,
        expect: str = "ok",
        category: str | None = None,
        contains: str | None = None,
        check: Callable[[Any], str | None] | None = None,
        group: str = "general",
    ) -> None:
        items.append(
            {
                "name": name,
                "frame": frame,
                "expect": expect,
                "category": category,
                "contains": contains,
                "check": check,
                "group": group,
            }
        )

    def compile_req(pattern: str, flags: int = 0) -> bytes:
        return encode_request(OP_COMPILE, pattern, flags=flags)

    # --- Resource-limit boundaries ---
    add(
        "pattern_length_exact_allowed",
        compile_req("a" * MAX_PATTERN_CODEPOINTS),
        check=_check_compile_groups(0),
        group="limits",
    )
    add(
        "pattern_length_over_limit",
        compile_req("a" * (MAX_PATTERN_CODEPOINTS + 1)),
        expect="error",
        category="limit:",
        contains="pattern too long",
        group="limits",
    )
    add(
        "groups_exact_allowed",
        compile_req("()" * MAX_GROUPS),
        check=_check_compile_groups(MAX_GROUPS),
        group="limits",
    )
    add(
        "groups_over_limit",
        compile_req("()" * (MAX_GROUPS + 1)),
        expect="error",
        category="limit:",
        contains="too many groups",
        group="limits",
    )
    nesting_ok = "(" * MAX_NESTING_DEPTH + "a" + ")" * MAX_NESTING_DEPTH
    nesting_over = "(" * (MAX_NESTING_DEPTH + 1) + "a" + ")" * (MAX_NESTING_DEPTH + 1)
    add(
        "nesting_exact_allowed",
        compile_req(nesting_ok),
        check=_check_compile_groups(MAX_NESTING_DEPTH),
        group="limits",
    )
    add(
        "nesting_over_limit",
        compile_req(nesting_over),
        expect="error",
        category="limit:",
        contains="pattern nesting depth exceeds 256",
        group="limits",
    )
    add(
        "repeat_bound_max_valid",
        compile_req("a{4294967294}"),
        check=_check_compile_groups(0),
        group="limits",
    )
    add(
        "repeat_bound_max_repeat",
        compile_req("a{4294967295}"),
        expect="error",
        category="limit:",
        contains="repetition number too large",
        group="limits",
    )
    add(
        "repeat_bound_overflow",
        compile_req("a{999999999999999999999}"),
        expect="error",
        category="limit:",
        contains="repetition number too large",
        group="limits",
    )
    add(
        "repeat_bound_min_gt_max",
        compile_req("a{3,2}"),
        expect="error",
        category="parse:",
        contains="min repeat greater than max repeat",
        group="limits",
    )

    # --- Malformed patterns/classes/references/replacements ---
    for pattern in [
        "[",
        "[z-a]",
        "[a-\\d]",
        "[\\400]",
        "[\\B]",
        "(",
        ")",
        "a**",
        "*a",
        "\\q",
        "\\",
        "(a\\1)",
        "(a)\\2",
        "(?P<x>a)(?P<x>b)",
        "(?P=y)",
        "(?<=a+)b",
        "(?<=a|ab)c",
        "(?<=(a)\\1)b",
        "(?<=ab?)c",
        "(?#abc",
        "(?i",
        "a(?i)b",
    ]:
        add(
            f"malformed_compile_{pattern!r}",
            compile_req(pattern),
            expect="error",
            category="parse:",
            group="malformed",
        )
    for name, frame, category, contains in [
        (
            "malformed_replace_group_ref",
            encode_request(OP_SUB, "(a)", string="a", repl=r"\2"),
            "replacement:",
            "invalid group reference",
        ),
        (
            "malformed_replace_escape",
            encode_request(OP_SUB, "a", string="a", repl=r"\q"),
            "replacement:",
            "bad escape",
        ),
        (
            "malformed_expand_template",
            encode_request(OP_EXPAND, "(a)", string="a", repl=r"\2"),
            "replacement:",
            "invalid group reference",
        ),
        (
            "malformed_group_index",
            encode_request(OP_GROUP_INDEX, "(a)", string="a", arg1=99),
            "value:",
            "no such group",
        ),
        (
            "malformed_group_named",
            encode_request(OP_GROUP_NAMED, "(a)", string="a", repl="missing"),
            "value:",
            "no such group",
        ),
    ]:
        add(name, frame, expect="error", category=category, contains=contains, group="malformed")

    # --- Deeply nested assertions (within approved nesting limit) ---
    nested_assertion = "(?=" * 100 + "a" + ")" * 100
    add(
        "deep_nested_assertions_compile",
        compile_req(nested_assertion),
        check=_check_compile_groups(0),
        group="nested_assertions",
    )
    add(
        "deep_nested_assertions_search",
        encode_request(OP_SEARCH, nested_assertion, string="a"),
        check=_check_match_span([0, 0]),
        group="nested_assertions",
    )

    # --- Long inputs (bounded; no stress-testing the host) ---
    long_text = "x" * 5000 + "12345"
    add(
        "long_input_search",
        encode_request(OP_SEARCH, "\\d+", string=long_text),
        check=_check_match_span([5000, 5005]),
        group="long_input",
    )
    add(
        "long_input_no_match",
        encode_request(OP_SEARCH, "z", string="x" * 10000),
        expect="ok",
        group="long_input",
    )

    # --- Step-budget adversarial cases via internal budget seam ---
    def budget(
        name: str,
        pattern: str,
        string: str,
        limit: int,
    ) -> None:
        add(
            name,
            encode_request(
                OP_BUDGET_SEARCH,
                pattern,
                flags=0,
                string=string,
                arg1=limit,
                arg2=-1,
                repl="",
            ),
            expect="error",
            category="limit:",
            contains="match step budget exceeded",
            group="budget",
        )

    budget("budget_nested_quantifiers", "(a+)+b", "a" * 20, 2000)
    budget("budget_ambiguous_alternation", "(a|aa)+b", "a" * 20, 500)
    budget("budget_repeated_branches", "(?:a|b)+", "ab" * 20, 50)
    budget("budget_empty_quantifier", "(a*)*b", "a" * 20, 500)
    budget("budget_lookahead_assertion", "(?=(a+))a", "a" * 100, 40)
    budget("budget_backreference_heavy", "(a+)\\1+b", "a" * 30, 500)
    budget("budget_search_positions", "a", "b" * 100 + "a", 50)
    budget("budget_zero_limit", "a", "a", 0)

    # Budget seams must distinguish limit errors from ordinary no-match.
    add(
        "budget_success_not_error",
        encode_request(
            OP_BUDGET_SEARCH,
            "a+",
            string="aaaa",
            arg1=5000,
            arg2=-1,
            repl="",
        ),
        expect="ok",
        check=_check_budget_result(True, [0, 4]),
        group="budget",
    )
    add(
        "budget_no_match_is_ok_result",
        encode_request(
            OP_BUDGET_SEARCH,
            "z",
            string="abc",
            arg1=100,
            arg2=-1,
            repl="",
        ),
        expect="ok",
        check=_check_budget_result(False),
        group="budget",
    )
    add(
        "budget_zero_width_loop_progress",
        encode_request(
            OP_BUDGET_SEARCH,
            "(?:a?)*",
            string="a" * 50,
            arg1=100000,
            arg2=-1,
            repl="",
        ),
        expect="ok",
        check=_check_budget_result(True, [0, 50]),
        group="budget",
    )

    # --- Output-size guard boundary via checked append seam ---
    add(
        "output_guard_over_limit",
        encode_request(OP_OUTPUT_GUARD, "", arg1=MAX_OUTPUT_BYTES, repl="x"),
        expect="error",
        category="size:",
        contains="output exceeds 1073741824 bytes",
        group="output_guard",
    )
    add(
        "output_guard_exact_limit",
        encode_request(OP_OUTPUT_GUARD, "", arg1=MAX_OUTPUT_BYTES - 1, repl="x"),
        expect="ok",
        check=_check_output_bytes(MAX_OUTPUT_BYTES),
        group="output_guard",
    )
    add(
        "output_guard_multibyte_over",
        encode_request(OP_OUTPUT_GUARD, "", arg1=MAX_OUTPUT_BYTES - 1, repl="é"),
        expect="error",
        category="size:",
        contains="output exceeds 1073741824 bytes",
        group="output_guard",
    )
    add(
        "output_guard_small_ok",
        encode_request(OP_OUTPUT_GUARD, "", arg1=0, repl="abc"),
        expect="ok",
        check=_check_output_bytes(3),
        group="output_guard",
    )
    add(
        "output_guard_negative_accounting",
        encode_request(OP_OUTPUT_GUARD, "", arg1=-1, repl="x"),
        expect="error",
        category="size:",
        contains="negative output size",
        group="output_guard",
    )

    responses = run_mojo_batch(cli, [item["frame"] for item in items])
    failures: list[dict[str, Any]] = []
    by_group: dict[str, dict[str, int]] = {}
    for item, (status, payload) in zip(items, responses, strict=True):
        group_stats = by_group.setdefault(item["group"], {"cases": 0, "passed": 0, "failed": 0})
        group_stats["cases"] += 1
        problem: str | None = None
        if item["expect"] == "error":
            if status == 0:
                problem = f"expected error {item['category']}, got success {payload!r}"
            else:
                if item["category"] and not payload.startswith(item["category"]):
                    problem = f"expected category {item['category']!r}, got {payload!r}"
                elif item["contains"] and item["contains"] not in payload:
                    problem = f"expected substring {item['contains']!r}, got {payload!r}"
        else:
            if status != 0:
                problem = f"expected success, got error {payload!r}"
            elif item["check"] is not None:
                try:
                    value = json.loads(payload)
                except json.JSONDecodeError as exc:
                    problem = f"invalid JSON: {exc}: {payload[:200]!r}"
                else:
                    problem = item["check"](value)
        if problem is None:
            group_stats["passed"] += 1
        else:
            group_stats["failed"] += 1
            failures.append(
                {
                    "name": item["name"],
                    "group": item["group"],
                    "problem": problem,
                }
            )

    return {
        "suite": "adversarial",
        "cases": len(items),
        "passed": len(items) - len(failures),
        "failed": len(failures),
        "budget_cases": sum(1 for item in items if item["group"] == "budget"),
        "limit_cases": sum(1 for item in items if item["group"] == "limits"),
        "output_guard_cases": sum(1 for item in items if item["group"] == "output_guard"),
        "by_group": {key: by_group[key] for key in sorted(by_group)},
        "failures": failures,
        "failure_count": len(failures),
    }


def test_adversarial_and_resource_limits(re_cli: Path) -> None:
    stats = run_adversarial_suite(re_cli)
    assert stats["cases"] > 0
    assert stats["failed"] == 0, f"{stats['failed']} adversarial failures: {stats['failures'][:5]}"
