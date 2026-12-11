#!/usr/bin/env python3
"""Focused, correctness-gated component benchmarks for Fractions optimization."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from fractions import Fraction as PythonFraction
from pathlib import Path
from typing import Any

from mojo.run import subprocess_run_mojo

LIBRARY_ROOT = Path(__file__).resolve().parents[1]
MOJO_ROOT = LIBRARY_ROOT / "mojo"
BENCHMARK_DIR = LIBRARY_ROOT / "benchmarks"
SEED = 0xFACADE_2026
SIZES = ((32, "small"), (128, "medium"), (1024, "large"), (8192, "very_large"))
SAMPLES = 7
WARMUPS = 1
sys.set_int_max_str_digits(20_000)


@dataclass
class Case:
    case_id: str
    operation: str
    bits: int
    size_name: str
    iterations: int
    kind: str
    setup: list[str]
    mojo: str
    python: str
    bindings: dict[str, Any]
    expected: Any
    inputs: dict[str, Any]
    result_is_tuple: bool = False

    @property
    def input_sha256(self) -> str:
        encoded = json.dumps(self.inputs, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(encoded.encode()).hexdigest()


def float_bits(value: float) -> int:
    return struct.unpack(">Q", struct.pack(">d", value))[0]


def payload(case: Case, value: Any) -> Any:
    if case.kind == "PAIR":
        return (value.numerator, value.denominator)
    if case.kind == "TUPLE":
        if isinstance(value, PythonFraction):
            return (value.numerator, value.denominator)
        return (int(value[0]), int(value[1]))
    if case.kind == "I":
        return int(value)
    if case.kind == "F":
        return float_bits(float(value))
    raise ValueError(case.kind)


def make_cases() -> list[Case]:
    rng = random.Random(SEED)
    cases: list[Case] = []
    sequence = 0

    def add(
        bits: int,
        size_name: str,
        operation: str,
        kind: str,
        setup: list[str],
        mojo: str,
        python: str,
        bindings: dict[str, Any],
        expected: Any,
        inputs: dict[str, Any],
        *,
        result_is_tuple: bool = False,
    ) -> None:
        nonlocal sequence
        iterations = {
            "bigint_copy": {32: 2000, 128: 1000, 1024: 100, 8192: 10},
            "bigint_multiply": {32: 1000, 128: 500, 1024: 25, 8192: 2},
            "gcd_coprime": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "normalize_coprime": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "normalize_shared": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "fraction_add": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "fraction_sub": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "fraction_mul_coprime": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "fraction_mul_cross_cancel": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "fraction_div": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "fraction_pow_2": {32: 1000, 128: 300, 1024: 10, 8192: 1},
            "fraction_pow_phase5": {32: 200, 128: 80, 1024: 5, 8192: 1},
            "rational_constructor": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "rational_constructor_raw": {32: 1000, 128: 300, 1024: 20, 8192: 1},
            "rational_to_float_only": {32: 1000, 128: 300, 1024: 10, 8192: 1},
            "fraction_to_float": {32: 1000, 128: 300, 1024: 10, 8192: 1},
        }[operation][bits]
        cases.append(
            Case(
                case_id=f"p{sequence:03d}",
                operation=operation,
                bits=bits,
                size_name=size_name,
                iterations=iterations,
                kind=kind,
                setup=setup,
                mojo=mojo,
                python=python,
                bindings=bindings,
                expected=expected,
                inputs=inputs,
                result_is_tuple=result_is_tuple,
            )
        )
        sequence += 1

    for bits, size_name in SIZES:
        x = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        y = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        while math.gcd(x, y) != 1:
            y = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
        raw_base_bits = max(2, bits // 2)
        raw_n = rng.getrandbits(raw_base_bits) | (1 << (raw_base_bits - 1)) | 1
        raw_d = rng.getrandbits(raw_base_bits) | (1 << (raw_base_bits - 1)) | 1
        while math.gcd(raw_n, raw_d) != 1:
            raw_d = rng.getrandbits(raw_base_bits) | (1 << (raw_base_bits - 1)) | 1
        common = rng.getrandbits(max(2, bits // 2)) | (1 << (max(2, bits // 2) - 1)) | 1
        reducible_n, reducible_d = raw_n * common, raw_d * common
        cross_factor = common
        cross_left_num = (rng.getrandbits(raw_base_bits) | 1) * cross_factor
        cross_left_den = rng.getrandbits(raw_base_bits) | (1 << (raw_base_bits - 1)) | 1
        cross_right_num = rng.getrandbits(raw_base_bits) | (1 << (raw_base_bits - 1)) | 1
        cross_right_den = (
            rng.getrandbits(raw_base_bits) | (1 << (raw_base_bits - 1)) | 1
        ) * cross_factor

        fx, fy = PythonFraction(x, y), PythonFraction(y, x + 2)
        fxn, fxd = fx.numerator, fx.denominator
        fyn, fyd = fy.numerator, fy.denominator
        fraction_setup = [
            f'    var left_{bits} = Fraction(BigInt("{fxn}"), BigInt("{fxd}"))',
            f'    var right_{bits} = Fraction(BigInt("{fyn}"), BigInt("{fyd}"))',
        ]
        integer_setup = [f'    var x_{bits} = BigInt("{x}")', f'    var y_{bits} = BigInt("{y}")']
        frac_pair_bindings = {"a": fx, "b": fy}
        pair_inputs = {"a": (fxn, fxd), "b": (fyn, fyd)}

        add(
            bits,
            size_name,
            "bigint_copy",
            "I",
            integer_setup,
            f"black_box(x_{bits}).copy()",
            "int(x)",
            {"x": x},
            x,
            {"x": x},
        )
        add(
            bits,
            size_name,
            "bigint_multiply",
            "I",
            integer_setup,
            f"black_box(x_{bits}) * black_box(y_{bits})",
            "x * y",
            {"x": x, "y": y},
            x * y,
            {"x": x, "y": y},
        )
        add(
            bits,
            size_name,
            "gcd_coprime",
            "I",
            integer_setup,
            f"_gcd(black_box(x_{bits}), black_box(y_{bits}))",
            "math.gcd(x, y)",
            {"x": x, "y": y},
            math.gcd(x, y),
            {"x": x, "y": y},
        )
        add(
            bits,
            size_name,
            "normalize_coprime",
            "TUPLE",
            integer_setup,
            f"_normalize(black_box(x_{bits}), black_box(y_{bits}))",
            "PythonFraction(x, y)",
            {"x": x, "y": y},
            fx,
            {"x": x, "y": y},
        )
        add(
            bits,
            size_name,
            "normalize_shared",
            "TUPLE",
            [
                f'    var raw_n_{bits} = BigInt("{reducible_n}")',
                f'    var raw_d_{bits} = BigInt("{reducible_d}")',
            ],
            f"_normalize(black_box(raw_n_{bits}), black_box(raw_d_{bits}))",
            "PythonFraction(n, d)",
            {"n": reducible_n, "d": reducible_d},
            PythonFraction(reducible_n, reducible_d),
            {"n": reducible_n, "d": reducible_d},
        )
        add(
            bits,
            size_name,
            "fraction_add",
            "PAIR",
            fraction_setup,
            f"black_box(left_{bits}) + black_box(right_{bits})",
            "a + b",
            frac_pair_bindings,
            fx + fy,
            pair_inputs,
        )
        add(
            bits,
            size_name,
            "fraction_sub",
            "PAIR",
            fraction_setup,
            f"black_box(left_{bits}) - black_box(right_{bits})",
            "a - b",
            frac_pair_bindings,
            fx - fy,
            pair_inputs,
        )
        add(
            bits,
            size_name,
            "fraction_mul_coprime",
            "PAIR",
            fraction_setup,
            f"black_box(left_{bits}) * black_box(right_{bits})",
            "a * b",
            frac_pair_bindings,
            fx * fy,
            pair_inputs,
        )
        cross_a = PythonFraction(-cross_left_num, cross_left_den)
        cross_b = PythonFraction(-cross_right_num, cross_right_den)
        cross_setup = [
            (
                f"    var cross_left_{bits} = Fraction("
                f'BigInt("{cross_a.numerator}"), BigInt("{cross_a.denominator}"))'
            ),
            (
                f"    var cross_right_{bits} = Fraction("
                f'BigInt("{cross_b.numerator}"), BigInt("{cross_b.denominator}"))'
            ),
        ]
        add(
            bits,
            size_name,
            "fraction_mul_cross_cancel",
            "PAIR",
            cross_setup,
            f"black_box(cross_left_{bits}) * black_box(cross_right_{bits})",
            "a * b",
            {"a": cross_a, "b": cross_b},
            cross_a * cross_b,
            {
                "a": (cross_a.numerator, cross_a.denominator),
                "b": (cross_b.numerator, cross_b.denominator),
                "shared_factor": cross_factor,
            },
        )
        add(
            bits,
            size_name,
            "fraction_div",
            "PAIR",
            fraction_setup,
            f"black_box(left_{bits}) / black_box(right_{bits})",
            "a / b",
            frac_pair_bindings,
            fx / fy,
            pair_inputs,
        )

        for operation, exponent in (
            ("fraction_pow_2", 2),
            ("fraction_pow_phase5", {32: 16, 128: 8, 1024: 4, 8192: 2}[bits]),
        ):
            power_setup = [
                f'    var power_base_{bits}_{exponent} = Fraction(BigInt("{fxn}"), BigInt("{fxd}"))'
            ]
            add(
                bits,
                size_name,
                operation,
                "PAIR",
                power_setup,
                f"black_box(power_base_{bits}_{exponent}) ** Int64({exponent})",
                f"a ** {exponent}",
                {"a": fx},
                fx**exponent,
                {"base": (fxn, fxd), "exponent": exponent},
            )

        rational_setup = [
            f'    var rat_num_{bits} = BigInt("{fxn}")',
            f'    var rat_den_{bits} = BigInt("{fxd}")',
        ]
        add(
            bits,
            size_name,
            "rational_constructor",
            "PAIR",
            rational_setup,
            f"Rational(black_box(rat_num_{bits}), black_box(rat_den_{bits}))",
            "PythonFraction(n, d)",
            {"n": fxn, "d": fxd},
            fx,
            {"n": fxn, "d": fxd},
        )
        add(
            bits,
            size_name,
            "rational_constructor_raw",
            "PAIR",
            rational_setup,
            (
                f"Rational(black_box(rat_num_{bits}).copy(), "
                f"black_box(rat_den_{bits}).copy(), raw=True)"
            ),
            "PythonFraction(n, d)",
            {"n": fxn, "d": fxd},
            fx,
            {"n": fxn, "d": fxd},
        )
        raw_rat_name = f"raw_rational_{bits}"
        rational_setup.extend(
            [f'    var {raw_rat_name} = Rational(BigInt("{fxn}"), BigInt("{fxd}"), raw=True)']
        )
        add(
            bits,
            size_name,
            "rational_to_float_only",
            "F",
            [f'    var {raw_rat_name} = Rational(BigInt("{fxn}"), BigInt("{fxd}"), raw=True)'],
            f"black_box({raw_rat_name}).to_float()",
            "float(a)",
            {"a": fx},
            float(fx),
            {"a": (fxn, fxd)},
        )
        add(
            bits,
            size_name,
            "fraction_to_float",
            "F",
            [f'    var float_fraction_{bits} = Fraction(BigInt("{fxn}"), BigInt("{fxd}"))'],
            f"black_box(float_fraction_{bits}).to_float()",
            "float(a)",
            {"a": fx},
            float(fx),
            {"a": (fxn, fxd)},
        )

    return cases


def py_function(case: Case) -> str:
    assignments = [f"    {key} = bindings[{key!r}]" for key in sorted(case.bindings)]
    return "\n".join(
        [
            f"def fn_{case.case_id}(bindings, iterations, samples):",
            *assignments,
            "    result = None",
            f"    for _ in range(iterations): result = {case.python}",
            "    raw = []",
            "    for _ in range(samples):",
            "        started = time.perf_counter_ns()",
            "        for _ in range(iterations):",
            f"            result = {case.python}",
            "        raw.append(time.perf_counter_ns() - started)",
            "    return result, raw",
        ]
    )


def mojo_result(case: Case, name: str) -> str:
    if case.kind == "PAIR":
        if case.operation.startswith("rational_") and case.operation != "rational_to_float_only":
            return (
                f'    print("RES", "{case.case_id}", "PAIR", '
                f"String({name}.numerator), String({name}.denominator))"
            )
        return (
            f'    print("RES", "{case.case_id}", "PAIR", '
            f"String({name}.numerator()), String({name}.denominator()))"
        )
    if case.kind == "TUPLE":
        return f'    print("RES", "{case.case_id}", "TUPLE", String({name}[0]), String({name}[1]))'
    if case.kind == "F":
        return f'    print("RES", "{case.case_id}", "F", String(bitcast[.uint64]({name})))'
    return f'    print("RES", "{case.case_id}", "I", String({name}))'


def mojo_source(cases: list[Case], samples: int) -> str:
    lines = [
        "from decimo import BigInt, Rational",
        "from std.benchmark import black_box",
        "from std.memory import bitcast",
        "from std.time import perf_counter_ns",
        "from mojo_fractions import Fraction",
        "from mojo_fractions.fraction import _gcd, _normalize",
        "",
        "def main() raises:",
    ]
    emitted_setup: set[str] = set()
    for case in cases:
        for statement in case.setup:
            if statement not in emitted_setup:
                lines.append(statement)
                emitted_setup.add(statement)
    for case in cases:
        name = f"result_{case.case_id}"
        lines.append("")
        if case.operation.startswith("rational_") and case.kind == "PAIR":
            initial_value = "Rational(BigInt(0), BigInt(1), raw=True)"
        else:
            initial_value = {
                "PAIR": "Fraction()",
                "TUPLE": "(BigInt(0), BigInt(1))",
                "I": "BigInt(0)",
                "F": "Float64(0)",
            }[case.kind]
        lines.append(f"    var {name} = {initial_value}")
        lines.append(f"    for _ in range({case.iterations * WARMUPS}):")
        lines.append(f"        {name} = {case.mojo}")
        lines.append(f"    for sample_{case.case_id} in range({samples}):")
        lines.append(f"        var start_{case.case_id} = perf_counter_ns()")
        lines.append(f"        for _ in range({case.iterations}):")
        lines.append(f"            {name} = {case.mojo}")
        lines.append(
            f'        print("TIME", "{case.case_id}", '
            f"String(sample_{case.case_id}), "
            f"String(perf_counter_ns() - start_{case.case_id}))"
        )
        lines.append(mojo_result(case, name))
    return "\n".join(lines) + "\n"


def parse_mojo(stdout: str) -> tuple[dict[str, Any], dict[str, list[int]]]:
    results: dict[str, Any] = {}
    times: dict[str, list[int]] = {}
    for line in stdout.splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "RES":
            _, case_id, kind, *values = fields
            if kind in ("PAIR", "TUPLE"):
                value: Any = (int(values[0]), int(values[1]))
            elif kind == "F":
                value = int(values[0])
            else:
                value = int(values[0])
            results[case_id] = (kind, value)
        elif fields[0] == "TIME":
            _, case_id, _, elapsed = fields
            times.setdefault(case_id, []).append(int(elapsed))
    return results, times


def mojo_expected(case: Case) -> tuple[str, Any]:
    value = payload(case, case.expected)
    kind = {"PAIR": "PAIR", "TUPLE": "TUPLE", "I": "I", "F": "F"}[case.kind]
    return kind, value


def run_mojo(cases: list[Case], samples: int) -> tuple[dict[str, Any], dict[str, list[int]], int]:
    source = mojo_source(cases, samples)
    with tempfile.TemporaryDirectory(prefix="pyromojo-fractions-profile-") as temp_dir:
        source_path = Path(temp_dir) / "profile.mojo"
        executable = Path(temp_dir) / "profile"
        source_path.write_text(source)
        started = time.perf_counter_ns()
        result = subprocess_run_mojo(
            ["build", "-O3", "-I", str(MOJO_ROOT), str(source_path), "-o", str(executable)],
            cwd=LIBRARY_ROOT,
            capture_output=True,
            text=True,
        )
        compile_ns = time.perf_counter_ns() - started
        if result.returncode:
            raise RuntimeError((result.stdout or "") + (result.stderr or ""))
        output = subprocess.run([str(executable)], cwd=LIBRARY_ROOT, capture_output=True, text=True)
        if output.returncode:
            raise RuntimeError((output.stdout or "") + (output.stderr or ""))
        results, times = parse_mojo(output.stdout)
        return results, times, compile_ns


def summarize(samples: list[int], iterations: int) -> dict[str, float]:
    each = [v / iterations for v in samples]
    med = statistics.median(each)
    mad = statistics.median(abs(v - med) for v in each)
    return {
        "median_ns_per_op": med,
        "mad_ns_per_op": mad,
        "mad_percent": 100 * mad / med if med else 0,
        "min_ns_per_op": min(each),
        "max_ns_per_op": max(each),
    }


def run(label: str, output_path: Path | None = None) -> None:
    if sys.version_info[:3] != (3, 12, 3):
        raise RuntimeError(f"requires CPython 3.12.3, found {sys.version.split()[0]}")
    mojo_version = subprocess_run_mojo(
        ["--version"], cwd=LIBRARY_ROOT, capture_output=True, text=True
    )
    if mojo_version.returncode or "1.2.0" not in (mojo_version.stdout + mojo_version.stderr):
        raise RuntimeError("requires Mojo 1.2.0")
    cases = make_cases()
    python_ns: dict[str, Any] = {"time": time, "math": math, "PythonFraction": PythonFraction}
    functions: dict[str, Any] = {}
    for case in cases:
        source = py_function(case)
        exec(compile(source, f"<profile:{case.case_id}>", "exec"), python_ns)
        functions[case.case_id] = python_ns[f"fn_{case.case_id}"]

    python_results: dict[str, Any] = {}
    python_samples: dict[str, list[int]] = {}
    for case in cases:
        result, times = functions[case.case_id](case.bindings, case.iterations, SAMPLES)
        python_results[case.case_id] = (case.kind, payload(case, result))
        python_samples[case.case_id] = times
        if python_results[case.case_id] != (case.kind, payload(case, case.expected)):
            raise AssertionError(f"CPython check failed: {case.case_id} {case.inputs!r}")

    mojo_results: dict[str, Any] = {}
    mojo_samples: dict[str, list[int]] = {}
    compile_times: dict[str, int] = {}
    groups: dict[int, list[Case]] = {}
    for case in cases:
        groups.setdefault(case.bits, []).append(case)
    for bits, group in groups.items():
        got, timing, compile_ns = run_mojo(group, SAMPLES)
        compile_times[str(bits)] = compile_ns
        for case in group:
            expected = mojo_expected(case)
            actual = got.get(case.case_id)
            if actual != expected:
                raise AssertionError(
                    f"Mojo check failed case={case.case_id} op={case.operation} bits={case.bits} "
                    f"inputs={case.inputs!r} expected={expected!r} actual={actual!r}"
                )
            if len(timing.get(case.case_id, [])) != SAMPLES:
                raise AssertionError(f"missing timing samples for {case.case_id}")
            mojo_results[case.case_id] = actual
            mojo_samples[case.case_id] = timing[case.case_id]

    records = []
    for case in cases:
        py = summarize(python_samples[case.case_id], case.iterations)
        mojo = summarize(mojo_samples[case.case_id], case.iterations)
        records.append(
            {
                "case_id": case.case_id,
                "operation": case.operation,
                "bits": case.bits,
                "size_name": case.size_name,
                "iterations_per_sample": case.iterations,
                "input_sha256": case.input_sha256,
                "python": py,
                "mojo": mojo,
                "cpython_over_mojo_ratio": py["median_ns_per_op"] / mojo["median_ns_per_op"],
                "python_samples_batch_ns": python_samples[case.case_id],
                "mojo_samples_batch_ns": mojo_samples[case.case_id],
                "expected": list(payload(case, case.expected))
                if case.kind in ("PAIR", "TUPLE")
                else payload(case, case.expected),
            }
        )
    output = {
        "label": label,
        "seed": SEED,
        "cpython": sys.version.split()[0],
        "mojo": (mojo_version.stdout or mojo_version.stderr).strip(),
        "decimo": "0.16.0 (workspace lock)",
        "samples": SAMPLES,
        "warmup_batches": WARMUPS,
        "compiler": "Mojo -O3; black_box on each input; grouped by bit size",
        "compile_wall_ns_by_bits": compile_times,
        "cases": records,
    }
    if output_path is None:
        output_path = BENCHMARK_DIR / f"OPTIMIZATION_PROFILE_{label.upper()}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2, sort_keys=True) + "\n")
    print(f"Correctness: {len(records)}/{len(records)} component workloads exact")
    print(f"Profile raw data: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", choices=("before", "after"), required=True)
    parser.add_argument(
        "--output",
        type=Path,
        help="write JSON to this path instead of replacing the labeled profile",
    )
    args = parser.parse_args()
    run(args.label, args.output)
