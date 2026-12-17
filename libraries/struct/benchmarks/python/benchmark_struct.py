"""CPython 3.12.3 timing/validation driver for the struct benchmark dataset.

Run with the exact oracle interpreter:

    /usr/bin/python3.12 benchmark_struct.py <dataset.bin> [--validate]

The Python reference uses standard-library ``struct`` throughout. Typed
BinaryWriter/BinaryReader workloads are compared against fair Python equivalents
built from precompiled ``struct.Struct`` objects and reusable bytearrays/offsets
for scalar and mixed-field buffer I/O; cursor-only checks use equivalent Python
offset arithmetic. The driver validates every workload before timing when the
orchestrator runs it with ``--validate``.
"""

from __future__ import annotations

import struct
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import workloads as W  # noqa: E402

WARMUPS = 5
SAMPLES = 7
MASK64 = (1 << 64) - 1
FNV_OFFSET = 0xCBF29CE484222325
FNV_PRIME = 0x100000001B3


class Checksum:
    def __init__(self) -> None:
        self.h1 = FNV_OFFSET
        self.h2 = 0x84222325CBF29CE4

    def mix_u8(self, value: int) -> None:
        value &= 0xFF
        self.h1 = ((self.h1 ^ value) * FNV_PRIME) & MASK64
        self.h2 = ((self.h2 + value + 1) * 0x9E3779B97F4A7C15) & MASK64

    def mix_u64(self, value: int) -> None:
        value &= MASK64
        for shift in (56, 48, 40, 32, 24, 16, 8, 0):
            self.mix_u8((value >> shift) & 0xFF)

    def mix_bytes(self, data: bytes | bytearray) -> None:
        for byte in data:
            self.mix_u8(byte)

    def digest(self) -> tuple[int, int]:
        return self.h1, self.h2


def _prefix(endian: int) -> str:
    return "<" if endian == 0 else ">"


def _py_values(workload: W.Workload) -> list[Any]:
    return [W.to_python_value(value) for value in workload.values]


def _struct_for(endian: int, type_code: int) -> struct.Struct:
    return struct.Struct(_prefix(endian) + W.CODE_TYPE_STRUCT[type_code])


def _typed_bits(kind: int, value: Any) -> int:
    if kind in (W.KIND_INT, W.KIND_UINT):
        return int(value) & MASK64
    if kind == W.KIND_FLOAT:
        return struct.unpack(">Q", struct.pack(">d", float(value)))[0]
    if kind == W.KIND_BOOL:
        return 1 if value else 0
    raise TypeError("typed_bits only supports scalar numeric/bool values")


def _hash_typed_value(h: Checksum, kind: int, value: Any) -> None:
    if kind in (W.KIND_INT, W.KIND_UINT) or kind == W.KIND_FLOAT:
        h.mix_u8(kind)
        h.mix_u64(_typed_bits(kind, value))
    elif kind == W.KIND_BOOL:
        h.mix_u8(kind)
        h.mix_u8(1 if value else 0)
    elif kind == W.KIND_BYTES:
        raw = bytes(value)
        h.mix_u8(kind)
        h.mix_u64(len(raw))
        h.mix_bytes(raw)
    else:
        raise ValueError(f"unknown kind {kind}")


def _hash_format_values(h: Checksum, kinds: list[int], values: tuple[Any, ...]) -> None:
    if len(kinds) != len(values):
        raise AssertionError("format kind/value count mismatch")
    for kind, value in zip(kinds, values, strict=True):
        _hash_typed_value(h, kind, value)


def _field_ops(
    endian: int, field_types: bytes, values: list[Any]
) -> list[tuple[struct.Struct, int, int, Any]]:
    """Return (Struct, width, offset, value) for a mixed typed record."""
    ops: list[tuple[struct.Struct, int, int, Any]] = []
    offset = 0
    for code, value in zip(field_types, values, strict=True):
        width = W.CODE_TYPE_WIDTH[code]
        ops.append((_struct_for(endian, code), width, offset, value))
        offset += width
    return ops


