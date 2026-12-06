"""Differential tests against CPython 3.12's accelerated ``bisect`` module."""

from __future__ import annotations

import bisect as cpython_bisect
import random
from pathlib import Path

from bisect_support import Case, assert_cpython_accelerator, run_and_compare


def test_reference_is_cpython_c_accelerator() -> None:
    assert_cpython_accelerator()


def test_valid_edge_and_restricted_interval_cases(bisect_cli: Path) -> None:
    cases: list[Case] = [
        ("bisect_left", [], 2, 0, 0),
        ("bisect_right", [], 2, 0, 0),
        ("insort_left", [], 2, 0, 0),
        ("insort_right", [], 2, 0, 0),
        ("bisect_left", [2], 2, 0, 1),
        ("bisect_right", [2], 2, 0, 1),
        ("insort_left", [2], 2, 0, 1),
        ("insort_right", [2], 2, 0, 1),
        ("bisect_left", [1, 3], 2, 0, 2),
        ("bisect_right", [1, 3], 2, 0, 2),
        ("bisect_left", [-5, -2, 0, 2, 2, 2, 7], 2, 0, 7),
        ("bisect_right", [-5, -2, 0, 2, 2, 2, 7], 2, 0, 7),
        ("insort_left", [-5, -2, 0, 2, 2, 2, 7], 2, 0, 7),
        ("insort_right", [-5, -2, 0, 2, 2, 2, 7], 2, 0, 7),
        ("bisect_left", [1, 2, 2, 3], 2, 2, 4),
        ("bisect_right", [1, 2, 2, 3], 2, 2, 4),
        ("insort_left", [1, 2, 2, 3], 2, 0, 4),
        ("insort_right", [1, 2, 2, 3], 2, 0, 4),
        ("bisect_left", [1, 2, 2, 3], 0, 0, 4),
        ("bisect_right", [1, 2, 2, 3], 4, 0, 4),
        ("insort_left", [1, 2, 3], 0, 0, 3),
        ("insort_right", [1, 2, 3], 4, 0, 3),
    ]
    run_and_compare(bisect_cli, cases, context="valid edge cases")


def test_deterministic_generated_valid_ranges(bisect_cli: Path) -> None:
    rng = random.Random(20261207)
    cases: list[Case] = []
    operations = ("bisect_left", "bisect_right", "insort_left", "insort_right")
    for case_index in range(240):
        values = sorted(rng.randint(-30, 30) for _ in range(rng.randrange(0, 80)))
        lo = rng.randrange(len(values) + 1)
        hi = rng.randrange(lo, len(values) + 1)
        x = rng.randint(-40, 40)
        operation = operations[case_index % len(operations)]
        cases.append((operation, values, x, lo, hi))
    run_and_compare(bisect_cli, cases, context="seed=20261207 generated ranges")


def test_repeated_insertions_match_cpython(bisect_cli: Path) -> None:
    rng = random.Random(20261208)
    values = [-4, -1, 0, 0, 0, 3]
    cases: list[Case] = []
    for index in range(100):
        value = rng.choice((-8, -4, -1, 0, 0, 1, 3, 8))
        operation = "insort_left" if index % 2 == 0 else "insort_right"
        cases.append((operation, list(values), value, 0, len(values)))
        if operation == "insort_left":
            cpython_bisect.insort_left(values, value)
        else:
            cpython_bisect.insort_right(values, value)
    run_and_compare(bisect_cli, cases, context="seed=20261208 repeated insertion")
