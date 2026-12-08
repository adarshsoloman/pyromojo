"""Bounded deterministic differential tests against CPython 3.12.3."""

from __future__ import annotations

import random
import statistics as cpython_statistics
from collections import Counter
from decimal import Decimal, localcontext
from pathlib import Path

from statistics_support import Case, assert_reference_environment, run_and_compare

SEED = 20261208


def _high_precision_sd(data: tuple[int | float, ...], center: float, sample: bool) -> float:
    with localcontext() as context:
        context.prec = 100
        exact_center = Decimal.from_float(center)
        squared = sum(
            ((Decimal.from_float(float(value)) - exact_center) ** 2 for value in data),
            Decimal(0),
        )
        denominator = len(data) - 1 if sample else len(data)
        return float((squared / Decimal(denominator)).sqrt())


def test_reference_is_the_pinned_cpython_module() -> None:
    assert_reference_environment()


def _handwritten_cases() -> list[Case]:
    cases = [
        Case("mean signed ints", "mean", "int", (-7, 0, 3, 10)),
        Case("mean cancellation", "mean", "float", (1e16, 1.0, -1e16)),
        Case("fmean weighted int", "fmean", "int", (1, 5), (3, 1)),
        Case("fmean weighted float", "fmean", "float", (1.0, 5.0), (3.0, 1.0)),
        Case("fmean negative weights", "fmean", "float", (1.0, 3.0), (2.0, -1.0)),
        Case("fmean mismatched weights", "fmean", "float", (1.0, 3.0), (1.0,)),
        Case("fmean zero weight sum", "fmean", "float", (1.0, 3.0), (1.0, -1.0)),
        Case("geometric positive", "geometric_mean", "int", (1, 4, 16)),
        Case("geometric with zero", "geometric_mean", "float", (0.0, 4.0)),
        Case("geometric negative domain", "geometric_mean", "float", (-1.0, 4.0)),
        Case("geometric mixed extremes", "geometric_mean", "float", (1e308, 1e-308)),
        Case(
            "geometric NaN documented difference",
            "geometric_mean",
            "float",
            (float("nan"),),
            force_native_error="geometric_mean does not support NaN",
        ),
        Case("harmonic positive", "harmonic_mean", "int", (1, 2, 4)),
        Case("harmonic weighted", "harmonic_mean", "float", (2.0, 4.0), (1.0, 3.0)),
        Case("harmonic zero", "harmonic_mean", "int", (0, 3)),
        Case("harmonic negative data", "harmonic_mean", "float", (-1.0, 2.0)),
        Case("harmonic negative weight", "harmonic_mean", "float", (1.0, 2.0), (-1.0, 2.0)),
        Case("harmonic mismatched weights", "harmonic_mean", "int", (2, 4), (1,)),
        Case("harmonic zero weights", "harmonic_mean", "float", (1.0, 2.0), (0.0, 0.0)),
        Case("harmonic tiny positive values", "harmonic_mean", "float", (1e-308, 2e-308)),
        Case("median odd", "median", "int", (8, -2, 3)),
        Case("median even", "median", "float", (4.0, 1.0, 3.0, 2.0)),
        Case("median subnormal", "median", "float", (5e-324, 5e-324)),
        Case("median low string", "median_low", "string", ("pear", "apple", "orange", "banana")),
        Case("median high float", "median_high", "float", (-1.5, 0.0, 0.5, 7.0)),
        Case(
            "grouped median int interval 10",
            "median_grouped",
            "int",
            (25, 35, 35, 35, 45),
            interval=10.0,
        ),
        Case(
            "grouped median float interval 2",
            "median_grouped",
            "float",
            (1.0, 3.0, 3.0, 5.0),
            interval=2.0,
        ),
        Case(
            "grouped median zero interval deliberate difference",
            "median_grouped",
            "float",
            (1.0, 2.0),
            interval=0.0,
            force_native_error="interval must be positive",
        ),
        Case("mode first-seen tie", "mode", "int", (4, 2, 4, 2, 9)),
        Case("mode string tie", "mode", "string", ("red", "blue", "blue", "red", "green")),
        Case("multimode tie order", "multimode", "int", (3, 1, 3, 1, 8)),
        Case("multimode empty", "multimode", "string", ()),
        Case("variance sample", "variance", "float", (2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0)),
        Case("pvariance population", "pvariance", "int", (1, 2, 3, 4)),
        Case("stdev supplied mean", "stdev", "float", (1.0, 2.0, 3.0), center=2.0),
        Case("pstdev supplied mean", "pstdev", "int", (1, 2, 3), center=2.0),
        Case(
            "variance large offset small spread",
            "variance",
            "float",
            (1e12, 1e12 + 0.001, 1e12 + 0.002),
        ),
        Case("quantiles exclusive", "quantiles", "int", (4, 1, 3, 2), n=4),
        Case(
            "quantiles inclusive",
            "quantiles",
            "float",
            (1.0, 2.0, 3.0, 4.0),
            n=4,
            method="inclusive",
        ),
        Case(
            "quantiles duplicate boundary",
            "quantiles",
            "int",
            (2, 1, 1, 1, 4, 4),
            n=10,
            method="exclusive",
        ),
        Case("quantiles n zero", "quantiles", "int", (1, 2, 3), n=0),
        Case("quantiles invalid method", "quantiles", "float", (1.0, 2.0), method="unknown"),
        Case(
            "Int64 precision guard",
            "mean",
            "int",
            (2**53 + 1,),
            force_native_error="exact Float64 integer range",
        ),
    ]
    empty_cases = [
        ("mean", "int"),
        ("fmean", "float"),
        ("geometric_mean", "int"),
        ("harmonic_mean", "float"),
        ("median", "int"),
        ("median_low", "string"),
        ("median_high", "float"),
        ("median_grouped", "int"),
        ("mode", "string"),
        ("variance", "float"),
        ("pvariance", "int"),
        ("stdev", "float"),
        ("pstdev", "int"),
        ("quantiles", "float"),
    ]
    cases.extend(Case(f"empty {operation}", operation, kind, ()) for operation, kind in empty_cases)
    return cases