# ---------------------------------------------------------------------------
# Correctness validation (one workload operation)
# ---------------------------------------------------------------------------


def validate_workload(workload: W.Workload) -> tuple[int, int]:
    h = Checksum()
    category = workload.category
    values = _py_values(workload)

    if category == "calcsize":
        h.mix_bytes(workload.format.encode())
        h.mix_u64(struct.calcsize(workload.format))
        return h.digest()

    if category == "format_construct":
        compiled = struct.Struct(workload.format)
        packed = compiled.pack(*values)
        h.mix_bytes(workload.format.encode())
        h.mix_u64(compiled.size)
        h.mix_bytes(packed)
        return h.digest()

    if category == "scalar_write":
        if workload.type_code != 0:
            width = W.CODE_TYPE_WIDTH[workload.type_code]
            buf = bytearray(width)
            _struct_for(workload.endian, workload.type_code).pack_into(buf, 0, values[0])
            h.mix_bytes(buf)
        else:
            ops = _field_ops(workload.endian, workload.field_types, values)
            record_size = W.typed_record_size(workload.field_types)
            buf = bytearray(record_size)
            for compiled, _, offset, value in ops:
                compiled.pack_into(buf, offset, value)
            h.mix_bytes(buf)
        return h.digest()

    if category == "scalar_read":
        if workload.type_code != 0:
            kind = W.CODE_TYPE_KIND[workload.type_code]
            value = _struct_for(workload.endian, workload.type_code).unpack_from(
                workload.buffer, 0
            )[0]
            _hash_typed_value(h, kind, value)
        else:
            ops = _field_ops(workload.endian, workload.field_types, values)
            for code, (compiled, _, offset, _) in zip(workload.field_types, ops, strict=True):
                value = compiled.unpack_from(workload.buffer, offset)[0]
                _hash_typed_value(h, W.CODE_TYPE_KIND[code], value)
        return h.digest()

    if category == "writer":
        return _validate_writer(workload, values)

    if category == "reader":
        return _validate_reader(workload, values)

    if category in ("module_pack", "format_pack"):
        if category == "module_pack":
            for _ in range(workload.count):
                out = struct.pack(workload.format, *values)
                h.mix_u64(len(out))
                h.mix_bytes(out)
        else:
            compiled = struct.Struct(workload.format)
            for _ in range(workload.count):
                out = compiled.pack(*values)
                h.mix_u64(len(out))
                h.mix_bytes(out)
        return h.digest()

    if category in ("module_unpack", "format_unpack"):
        kinds = W.format_value_kinds(workload.format)
        if category == "module_unpack":
            for _ in range(workload.count):
                result = struct.unpack(workload.format, workload.buffer)
                _hash_format_values(h, kinds, result)
        else:
            compiled = struct.Struct(workload.format)
            for _ in range(workload.count):
                result = compiled.unpack(workload.buffer)
                _hash_format_values(h, kinds, result)
        return h.digest()

    if category in ("module_pack_into", "format_pack_into"):
        record_size = struct.calcsize(workload.format)
        total = workload.offset + workload.count * record_size
        buf = bytearray([0xAA]) * total
        if category == "module_pack_into":
            for index in range(workload.count):
                position = workload.offset + index * record_size
                struct.pack_into(workload.format, buf, position, *values)
        else:
            compiled = struct.Struct(workload.format)
            for index in range(workload.count):
                position = workload.offset + index * record_size
                compiled.pack_into(buf, position, *values)
        h.mix_bytes(buf[workload.offset : workload.offset + workload.count * record_size])
        return h.digest()

    if category in ("module_unpack_from", "format_unpack_from"):
        record_size = struct.calcsize(workload.format)
        kinds = W.format_value_kinds(workload.format)
        buf = b"\x00" * workload.offset + workload.buffer * workload.count
        if category == "module_unpack_from":
            for index in range(workload.count):
                position = workload.offset + index * record_size
                result = struct.unpack_from(workload.format, buf, position)
                _hash_format_values(h, kinds, result)
        else:
            compiled = struct.Struct(workload.format)
            for index in range(workload.count):
                position = workload.offset + index * record_size
                result = compiled.unpack_from(buf, position)
                _hash_format_values(h, kinds, result)
        return h.digest()

    if category in ("module_iter_unpack", "format_iter_unpack"):
        kinds = W.format_value_kinds(workload.format)
        buf = workload.buffer * workload.count
        if category == "module_iter_unpack":
            records = list(struct.iter_unpack(workload.format, buf))
        else:
            compiled = struct.Struct(workload.format)
            records = list(compiled.iter_unpack(buf))
        h.mix_u64(len(records))
        for record in records:
            _hash_format_values(h, kinds, record)
        return h.digest()

    raise ValueError(f"unknown category {category!r}")


