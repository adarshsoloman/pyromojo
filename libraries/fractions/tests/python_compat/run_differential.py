"""Deterministic differential checks against CPython 3.12.3 fractions.Fraction."""

from __future__ import annotations

import json
import random
import re
import struct
import sys
import tempfile
from dataclasses import dataclass
from fractions import Fraction as PythonFraction
from pathlib import Path
from typing import Any

from mojo.run import subprocess_run_mojo

LIBRARY_ROOT = Path(__file__).resolve().parents[2]
MOJO_ROOT = LIBRARY_ROOT / "mojo"
SEED = 0x5EED_2026
GENERATED_PAIRS = 10
MOJO_ONLY_DECIMAL_LIMIT_CASES = 4


@dataclass(frozen=True)
class Operand:
    name: str
    value: PythonFraction


class DifferentialProgram:
    def __init__(self) -> None:
        self.declarations: list[str] = []
        self.results: list[str] = []
        self.expected: dict[str, tuple[str, Any]] = {}
        self.metadata: dict[str, str] = {}
        self.result_number = 0

    def operand(self, name: str, numerator: int, denominator: int) -> Operand:
        value = PythonFraction(numerator, denominator)
        expression = f'Fraction(BigInt("{numerator}"), BigInt("{denominator}"))'
        self.declarations.append(f"    var {name} = {expression}")
        return Operand(name, value)

    def constructor(self, name: str, expression: str, value: PythonFraction) -> Operand:
        self.declarations.append(f"    var {name} = {expression}")
        operand = Operand(name, value)
        self.add_result(
            f"construct_{name}",
            "R",
            f"Fraction(copy={name})",
            (value.numerator, value.denominator),
            f"construction input={expression}",
        )
        return operand

    def add_result(
        self,
        label: str,
        kind: str,
        expression: str,
        expected: Any,
        detail: str,
    ) -> None:
        variable = f"result_{self.result_number}"
        self.result_number += 1
        self.results.append(f"    var {variable} = {expression}")
        if kind == "R":
            output = (
                f'    print("PYRESULT", "{label}", "R", '
                f"String({variable}.numerator()), String({variable}.denominator()))"
            )
        elif kind == "I":
            output = f'    print("PYRESULT", "{label}", "I", String({variable}))'
        elif kind == "B":
            output = f'    print("PYRESULT", "{label}", "B", String({variable}))'
        elif kind == "F":
            output = f'    print("PYRESULT", "{label}", "F", String(bitcast[.uint64]({variable})))'
        elif kind == "S":
            output = f'    print("PYRESULT", "{label}", "S", {variable})'
        elif kind == "D":
            output = (
                f'    print("PYRESULT", "{label}", "D", '
                f"String({variable}[0]), String({variable}[1].numerator()), "
                f"String({variable}[1].denominator()))"
            )
        else:
            raise ValueError(f"unknown output kind {kind}")
        self.results.append(output)
        self.expected[label] = (kind, expected)
        self.metadata[label] = detail

    def source(self, results: list[str]) -> str:
        return "\n".join(
            [
                "from decimo import BigInt",
                "from std.memory import bitcast",
                "from mojo_fractions import Fraction",
                "",
                "def main() raises:",
                *self.declarations,
                *results,
                "",
            ]
        )


def ratio(value: PythonFraction) -> tuple[int, int]:
    return value.numerator, value.denominator


