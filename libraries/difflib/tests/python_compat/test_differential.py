"""Differential tests against the exact CPython 3.12.3 oracle."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

import pytest
from difflib_support import (
    ROOT,
    Case,
    find_oracle,
    format_mismatch,
    run_native,
    run_reference,
)

GOLDEN = ROOT / "libraries/difflib/tests/vectors/golden_cases.json"
SEED_CORE = 20261215
SEED_AUTOJUNK = 20261216
SEED_TEXT = 20261217
SEED_CLOSE = 20261218
SEED_CALLBACK = 20261219
GENERATOR_VERSION = 1


def _compare(cases: list[Case], expected: list, actual: list, callback: bool = False) -> None:
    assert len(cases) == len(expected) == len(actual)
    for case, want, got in zip(cases, expected, actual, strict=True):
        if callback:
            if "error" in got:
                pytest.fail(f"native callback error: {got['error']}\n{case.describe()}")
            got = got[case.op]
        if want != got:
            pytest.fail(format_mismatch(case, want, got))


def _reference_environment() -> dict:
    environment, _ = run_reference([])
    return environment


def test_reference_is_exact_cpython_3123() -> None:
    oracle = find_oracle()
    environment = _reference_environment()
    assert environment["version"] == "3.12.3"
    assert Path(environment["executable"]).resolve() == oracle.resolve()
    assert environment["difflib_file"].endswith("difflib.py")


def test_golden_vectors(difflib_cli, difflib_junk_cli) -> None:
    document = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert document["generator_version"] == GENERATOR_VERSION
    assert document["reference"]["python"] == "3.12.3"
    cases = [Case(**entry["case"]) for entry in document["cases"]]
    expected = [entry["expected"] for entry in document["cases"]]

    environment, reference = run_reference(cases)
    assert environment["version"] == "3.12.3"
    assert reference == expected, "golden vectors are stale against CPython 3.12.3"

    callback_cases = [case for case in cases if case.use_junk]
    plain_cases = [case for case in cases if not case.use_junk]
    callback_expected = [
        entry["expected"]
        for entry, case in zip(document["cases"], cases, strict=True)
        if case.use_junk
    ]
    plain_expected = [
        entry["expected"]
        for entry, case in zip(document["cases"], cases, strict=True)
        if not case.use_junk
    ]
    if callback_cases:
        actual = run_native(difflib_junk_cli, callback_cases, callback=True)
        _compare(callback_cases, callback_expected, actual, callback=True)
    if plain_cases:
        actual = run_native(difflib_cli, plain_cases)
        _compare(plain_cases, plain_expected, actual)


def _random_core_cases() -> list[Case]:
    rng = random.Random(SEED_CORE)
    cases = []
    for index in range(240):
        la = rng.randint(0, 11)
        lb = rng.randint(0, 11)
        a = [rng.choice([-1, 0, 1, 2, 3]) for _ in range(la)]
        b = [rng.choice([-1, 0, 1, 2, 3]) for _ in range(lb)]
        op = rng.choice(["blocks", "opcodes", "grouped", "ratios", "find"])
        kwargs = {}
        if op == "grouped":
            kwargs["n"] = rng.choice([0, 1, 3, 8])
        if op == "find":
            kwargs["alo"] = rng.randint(0, la)
            kwargs["ahi"] = rng.randint(kwargs["alo"], la)
            kwargs["blo"] = rng.randint(0, lb)
            kwargs["bhi"] = rng.randint(kwargs["blo"], lb)
        cases.append(
            Case(
                op=op,
                kind="int",
                a=a,
                b=b,
                autojunk=rng.choice([True, False]),
                label=f"core-{index}",
                category="random-core",
                seed=SEED_CORE,
                index=index,
                **kwargs,
            )
        )
    return cases


def test_random_core(difflib_cli) -> None:
    cases = _random_core_cases()
    _, expected = run_reference(cases)
    actual = run_native(difflib_cli, cases)
    _compare(cases, expected, actual)


def _random_autojunk_cases() -> list[Case]:
    rng = random.Random(SEED_AUTOJUNK)
    cases = []
    for index in range(40):
        la = rng.randint(0, 24)
        lb = rng.randint(200, 250)
        a = [rng.choice([-1, 0, 1, 2, 3]) for _ in range(la)]
        b = [rng.choice([-1, 0, 1, 2, 3]) for _ in range(lb)]
        cases.append(
            Case(
                op=rng.choice(["blocks", "opcodes", "ratios"]),
                kind="int",
                a=a,
                b=b,
                autojunk=rng.choice([True, False]),
                label=f"autojunk-{index}",
                category="random-autojunk",
                seed=SEED_AUTOJUNK,
                index=index,
            )
        )
    return cases


def test_random_large_autojunk(difflib_cli) -> None:
    cases = _random_autojunk_cases()
    _, expected = run_reference(cases)
    actual = run_native(difflib_cli, cases)
    _compare(cases, expected, actual)


def _mutate_lines(rng: random.Random, base: list[str]) -> list[str]:
    result = list(base)
    for _ in range(rng.randint(1, 4)):
        action = rng.choice(["replace", "insert", "delete"])
        if action == "replace" and result:
            result[rng.randrange(len(result))] = rng.choice(["A\n", "B\n", "\n", "C\n"])
        elif action == "insert":
            result.insert(rng.randrange(len(result) + 1), rng.choice(["A\n", "B\n", "\n"]))
        elif result:
            del result[rng.randrange(len(result))]
    return result


def _random_text_cases() -> list[Case]:
    rng = random.Random(SEED_TEXT)
    cases = []
    for index in range(30):
        count = rng.randint(0, 14)
        base = [f"{rng.randint(0, 5)}\n" for _ in range(count)]
        if rng.random() < 0.2 and base:
            base[-1] = base[-1].rstrip("\n")
        changed = _mutate_lines(rng, base)
        if rng.random() < 0.2 and changed:
            changed[-1] = changed[-1].rstrip("\n")
        if rng.random() < 0.2:
            base = [line.replace("\n", "\r\n") if line.endswith("\n") else line for line in base]
            changed = [
                line.replace("\n", "\r\n") if line.endswith("\n") else line for line in changed
            ]
        for op in ("unified", "context"):
            for n in (0, 1, 3):
                cases.append(
                    Case(
                        op=op,
                        kind="string",
                        a=base,
                        b=changed,
                        n=n,
                        fromfile="old",
                        tofile="new",
                        fromfiledate="2026-12-12",
                        tofiledate="2026-12-13",
                        label=f"text-{index}-{op}-{n}",
                        category="random-text",
                        seed=SEED_TEXT,
                        index=index,
                    )
                )
    return cases


def test_random_text_diff(difflib_cli) -> None:
    cases = _random_text_cases()
    _, expected = run_reference(cases)
    actual = run_native(difflib_cli, cases)
    _compare(cases, expected, actual)


def _random_close_cases() -> list[Case]:
    rng = random.Random(SEED_CLOSE)
    alphabet = "abcé🙂"
    cases = []
    for index in range(80):
        word = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 5)))
        possibilities = [
            "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 6)))
            for _ in range(rng.randint(1, 7))
        ]
        cases.append(
            Case(
                op="close",
                kind="string",
                a=[word],
                possibilities=possibilities,
                n=rng.randint(1, 5),
                cutoff=rng.choice([0.0, 0.25, 0.6, 0.75, 1.0]),
                label=f"close-{index}",
                category="random-close",
                seed=SEED_CLOSE,
                index=index,
            )
        )
    return cases


def test_random_close_matches(difflib_cli) -> None:
    cases = _random_close_cases()
    _, expected = run_reference(cases)
    actual = run_native(difflib_cli, cases)
    _compare(cases, expected, actual)


def _random_callback_cases() -> list[Case]:
    rng = random.Random(SEED_CALLBACK)
    alphabet = ["a", "b", "c", " ", "🙂"]
    cases = []
    for index in range(80):
        la = rng.randint(0, 12)
        lb = rng.randint(0, 12)
        a = [rng.choice(alphabet) for _ in range(la)]
        b = [rng.choice(alphabet) for _ in range(lb)]
        junk = rng.choice(alphabet)
        cases.append(
            Case(
                op=rng.choice(["blocks", "opcodes", "grouped", "ratios"]),
                kind="string",
                a=a,
                b=b,
                use_junk=True,
                junk=junk,
                autojunk=rng.choice([True, False]),
                n=rng.choice([0, 1, 3, 5]),
                label=f"callback-{index}",
                category="random-callback",
                seed=SEED_CALLBACK,
                index=index,
            )
        )
    return cases


def test_random_callbacks(difflib_junk_cli) -> None:
    cases = _random_callback_cases()
    _, expected = run_reference(cases)
    actual = run_native(difflib_junk_cli, cases, callback=True)
    _compare(cases, expected, actual, callback=True)


def test_native_error_contract(difflib_cli) -> None:
    cases = [
        Case(
            op="close",
            kind="string",
            a=["a"],
            possibilities=["a"],
            n=0,
            label="close n0",
            category="error",
        ),
        Case(
            op="close",
            kind="string",
            a=["a"],
            possibilities=["a"],
            cutoff=-0.1,
            label="close negative cutoff",
            category="error",
        ),
        Case(
            op="close",
            kind="string",
            a=["a"],
            possibilities=["a"],
            cutoff=math.nan,
            label="close nan cutoff",
            category="error",
        ),
        Case(
            op="grouped",
            kind="int",
            a=[1],
            b=[1],
            n=-1,
            label="negative context",
            category="error",
        ),
        Case(
            op="find",
            kind="int",
            a=[1, 2],
            b=[1, 2],
            alo=2,
            ahi=1,
            label="invalid find bounds",
            category="error",
        ),
    ]
    actual = run_native(difflib_cli, cases)
    assert len(actual) == len(cases)
    for case, result in zip(cases, actual, strict=True):
        assert "error" in result, case.describe()
    assert "greater than zero" in actual[0]["error"]
    assert "cutoff" in actual[1]["error"]
    assert "cutoff" in actual[2]["error"]
    assert "context size" in actual[3]["error"]
    assert "ordered" in actual[4]["error"]