def _validate_writer(workload: W.Workload, values: list[Any]) -> tuple[int, int]:
    h = Checksum()
    if workload.op == W.W_SCALAR:
        compiled = _struct_for(workload.endian, workload.type_code)
        width = W.CODE_TYPE_WIDTH[workload.type_code]
        buf = bytearray(width * workload.count)
        position = 0
        for _ in range(workload.count):
            compiled.pack_into(buf, position, values[0])
            position += width
        h.mix_bytes(buf)
        return h.digest()
    if workload.op == W.W_MIXED:
        ops = _field_ops(workload.endian, workload.field_types, values)
        record_size = W.typed_record_size(workload.field_types)
        buf = bytearray(record_size * workload.count)
        position = 0
        for _ in range(workload.count):
            for compiled, _, offset, value in ops:
                compiled.pack_into(buf, position + offset, value)
            position += record_size
        h.mix_bytes(buf)
        return h.digest()
    if workload.op == W.W_BULK:
        payload = workload.payload
        buf = bytearray(len(payload) * workload.count)
        position = 0
        for _ in range(workload.count):
            buf[position : position + len(payload)] = payload
            position += len(payload)
        h.mix_bytes(buf)
        return h.digest()
    if workload.op == W.W_ZEROS:
        zeros = bytes(workload.param)
        buf = bytearray(workload.param * workload.count)
        position = 0
        for _ in range(workload.count):
            buf[position : position + workload.param] = zeros
            position += workload.param
        h.mix_bytes(buf)
        return h.digest()
    if workload.op in (W.W_CONSTRUCT_DEFAULT, W.W_CONSTRUCT_CAP):
        ops = _field_ops(workload.endian, workload.field_types, values)
        record_size = W.typed_record_size(workload.field_types)
        if workload.op == W.W_CONSTRUCT_DEFAULT:
            buf = bytearray()
            for compiled, _, _, value in ops:
                buf.extend(compiled.pack(value))
        else:
            buf = bytearray(record_size)
            for compiled, _, offset, value in ops:
                compiled.pack_into(buf, offset, value)
        h.mix_bytes(buf)
        return h.digest()
    raise ValueError(f"unknown writer op {workload.op}")


def _validate_reader(workload: W.Workload, values: list[Any]) -> tuple[int, int]:
    h = Checksum()
    if workload.op == W.R_SCALAR:
        full = workload.buffer * workload.count
        compiled = _struct_for(workload.endian, workload.type_code)
        kind = W.CODE_TYPE_KIND[workload.type_code]
        width = W.CODE_TYPE_WIDTH[workload.type_code]
        position = 0
        for _ in range(workload.count):
            value = compiled.unpack_from(full, position)[0]
            _hash_typed_value(h, kind, value)
            position += width
        return h.digest()
    if workload.op == W.R_MIXED:
        full = workload.buffer * workload.count
        ops = _field_ops(workload.endian, workload.field_types, values)
        record_size = W.typed_record_size(workload.field_types)
        position = 0
        for _ in range(workload.count):
            for code, (compiled, _, offset, _) in zip(workload.field_types, ops, strict=True):
                value = compiled.unpack_from(full, position + offset)[0]
                _hash_typed_value(h, W.CODE_TYPE_KIND[code], value)
            position += record_size
        return h.digest()
    if workload.op == W.R_CURSOR:
        length = len(workload.buffer)
        mid = length // 2
        position = 0
        acc = 0
        for _ in range(workload.count):
            if mid < 0 or mid > length:
                raise IndexError("seek out of range")
            position = mid
            acc += length - position
            position = length
            if position == length:
                acc += 1
            position = 0
            acc += length - position
        h.mix_u64(acc)
        return h.digest()
    if workload.op == W.R_REMAINING:
        length = len(workload.buffer)
        position = 0
        acc = 0
        for _ in range(workload.count):
            acc += length - position
            if position == length:
                acc += 1
        h.mix_u64(acc)
        return h.digest()
    raise ValueError(f"unknown reader op {workload.op}")