def float_bits(value: float) -> int:
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def add_pair_checks(
    program: DifferentialProgram,
    left: Operand,
    right: Operand,
    case_label: str,
    include_conversions: bool = False,
) -> int:
    before = len(program.expected)
    a, b = left.value, right.value
    x, y = left.name, right.name

    rational_operations = {
        "add": (f"{x} + {y}", a + b),
        "sub": (f"{x} - {y}", a - b),
        "mul": (f"{x} * {y}", a * b),
        "truediv": (f"{x} / {y}", a / b),
        "mod": (f"{x} % {y}", a % b),
    }
    for operation, (expression, expected) in rational_operations.items():
        program.add_result(
            f"{case_label}_{operation}",
            "R",
            expression,
            ratio(expected),
            f"case={case_label} operation={operation} operands={a!r}, {b!r}",
        )

    program.add_result(
        f"{case_label}_floordiv",
        "I",
        f"{x} // {y}",
        a // b,
        f"case={case_label} operation=floordiv operands={a!r}, {b!r}",
    )
    divmod_expected = divmod(a, b)
    program.add_result(
        f"{case_label}_divmod",
        "D",
        f"{x}.__divmod__({y})",
        (divmod_expected[0], ratio(divmod_expected[1])),
        f"case={case_label} operation=divmod operands={a!r}, {b!r}",
    )
    program.add_result(
        f"{case_label}_division_identity",
        "B",
        f"{x} == Fraction({x} // {y}) * {y} + ({x} % {y})",
        True,
        f"case={case_label} operation=division_identity operands={a!r}, {b!r}",
    )

    comparisons = {
        "eq": (f"{x} == {y}", a == b),
        "ne": (f"{x} != {y}", a != b),
        "lt": (f"{x} < {y}", a < b),
        "le": (f"{x} <= {y}", a <= b),
        "gt": (f"{x} > {y}", a > b),
        "ge": (f"{x} >= {y}", a >= b),
    }
    for operation, (expression, expected) in comparisons.items():
        program.add_result(
            f"{case_label}_{operation}",
            "B",
            expression,
            expected,
            f"case={case_label} operation={operation} operands={a!r}, {b!r}",
        )

    for suffix, expression, expected in (
        ("pos", f"+{x}", a),
        ("neg", f"-{x}", -a),
        ("abs", f"{x}.__abs__()", abs(a)),
    ):
        program.add_result(
            f"{case_label}_{suffix}",
            "R",
            expression,
            ratio(expected),
            f"case={case_label} operation={suffix} operand={a!r}",
        )

    for exponent in (-3, -1, 0, 1, 2, 8):
        if a == 0 and exponent < 0:
            continue
        expected = a**exponent
        program.add_result(
            f"{case_label}_pow_{exponent}",
            "R",
            f"{x} ** Int64({exponent})",
            ratio(expected),
            f"case={case_label} operation=pow exponent={exponent} operand={a!r}",
        )

    integer = a.numerator // a.denominator
    for operation, expression, expected in (
        ("int_eq", f'{x} == BigInt("{integer}")', a == integer),
        ("int_ne", f'{x} != BigInt("{integer}")', a != integer),
        ("int_lt", f'{x} < BigInt("{integer}")', a < integer),
        ("int_le", f'{x} <= BigInt("{integer}")', a <= integer),
        ("int_gt", f'{x} > BigInt("{integer}")', a > integer),
        ("int_ge", f'{x} >= BigInt("{integer}")', a >= integer),
    ):
        program.add_result(
            f"{case_label}_{operation}",
            "B",
            expression,
            expected,
            f"case={case_label} operation={operation} operands={a!r}, {integer}",
        )

    if include_conversions:
        for target, operand in (("a", left), ("b", right)):
            value = operand.value
            name = operand.name
            program.add_result(
                f"{case_label}_{target}_ratio",
                "R",
                f"Fraction(copy={name})",
                ratio(value),
                f"case={case_label} operation=as_integer_ratio operand={value!r}",
            )
            program.add_result(
                f"{case_label}_{target}_is_integer",
                "B",
                f"{name}.is_integer()",
                value.denominator == 1,
                f"case={case_label} operation=is_integer operand={value!r}",
            )
            for operation, expression, expected in (
                ("to_int", f"{name}.to_int()", int(value)),
                ("floor", f"{name}.floor()", value.numerator // value.denominator),
                ("ceil", f"{name}.ceil()", -((-value.numerator) // value.denominator)),
                ("round", f"{name}.round()", round(value)),
            ):
                program.add_result(
                    f"{case_label}_{target}_{operation}",
                    "I",
                    expression,
                    expected,
                    f"case={case_label} operation={operation} operand={value!r}",
                )
            program.add_result(
                f"{case_label}_{target}_float",
                "F",
                f"{name}.to_float()",
                float_bits(float(value)),
                f"case={case_label} operation=float operand={value!r}",
            )
            program.add_result(
                f"{case_label}_{target}_str",
                "S",
                f"{name}.to_string()",
                str(value),
                f"case={case_label} operation=str operand={value!r}",
            )
            program.add_result(
                f"{case_label}_{target}_repr",
                "S",
                f"{name}.__repr__()",
                repr(value),
                f"case={case_label} operation=repr operand={value!r}",
            )
            for maximum in (1, 2, 10, 100):
                limited = value.limit_denominator(maximum)
                program.add_result(
                    f"{case_label}_{target}_limit_{maximum}",
                    "R",
                    f"{name}.limit_denominator(BigInt({maximum}))",
                    ratio(limited),
                    f"case={case_label} operation=limit_denominator "
                    f"max={maximum} operand={value!r}",
                )

    return len(program.expected) - before


def random_integer(rng: random.Random, index: int) -> tuple[int, int]:
    mode = index % 5
    if mode == 0:
        numerator = rng.randint(-1000, 1000)
        denominator = rng.randint(1, 1000)
    elif mode == 1:
        numerator = rng.getrandbits(rng.randint(65, 140))
        if rng.randrange(2):
            numerator = -numerator
        denominator = rng.getrandbits(rng.randint(65, 140)) or 1
    elif mode == 2:
        factor = rng.randint(2, 500)
        numerator = factor * rng.randint(-10000, 10000)
        denominator = factor * rng.randint(1, 10000)
    elif mode == 3:
        numerator = rng.randint(-(10**30), 10**30)
        denominator = rng.randint(1, 10**30)
    else:
        numerator = rng.choice((-1, 0, 1, -7, 7, 2**80 + 1))
        denominator = rng.choice((1, 2, 3, 97, 2**67 - 1))
    if index % 3 == 0:
        denominator = -denominator
    return numerator, denominator


def parse_output(stdout: str) -> dict[str, tuple[str, Any]]:
    actual: dict[str, tuple[str, Any]] = {}
    for line in stdout.splitlines():
        if not line.startswith("PYRESULT "):
            continue
        fields = line.split(maxsplit=3)
        if len(fields) < 3:
            continue
        _, label, kind = fields[:3]
        payload = fields[3] if len(fields) == 4 else ""
        values = payload.split()
        if kind == "R":
            parsed: Any = (int(values[0]), int(values[1]))
        elif kind == "I":
            parsed = int(values[0])
        elif kind == "B":
            boolean_token = values[0].lower()
            if boolean_token not in ("true", "false"):
                raise AssertionError(f"invalid Mojo boolean token {values[0]!r} in {line!r}")
            parsed = boolean_token == "true"
        elif kind == "F":
            parsed = int(values[0])
        elif kind == "S":
            parsed = payload
        elif kind == "D":
            parsed = (int(values[0]), (int(values[1]), int(values[2])))
        else:
            raise AssertionError(f"unknown Mojo result kind {kind!r}: {line}")
        actual[label] = (kind, parsed)
    return actual


def invalid_mojo_source() -> str:
    tests: list[tuple[str, str, str]] = [
        ("zero_denominator", "Fraction(BigInt(1), BigInt(0))", "denominator cannot be zero"),
        ("empty_string", 'Fraction("")', "invalid Fraction string"),
        ("slash_only", 'Fraction("/")', "invalid Fraction string"),
        ("missing_denominator", 'Fraction("1/")', "invalid Fraction string"),
        ("zero_string_denominator", 'Fraction("1/0")', "denominator cannot be zero"),
        ("fraction_decimal", 'Fraction("1.2/3")', "invalid Fraction string"),
        ("empty_exponent", 'Fraction("1e")', "invalid Fraction string"),
        ("decimal_exponent_over_limit", 'Fraction("1e10001")', "exceeds supported limit"),
        ("negative_decimal_exponent_over_limit", 'Fraction("1e-10001")', "exceeds supported limit"),
        ("decimal_scale_over_limit", 'Fraction("1.0e-10000")', "exceeds supported limit"),
        (
            "explicit_exponent_over_limit_with_compensating_scale",
            'Fraction("1.0e10001")',
            "exceeds supported limit",
        ),
        ("division_by_zero", "Fraction(1) / Fraction()", "division by zero"),
        ("floor_division_by_zero", "Fraction(1) // Fraction()", "division by zero"),
        ("modulo_by_zero", "Fraction(1) % Fraction()", "division by zero"),
        ("negative_power_of_zero", "Fraction() ** Int64(-1)", "zero cannot be raised"),
        ("limit_denominator_zero", "Fraction(1, 3).limit_denominator(BigInt(0))", "at least 1"),
        (
            "limit_denominator_negative",
            "Fraction(1, 3).limit_denominator(BigInt(-4))",
            "at least 1",
        ),
        (
            "infinite_float",
            "Fraction.from_float(bitcast[.float64](UInt64(9218868437227405312)))",
            "finite",
        ),
        (
            "nan_float",
            "Fraction.from_float(bitcast[.float64](UInt64(9218868437227405313)))",
            "finite",
        ),
        ("float_conversion_overflow", "(Fraction(2) ** Int64(1024)).to_float()", "overflow"),
    ]
    lines = [
        "from decimo import BigInt",
        "from std.memory import bitcast",
        "from std.testing import TestSuite, assert_raises",
        "from mojo_fractions import Fraction",
        "",
    ]
    for name, expression, message in tests:
        lines.extend(
            [
                f"def test_{name}() raises:",
                f'    with assert_raises(contains="{message}"):',
                f"        _ = {expression}",
                "",
            ]
        )
    lines.extend(
        [
            "def main() raises:",
            "    TestSuite.discover_tests[__functions_in_module()]().run()",
            "",
        ]
    )
    return "\n".join(lines)


def python_invalid_cases() -> list[tuple[str, Any]]:
    return [
        ("zero_denominator", lambda: PythonFraction(1, 0)),
        ("empty_string", lambda: PythonFraction("")),
        ("slash_only", lambda: PythonFraction("/")),
        ("missing_denominator", lambda: PythonFraction("1/")),
        ("zero_string_denominator", lambda: PythonFraction("1/0")),
        ("fraction_decimal", lambda: PythonFraction("1.2/3")),
        ("empty_exponent", lambda: PythonFraction("1e")),
        ("division_by_zero", lambda: PythonFraction(1, 2) / PythonFraction(0)),
        ("floor_division_by_zero", lambda: PythonFraction(1, 2) // PythonFraction(0)),
        ("modulo_by_zero", lambda: PythonFraction(1, 2) % PythonFraction(0)),
        ("negative_power_of_zero", lambda: PythonFraction(0) ** -1),
        ("limit_denominator_zero", lambda: PythonFraction(1, 3).limit_denominator(0)),
        ("limit_denominator_negative", lambda: PythonFraction(1, 3).limit_denominator(-4)),
        ("infinite_float", lambda: PythonFraction.from_float(float("inf"))),
        ("nan_float", lambda: PythonFraction.from_float(float("nan"))),
        ("float_conversion_overflow", lambda: float(PythonFraction(2**1024))),
    ]


def run_invalid_mojo() -> None:
    with tempfile.TemporaryDirectory(prefix="fractions-invalid-") as temporary:
        source = Path(temporary) / "invalid_cases.mojo"
        source.write_text(invalid_mojo_source(), encoding="utf-8")
        result = subprocess_run_mojo(
            ["run", "-I", str(MOJO_ROOT), str(source)],
            cwd=LIBRARY_ROOT,
            capture_output=True,
            text=True,
        )
    if result.returncode:
        raise AssertionError(
            "Mojo invalid-input regression suite failed:\n"
            + (result.stdout or "")
            + (result.stderr or "")
        )
    for name, operation in python_invalid_cases():
        try:
            operation()
        except (ArithmeticError, ValueError, OverflowError):
            continue
        raise AssertionError(f"CPython unexpectedly accepted invalid case {name}")


def probe_unpromised_string(value: str) -> tuple[bool, tuple[int, int] | None]:
    with tempfile.TemporaryDirectory(prefix="fractions-string-probe-") as temporary:
        source = Path(temporary) / "probe.mojo"
        source.write_text(
            "\n".join(
                [
                    "from decimo import BigInt",
                    "from mojo_fractions import Fraction",
                    "def main() raises:",
                    f"    var value = Fraction({json.dumps(value)})",
                    '    print("PYRESULT", "probe", "R", '
                    "String(value.numerator()), String(value.denominator()))",
                    "",
                ]
            ),
            encoding="utf-8",
        )
        result = subprocess_run_mojo(
            ["run", "-I", str(MOJO_ROOT), str(source)],
            cwd=LIBRARY_ROOT,
            capture_output=True,
            text=True,
        )
    if result.returncode:
        diagnostics = (result.stdout or "") + (result.stderr or "")
        if "failed to parse" in diagnostics.lower() or re.search(
            r":\d+:\d+:\s+error:", diagnostics
        ):
            raise AssertionError(
                f"Mojo string probe failed to compile for {value!r}:\n{diagnostics}"
            )
        return False, None
    parsed = parse_output(result.stdout)
    return True, parsed["probe"][1]


def main() -> int:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise RuntimeError(
            "Differential oracle requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version.split()[0]}"
        )
    sys.set_int_max_str_digits(0)
    version = subprocess_run_mojo(["--version"], cwd=LIBRARY_ROOT, capture_output=True, text=True)
    if version.returncode or not re.search(r"\b1\.2\.0\b", version.stdout + version.stderr):
        raise RuntimeError(
            "Differential suite requires Mojo 1.2.0; got "
            + (version.stdout or "")
            + (version.stderr or "")
        )

    program = DifferentialProgram()
    hand_constructions = [
        ("default_zero", "Fraction()", PythonFraction(0)),
        ("positive_integer", 'Fraction(BigInt("42"))', PythonFraction(42)),
        ("negative_integer", 'Fraction(BigInt("-42"))', PythonFraction(-42)),
        (
            "negative_denominator",
            'Fraction(BigInt("6"), BigInt("-8"))',
            PythonFraction(6, -8),
        ),
        (
            "both_negative",
            'Fraction(BigInt("-6"), BigInt("-8"))',
            PythonFraction(-6, -8),
        ),
        (
            "zero_negative_denominator",
            'Fraction(BigInt("0"), BigInt("-99"))',
            PythonFraction(0, -99),
        ),
        (
            "big_pair",
            'Fraction(BigInt("1234567890123456789012345678901234567890"), '
            'BigInt("-987654321098765432109876543210"))',
            PythonFraction(
                1234567890123456789012345678901234567890,
                -987654321098765432109876543210,
            ),
        ),
        ("rational_string", 'Fraction("3/7")', PythonFraction("3/7")),
        ("negative_rational_string", 'Fraction("-6/8")', PythonFraction("-6/8")),
        ("decimal_string", 'Fraction("1.25")', PythonFraction("1.25")),
        ("scientific_string", 'Fraction("-1.25e2")', PythonFraction("-1.25e2")),
        ("leading_decimal_string", 'Fraction(".125e1")', PythonFraction(".125e1")),
        ("trailing_decimal_string", 'Fraction("5.")', PythonFraction("5.")),
    ]
    for name, expression, expected in hand_constructions:
        program.constructor(name, expression, expected)

    float_values = [
        0.0,
        -0.0,
        0.1,
        -2.5,
        1.0,
        5e-324,
        float.fromhex("0x1.fffffffffffffp+1023"),
        float.fromhex("0x1.0000000000001p-1022"),
    ]
    for index, value in enumerate(float_values):
        bits = float_bits(value)
        expected = PythonFraction.from_float(value)
        program.constructor(
            f"float_{index}",
            f"Fraction.from_float(bitcast[.float64](UInt64({bits})))",
            expected,
        )

    rounding_values = [
        (1, 2),
        (3, 2),
        (5, 2),
        (7, 2),
        (-1, 2),
        (-3, 2),
        (-5, 2),
        (-7, 2),
    ]
    for index, (numerator, denominator) in enumerate(rounding_values):
        value = PythonFraction(numerator, denominator)
        operand = program.operand(f"rounding_{index}", numerator, denominator)
        program.add_result(
            f"rounding_{index}_round",
            "I",
            f"{operand.name}.round()",
            round(value),
            f"case=rounding_{index} operation=round operand={value!r}",
        )

    handwritten_pairs = [
        ((2, 3), (5, 7)),
        ((-7, 3), (2, 3)),
        ((7, 3), (-2, 3)),
        ((-7, 3), (-2, 3)),
        ((0, 1), (-1, 7)),
        ((1, 9999999967), (1, 9999999968)),
        ((2**100 + 1, 3**50), (-(2**95), -(5**25))),
        ((10**30, 3 * 10**29), (3 * 10**29, -(10**30))),
        ((2, 4), (1, 2)),
        ((1, 2), (2**200 + 1, 2**201)),
        ((2**80 + 3, 2**67 - 1), (-(2**77), 2**64 + 1)),
        ((-355, 113), (22, 7)),
    ]

    hand_pair_count = 0
    for index, (left_parts, right_parts) in enumerate(handwritten_pairs):
        left = program.operand(f"hand_{index}_a", *left_parts)
        right = program.operand(f"hand_{index}_b", *right_parts)
        add_pair_checks(program, left, right, f"hand_{index}", include_conversions=index < 5)
        hand_pair_count += 1

    rng = random.Random(SEED)
    generated_pair_count = 0

    for index in range(GENERATED_PAIRS):
        left_parts = random_integer(rng, index)
        right_parts = random_integer(rng, index + 37)
        if PythonFraction(*right_parts) == 0:
            right_parts = (1, right_parts[1])

        left = program.operand(f"generated_{index}_a", *left_parts)
        right = program.operand(f"generated_{index}_b", *right_parts)
        add_pair_checks(program, left, right, f"seed_{SEED:08x}_case_{index:03d}")
        generated_pair_count += 1

    # Each sequence uses five seeded operands and checks a multi-step exact expression.
    sequence_count = 0
    for index in range(8):
        parts = [random_integer(rng, index + 101 + offset * 17) for offset in range(5)]
        operands = [PythonFraction(*item) for item in parts]
        if operands[4] == 0:
            parts[4] = (1, parts[4][1])
            operands[4] = PythonFraction(*parts[4])
        names = [f"sequence_{index}_{offset}" for offset in range(5)]
        mojo_operands = [
            program.operand(name, *item) for name, item in zip(names, parts, strict=True)
        ]
        a, b, c, d, e = mojo_operands
        expected = (((operands[0] + operands[1]) * operands[2]) - operands[3]) / operands[4]
        label = f"seed_{SEED:08x}_sequence_{index:03d}"
        expression = f"((({a.name} + {b.name}) * {c.name}) - {d.name}) / {e.name}"
        program.add_result(
            label,
            "R",
            expression,
            ratio(expected),
            f"seed={SEED} case={index} operation=sequence operands={operands!r}",
        )
        sequence_count += 1

    # Float conversion cases are constructed from exact rationals near binary64 limits.
    float_ratio_cases = [
        PythonFraction(1, 10),
        PythonFraction(-1, 10),
        PythonFraction(1, 2**1074),
        PythonFraction(1, 2**1075),
        PythonFraction(3, 2**1075),
        PythonFraction(2**1023 * (2**53 - 1), 2**52),
        PythonFraction(2**1023 * (2**53 - 1) - 1, 2**52),
    ]
    for index, value in enumerate(float_ratio_cases):
        operand = program.operand(f"float_ratio_{index}", value.numerator, value.denominator)
        program.add_result(
            f"float_ratio_{index}_to_float",
            "F",
            f"{operand.name}.to_float()",
            float_bits(float(value)),
            f"case=float_ratio_{index} operation=float operand={value!r}",
        )

    actual: dict[str, tuple[str, Any]] = {}
    outputs_per_shard = 100
    with tempfile.TemporaryDirectory(prefix="fractions-differential-") as temporary:
        temporary_path = Path(temporary)
        total_shards = (len(program.expected) + outputs_per_shard - 1) // outputs_per_shard
        for shard_index, start in enumerate(range(0, len(program.expected), outputs_per_shard)):
            end = min(start + outputs_per_shard, len(program.expected))
            shard_results = program.results[start * 2 : end * 2]
            driver = temporary_path / f"differential_{shard_index:02d}.mojo"
            driver.write_text(program.source(shard_results), encoding="utf-8")
            print(f"Running Mojo differential shard {shard_index + 1}/{total_shards}", flush=True)
            result = subprocess_run_mojo(
                ["run", "-I", str(MOJO_ROOT), str(driver)],
                cwd=LIBRARY_ROOT,
                capture_output=True,
                text=True,
            )
            if result.returncode:
                raise AssertionError(
                    f"Generated Mojo differential shard {shard_index + 1} failed:\n"
                    + (result.stdout or "")
                    + (result.stderr or "")
                )
            actual.update(parse_output(result.stdout))
    failures: list[str] = []
    for label, expected in program.expected.items():
        got = actual.get(label)
        if got != expected:
            failures.append(
                f"seed={SEED if label.startswith('seed_') else 'handwritten'} "
                f"case={label} operation={label.rsplit('_', 1)[-1]} "
                f"inputs={program.metadata[label]} expected={expected!r} actual={got!r}"
            )
    extra_labels = sorted(set(actual) - set(program.expected))
    if extra_labels:
        failures.append(f"unexpected Mojo output labels: {extra_labels!r}")
    if failures:
        raise AssertionError(
            f"{len(failures)} differential mismatch(es) among "
            f"{len(program.expected)} exact comparisons:\n" + "\n".join(failures)
        )

    exponent_program = DifferentialProgram()
    exponent_program.declarations.extend(
        [
            "    var minimum_exponent = Int64(-9223372036854775807) - 1",
            "    var maximum_exponent = Int64(9223372036854775807)",
        ]
    )
    large_exponent_cases = [
        (
            "negative_one_min_exponent",
            "Fraction(-1) ** minimum_exponent",
            PythonFraction(-1) ** -(2**63),
        ),
        (
            "positive_one_min_exponent",
            "Fraction(1) ** minimum_exponent",
            PythonFraction(1) ** -(2**63),
        ),
        (
            "negative_one_max_exponent",
            "Fraction(-1) ** maximum_exponent",
            PythonFraction(-1) ** (2**63 - 1),
        ),
        (
            "positive_large_exponent",
            "Fraction(2, 3) ** Int64(1000)",
            PythonFraction(2, 3) ** 1000,
        ),
        (
            "negative_large_exponent",
            "Fraction(2, 3) ** Int64(-1000)",
            PythonFraction(2, 3) ** -1000,
        ),
    ]
    for label, expression, expected in large_exponent_cases:
        exponent_program.add_result(
            label,
            "R",
            expression,
            ratio(expected),
            f"operation=large_power input={expression}",
        )
    with tempfile.TemporaryDirectory(prefix="fractions-large-powers-") as temporary:
        exponent_source = Path(temporary) / "large_powers.mojo"
        exponent_source.write_text(
            exponent_program.source(exponent_program.results), encoding="utf-8"
        )
        exponent_result = subprocess_run_mojo(
            ["run", "-I", str(MOJO_ROOT), str(exponent_source)],
            cwd=LIBRARY_ROOT,
            capture_output=True,
            text=True,
        )
    if exponent_result.returncode:
        raise AssertionError(
            "Large exponent differential cases failed:\n"
            + (exponent_result.stdout or "")
            + (exponent_result.stderr or "")
        )
    exponent_actual = parse_output(exponent_result.stdout)
    if exponent_actual != exponent_program.expected:
        raise AssertionError(
            f"Large exponent mismatch: expected={exponent_program.expected!r}, "
            f"actual={exponent_actual!r}"
        )

    print("Checking invalid-input cases on both runtimes", flush=True)
    run_invalid_mojo()

    print("Checking exact decimal exponent boundaries", flush=True)
    boundary_program = DifferentialProgram()
    boundary_program.constructor(
        "positive_decimal_exponent_boundary",
        'Fraction("1e10000")',
        PythonFraction("1e10000"),
    )
    boundary_program.constructor(
        "negative_decimal_exponent_boundary",
        'Fraction("1e-10000")',
        PythonFraction("1e-10000"),
    )
    with tempfile.TemporaryDirectory(prefix="fractions-boundary-") as temporary:
        boundary_source = Path(temporary) / "decimal_boundaries.mojo"
        boundary_source.write_text(
            boundary_program.source(boundary_program.results), encoding="utf-8"
        )
        boundary_result = subprocess_run_mojo(
            ["run", "-I", str(MOJO_ROOT), str(boundary_source)],
            cwd=LIBRARY_ROOT,
            capture_output=True,
            text=True,
        )
    if boundary_result.returncode:
        raise AssertionError(
            "Decimal exponent boundary cases failed:\n"
            + (boundary_result.stdout or "")
            + (boundary_result.stderr or "")
        )
    boundary_actual = parse_output(boundary_result.stdout)
    if boundary_actual != boundary_program.expected:
        raise AssertionError(
            f"Decimal exponent boundary mismatch: expected={boundary_program.expected!r}, "
            f"actual={boundary_actual!r}"
        )

    for spelling in ("1e10001", "1e-10001", "1.0e-10000", "1.0e10001"):
        try:
            PythonFraction(spelling)
        except (ValueError, OverflowError) as error:
            raise AssertionError(
                f"CPython rejected decimal string unexpectedly: {spelling!r}"
            ) from error
    documented_differences: list[str] = [
        "Mojo caps both the explicit decimal exponent and effective power-of-ten "
        "scale at magnitude 10,000; CPython accepts larger values."
    ]
    for label, spelling in (
        ("whitespace", " 1/2 "),
        ("underscore", "1_0/2"),
        ("negative_denominator_string", "6/-8"),
        ("two_negative_components_string", "-6/-8"),
    ):
        try:
            python_value = PythonFraction(spelling)
            python_result: tuple[int, int] | None = ratio(python_value)
            python_accepted = True
        except (ArithmeticError, ValueError, OverflowError):
            python_result = None
            python_accepted = False
        print(f"Probing out-of-contract string spelling: {label}", flush=True)
        mojo_accepted, mojo_result = probe_unpromised_string(spelling)
        if python_accepted != mojo_accepted or (
            python_accepted and mojo_accepted and python_result != mojo_result
        ):
            documented_differences.append(
                f"{label} string {spelling!r}: CPython="
                f"{python_result if python_accepted else 'rejected'}, Mojo="
                f"{mojo_result if mojo_accepted else 'rejected'}"
            )

    print("CPython oracle: 3.12.3")
    print("Mojo toolchain: 1.2.0")
    print(f"Hand-written construction cases: {len(hand_constructions) + len(float_values)}")
    print(f"Hand-written operand-pair cases: {hand_pair_count}")
    print(f"Hand-written rounding edge cases: {len(rounding_values)}")
    print(f"Generated operand-pair cases: {generated_pair_count} (seed=0x{SEED:08x})")
    print(f"Generated multi-operation sequences: {sequence_count} (seed=0x{SEED:08x})")
    exact_comparisons = (
        len(program.expected) + len(exponent_program.expected) + len(boundary_program.expected)
    )
    print(f"Exact differential comparisons passed: {exact_comparisons}")
    print(f"  core operations/conversions: {len(program.expected)}")
    print(f"  large-exponent cases: {len(exponent_program.expected)}")
    print(f"  decimal exponent boundaries: {len(boundary_program.expected)}")
    print(f"Invalid/error behavior cases passed on both runtimes: {len(python_invalid_cases())}")
    print(
        "Mojo invalid/error regression cases: "
        f"{len(python_invalid_cases()) + MOJO_ONLY_DECIMAL_LIMIT_CASES} "
        f"(includes {MOJO_ONLY_DECIMAL_LIMIT_CASES} documented decimal-bound rejections)"
    )
    if documented_differences:
        print("Documented compatibility differences:")
        for difference in documented_differences:
            print(f"  - {difference}")
    else:
        print("Documented out-of-contract string probes: no observed differences")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