def _datasets(kind: str, rng: random.Random) -> list[tuple[str, tuple[int | float, ...]]]:
    samples: list[tuple[str, tuple[int | float, ...]]] = [
        ("empty", ()),
        ("singleton", (7 if kind == "int" else 7.25,)),
    ]
    for sample in range(5):
        size = rng.randint(2, 18)
        samples.append(
            (
                f"uniform-{sample}",
                tuple(rng.randint(-1000, 1000) for _ in range(size))
                if kind == "int"
                else tuple(rng.uniform(-1000.0, 1000.0) for _ in range(size)),
            )
        )
        samples.append(
            (
                f"duplicate-heavy-{sample}",
                tuple(rng.choice((-5, 0, 0, 1, 1, 1, 8)) for _ in range(size))
                if kind == "int"
                else tuple(rng.choice((-5.0, 0.0, 0.0, 1.0, 1.0, 1.0, 8.0)) for _ in range(size)),
            )
        )
        constant = rng.randint(-20, 20) if kind == "int" else rng.uniform(-20.0, 20.0)
        samples.append((f"constant-{sample}", tuple(constant for _ in range(size))))
        ordered = tuple(range(-size // 2, -size // 2 + size))
        samples.append((f"ordered-{sample}", ordered))
        samples.append((f"reverse-{sample}", tuple(reversed(ordered))))
        if kind == "int":
            large = tuple(2**50 + rng.randint(-50, 50) for _ in range(size))
            cancellation = (2**52, 1, -(2**52), *[rng.randint(-5, 5) for _ in range(size - 3)])
            mixed = tuple(rng.choice((-(2**48), -1, 0, 1, 2**48)) for _ in range(size))
        else:
            large = tuple(1e12 + rng.randint(-30, 30) / 1024.0 for _ in range(size))
            cancellation = (1e16, 1.0, -1e16, *[rng.uniform(-1.0, 1.0) for _ in range(size - 3)])
            mixed = tuple(
                rng.choice((-1e150, -1e-150, -1.0, 0.0, 1.0, 1e-150, 1e150)) for _ in range(size)
            )
        samples.append((f"large-offset-{sample}", large))
        samples.append((f"cancellation-{sample}", cancellation))
        samples.append((f"mixed-magnitude-{sample}", mixed))
        if kind == "float":
            tiny = tuple(rng.choice((-1.0, 0.0, 1.0)) * 1e-200 for _ in range(size))
            samples.append((f"small-magnitude-{sample}", tiny))
    return samples


def _generated_cases() -> list[Case]:
    rng = random.Random(SEED)
    cases: list[Case] = []
    for kind in ("int", "float"):
        datasets = _datasets(kind, rng)
        for sample_index, (label, data) in enumerate(datasets):
            prefix = f"seed={SEED}/{kind}/{label}"
            for operation in (
                "mean",
                "fmean",
                "median",
                "median_low",
                "median_high",
                "variance",
                "pvariance",
                "stdev",
                "pstdev",
            ):
                cases.append(Case(prefix, operation, kind, data))
            cases.append(
                Case(
                    prefix,
                    "quantiles",
                    kind,
                    data,
                    n=(2, 4, 7)[sample_index % 3],
                    method="exclusive",
                )
            )
            cases.append(
                Case(
                    prefix,
                    "quantiles",
                    kind,
                    data,
                    n=(2, 4, 7)[sample_index % 3],
                    method="inclusive",
                )
            )

            positive_data = tuple(abs(value) for value in data)
            cases.append(Case(prefix, "geometric_mean", kind, positive_data))
            harmonic_data = tuple(abs(value) + (1 if kind == "int" else 1e-200) for value in data)
            cases.append(Case(prefix, "harmonic_mean", kind, harmonic_data))

            if len(data) >= 2 and sample_index % 2 == 0:
                center = float(cpython_statistics.mean(data))
                for operation in ("variance", "pvariance", "stdev", "pstdev"):
                    if (
                        kind == "float"
                        and label.startswith("small-magnitude-")
                        and operation in ("stdev", "pstdev")
                    ):
                        cases.append(
                            Case(
                                prefix + "/supplied-center",
                                operation,
                                kind,
                                data,
                                center=center,
                                expected_cpython=0.0,
                                expected_native=_high_precision_sd(
                                    data, center, sample=operation == "stdev"
                                ),
                                difference_note=(
                                    "CPython squares subnormal-scale deviations before taking the "
                                    "square root; Mojo uses scaled sum-of-squares. The Mojo value "
                                    "is checked against a 100-digit Decimal calculation."
                                ),
                            )
                        )
                    else:
                        cases.append(
                            Case(prefix + "/supplied-center", operation, kind, data, center=center)
                        )

            if data and kind == "int":
                cases.append(Case(prefix, "mode", kind, data))
                cases.append(Case(prefix, "multimode", kind, data))

            if len(data) >= 2:
                weights = tuple(rng.randint(0, 5) for _ in data)
                if not any(weights):
                    weights = (1, *weights[1:])
                cases.append(Case(prefix + "/weighted", "fmean", kind, data, weights=weights))
                cases.append(
                    Case(
                        prefix + "/weighted-harmonic",
                        "harmonic_mean",
                        kind,
                        harmonic_data,
                        weights=weights,
                    )
                )

    for _sample_index, (label, data) in enumerate(_datasets("int", random.Random(SEED + 1))):
        if len(data) >= 2:
            interval = 10.0
            grouped = tuple(25 + 10 * int(value) for value in data)
            selected_midpoint = sorted(grouped)[len(grouped) // 2]
            precision_guard = (
                "exact Float64 integer range" if abs(selected_midpoint) > 2**53 else None
            )
            cases.append(
                Case(
                    f"seed={SEED + 1}/grouped/{label}",
                    "median_grouped",
                    "int",
                    grouped,
                    interval=interval,
                    force_native_error=precision_guard,
                )
            )
    float_rng = random.Random(SEED + 2)
    for sample_index in range(24):
        size = float_rng.randint(1, 20)
        grouped = tuple(1.25 + 2.5 * float_rng.randint(-4, 4) for _ in range(size))
        cases.append(
            Case(
                f"seed={SEED + 2}/grouped-float/{sample_index}",
                "median_grouped",
                "float",
                grouped,
                interval=2.5,
            )
        )

    string_rng = random.Random(SEED + 3)
    vocabulary = ("amber", "blue", "café", "delta", "violet", "zinc")
    for sample_index in range(40):
        size = string_rng.randint(0, 24)
        if sample_index % 3 == 0:
            data = tuple(string_rng.choice(("blue", "blue", "café", "amber")) for _ in range(size))
        else:
            data = tuple(string_rng.choice(vocabulary) for _ in range(size))
        prefix = f"seed={SEED + 3}/string/{sample_index}"
        for operation in ("median_low", "median_high", "mode", "multimode"):
            cases.append(Case(prefix, operation, "string", data))
    return cases


def test_handwritten_differential_cases(statistics_cli: Path) -> None:
    cases = _handwritten_cases()
    result = run_and_compare(statistics_cli, cases, report=True)
    assert result["cases"] == len(cases)


def test_deterministic_generated_differential_cases(statistics_cli: Path) -> None:
    cases = _generated_cases()
    result = run_and_compare(statistics_cli, cases, report=True)
    assert result["cases"] == len(cases) == 1805
    assert result["known_cpython_numerical_differences"] == 6
    assert result["per_function"] == dict(sorted(Counter(case.operation for case in cases).items()))