# ---------------------------------------------------------------------------
# Timing
# ---------------------------------------------------------------------------


def _observe_bytes(data: bytes | bytearray) -> int:
    if len(data) == 0:
        return 0
    return len(data) + data[0] + data[-1]


def _time_scalar_write(workload: W.Workload, values: list[Any]) -> tuple[int, list[int]]:
    reps = workload.reps
    samples: list[int] = []
    guard = 0
    if workload.type_code != 0:
        width = W.CODE_TYPE_WIDTH[workload.type_code]
        # Write each repetition to its own slot so the store is not loop-invariant.
        buf = bytearray(width * reps)
        pack_into = _struct_for(workload.endian, workload.type_code).pack_into
        value = values[0]
        for _ in range(WARMUPS):
            position = 0
            for _ in range(reps):
                pack_into(buf, position, value)
                position += width
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            position = 0
            for _ in range(reps):
                pack_into(buf, position, value)
                acc += buf[position] + buf[position + width - 1]
                position += width
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    ops = _field_ops(workload.endian, workload.field_types, values)
    record_size = W.typed_record_size(workload.field_types)
    buf = bytearray(record_size * reps)
    for _ in range(WARMUPS):
        position = 0
        for _ in range(reps):
            for compiled, _, offset, value in ops:
                compiled.pack_into(buf, position + offset, value)
            position += record_size
    for _ in range(SAMPLES):
        start = time.perf_counter_ns()
        acc = 0
        position = 0
        for _ in range(reps):
            for compiled, _, offset, value in ops:
                compiled.pack_into(buf, position + offset, value)
            acc += buf[position] + buf[position + record_size - 1]
            position += record_size
        samples.append(time.perf_counter_ns() - start)
        guard += acc
    return guard, samples


def _time_scalar_read(workload: W.Workload, values: list[Any]) -> tuple[int, list[int]]:
    reps = workload.reps
    samples: list[int] = []
    guard = 0
    if workload.type_code != 0:
        width = W.CODE_TYPE_WIDTH[workload.type_code]
        # Read each repetition from its own slot so the load is not loop-invariant.
        buf = workload.buffer * reps
        unpack_from = _struct_for(workload.endian, workload.type_code).unpack_from
        for _ in range(WARMUPS):
            position = 0
            for _ in range(reps):
                _ = unpack_from(buf, position)[0]
                position += width
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            position = 0
            for _ in range(reps):
                value = unpack_from(buf, position)[0]
                acc += int(value) & 0xFF
                position += width
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    record_size = W.typed_record_size(workload.field_types)
    buf = workload.buffer * reps
    ops = _field_ops(workload.endian, workload.field_types, values)
    for _ in range(WARMUPS):
        position = 0
        for _ in range(reps):
            for compiled, _, offset, _ in ops:
                _ = compiled.unpack_from(buf, position + offset)[0]
            position += record_size
    for _ in range(SAMPLES):
        start = time.perf_counter_ns()
        acc = 0
        position = 0
        for _ in range(reps):
            for compiled, _, offset, _ in ops:
                value = compiled.unpack_from(buf, position + offset)[0]
                acc += int(value) & 0xFF
            position += record_size
        samples.append(time.perf_counter_ns() - start)
        guard += acc
    return guard, samples


