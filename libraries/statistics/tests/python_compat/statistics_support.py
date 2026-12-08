"""Typed framed transport and CPython 3.12.3 oracle helpers."""

from __future__ import annotations

import _statistics
import math
import statistics as cpython_statistics
import struct
import subprocess
import sys
import sysconfig
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

OPS = {
    "mean": 1,
    "fmean": 2,
    "geometric_mean": 3,
    "harmonic_mean": 4,
    "median": 5,
    "median_low": 6,
    "median_high": 7,
    "median_grouped": 8,
    "mode": 9,
    "multimode": 10,
    "variance": 11,
    "pvariance": 12,
    "stdev": 13,
    "pstdev": 14,
    "quantiles": 15,
}
TYPES = {"int": 0, "float": 1, "string": 2}
STATUS_OK = 0
STATUS_ERROR = 1
REL_TOL = 5e-12
ABS_TOL = 1e-12


@dataclass(frozen=True)
class Case:
    label: str
    operation: str
    kind: str
    data: tuple[int | float | str, ...]
    weights: tuple[int | float, ...] | None = None
    center: float | None = None
    interval: float = 1.0
    n: int = 4
    method: str = "exclusive"
    force_native_error: str | None = None
    expected_cpython: float | None = None
    expected_native: float | None = None
    difference_note: str | None = None

    def describe(self) -> str:
        return (
            f"{self.label}: {self.operation}(data={list(self.data)!r}, "
            f"weights={self.weights!r}, center={self.center!r}, "
            f"interval={self.interval!r}, n={self.n}, method={self.method!r})"
        )


def assert_reference_environment() -> None:
    assert sys.version_info[:3] == (3, 12, 3), f"expected CPython 3.12.3, got {sys.version}"
    assert cpython_statistics.__file__ is not None
    assert Path(cpython_statistics.__file__).name == "statistics.py"
    stdlib = Path(sysconfig.get_path("stdlib")).resolve()
    assert Path(cpython_statistics.__file__).resolve().is_relative_to(stdlib)
    assert cpython_statistics._normal_dist_inv_cdf is _statistics._normal_dist_inv_cdf


def _pack_values(kind: str, values: tuple[int | float | str, ...]) -> bytes:
    if kind == "int":
        return b"".join(struct.pack(">q", int(value)) for value in values)
    if kind == "float":
        return b"".join(struct.pack(">d", float(value)) for value in values)
    output = bytearray()
    for value in values:
        encoded = str(value).encode("utf-8")
        output += struct.pack(">I", len(encoded)) + encoded
    return bytes(output)


def _request(case: Case) -> bytes:
    if case.operation not in OPS or case.kind not in TYPES:
        raise ValueError(case.describe())
    flags = 0
    if case.weights is not None:
        flags |= 1
    if case.center is not None:
        flags |= 2
    body = bytearray(
        struct.pack(">BBBI", OPS[case.operation], TYPES[case.kind], flags, len(case.data))
    )
    body += _pack_values(case.kind, case.data)
    if case.weights is not None:
        body += struct.pack(">I", len(case.weights))
        body += _pack_values(case.kind, case.weights)
    if case.center is not None:
        body += struct.pack(">d", case.center)
    if case.operation == "median_grouped":
        body += struct.pack(">d", case.interval)
    if case.operation == "quantiles":
        method_code = {"exclusive": 0, "inclusive": 1}.get(case.method, 255)
        body += struct.pack(">IB", case.n, method_code)
    return struct.pack(">I", len(body)) + body


def _decode_string(payload: bytes, offset: int) -> tuple[str, int]:
    if len(payload) < offset + 4:
        raise AssertionError("truncated string length in native response")
    (size,) = struct.unpack_from(">I", payload, offset)
    offset += 4
    end = offset + size
    if end > len(payload):
        raise AssertionError("truncated UTF-8 string in native response")
    return payload[offset:end].decode("utf-8"), end


