"""Framed CLI transport and CPython ``_bisect`` differential helpers."""

from __future__ import annotations

import _bisect
import bisect as cpython_bisect
import struct
import subprocess
from pathlib import Path

OPCODES = {
    "bisect_left": 0x21,
    "bisect_right": 0x22,
    "insort_left": 0x23,
    "insort_right": 0x24,
}
STATUS_OK = 0
STATUS_ERROR = 1
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1

Case = tuple[str, list[int], int, int, int]


def assert_cpython_accelerator() -> None:
    assert cpython_bisect.bisect_left is _bisect.bisect_left
    assert cpython_bisect.bisect_right is _bisect.bisect_right
    assert cpython_bisect.insort_left is _bisect.insort_left
    assert cpython_bisect.insort_right is _bisect.insort_right


def _frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def _request(case: Case) -> bytes:
    operation, values, x, lo, hi = case
    assert operation in OPCODES
    assert 0 <= lo <= hi <= len(values)
    for value in [*values, x]:
        if not INT64_MIN <= value <= INT64_MAX:
            raise ValueError(f"value outside Int64 range: {value}")
    body = struct.pack(">BqqqI", OPCODES[operation], lo, hi, x, len(values))
    body += b"".join(struct.pack(">q", value) for value in values)
    return _frame(body)


def _parse_frames(data: bytes) -> list[bytes]:
    frames: list[bytes] = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError("truncated response frame header")
        (length,) = struct.unpack_from(">I", data, offset)
        offset += 4
        if length < 1 or len(data) - offset < length:
            raise AssertionError("truncated or empty response frame")
        frames.append(data[offset : offset + length])
        offset += length
    return frames


def _decode_success(body: bytes) -> tuple[int | None, list[int]]:
    if len(body) < 5 or body[0] not in (0, 1):
        raise AssertionError(f"malformed success response: {body!r}")
    has_index = body[0]
    offset = 1
    index = None
    if has_index:
        if len(body) < offset + 8:
            raise AssertionError("missing search index")
        (index,) = struct.unpack_from(">q", body, offset)
        offset += 8
    if len(body) < offset + 4:
        raise AssertionError("missing response item count")
    (count,) = struct.unpack_from(">I", body, offset)
    offset += 4
    if len(body) != offset + 8 * count:
        raise AssertionError("response item count does not match payload")
    values = [struct.unpack_from(">q", body, offset + 8 * i)[0] for i in range(count)]
    return index, values


def _apply_reference(case: Case) -> tuple[int | None, list[int]]:
    operation, original, x, lo, hi = case
    values = list(original)
    if operation == "bisect_left":
        return cpython_bisect.bisect_left(values, x, lo, hi), values
    if operation == "bisect_right":
        return cpython_bisect.bisect_right(values, x, lo, hi), values
    if operation == "insort_left":
        result = cpython_bisect.insort_left(values, x, lo, hi)
        assert result is None
        return None, values
    if operation == "insort_right":
        result = cpython_bisect.insort_right(values, x, lo, hi)
        assert result is None
        return None, values
    raise AssertionError(f"unknown operation: {operation}")


def run_and_compare(binary: Path, cases: list[Case], *, context: str = "") -> None:
    assert_cpython_accelerator()
    requests = b"".join(_request(case) for case in cases)
    result = subprocess.run(
        [str(binary)],
        input=requests,
        capture_output=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    assert result.stderr == b""
    frames = _parse_frames(result.stdout)
    assert len(frames) == len(cases)

    for index, (case, body) in enumerate(zip(cases, frames, strict=True)):
        label = f"{context} case={index} {case!r}"
        if body[0] != STATUS_OK:
            message = body[1:].decode("utf-8", "replace")
            raise AssertionError(f"{label}: native error response: {message}")
        expected_index, expected_values = _apply_reference(case)
        actual_index, actual_values = _decode_success(body[1:])
        assert actual_index == expected_index, label
        assert actual_values == expected_values, label