def _time_writer(workload: W.Workload, values: list[Any]) -> tuple[int, list[int]]:
    reps = workload.reps
    samples: list[int] = []
    guard = 0
    if workload.op == W.W_SCALAR:
        width = W.CODE_TYPE_WIDTH[workload.type_code]
        buf = bytearray(width * workload.count)
        pack_into = _struct_for(workload.endian, workload.type_code).pack_into
        value = values[0]
        count = workload.count
        for _ in range(WARMUPS):
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    pack_into(buf, position, value)
                    position += width
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    pack_into(buf, position, value)
                    position += width
                acc += _observe_bytes(buf)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if workload.op == W.W_MIXED:
        ops = _field_ops(workload.endian, workload.field_types, values)
        record_size = W.typed_record_size(workload.field_types)
        count = workload.count
        buf = bytearray(record_size * count)
        for _ in range(WARMUPS):
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    for compiled, _, offset, value in ops:
                        compiled.pack_into(buf, position + offset, value)
                    position += record_size
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    for compiled, _, offset, value in ops:
                        compiled.pack_into(buf, position + offset, value)
                    position += record_size
                acc += _observe_bytes(buf)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if workload.op == W.W_BULK:
        payload = workload.payload
        count = workload.count
        payload_len = len(payload)
        buf = bytearray(payload_len * count)
        for _ in range(WARMUPS):
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    buf[position : position + payload_len] = payload
                    position += payload_len
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    buf[position : position + payload_len] = payload
                    position += payload_len
                acc += _observe_bytes(buf)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if workload.op == W.W_ZEROS:
        zeros = bytes(workload.param)
        count = workload.count
        param = workload.param
        buf = bytearray(param * count)
        for _ in range(WARMUPS):
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    buf[position : position + param] = zeros
                    position += param
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    buf[position : position + param] = zeros
                    position += param
                acc += _observe_bytes(buf)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if workload.op in (W.W_CONSTRUCT_DEFAULT, W.W_CONSTRUCT_CAP):
        ops = _field_ops(workload.endian, workload.field_types, values)
        record_size = W.typed_record_size(workload.field_types)
        if workload.op == W.W_CONSTRUCT_DEFAULT:
            packers = [(compiled.pack, value) for compiled, _, _, value in ops]
            for _ in range(WARMUPS):
                for _ in range(reps):
                    buf = bytearray()
                    for pack, value in packers:
                        buf.extend(pack(value))
            for _ in range(SAMPLES):
                start = time.perf_counter_ns()
                acc = 0
                for _ in range(reps):
                    buf = bytearray()
                    for pack, value in packers:
                        buf.extend(pack(value))
                    acc += _observe_bytes(buf)
                samples.append(time.perf_counter_ns() - start)
                guard += acc
            return guard, samples
        for _ in range(WARMUPS):
            for _ in range(reps):
                buf = bytearray(record_size)
                for compiled, _, offset, value in ops:
                    compiled.pack_into(buf, offset, value)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                buf = bytearray(record_size)
                for compiled, _, offset, value in ops:
                    compiled.pack_into(buf, offset, value)
                acc += _observe_bytes(buf)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    raise ValueError(f"unknown writer op {workload.op}")