def _decode_result(case: Case, payload: bytes) -> Any:
    operation = case.operation
    if operation in {"multimode", "quantiles"}:
        if len(payload) < 4:
            raise AssertionError("missing native list result count")
        (count,) = struct.unpack_from(">I", payload)
        offset = 4
        if operation == "multimode" and case.kind == "string":
            values = []
            for _ in range(count):
                value, offset = _decode_string(payload, offset)
                values.append(value)
        elif operation == "multimode" and case.kind == "int":
            if len(payload) != 4 + count * 8:
                raise AssertionError("malformed Int64 multimode result")
            values = list(struct.unpack_from(f">{count}q", payload, 4)) if count else []
            offset = len(payload)
        else:
            if len(payload) != 4 + count * 8:
                raise AssertionError("malformed Float64 list result")
            values = list(struct.unpack_from(f">{count}d", payload, 4)) if count else []
            offset = len(payload)
        if offset != len(payload):
            raise AssertionError("trailing bytes in native list result")
        return values
    if operation in {"median_low", "median_high", "mode"}:
        if case.kind == "string":
            value, offset = _decode_string(payload, 0)
            if offset != len(payload):
                raise AssertionError("trailing bytes in native String result")
            return value
        if len(payload) != 8:
            raise AssertionError("malformed native scalar result")
        if case.kind == "int":
            return struct.unpack(">q", payload)[0]
        return struct.unpack(">d", payload)[0]
    if len(payload) != 8:
        raise AssertionError("malformed native Float64 result")
    return struct.unpack(">d", payload)[0]


def _parse_frames(data: bytes) -> list[bytes]:
    frames = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError("truncated native response frame header")
        (size,) = struct.unpack_from(">I", data, offset)
        offset += 4
        if size < 1 or offset + size > len(data):
            raise AssertionError("truncated or empty native response frame")
        frames.append(data[offset : offset + size])
        offset += size
    return frames


def _reference(case: Case) -> Any:
    fn = getattr(cpython_statistics, case.operation)
    data = list(case.data)
    if case.operation in {"fmean", "harmonic_mean"} and case.weights is not None:
        return fn(data, weights=list(case.weights))
    if case.operation == "median_grouped":
        return fn(data, interval=case.interval)
    if case.operation in {"variance", "stdev"} and case.center is not None:
        return fn(data, xbar=case.center)
    if case.operation in {"pvariance", "pstdev"} and case.center is not None:
        return fn(data, mu=case.center)
    if case.operation == "quantiles":
        return fn(data, n=case.n, method=case.method)
    return fn(data)


def _float_tolerance(expected: float) -> float:
    return 0.0 if expected == 0 or abs(expected) < ABS_TOL else ABS_TOL


def _assert_equal_value(case: Case, expected: Any, actual: Any) -> tuple[float, float]:
    if isinstance(expected, (list, tuple)):
        assert isinstance(actual, list), f"{case.describe()}: expected list, got {actual!r}"
        assert len(expected) == len(actual), (
            f"{case.describe()}: length mismatch {expected!r} vs {actual!r}"
        )
        errors = [
            _assert_equal_value(case, expected_item, actual_item)
            for expected_item, actual_item in zip(expected, actual, strict=True)
        ]
        return max((item[0] for item in errors), default=0.0), max(
            (item[1] for item in errors), default=0.0
        )
    if isinstance(expected, float):
        assert isinstance(actual, float), f"{case.describe()}: expected Float64, got {actual!r}"
        absolute = abs(actual - expected)
        relative = (
            absolute / abs(expected) if expected != 0 else (0.0 if absolute == 0 else math.inf)
        )
        tolerance = _float_tolerance(expected)
        relative_tolerance = REL_TOL
        assert math.isclose(actual, expected, rel_tol=relative_tolerance, abs_tol=tolerance), (
            f"{case.describe()}\n"
            f"CPython={expected!r}, Mojo={actual!r}, abs_error={absolute:.17g}, "
            f"rel_error={relative:.17g}, tolerance=(rel={relative_tolerance}, abs={tolerance})"
        )
        return absolute, relative
    assert actual == expected, f"{case.describe()}: CPython={expected!r}, Mojo={actual!r}"
    return 0.0, 0.0


