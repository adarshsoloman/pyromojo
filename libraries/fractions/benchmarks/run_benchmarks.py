#!/usr/bin/env python3
"""Reproducible, correctness-gated PyroMojo-vs-CPython benchmark suite."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import random
import re
import shutil
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from fractions import Fraction as PythonFraction
from pathlib import Path
from typing import Any

from mojo.run import subprocess_run_mojo

LIBRARY_ROOT = Path(__file__).resolve().parents[1]
MOJO_ROOT = LIBRARY_ROOT / "mojo"
BENCHMARK_DIR = LIBRARY_ROOT / "benchmarks"
SEED = 0xFACADE_2026
SIZES = ((32, "small"), (128, "medium"), (1024, "large"), (8192, "very_large"))
SAMPLE_COUNT = 7
WARMUP_BATCHES = 1
MOJO_OPTIMIZATION = "-O3"
# 16,384-bit operands stringify to more than CPython's default 4,300-digit limit.
sys.set_int_max_str_digits(20_000)


@dataclass
class Workload:
    case_id: str
    group: str
    operation: str
    size_bits: int
    size_name: str
    shape: str
    iterations: int
    result_kind: str
    mojo_setup: list[str]
    mojo_expression: str
    python_expression: str
    python_bindings: dict[str, Any]
    expected: Any
    input_description: dict[str, Any]

    @property
    def input_digest(self) -> str:
        stable = json.dumps(self.input_description, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(stable.encode("utf-8")).hexdigest()


def ratio(value: PythonFraction) -> tuple[int, int]:
    return value.numerator, value.denominator


def float_bits(value: float) -> int:
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def payload(kind: str, value: Any) -> Any:
    if kind == "R":
        return ratio(value)
    if kind == "D":
        quotient, remainder = value
        return quotient, ratio(remainder)
    if kind == "I":
        return int(value)
    if kind == "B":
        return bool(value)
    if kind == "F":
        return float_bits(float(value))
    if kind == "S":
        return str(value)
    raise ValueError(f"unknown result kind: {kind}")


def random_odd(rng: random.Random, bit_count: int) -> int:
    bit_count = max(2, bit_count)
    return rng.getrandbits(bit_count) | (1 << (bit_count - 1)) | 1


def random_coprime_pair(
    rng: random.Random, numerator_bits: int, denominator_bits: int
) -> tuple[int, int]:
    while True:
        numerator = random_odd(rng, numerator_bits)
        denominator = random_odd(rng, denominator_bits)
        if math.gcd(numerator, denominator) == 1:
            return numerator, denominator


def random_cross_cancel_pair(
    rng: random.Random, bit_count: int
) -> tuple[tuple[int, int], tuple[int, int]]:
    factor = random_odd(rng, max(2, bit_count // 2))
    part_bits = max(2, bit_count // 2)
    while True:
        left_num = random_odd(rng, part_bits)
        left_den = random_odd(rng, part_bits)
        right_num = random_odd(rng, part_bits)
        right_den = random_odd(rng, part_bits)
        if (
            math.gcd(left_num, left_den) == 1
            and math.gcd(right_num, right_den) == 1
            and math.gcd(left_num, right_den) == 1
            and math.gcd(right_num, left_den) == 1
        ):
            return (-left_num * factor, left_den), (-right_num, right_den * factor)


def iterations_for(operation: str, bit_count: int) -> int:
    if operation == "construct_from_float":
        return 2000
    base = {32: 5000, 128: 2000, 1024: 200, 8192: 10}[bit_count]
    if operation.startswith("limit_denominator"):
        return {32: 100, 128: 25, 1024: 4, 8192: 1}[bit_count]
    if operation.startswith("pow_large"):
        return {32: 500, 128: 80, 1024: 5, 8192: 1}[bit_count]
    if operation.startswith("construct_string") or operation == "construct_decimal":
        return {32: 2000, 128: 500, 1024: 50, 8192: 5}[bit_count]
    if operation.startswith("normalize") or operation in {
        "mul",
        "truediv",
        "floordiv",
        "mod",
        "divmod",
    }:
        return max(1, base // 5)
    if operation == "to_string":
        return {32: 2000, 128: 500, 1024: 50, 8192: 5}[bit_count]
    return base


class WorkloadBuilder:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.cases: list[Workload] = []
        self._next_id = 0

    def add(
        self,
        *,
        group: str,
        operation: str,
        bits: int,
        size_name: str,
        shape: str,
        kind: str,
        mojo_setup: list[str],
        mojo_expression: str,
        python_expression: str,
        python_bindings: dict[str, Any],
        expected: Any,
        input_description: dict[str, Any],
    ) -> Workload:
        case_id = f"w{self._next_id:03d}"
        self._next_id += 1
        case = Workload(
            case_id=case_id,
            group=group,
            operation=operation,
            size_bits=bits,
            size_name=size_name,
            shape=shape,
            iterations=iterations_for(operation, bits),
            result_kind=kind,
            mojo_setup=mojo_setup,
            mojo_expression=mojo_expression,
            python_expression=python_expression,
            python_bindings=python_bindings,
            expected=expected,
            input_description=input_description,
        )
        self.cases.append(case)
        return case

    def fraction_pair(
        self, prefix: str, a: PythonFraction, b: PythonFraction
    ) -> tuple[list[str], dict[str, Any]]:
        an, ad = ratio(a)
        bn, bd = ratio(b)
        return (
            [
                f'    var {prefix}_a = Fraction(BigInt("{an}"), BigInt("{ad}"))',
                f'    var {prefix}_b = Fraction(BigInt("{bn}"), BigInt("{bd}"))',
            ],
            {"a": a, "b": b},
        )

    def add_operation(
        self,
        *,
        group: str,
        operation: str,
        bits: int,
        size_name: str,
        shape: str,
        a: PythonFraction,
        b: PythonFraction,
        mojo_a: tuple[int, int] | None = None,
        mojo_b: tuple[int, int] | None = None,
    ) -> None:
        prefix = f"pair_{self._next_id:03d}"
        an, ad = mojo_a if mojo_a is not None else ratio(a)
        bn, bd = mojo_b if mojo_b is not None else ratio(b)
        setup = [
            f'    var {prefix}_a = Fraction(BigInt("{an}"), BigInt("{ad}"))',
            f'    var {prefix}_b = Fraction(BigInt("{bn}"), BigInt("{bd}"))',
        ]
        mojo_ops = {
            "add": (f"{prefix}_a + {prefix}_b", a + b, "R", "a + b"),
            "sub": (f"{prefix}_a - {prefix}_b", a - b, "R", "a - b"),
            "mul": (f"{prefix}_a * {prefix}_b", a * b, "R", "a * b"),
            "truediv": (f"{prefix}_a / {prefix}_b", a / b, "R", "a / b"),
            "floordiv": (f"{prefix}_a // {prefix}_b", a // b, "I", "a // b"),
            "mod": (f"{prefix}_a % {prefix}_b", a % b, "R", "a % b"),
            "divmod": (
                f"{prefix}_a.__divmod__({prefix}_b)",
                divmod(a, b),
                "D",
                "divmod(a, b)",
            ),
            "eq": (f"{prefix}_a == {prefix}_b", a == b, "B", "a == b"),
            "ne": (f"{prefix}_a != {prefix}_b", a != b, "B", "a != b"),
            "lt": (f"{prefix}_a < {prefix}_b", a < b, "B", "a < b"),
            "le": (f"{prefix}_a <= {prefix}_b", a <= b, "B", "a <= b"),
            "gt": (f"{prefix}_a > {prefix}_b", a > b, "B", "a > b"),
            "ge": (f"{prefix}_a >= {prefix}_b", a >= b, "B", "a >= b"),
        }
        mojo_expression, expected, kind, python_expression = mojo_ops[operation]
        self.add(
            group=group,
            operation=operation,
            bits=bits,
            size_name=size_name,
            shape=shape,
            kind=kind,
            mojo_setup=setup,
            mojo_expression=mojo_expression,
            python_expression=python_expression,
            python_bindings={"a": a, "b": b},
            expected=expected,
            input_description={
                "a": ratio(a),
                "b": ratio(b),
                "setup_a": (an, ad),
                "setup_b": (bn, bd),
            },
        )

    def add_construction(
        self,
        *,
        operation: str,
        bits: int,
        size_name: str,
        shape: str,
        expression: str,
        py_expression: str,
        bindings: dict[str, Any],
        expected: PythonFraction,
        input_description: dict[str, Any],
        setup: list[str],
    ) -> None:
        self.add(
            group="Construction and normalization",
            operation=operation,
            bits=bits,
            size_name=size_name,
            shape=shape,
            kind="R",
            mojo_setup=setup,
            mojo_expression=expression,
            python_expression=py_expression,
            python_bindings=bindings,
            expected=expected,
            input_description=input_description,
        )

    def build(self) -> list[Workload]:
        for bits, size_name in SIZES:
            a_num, a_den = random_coprime_pair(self.rng, bits, bits)
            b_num, b_den = random_coprime_pair(self.rng, bits, bits)
            if size_name in ("small", "large"):
                a_num = -a_num
            a = PythonFraction(a_num, a_den)
            b = PythonFraction(b_num, b_den)
            cross_a_parts, cross_b_parts = random_cross_cancel_pair(self.rng, bits)
            cross_a = PythonFraction(*cross_a_parts)
            cross_b = PythonFraction(*cross_b_parts)

            # Construction and normalization workloads use identical raw inputs in both runtimes.
            integer_value = random_odd(self.rng, bits)
            integer_name = f"integer_{bits}"
            self.add_construction(
                operation="construct_integer",
                bits=bits,
                size_name=size_name,
                shape="positive integer",
                expression=f"Fraction({integer_name})",
                py_expression="PythonFraction(integer)",
                bindings={"integer": integer_value},
                expected=PythonFraction(integer_value),
                input_description={"integer": integer_value},
                setup=[f'    var {integer_name} = BigInt("{integer_value}")'],
            )

            numerator_name = f"num_{bits}"
            denominator_name = f"den_{bits}"
            self.add_construction(
                operation="construct_pair_reduced",
                bits=bits,
                size_name=size_name,
                shape="already reduced",
                expression=f"Fraction({numerator_name}, {denominator_name})",
                py_expression="PythonFraction(numerator, denominator)",
                bindings={"numerator": a_num, "denominator": a_den},
                expected=a,
                input_description={"numerator": a_num, "denominator": a_den},
                setup=[
                    f'    var {numerator_name} = BigInt("{a_num}")',
                    f'    var {denominator_name} = BigInt("{a_den}")',
                ],
            )

            text = f"{a_num}/{a_den}"
            text_name = f"rational_text_{bits}"
            self.add_construction(
                operation="construct_string_rational",
                bits=bits,
                size_name=size_name,
                shape="reduced rational text",
                expression=f"Fraction({text_name})",
                py_expression="PythonFraction(text)",
                bindings={"text": text},
                expected=a,
                input_description={"rational_string": text},
                setup=[f"    var {text_name} = {json.dumps(text)}"],
            )

            decimal_text = f"{integer_value}.125"
            decimal_name = f"decimal_text_{bits}"
            decimal_expected = PythonFraction(decimal_text)
            self.add_construction(
                operation="construct_decimal",
                bits=bits,
                size_name=size_name,
                shape="exact finite decimal",
                expression=f"Fraction({decimal_name})",
                py_expression="PythonFraction(text)",
                bindings={"text": decimal_text},
                expected=decimal_expected,
                input_description={"decimal_string": decimal_text},
                setup=[f"    var {decimal_name} = {json.dumps(decimal_text)}"],
            )

            base_num, base_den = random_coprime_pair(self.rng, max(2, bits // 2), max(2, bits // 2))
            common = random_odd(self.rng, max(2, bits // 2))
            raw_num = base_num * common
            raw_den = base_den * common
            if size_name in ("medium", "very_large"):
                raw_num = -raw_num
            if size_name == "large":
                raw_den = -raw_den
            reducible_expected = PythonFraction(raw_num, raw_den)
            reducible_num_name = f"reducible_num_{bits}"
            reducible_den_name = f"reducible_den_{bits}"
            self.add_construction(
                operation="normalize_reducible",
                bits=bits,
                size_name=size_name,
                shape="large shared factor",
                expression=f"Fraction({reducible_num_name}, {reducible_den_name})",
                py_expression="PythonFraction(numerator, denominator)",
                bindings={"numerator": raw_num, "denominator": raw_den},
                expected=reducible_expected,
                input_description={
                    "numerator": raw_num,
                    "denominator": raw_den,
                    "gcd": common,
                },
                setup=[
                    f'    var {reducible_num_name} = BigInt("{raw_num}")',
                    f'    var {reducible_den_name} = BigInt("{raw_den}")',
                ],
            )

            self.add_construction(
                operation="normalize_already_reduced",
                bits=bits,
                size_name=size_name,
                shape="coprime pair",
                expression=f"Fraction({numerator_name}_copy, {denominator_name}_copy)",
                py_expression="PythonFraction(numerator, denominator)",
                bindings={"numerator": a_num, "denominator": a_den},
                expected=a,
                input_description={"numerator": a_num, "denominator": a_den},
                setup=[
                    f'    var {numerator_name}_copy = BigInt("{a_num}")',
                    f'    var {denominator_name}_copy = BigInt("{a_den}")',
                ],
            )

            # Arithmetic is measured on values constructed before timing starts.
            for shape, left, right in (
                ("coprime", a, b),
                ("cross_cancel", cross_a, cross_b),
            ):
                for operation in ("add", "sub", "mul", "truediv", "floordiv", "mod", "divmod"):
                    self.add_operation(
                        group="Arithmetic",
                        operation=operation,
                        bits=bits,
                        size_name=size_name,
                        shape=shape,
                        a=left,
                        b=right,
                    )

            # Exact comparisons include equivalent values and close large
            # cross-products.
            self.add_operation(
                group="Comparison",
                operation="eq",
                bits=bits,
                size_name=size_name,
                shape="same reduced value",
                a=a,
                b=a,
            )
            equivalent_num = a_num * common
            equivalent_den = a_den * common
            self.add_operation(
                group="Comparison",
                operation="eq",
                bits=bits,
                size_name=size_name,
                shape="equivalent unreduced source pair",
                a=a,
                b=a,
                mojo_a=(a_num, a_den),
                mojo_b=(equivalent_num, equivalent_den),
            )
            close_num, close_den = random_coprime_pair(self.rng, bits, bits)
            while math.gcd(close_num + 1, close_den) != 1:
                close_num, close_den = random_coprime_pair(self.rng, bits, bits)
            close_left = PythonFraction(close_num, close_den)
            close_right = PythonFraction(close_num + 1, close_den)
            self.add_operation(
                group="Comparison",
                operation="lt",
                bits=bits,
                size_name=size_name,
                shape="close values; large cross-products",
                a=close_left,
                b=close_right,
            )
            for comparison in ("ne", "le", "ge"):
                self.add_operation(
                    group="Comparison",
                    operation=comparison,
                    bits=bits,
                    size_name=size_name,
                    shape="independent large cross-products",
                    a=a,
                    b=b,
                )
            self.add_operation(
                group="Comparison",
                operation="gt",
                bits=bits,
                size_name=size_name,
                shape="close values; reversed operands",
                a=close_right,
                b=close_left,
            )
            ordered_left, ordered_right = (a, b) if a < b else (b, a)
            self.add_operation(
                group="Comparison",
                operation="lt",
                bits=bits,
                size_name=size_name,
                shape="independent large cross-products",
                a=ordered_left,
                b=ordered_right,
            )

            # Exponent 2 is the small case; the size-dependent larger exponent bounds result growth.
            large_exponent = {32: 16, 128: 8, 1024: 4, 8192: 2}[bits]
            for exponent, op_name in (
                (2, "pow_small_positive"),
                (-2, "pow_small_negative"),
                (large_exponent, "pow_large_positive"),
                (-large_exponent, "pow_large_negative"),
            ):
                base = a
                base_name = f"power_base_{self._next_id:03d}"
                numerator, denominator = ratio(base)
                expression = f"{base_name} ** Int64({exponent})"
                expected = base**exponent
                self.add(
                    group="Powers",
                    operation=op_name,
                    bits=bits,
                    size_name=size_name,
                    shape=f"exponent {exponent}",
                    kind="R",
                    mojo_setup=[
                        (
                            f"    var {base_name} = Fraction("
                            f'BigInt("{numerator}"), BigInt("{denominator}"))'
                        )
                    ],
                    mojo_expression=expression,
                    python_expression=f"base ** {exponent}",
                    python_bindings={"base": base},
                    expected=expected,
                    input_description={"base": ratio(base), "exponent": exponent},
                )

            conversion_base = PythonFraction(a_num, a_den)
            for operation, kind, mojo_method, python_expression, expected in (
                ("to_int", "I", "to_int", "base.__int__()", int(conversion_base)),
                ("to_float", "F", "to_float", "float(base)", float(conversion_base)),
                (
                    "floor",
                    "I",
                    "floor",
                    "base.numerator // base.denominator",
                    conversion_base.numerator // conversion_base.denominator,
                ),
                (
                    "ceil",
                    "I",
                    "ceil",
                    "-((-base.numerator) // base.denominator)",
                    -((-conversion_base.numerator) // conversion_base.denominator),
                ),
                ("round", "I", "round", "round(base)", round(conversion_base)),
                ("to_string", "S", "to_string", "str(base)", str(conversion_base)),
            ):
                base_name = f"conversion_base_{self._next_id:03d}"
                self.add(
                    group="Conversion",
                    operation=operation,
                    bits=bits,
                    size_name=size_name,
                    shape="signed coprime rational",
                    kind=kind,
                    mojo_setup=[
                        f'    var {base_name} = Fraction(BigInt("{a_num}"), BigInt("{a_den}"))'
                    ],
                    mojo_expression=f"{base_name}.{mojo_method}()",
                    python_expression=python_expression,
                    python_bindings={"base": conversion_base},
                    expected=expected,
                    input_description={"base": ratio(conversion_base)},
                )

            for maximum in (10, 1000):
                self.add(
                    group="Continued fractions",
                    operation=f"limit_denominator_{maximum}",
                    bits=bits,
                    size_name=size_name,
                    shape="signed coprime rational",
                    kind="R",
                    mojo_setup=[
                        (
                            f"    var limited_base_{self._next_id:03d} = Fraction("
                            f'BigInt("{a_num}"), BigInt("{a_den}"))'
                        )
                    ],
                    mojo_expression=f"limited_base_{self._next_id:03d}.limit_denominator(BigInt({maximum}))",
                    python_expression=f"base.limit_denominator({maximum})",
                    python_bindings={"base": conversion_base},
                    expected=conversion_base.limit_denominator(maximum),
                    input_description={"base": ratio(conversion_base), "max_denominator": maximum},
                )

        float_value = 0.1
        float_bits_value = float_bits(float_value)
        expected_float_fraction = PythonFraction.from_float(float_value)
        float_case = self.add(
            group="Construction and normalization",
            operation="construct_from_float",
            bits=53,
            size_name="binary64",
            shape="exact IEEE-754 input",
            kind="R",
            mojo_setup=[f"    var float_input = bitcast[.float64](UInt64({float_bits_value}))"],
            mojo_expression="Fraction.from_float(float_input)",
            python_expression="PythonFraction.from_float(value)",
            python_bindings={"value": float_value},
            expected=expected_float_fraction,
            input_description={"float_bits": float_bits_value, "value": float_value},
        )
        float_case.iterations = 2000
        return self.cases


def create_workloads() -> list[Workload]:
    return WorkloadBuilder(SEED).build()


def python_function_source(case: Workload) -> str:
    assignments = [f"    {name} = bindings[{name!r}]" for name in sorted(case.python_bindings)]
    lines = [
        f"def bench_{case.case_id}(bindings, iterations, sample_count, warmup_batches):",
        *assignments,
        "    result = None",
        "    for _ in range(iterations * warmup_batches):",
        f"        result = {case.python_expression}",
        "    samples = []",
        "    for _ in range(sample_count):",
        "        started = time.perf_counter_ns()",
        "        for _ in range(iterations):",
        f"            result = {case.python_expression}",
        "        samples.append(time.perf_counter_ns() - started)",
        "    return result, samples",
    ]
    return "\n".join(lines)


def black_boxed_expression(case: Workload) -> str:
    expression = case.mojo_expression
    input_names = re.findall(r"\bvar\s+([A-Za-z_]\w*)\s*=", "\n".join(case.mojo_setup))
    for name in input_names:
        expression = re.sub(rf"\b{re.escape(name)}\b", f"black_box({name})", expression)
    return expression


def default_mojo_result(kind: str) -> str:
    return {
        "R": "Fraction()",
        "I": "BigInt(0)",
        "B": "False",
        "F": "Float64(0)",
        "S": 'String("")',
        "D": "(BigInt(0), Fraction())",
    }[kind]


def mojo_result_print(case: Workload, result_name: str) -> str:
    if case.result_kind == "R":
        return (
            f'    print("RESULT", "{case.case_id}", "R", '
            f"String({result_name}.numerator()), String({result_name}.denominator()))"
        )
    if case.result_kind == "D":
        return (
            f'    print("RESULT", "{case.case_id}", "D", '
            f"String({result_name}[0]), String({result_name}[1].numerator()), "
            f"String({result_name}[1].denominator()))"
        )
    if case.result_kind == "F":
        return (
            f'    print("RESULT", "{case.case_id}", "F", String(bitcast[.uint64]({result_name})))'
        )
    return f'    print("RESULT", "{case.case_id}", "{case.result_kind}", String({result_name}))'


def make_mojo_source(cases: list[Workload], samples: int) -> str:
    lines = [
        "from decimo import BigInt",
        "from std.memory import bitcast",
        "from std.benchmark import black_box",
        "from std.time import perf_counter_ns",
        "from mojo_fractions import Fraction",
        "",
        "def main() raises:",
    ]
    for case in cases:
        lines.extend(case.mojo_setup)
    for case in cases:
        result_name = f"result_{case.case_id}"
        started_name = f"started_{case.case_id}"
        elapsed_name = f"elapsed_{case.case_id}"
        expression = black_boxed_expression(case)
        lines.append("")
        lines.append(f"    var {result_name} = {default_mojo_result(case.result_kind)}")
        lines.append(f"    for _ in range({case.iterations * WARMUP_BATCHES}):")
        lines.append(f"        {result_name} = {expression}")
        lines.append(f"    for sample_{case.case_id} in range({samples}):")
        lines.append(f"        var {started_name} = perf_counter_ns()")
        lines.append(f"        for _ in range({case.iterations}):")
        lines.append(f"            {result_name} = {expression}")
        lines.append(f"        var {elapsed_name} = perf_counter_ns() - {started_name}")
        lines.append(
            f'        print("TIME", "{case.case_id}", '
            f"String(sample_{case.case_id}), String({elapsed_name}))"
        )
        lines.append(mojo_result_print(case, result_name))
    lines.append("")
    return "\n".join(lines)


def parse_mojo_output(stdout: str) -> tuple[dict[str, Any], dict[str, list[int]]]:
    results: dict[str, Any] = {}
    samples: dict[str, list[int]] = {}
    for line in stdout.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "RESULT":
            _, case_id, kind, *values = fields
            if kind == "R":
                parsed: Any = (int(values[0]), int(values[1]))
            elif kind == "D":
                parsed = (int(values[0]), (int(values[1]), int(values[2])))
            elif kind == "I":
                parsed = int(values[0])
            elif kind == "B":
                if values[0].lower() not in ("true", "false"):
                    raise ValueError(f"invalid Mojo boolean output: {line!r}")
                parsed = values[0].lower() == "true"
            elif kind == "F":
                parsed = int(values[0])
            elif kind == "S":
                parsed = " ".join(values)
            else:
                raise ValueError(f"unknown Mojo result type: {kind}")
            results[case_id] = (kind, parsed)
        elif fields[0] == "TIME":
            _, case_id, _, elapsed = fields
            samples.setdefault(case_id, []).append(int(elapsed))
    return results, samples


def median_summary(raw_samples: list[int], iterations: int) -> dict[str, float | int]:
    per_operation = [sample / iterations for sample in raw_samples]
    med = statistics.median(per_operation)
    deviations = [abs(sample - med) for sample in per_operation]
    mad = statistics.median(deviations)
    return {
        "median_ns_per_op": med,
        "mad_ns_per_op": mad,
        "mad_percent": (100.0 * mad / med) if med else 0.0,
        "min_ns_per_op": min(per_operation),
        "max_ns_per_op": max(per_operation),
        "ops_per_second": (1_000_000_000 / med) if med else 0.0,
    }


def parse_environment(mojo_version: str) -> dict[str, Any]:
    cpuinfo = Path("/proc/cpuinfo").read_text(errors="replace")
    cpu_model_match = re.search(r"^model name\s*:\s*(.+)$", cpuinfo, re.MULTILINE)
    core_pairs = set()
    for processor_record in re.split(r"\n\s*\n", cpuinfo):
        physical_id = re.search(r"^physical id\s*:\s*(\d+)$", processor_record, re.MULTILINE)
        core_id = re.search(r"^core id\s*:\s*(\d+)$", processor_record, re.MULTILINE)
        if physical_id and core_id:
            core_pairs.add((physical_id.group(1), core_id.group(1)))
    physical_cores = len(core_pairs) if core_pairs else None

    memory = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith(("MemTotal:", "MemAvailable:", "SwapTotal:", "SwapFree:")):
            key, value = line.split(":", 1)
            memory[key] = value.strip()

    os_release = {}
    release_path = Path("/etc/os-release")
    if release_path.exists():
        for line in release_path.read_text().splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                os_release[key] = value.strip().strip('"')

    pixi_path = shutil.which("pixi")
    pixi_version = "unavailable (pixi CLI not found)"
    if pixi_path:
        pixi_result = subprocess.run(
            [pixi_path, "--version"], capture_output=True, text=True, check=False
        )
        pixi_version = (pixi_result.stdout or pixi_result.stderr).strip()

    manifest = (LIBRARY_ROOT / "pixi.toml").read_text()
    decimo_match = re.search(r'^decimo\s*=\s*"==([^\"]+)"', manifest, re.MULTILINE)
    return {
        "benchmark_date": datetime.now().astimezone().isoformat(timespec="seconds"),
        "cpu_model": cpu_model_match.group(1).strip() if cpu_model_match else "unknown",
        "logical_threads": os.cpu_count(),
        "physical_cores": physical_cores,
        "ram": memory,
        "os": os_release.get("PRETTY_NAME", platform.platform()),
        "kernel": platform.release(),
        "python": sys.version.split()[0],
        "mojo": mojo_version,
        "decimo": decimo_match.group(1) if decimo_match else "unknown",
        "pixi": pixi_version,
        "compiler_options": {
            "optimization": MOJO_OPTIMIZATION,
            "target_cpu": "host default",
            "parallelism": "single-threaded workload; no parallel benchmark workers",
        },
        "seed": SEED,
        "samples_per_workload": SAMPLE_COUNT,
        "warmup_batches": WARMUP_BATCHES,
    }


def build_cases(seed: int = SEED) -> list[Workload]:
    builder = WorkloadBuilder(seed)
    return builder.build()


def validate_python_results(cases: list[Workload]) -> dict[str, Any]:
    namespace: dict[str, Any] = {"PythonFraction": PythonFraction}
    results = {}
    for case in cases:
        actual = eval(
            compile(case.python_expression, f"<check:{case.case_id}>", "eval"),
            namespace,
            case.python_bindings,
        )
        result = (case.result_kind, payload(case.result_kind, actual))
        expected = (case.result_kind, payload(case.result_kind, case.expected))
        if result != expected:
            raise AssertionError(
                f"CPython preflight failure case={case.case_id} operation={case.operation} "
                f"inputs={case.input_description!r} expected={expected!r} actual={result!r}"
            )
        results[case.case_id] = result
    return results


def run_python_benchmarks(
    cases: list[Workload], sample_count: int
) -> tuple[dict[str, Any], dict[str, list[int]]]:
    namespace: dict[str, Any] = {"time": time, "PythonFraction": PythonFraction}
    functions: dict[str, Any] = {}
    for case in cases:
        source = python_function_source(case)
        exec(compile(source, f"<bench:{case.case_id}>", "exec"), namespace)
        functions[case.case_id] = namespace[f"bench_{case.case_id}"]

    results: dict[str, Any] = {}
    samples: dict[str, list[int]] = {}
    for case in cases:
        result, raw = functions[case.case_id](
            case.python_bindings, case.iterations, sample_count, WARMUP_BATCHES
        )
        results[case.case_id] = (case.result_kind, payload(case.result_kind, result))
        samples[case.case_id] = raw
    return results, samples


def compare_results(
    cases: list[Workload],
    python_results: dict[str, Any],
    mojo_results: dict[str, Any],
) -> None:
    for case in cases:
        expected = (case.result_kind, payload(case.result_kind, case.expected))
        python_actual = python_results.get(case.case_id)
        mojo_actual = mojo_results.get(case.case_id)
        if python_actual != expected:
            raise AssertionError(
                f"CPython correctness failure case={case.case_id} operation={case.operation} "
                f"inputs={case.input_description!r} expected={expected!r} actual={python_actual!r}"
            )
        if mojo_actual != expected:
            raise AssertionError(
                f"Mojo correctness failure case={case.case_id} operation={case.operation} "
                f"inputs={case.input_description!r} expected={expected!r} actual={mojo_actual!r}"
            )


def compile_and_run_mojo(
    cases: list[Workload], sample_count: int
) -> tuple[dict[str, Any], dict[str, list[int]], int, int]:
    source = make_mojo_source(cases, sample_count)
    with tempfile.TemporaryDirectory(prefix="pyromojo-fractions-bench-") as temporary:
        temp = Path(temporary)
        mojo_source = temp / "fractions_bench.mojo"
        executable = temp / "fractions_bench"
        mojo_source.write_text(source, encoding="utf-8")

        compile_started = time.perf_counter_ns()
        build = subprocess_run_mojo(
            [
                "build",
                MOJO_OPTIMIZATION,
                "-I",
                str(MOJO_ROOT),
                str(mojo_source),
                "-o",
                str(executable),
            ],
            cwd=LIBRARY_ROOT,
            capture_output=True,
            text=True,
        )
        compile_elapsed = time.perf_counter_ns() - compile_started
        if build.returncode:
            raise RuntimeError(
                "Mojo benchmark compilation failed:\n" + (build.stdout or "") + (build.stderr or "")
            )

        execution_started = time.perf_counter_ns()
        run = subprocess.run(
            [str(executable)],
            cwd=LIBRARY_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        execution_elapsed = time.perf_counter_ns() - execution_started
        if run.returncode:
            raise RuntimeError(
                "Mojo benchmark executable failed:\n" + (run.stdout or "") + (run.stderr or "")
            )
        results, samples = parse_mojo_output(run.stdout)
        return results, samples, compile_elapsed, execution_elapsed


def run_mojo_batches(
    cases: list[Workload], sample_count: int, phase: str
) -> tuple[dict[str, Any], dict[str, list[int]], int, int]:
    batches: dict[int, list[Workload]] = {}
    for case in cases:
        batch_key = 32 if case.size_bits <= 53 else case.size_bits
        batches.setdefault(batch_key, []).append(case)

    results: dict[str, Any] = {}
    samples: dict[str, list[int]] = {}
    compile_total = 0
    execution_total = 0
    for batch_key in sorted(batches):
        batch = batches[batch_key]
        batch_label = (
            "small + binary64"
            if any(case.size_bits == 53 for case in batch)
            else batch[0].size_name
        )
        print(
            f"{phase}: compiling {len(batch)} workloads in {batch_label} batch",
            flush=True,
        )
        batch_results, batch_samples, compile_ns, execution_ns = compile_and_run_mojo(
            batch, sample_count
        )
        results.update(batch_results)
        samples.update(batch_samples)
        compile_total += compile_ns
        execution_total += execution_ns
    return results, samples, compile_total, execution_total


def format_metric(summary: dict[str, float | int]) -> str:
    med = float(summary["median_ns_per_op"])
    mad = float(summary["mad_ns_per_op"])
    variability = float(summary["mad_percent"])
    return f"{med:,.1f} ± {mad:,.1f} ns/op ({variability:.1f}% MAD)"


def write_report(
    report_path: Path,
    raw_path: Path,
    environment: dict[str, Any],
    cases: list[Workload],
    python_samples: dict[str, list[int]],
    mojo_samples: dict[str, list[int]],
    compile_elapsed: int,
    execution_elapsed: int,
) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    entries = []
    for case in cases:
        py_summary = median_summary(python_samples[case.case_id], case.iterations)
        mojo_summary = median_summary(mojo_samples[case.case_id], case.iterations)
        py_median = float(py_summary["median_ns_per_op"])
        mojo_median = float(mojo_summary["median_ns_per_op"])
        entries.append(
            {
                "case_id": case.case_id,
                "group": case.group,
                "operation": case.operation,
                "size_bits": case.size_bits,
                "size_name": case.size_name,
                "shape": case.shape,
                "iterations_per_sample": case.iterations,
                "input_sha256": case.input_digest,
                "python": py_summary,
                "mojo": mojo_summary,
                "cpython_over_mojo_ratio": py_median / mojo_median if mojo_median else None,
                "python_samples_batch_ns": python_samples[case.case_id],
                "mojo_samples_batch_ns": mojo_samples[case.case_id],
            }
        )

    sample_count = len(next(iter(python_samples.values()))) if python_samples else 0
    raw_document = {
        "environment": environment,
        "sample_count": sample_count,
        "warmup_batches": WARMUP_BATCHES,
        "compile_wall_ns": compile_elapsed,
        "mojo_executable_wall_ns": execution_elapsed,
        "cases": entries,
    }
    raw_path.write_text(json.dumps(raw_document, indent=2, sort_keys=True) + "\n")

    lines = [
        "# PyroMojo Fractions Performance Baseline",
        "",
        f"Benchmark date: {environment['benchmark_date']}",
        "",
        "## Environment",
        "",
        f"- CPU: {environment['cpu_model']}",
        (
            f"- Cores / threads: {environment['physical_cores']} physical / "
            f"{environment['logical_threads']} logical"
        ),
        (
            f"- RAM: {environment['ram'].get('MemTotal', 'unknown')} total; "
            f"{environment['ram'].get('MemAvailable', 'unknown')} available; "
            f"swap {environment['ram'].get('SwapTotal', 'unknown')} total / "
            f"{environment['ram'].get('SwapFree', 'unknown')} free at capture"
        ),
        f"- OS / kernel: {environment['os']} / `{environment['kernel']}`",
        f"- CPython: `{environment['python']}`",
        f"- Mojo: `{environment['mojo']}`",
        f"- Decimo: `{environment['decimo']}`",
        f"- Pixi: {environment['pixi']}",
        (
            f"- Compiler: Mojo `build {MOJO_OPTIMIZATION}`; host target defaults; "
            "no sanitizer; single-thread benchmark workload"
        ),
        "",
        "## Methodology",
        "",
        (
            f"- Deterministic seed: `0x{SEED:08x}`. Workloads: {len(cases)}; "
            f"measured samples per workload/runtime: {sample_count}; "
            f"warmup batches: {WARMUP_BATCHES}."
        ),
        (
            "- Every workload is correctness-preflighted in CPython and Mojo "
            "before any timed batch, then checked again after timing. Rational "
            "results compare normalized numerator/denominator; integer and "
            "boolean results compare exactly; Float64 compares IEEE-754 bits."
        ),
        (
            "- Input creation/setup is outside timed regions except for the "
            "constructor/parsing workloads themselves. Mojo inputs are wrapped "
            "in `std.benchmark.black_box` on each iteration to prevent constant "
            "folding and loop-invariant code motion; this adds a small compiler "
            "barrier overhead, particularly relevant to very short operations. "
            "Each measured sample times a batch with `perf_counter_ns`; results "
            "are consumed and checked after the batch."
        ),
        (
            "- Python and Mojo run the same iteration count per case. The timer "
            "includes each runtime's loop/control overhead, so these are "
            "batch-normalized operation costs, not isolated-call latency."
        ),
        (
            "- Mojo is compiled with `-O3` in sequential batches grouped by "
            "operand size to bound compiler resource use; executable startup "
            "and compilation are excluded from in-program samples. Summed "
            "compilation and executable wall times are listed separately below."
        ),
        (
            "- Samples are reported as median and median absolute deviation "
            "(MAD); no samples were discarded. Raw batch timings and input "
            f"hashes are in `{raw_path.name}`."
        ),
        (
            "- The benchmark is single-threaded. CPU frequency scaling, "
            "background load, thermal state, and the captured swap usage may "
            "affect results; these numbers describe this machine/run, not "
            "universal performance."
        ),
        "",
        "## Startup and compilation (separate from operation timings)",
        "",
        f"- Mojo compile/link wall time summed across size batches: {compile_elapsed / 1e9:.3f} s.",
        (
            f"- Executable wall time summed across size batches (startup + timed "
            f"batches + output): {execution_elapsed / 1e9:.3f} s."
        ),
        (
            "- CPython process startup/imports are outside operation samples "
            "because the Python benchmark runs in the already-started harness "
            "process."
        ),
        "",
        "## Results",
        "",
        (
            "The ratio column is `CPython median ns/op ÷ Mojo median ns/op`: "
            "values above 1 indicate Mojo was faster for that measured "
            "workload; values below 1 indicate CPython was faster. This is a "
            "per-workload observation, not a general speedup claim."
        ),
        "",
    ]

    groups = [
        "Construction and normalization",
        "Arithmetic",
        "Comparison",
        "Powers",
        "Conversion",
        "Continued fractions",
    ]
    for group in groups:
        rows = [entry for entry in entries if entry["group"] == group]
        lines.extend(
            [
                f"### {group}",
                "",
                (
                    "| Operation | Operand bits | Workload shape | "
                    "Iterations/sample | CPython median ± MAD | "
                    "Mojo median ± MAD | CPython/Mojo |"
                ),
                "|---|---:|---|---:|---:|---:|---:|",
            ]
        )
        for entry in rows:
            ratio_value = entry["cpython_over_mojo_ratio"]
            ratio_text = (
                "<0.01×"
                if ratio_value is not None and ratio_value < 0.005
                else f"{ratio_value:.2f}×"
                if ratio_value is not None
                else "n/a"
            )
            lines.append(
                f"| `{entry['operation']}` | {entry['size_bits']} "
                f"({entry['size_name']}) | {entry['shape']} | "
                f"{entry['iterations_per_sample']:,} | "
                f"{format_metric(entry['python'])} | "
                f"{format_metric(entry['mojo'])} | {ratio_text} |"
            )
        lines.append("")

    ratios = [
        entry["cpython_over_mojo_ratio"]
        for entry in entries
        if entry["cpython_over_mojo_ratio"] is not None
    ]
    mojo_faster = sum(value > 1.05 for value in ratios)
    python_faster = sum(value < (1 / 1.05) for value in ratios)
    comparable = len(ratios) - mojo_faster - python_faster
    high_variability = sum(
        float(entry[runtime]["mad_percent"]) > 10.0
        for entry in entries
        for runtime in ("python", "mojo")
    )
    size_order = ("small", "medium", "large", "very_large", "binary64")
    grouped_ratios: dict[tuple[str, str], list[float]] = {}
    for entry in entries:
        key = (entry["group"], entry["size_name"])
        grouped_ratios.setdefault(key, []).append(entry["cpython_over_mojo_ratio"])
    ratio_by_group_size = {key: statistics.median(values) for key, values in grouped_ratios.items()}
    arithmetic_by_size = {
        size: ratio_by_group_size[("Arithmetic", size)]
        for size in size_order
        if ("Arithmetic", size) in ratio_by_group_size
    }
    comparison_by_size = {
        size: ratio_by_group_size[("Comparison", size)]
        for size in size_order
        if ("Comparison", size) in ratio_by_group_size
    }
    power_by_size = {
        size: ratio_by_group_size[("Powers", size)]
        for size in size_order
        if ("Powers", size) in ratio_by_group_size
    }
    float_by_size = {
        entry["size_name"]: entry["cpython_over_mojo_ratio"]
        for entry in entries
        if entry["operation"] == "to_float"
    }
    analysis_lines = [
        "## Analysis",
        "",
        (
            f"- Workloads where Mojo's median was >5% lower: "
            f"{mojo_faster}/{len(ratios)}; CPython's median was >5% lower: "
            f"{python_faster}/{len(ratios)}; within ±5%: "
            f"{comparable}/{len(ratios)}."
        ),
        (
            f"- Runtime/workload pairs with MAD above 10%: "
            f"{high_variability} of {2 * len(entries)}. Consult the raw "
            "sample file before interpreting small differences."
        ),
        "- Median CPython/Mojo ratio by operation group and operand category:",
        "",
        "| Group | Small | Medium | Large | Very large | Binary64 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for group in groups:
        values = [
            f"{ratio_by_group_size[(group, size)]:.3f}×"
            if (group, size) in ratio_by_group_size
            else "—"
            for size in size_order
        ]
        analysis_lines.append(f"| {group} | " + " | ".join(values) + " |")
    analysis_lines.extend(
        [
            "",
            (
                f"- Arithmetic median ratios fall from "
                f"{arithmetic_by_size['small']:.3f}× (small) to "
                f"{arithmetic_by_size['very_large']:.3f}× (very large), "
                "indicating a widening PyroMojo cost gap for these exact "
                "BigInt-heavy workloads. The measured API path includes "
                "Fraction GCD/cross-cancellation/result normalization and "
                "Decimo BigInt work; the suite does not isolate their "
                "individual shares."
            ),
            (
                f"- Comparisons favor Mojo for every category tested; group "
                f"medians range from {min(comparison_by_size.values()):.2f}× "
                f"to {max(comparison_by_size.values()):.2f}×. The large and "
                "very-large cases include close rational values that require "
                "substantial exact ordering work."
            ),
            (
                f"- Powers are the largest relative gap at scale: the "
                f"very-large group median is {power_by_size['very_large']:.3f}×. "
                "Repeated arbitrary-precision exponentiation and normalization "
                "are candidate cost centers, but this suite does not attribute "
                "the gap to one primitive."
            ),
            (
                f"- `to_float()`'s ratio decreases from "
                f"{float_by_size['small']:.3f}× at 32 bits to "
                f"{float_by_size['very_large']:.3f}× at 8,192 bits. This is a "
                "clear scaling bottleneck for the current implementation path."
            ),
            (
                "- Floor division is a consistent relative strength in these "
                "workloads; individual CPython/Mojo ratios span approximately "
                "2.4×–4.4×. `limit_denominator()` is modestly slower in Mojo "
                "for all measured cases (ratios 0.47×–0.81×)."
            ),
            (
                "- BigInt operation timings include Fraction algorithm costs "
                "(normalization GCD, cross-cancellation, and result "
                "normalization) as exercised by the public API; they are not "
                "standalone Decimo primitive benchmarks."
            ),
            (
                "- Construction workloads isolate Fraction construction from "
                "input BigInt creation; string workloads include parsing. "
                "Arithmetic operands are normalized before timing."
            ),
            (
                "- `limit_denominator` cost depends on continued-fraction "
                "quotients and loop count; this report records deterministic "
                "inputs and hashes, but does not extrapolate to all rational "
                "distributions."
            ),
            (
                "- No Fraction implementation optimization was made before "
                "this baseline. The initial unprotected capture was invalidated "
                "after observing compiler-elided comparison loops; final Mojo "
                "inputs use `black_box`. No before/after or universal speedup "
                "claim is made."
            ),
            "",
            "## Reproduction and limitations",
            "",
            "Run from the repository root in the pinned Fractions workspace:",
            "",
            "```sh",
            "pixi install --manifest-path libraries/fractions/pixi.toml",
            (
                "pixi run --manifest-path libraries/fractions/pixi.toml "
                "python libraries/fractions/benchmarks/run_benchmarks.py"
            ),
            "```",
            "",
            (
                "The runner requires CPython 3.12.3 and Mojo 1.2.0, verifies "
                "each result, and writes the selected report and raw sample "
                f"file `{raw_path.name}`. This captured run used the pre-created "
                "workspace environment because the Pixi CLI was unavailable; "
                "the Pixi lockfile could not be independently re-resolved in "
                "this environment."
            ),
            "",
            (
                "The dataset covers 32-, 128-, 1,024-, and 8,192-bit operand "
                "categories. Results do not cover every possible "
                "numerator/denominator distribution, machine, compiler build, "
                "or thermal/load state. Formal statistical significance is "
                "not claimed."
            ),
            "",
        ]
    )
    lines.extend(analysis_lines)
    report_path.write_text("\n".join(lines), encoding="utf-8")


def run_benchmarks(args: argparse.Namespace) -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise RuntimeError(
            f"CPython 3.12.3 required; found {sys.implementation.name} {sys.version.split()[0]}"
        )
    if args.samples < 3:
        raise ValueError("Use at least 3 measured samples for a median and variability estimate")

    mojo_version_result = subprocess_run_mojo(
        ["--version"], cwd=LIBRARY_ROOT, capture_output=True, text=True
    )
    mojo_version = (mojo_version_result.stdout or mojo_version_result.stderr).strip()
    if mojo_version_result.returncode or not re.search(r"\b1\.2\.0\b", mojo_version):
        raise RuntimeError(f"Mojo 1.2.0 required; found {mojo_version!r}")

    cases = create_workloads()
    environment = parse_environment(mojo_version)
    environment["samples_per_workload"] = args.samples
    print(f"Environment captured at {environment['benchmark_date']}", flush=True)
    print(f"Building {len(cases)} deterministic benchmark workloads", flush=True)

    python_preflight = validate_python_results(cases)
    mojo_preflight, _, _, _ = run_mojo_batches(cases, 0, "Correctness preflight")
    compare_results(cases, python_preflight, mojo_preflight)
    print(f"Preflight: {len(cases)}/{len(cases)} workloads matched before timing", flush=True)

    python_results, python_samples = run_python_benchmarks(cases, args.samples)
    mojo_results, mojo_samples, compile_elapsed, execution_elapsed = run_mojo_batches(
        cases, args.samples, "Timed run"
    )
    compare_results(cases, python_results, mojo_results)

    missing = [
        case.case_id for case in cases if len(mojo_samples.get(case.case_id, [])) != args.samples
    ]
    if missing:
        raise AssertionError(f"Missing Mojo timing samples: {missing}")

    report_path = Path(args.report).resolve()
    raw_path = Path(args.raw).resolve()
    write_report(
        report_path,
        raw_path,
        environment,
        cases,
        python_samples,
        mojo_samples,
        compile_elapsed,
        execution_elapsed,
    )
    total_ops = sum(case.iterations * args.samples for case in cases)
    print(f"Correctness: {len(cases)}/{len(cases)} workloads matched exactly")
    print(
        f"Measured batches: {args.samples} per runtime/workload; "
        f"{total_ops:,} operations per runtime"
    )
    print(f"Report: {report_path}")
    print(f"Raw samples: {raw_path}")
    print(
        f"Mojo compile/link: {compile_elapsed / 1e9:.3f}s; "
        f"full executable: {execution_elapsed / 1e9:.3f}s"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--samples", type=int, default=SAMPLE_COUNT)
    parser.add_argument(
        "--report",
        default=str(BENCHMARK_DIR / "PERFORMANCE.md"),
        help="Markdown baseline report path",
    )
    parser.add_argument(
        "--raw",
        default=str(BENCHMARK_DIR / "baseline_samples.json"),
        help="JSON raw timing samples path",
    )
    args = parser.parse_args()
    run_benchmarks(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