def _time_reader(workload: W.Workload, values: list[Any]) -> tuple[int, list[int]]:
    reps = workload.reps
    samples: list[int] = []
    guard = 0
    if workload.op == W.R_SCALAR:
        full = workload.buffer * workload.count
        compiled = _struct_for(workload.endian, workload.type_code)
        unpack_from = compiled.unpack_from
        width = W.CODE_TYPE_WIDTH[workload.type_code]
        count = workload.count
        for _ in range(WARMUPS):
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    _ = unpack_from(full, position)[0]
                    position += width
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    value = unpack_from(full, position)[0]
                    position += width
                    acc += int(value) & 0xFF
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if workload.op == W.R_MIXED:
        full = workload.buffer * workload.count
        ops = _field_ops(workload.endian, workload.field_types, values)
        record_size = W.typed_record_size(workload.field_types)
        count = workload.count
        for _ in range(WARMUPS):
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    for compiled, _, offset, _ in ops:
                        _ = compiled.unpack_from(full, position + offset)[0]
                    position += record_size
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                position = 0
                for _ in range(count):
                    for compiled, _, offset, _ in ops:
                        value = compiled.unpack_from(full, position + offset)[0]
                        acc += int(value) & 0xFF
                    position += record_size
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if workload.op == W.R_CURSOR:
        length = len(workload.buffer)
        mid = length // 2
        count = workload.count
        for _ in range(WARMUPS):
            for _ in range(reps):
                position = 0
                acc = 0
                for _ in range(count):
                    if mid < 0 or mid > length:
                        raise IndexError("seek out of range")
                    position = mid
                    acc += length - position
                    position = length
                    if position == length:
                        acc += 1
                    position = 0
                    acc += length - position
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                position = 0
                inner = 0
                for _ in range(count):
                    if mid < 0 or mid > length:
                        raise IndexError("seek out of range")
                    position = mid
                    inner += length - position
                    position = length
                    if position == length:
                        inner += 1
                    position = 0
                    inner += length - position
                acc += inner & 0xFF
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if workload.op == W.R_REMAINING:
        length = len(workload.buffer)
        count = workload.count
        for _ in range(WARMUPS):
            position = 0
            for _ in range(reps):
                inner = 0
                for _ in range(count):
                    if position < 0 or position > length:
                        raise IndexError("seek out of range")
                    inner += length - position
                    if position == length:
                        inner += 1
                    position += 1
                    if position > length:
                        position = 0
        for _ in range(SAMPLES):
            position = 0
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                inner = 0
                for _ in range(count):
                    if position < 0 or position > length:
                        raise IndexError("seek out of range")
                    inner += length - position
                    if position == length:
                        inner += 1
                    position += 1
                    if position > length:
                        position = 0
                acc += inner & 0xFF
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    raise ValueError(f"unknown reader op {workload.op}")


