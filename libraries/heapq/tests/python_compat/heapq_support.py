"""Binary framing and CPython heapq oracle helpers for compatibility tests."""

from __future__ import annotations

import heapq
import struct
import subprocess
from pathlib import Path

OP_HEAPIFY = 0x10
OP_HEAPPUSH = 0x11
OP_HEAPPOP = 0x12
OP_HEAPPUSHPOP = 0x13
OP_HEAPREPLACE = 0x14
STATUS_OK = 0
STATUS_ERROR = 1
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1

Operation = tuple[str, int | list[int] | None]


def _validate_i64(value: int) -> None:
    if not INT64_MIN <= value <= INT64_MAX:
        raise ValueError(f"value outside Int64 range: {value}")


def _frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def _request(operation: Operation) -> bytes:
    name, argument = operation
    if name == "heapify":
        assert isinstance(argument, list)
        for value in argument:
            _validate_i64(value)
        payload = struct.pack(">I", len(argument))
        payload += b"".join(struct.pack(">q", value) for value in argument)
        return _frame(bytes([OP_HEAPIFY]) + payload)
    if name == "heappop":
        return _frame(bytes([OP_HEAPPOP]))

    assert isinstance(argument, int)
    _validate_i64(argument)
    opcodes = {
        "heappush": OP_HEAPPUSH,
        "heappushpop": OP_HEAPPUSHPOP,
        "heapreplace": OP_HEAPREPLACE,
    }
    return _frame(bytes([opcodes[name]]) + struct.pack(">q", argument))


def _parse_frames(data: bytes) -> list[bytes]:
    bodies = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError("truncated response frame header")
        (length,) = struct.unpack_from(">I", data, offset)
        offset += 4
        if length < 1 or len(data) - offset < length:
            raise AssertionError("truncated or empty response frame")
        bodies.append(data[offset : offset + length])
        offset += length
    return bodies


def _decode_success(body: bytes) -> tuple[int | None, list[int]]:
    if len(body) < 5:
        raise AssertionError("short success response")
    has_result = body[0]
    if has_result not in (0, 1):
        raise AssertionError(f"invalid return-value flag: {has_result}")
    offset = 1
    result = None
    if has_result:
        if len(body) < offset + 8:
            raise AssertionError("missing return value")
        (result,) = struct.unpack_from(">q", body, offset)
        offset += 8
    (count,) = struct.unpack_from(">I", body, offset)
    offset += 4
    if len(body) != offset + count * 8:
        raise AssertionError("heap count does not match response length")
    values = [struct.unpack_from(">q", body, offset + index * 8)[0] for index in range(count)]
    return result, values


def _apply_reference(heap: list[int], operation: Operation) -> tuple[int, int | None, list[int]]:
    name, argument = operation
    try:
        if name == "heapify":
            assert isinstance(argument, list)
            heap[:] = argument
            heapq.heapify(heap)
            return STATUS_OK, None, list(heap)
        if name == "heappush":
            assert isinstance(argument, int)
            heapq.heappush(heap, argument)
            return STATUS_OK, None, list(heap)
        if name == "heappop":
            return STATUS_OK, heapq.heappop(heap), list(heap)
        if name == "heappushpop":
            assert isinstance(argument, int)
            return STATUS_OK, heapq.heappushpop(heap, argument), list(heap)
        if name == "heapreplace":
            assert isinstance(argument, int)
            return STATUS_OK, heapq.heapreplace(heap, argument), list(heap)
    except IndexError:
        return STATUS_ERROR, None, list(heap)
    raise AssertionError(f"unknown operation: {name}")


def _is_heap(heap: list[int]) -> bool:
    return all(heap[(index - 1) // 2] <= heap[index] for index in range(1, len(heap)))


def _fail(
    context: str,
    operation_index: int,
    operation: Operation,
    input_heap: list[int],
    expected: object,
    actual: object,
) -> None:
    label = f"{context} " if context else ""
    minimal_repro = (("heapify", input_heap), operation)
    raise AssertionError(
        f"{label}operation_index={operation_index} operation={operation!r} "
        f"input_heap={input_heap!r} expected={expected!r} actual={actual!r} "
        f"minimal_repro={minimal_repro!r}"
    )


def run_and_compare(binary: Path, operations: list[Operation], *, context: str = "") -> None:
    requests = b"".join(_request(operation) for operation in operations)
    result = subprocess.run(
        [str(binary)],
        input=requests,
        capture_output=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    assert result.stderr == b""
    frames = _parse_frames(result.stdout)
    assert len(frames) == len(operations)

    reference_heap: list[int] = []
    for operation_index, (operation, body) in enumerate(zip(operations, frames, strict=True)):
        input_heap = list(reference_heap)
        expected_status, expected_result, expected_heap = _apply_reference(
            reference_heap, operation
        )
        if body[0] != expected_status:
            _fail(context, operation_index, operation, input_heap, expected_status, body[0])
        if expected_status == STATUS_ERROR:
            if body[1:] != b"heap is empty":
                _fail(
                    context,
                    operation_index,
                    operation,
                    input_heap,
                    b"heap is empty",
                    body[1:],
                )
            continue

        actual_result, actual_heap = _decode_success(body[1:])
        if actual_result != expected_result:
            _fail(context, operation_index, operation, input_heap, expected_result, actual_result)
        if not _is_heap(actual_heap):
            _fail(context, operation_index, operation, input_heap, "valid heap", actual_heap)
        if sorted(actual_heap) != sorted(expected_heap):
            _fail(
                context,
                operation_index,
                operation,
                input_heap,
                sorted(expected_heap),
                sorted(actual_heap),
            )
        if len(actual_heap) != len(expected_heap):
            _fail(
                context,
                operation_index,
                operation,
                input_heap,
                len(expected_heap),
                len(actual_heap),
            )