def run_and_compare(binary: Path, cases: list[Case], *, report: bool = False) -> dict[str, Any]:
    assert_reference_environment()
    request_bytes = b"".join(_request(case) for case in cases)
    process = subprocess.run(
        [str(binary)],
        input=request_bytes,
        capture_output=True,
        timeout=120,
        check=False,
    )
    assert process.returncode == 0, process.stderr.decode("utf-8", "replace")
    assert process.stderr == b"", process.stderr.decode("utf-8", "replace")
    frames = _parse_frames(process.stdout)
    assert len(frames) == len(cases), f"expected {len(cases)} responses, got {len(frames)}"

    counts: Counter[str] = Counter()
    errors = 0
    known_differences = 0
    known_difference_details: list[dict[str, Any]] = []
    max_absolute = 0.0
    max_relative = 0.0
    for index, (case, frame) in enumerate(zip(cases, frames, strict=True)):
        label = f"case_index={index} {case.describe()}"
        assert frame, f"{label}: empty response"
        counts[case.operation] += 1
        status, payload = frame[0], frame[1:]
        reference_error: Exception | None = None
        try:
            expected = _reference(case)
        except Exception as exc:  # CPython exception class is not mirrored by Mojo Error.
            reference_error = exc
            expected = None
        if case.force_native_error is not None:
            assert reference_error is None, (
                f"{label}: case was marked as a deliberate native difference, "
                f"but CPython raised {type(reference_error).__name__}: {reference_error}"
            )
            assert status == STATUS_ERROR, f"{label}: expected documented native error"
            message = payload.decode("utf-8", "replace")
            assert case.force_native_error in message, (
                f"{label}: unexpected native error: {message}"
            )
            errors += 1
            continue
        if case.difference_note is not None:
            assert reference_error is None, (
                f"{label}: expected CPython value, got {reference_error}"
            )
            assert case.expected_cpython is not None and case.expected_native is not None
            assert expected == case.expected_cpython, (
                f"{label}: CPython behavior changed: expected {case.expected_cpython!r}, "
                f"got {expected!r}"
            )
            assert status == STATUS_OK, (
                f"{label}: CPython returned {expected!r}, Mojo raised "
                f"{payload.decode('utf-8', 'replace')}"
            )
            actual = _decode_result(case, payload)
            _assert_equal_value(case, case.expected_native, actual)
            known_difference_details.append(
                {
                    "function": case.operation,
                    "input": case.data,
                    "center": case.center,
                    "cpython": expected,
                    "mojo": actual,
                    "absolute_difference": abs(float(actual) - expected),
                    "relative_difference": "undefined/infinite because CPython result is zero",
                    "numerical_oracle": case.expected_native,
                    "note": case.difference_note,
                }
            )
            known_differences += 1
            continue
        if reference_error is not None:
            assert status == STATUS_ERROR, (
                f"{label}: CPython raised {type(reference_error).__name__}, Mojo succeeded"
            )
            errors += 1
            continue
        assert status == STATUS_OK, (
            f"{label}: CPython returned {expected!r}, Mojo raised "
            f"{payload.decode('utf-8', 'replace')}"
        )
        actual = _decode_result(case, payload)
        absolute, relative = _assert_equal_value(case, expected, actual)
        max_absolute = max(max_absolute, absolute)
        max_relative = max(max_relative, relative)

    result = {
        "cases": len(cases),
        "per_function": dict(sorted(counts.items())),
        "native_errors": errors,
        "known_cpython_numerical_differences": known_differences,
        "known_difference_details": known_difference_details,
        "worst_absolute_error": max_absolute,
        "worst_relative_error": max_relative,
    }
    if report:
        print(f"differential summary: {result}")
    return result