def _time_format(workload: W.Workload, values: list[Any]) -> tuple[int, list[int]]:
    category = workload.category
    reps = workload.reps
    count = workload.count
    samples: list[int] = []
    guard = 0
    if category == "calcsize":
        fmt = workload.format
        for _ in range(WARMUPS):
            for _ in range(reps):
                _ = struct.calcsize(fmt)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                acc += struct.calcsize(fmt) & 0xFFFF
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if category == "format_construct":
        fmt = workload.format
        for _ in range(WARMUPS):
            for _ in range(reps):
                _ = struct.Struct(fmt)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                compiled = struct.Struct(fmt)
                acc += compiled.size & 0xFFFF
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if category in ("module_pack", "format_pack"):
        if category == "module_pack":
            pack = struct.pack
            args: tuple[Any, ...] = (workload.format, *values)
        else:
            pack = struct.Struct(workload.format).pack
            args = tuple(values)
        for _ in range(WARMUPS):
            for _ in range(reps):
                for _ in range(count):
                    _ = pack(*args)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                for _ in range(count):
                    out = pack(*args)
                    acc += _observe_bytes(out)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if category in ("module_unpack", "format_unpack"):
        if category == "module_unpack":
            unpack = struct.unpack
            args = (workload.format, workload.buffer)
        else:
            unpack = struct.Struct(workload.format).unpack
            args = (workload.buffer,)
        for _ in range(WARMUPS):
            for _ in range(reps):
                for _ in range(count):
                    _ = unpack(*args)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                for _ in range(count):
                    out = unpack(*args)
                    acc += len(out)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if category in ("module_pack_into", "format_pack_into"):
        fmt = workload.format
        record_size = struct.calcsize(fmt)
        total = workload.offset + count * record_size
        buf = bytearray([0xAA]) * total
        if category == "module_pack_into":
            for _ in range(WARMUPS):
                for _ in range(reps):
                    for index in range(count):
                        position = workload.offset + index * record_size
                        struct.pack_into(fmt, buf, position, *values)
            for _ in range(SAMPLES):
                start = time.perf_counter_ns()
                acc = 0
                for _ in range(reps):
                    for index in range(count):
                        position = workload.offset + index * record_size
                        struct.pack_into(fmt, buf, position, *values)
                    acc += buf[workload.offset] + buf[workload.offset + count * record_size - 1]
                samples.append(time.perf_counter_ns() - start)
                guard += acc
            return guard, samples
        compiled = struct.Struct(fmt)
        for _ in range(WARMUPS):
            for _ in range(reps):
                for index in range(count):
                    position = workload.offset + index * record_size
                    compiled.pack_into(buf, position, *values)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                for index in range(count):
                    position = workload.offset + index * record_size
                    compiled.pack_into(buf, position, *values)
                acc += buf[workload.offset]
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if category in ("module_unpack_from", "format_unpack_from"):
        fmt = workload.format
        record_size = struct.calcsize(fmt)
        buf = b"\x00" * workload.offset + workload.buffer * count
        if category == "module_unpack_from":
            for _ in range(WARMUPS):
                for _ in range(reps):
                    for index in range(count):
                        position = workload.offset + index * record_size
                        _ = struct.unpack_from(fmt, buf, position)
            for _ in range(SAMPLES):
                start = time.perf_counter_ns()
                acc = 0
                for _ in range(reps):
                    for index in range(count):
                        position = workload.offset + index * record_size
                        out = struct.unpack_from(fmt, buf, position)
                        acc += len(out)
                samples.append(time.perf_counter_ns() - start)
                guard += acc
            return guard, samples
        compiled = struct.Struct(fmt)
        for _ in range(WARMUPS):
            for _ in range(reps):
                for index in range(count):
                    position = workload.offset + index * record_size
                    _ = compiled.unpack_from(buf, position)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                for index in range(count):
                    position = workload.offset + index * record_size
                    out = compiled.unpack_from(buf, position)
                    acc += len(out)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    if category in ("module_iter_unpack", "format_iter_unpack"):
        fmt = workload.format
        buf = workload.buffer * count
        if category == "module_iter_unpack":
            iter_fn = struct.iter_unpack
            args = (fmt, buf)
        else:
            iter_fn = struct.Struct(fmt).iter_unpack
            args = (buf,)
        for _ in range(WARMUPS):
            for _ in range(reps):
                records = list(iter_fn(*args))
                _ = len(records)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                records = list(iter_fn(*args))
                acc += len(records)
            samples.append(time.perf_counter_ns() - start)
            guard += acc
        return guard, samples
    raise ValueError(f"unknown format category {category!r}")


def time_workload(workload: W.Workload) -> tuple[int, list[int]]:
    values = _py_values(workload)
    if workload.category in ("scalar_write", "scalar_read"):
        if workload.category == "scalar_write":
            return _time_scalar_write(workload, values)
        return _time_scalar_read(workload, values)
    if workload.category == "writer":
        return _time_writer(workload, values)
    if workload.category == "reader":
        return _time_reader(workload, values)
    return _time_format(workload, values)


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        print(
            f"benchmark driver requires CPython 3.12.3, got {sys.version}",
            file=sys.stderr,
        )
        return 2
    if len(sys.argv) not in (2, 3):
        print(
            "usage: benchmark_struct.py <dataset.bin> [--validate]",
            file=sys.stderr,
        )
        return 2
    validate_only = len(sys.argv) == 3 and sys.argv[2] == "--validate"
    if len(sys.argv) == 3 and not validate_only:
        print(f"unknown option: {sys.argv[2]}", file=sys.stderr)
        return 2
    workloads = W.read_dataset(Path(sys.argv[1]))
    print("IMPL python", flush=True)
    print("VERSION 3.12.3", flush=True)
    for workload in workloads:
        if validate_only:
            h1, h2 = validate_workload(workload)
            print(f"VALIDATE {workload.id} {h1} {h2}", flush=True)
        else:
            guard, samples = time_workload(workload)
            joined = " ".join(str(sample) for sample in samples)
            print(
                f"WORKLOAD {workload.id} {guard} {len(samples)} {joined}",
                flush=True,
            )
    print("END", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
