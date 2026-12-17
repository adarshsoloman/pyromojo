"""Deterministic benchmark workloads and the shared binary dataset format.

This module is the single source of truth for benchmark inputs. The orchestrator
builds the workloads once, serializes them to a dataset file, and both timing
drivers (Mojo and CPython 3.12.3) read the same dataset. Inputs are fully
deterministic; no generation happens in timed regions.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DATASET_MAGIC = b"PMSBEN01"

KIND_INT = 0
KIND_UINT = 1
KIND_FLOAT = 2
KIND_BOOL = 3
KIND_BYTES = 4

CATEGORY_CODES = {
    "scalar_write": 1,
    "scalar_read": 2,
    "writer": 3,
    "reader": 4,
    "calcsize": 5,
    "format_construct": 6,
    "module_pack": 7,
    "module_unpack": 8,
    "format_pack": 9,
    "format_unpack": 10,
    "module_pack_into": 11,
    "format_pack_into": 12,
    "module_unpack_from": 13,
    "format_unpack_from": 14,
    "module_iter_unpack": 15,
    "format_iter_unpack": 16,
}
CODE_CATEGORIES = {code: name for name, code in CATEGORY_CODES.items()}

TYPE_CODES = {
    "u8": 1,
    "u16": 2,
    "u32": 3,
    "u64": 4,
    "i8": 5,
    "i16": 6,
    "i32": 7,
    "i64": 8,
    "f16": 9,
    "f32": 10,
    "f64": 11,
    "bool": 12,
}
CODE_TYPES = {code: name for name, code in TYPE_CODES.items()}

TYPE_STRUCT = {
    "u8": "B",
    "u16": "H",
    "u32": "I",
    "u64": "Q",
    "i8": "b",
    "i16": "h",
    "i32": "i",
    "i64": "q",
    "f16": "e",
    "f32": "f",
    "f64": "d",
    "bool": "?",
}
CODE_TYPE_STRUCT = {TYPE_CODES[name]: code for name, code in TYPE_STRUCT.items()}

TYPE_WIDTH = {
    "u8": 1,
    "u16": 2,
    "u32": 4,
    "u64": 8,
    "i8": 1,
    "i16": 2,
    "i32": 4,
    "i64": 8,
    "f16": 2,
    "f32": 4,
    "f64": 8,
    "bool": 1,
}
CODE_TYPE_WIDTH = {TYPE_CODES[name]: width for name, width in TYPE_WIDTH.items()}

TYPE_KIND = {
    "u8": KIND_UINT,
    "u16": KIND_UINT,
    "u32": KIND_UINT,
    "u64": KIND_UINT,
    "i8": KIND_INT,
    "i16": KIND_INT,
    "i32": KIND_INT,
    "i64": KIND_INT,
    "f16": KIND_FLOAT,
    "f32": KIND_FLOAT,
    "f64": KIND_FLOAT,
    "bool": KIND_BOOL,
}
CODE_TYPE_KIND = {TYPE_CODES[name]: kind for name, kind in TYPE_KIND.items()}

# Writer / reader variant codes.
W_SCALAR = 1
W_MIXED = 2
W_BULK = 3
W_ZEROS = 4
W_CONSTRUCT_DEFAULT = 5
W_CONSTRUCT_CAP = 6

R_SCALAR = 1
R_MIXED = 2
R_CURSOR = 3
R_REMAINING = 4

UINT64_MASK = (1 << 64) - 1

SENSOR_FORMAT = ">QffffB"
SENSOR_VALUES_SPEC = (
    ("uint", 1700000000000),
    ("float", 21.5),
    ("float", 7.8),
    ("float", 34.2),
    ("float", 3.7),
    ("uint", 1),
)
SENSOR_FIELD_TYPES = bytes(
    [
        TYPE_CODES["u64"],
        TYPE_CODES["f32"],
        TYPE_CODES["f32"],
        TYPE_CODES["f32"],
        TYPE_CODES["f32"],
        TYPE_CODES["u8"],
    ]
)

TELEMETRY_FORMAT = ">QhHff4s3p?xI"
TELEMETRY_VALUES_SPEC = (
    ("uint", 1700000000123),
    ("int", -7),
    ("uint", 42),
    ("float", 23.5),
    ("float", 7.6),
    ("bytes", b"dev1"),
    ("bytes", b"ok"),
    ("bool", True),
    ("uint", 99),
)

LARGE_RECORD_FORMAT = ">32d"
LARGE_RECORD_VALUES_SPEC = tuple(("float", -16.0 + index * 1.25) for index in range(32))

ALL_WIDTHS_FORMAT = ">bBhHiIlLqQefd"
ALL_WIDTHS_VALUES_SPEC = (
    ("int", -5),
    ("uint", 200),
    ("int", -1234),
    ("uint", 54321),
    ("int", -1234567),
    ("uint", 4000000000),
    ("int", -987654),
    ("uint", 3000000000),
    ("int", -(1 << 40)),
    ("uint", 1 << 60),
    ("float", 1.5),
    ("float", -2.25),
    ("float", 3.125),
)


@dataclass
class Value:
    kind: str
    value: Any


def v_int(value: int) -> Value:
    return Value("int", int(value))


def v_uint(value: int) -> Value:
    return Value("uint", int(value))


def v_float(value: float) -> Value:
    return Value("float", float(value))


def v_bool(value: bool) -> Value:
    return Value("bool", bool(value))


def v_bytes(value: bytes) -> Value:
    return Value("bytes", bytes(value))


def _spec_values(spec: tuple[tuple[str, Any], ...]) -> list[Value]:
    result: list[Value] = []
    for kind, value in spec:
        if kind == "int":
            result.append(v_int(value))
        elif kind == "uint":
            result.append(v_uint(value))
        elif kind == "float":
            result.append(v_float(value))
        elif kind == "bool":
            result.append(v_bool(value))
        elif kind == "bytes":
            result.append(v_bytes(value))
        else:
            raise ValueError(f"unknown value kind {kind!r}")
    return result


def to_python_value(value: Value) -> Any:
    if value.kind in {"int", "uint"}:
        return int(value.value)
    if value.kind == "float":
        return float(value.value)
    if value.kind == "bool":
        return bool(value.value)
    if value.kind == "bytes":
        return bytes(value.value)
    raise ValueError(f"unknown value kind {value.kind!r}")


def typed_format_string(endian: int, field_types: bytes) -> str:
    prefix = "<" if endian == 0 else ">"
    return prefix + "".join(CODE_TYPE_STRUCT[code] for code in field_types)


def typed_record_size(field_types: bytes) -> int:
    return sum(CODE_TYPE_WIDTH[code] for code in field_types)


def typed_struct_bytes(endian: int, field_types: bytes, values: list[Value]) -> bytes:
    if len(field_types) != len(values):
        raise ValueError("field_types/value count mismatch")
    pieces: list[bytes] = []
    prefix = "<" if endian == 0 else ">"
    for code, value in zip(field_types, values, strict=True):
        pieces.append(struct.pack(prefix + CODE_TYPE_STRUCT[code], to_python_value(value)))
    return b"".join(pieces)


def pack_format_bytes(format_string: str, values: list[Value]) -> bytes:
    return struct.pack(format_string, *(to_python_value(value) for value in values))


def format_value_kinds(format_string: str) -> list[int]:
    """Return canonical value kind codes for a supported struct format."""
    if format_string == "" or all(ch in " \t\n\r\v\f" for ch in format_string):
        return []
    if len(format_string) < 2 or format_string[0] not in "=<>!":
        raise ValueError(f"unsupported format for benchmark kinds: {format_string!r}")
    kinds: list[int] = []
    position = 1
    length = len(format_string)
    while position < length:
        while position < length and format_string[position] in " \t\n\r\v\f":
            position += 1
        if position >= length:
            break
        start = position
        while position < length and "0" <= format_string[position] <= "9":
            position += 1
        count = int(format_string[start:position]) if position > start else 1
        if position >= length:
            raise ValueError(f"repeat count without code in {format_string!r}")
        code = format_string[position]
        position += 1
        if code == "x":
            continue
        if code in "sp":
            kinds.append(KIND_BYTES)
            continue
        if code in ("b", "h", "i", "l", "q"):
            kind = KIND_INT
        elif code in ("B", "H", "I", "L", "Q"):
            kind = KIND_UINT
        elif code in ("e", "f", "d"):
            kind = KIND_FLOAT
        elif code == "?":
            kind = KIND_BOOL
        elif code == "c":
            kind = KIND_BYTES
        else:
            raise ValueError(f"unsupported code {code!r} in {format_string!r}")
        kinds.extend([kind] * count)
    return kinds


@dataclass
class Workload:
    id: str
    category: str
    group: str
    size_label: str
    op: int = 0
    type_code: int = 0
    endian: int = 0
    format: str = ""
    count: int = 1
    reps: int = 1
    offset: int = 0
    param: int = 0
    buffer: bytes = b""
    payload: bytes = b""
    field_types: bytes = b""
    values: list[Value] = field(default_factory=list)


def _add(
    workloads: list[Workload],
    identifier: str,
    category: str,
    group: str,
    size_label: str,
    *,
    op: int = 0,
    type_code: int = 0,
    endian: int = 0,
    format_string: str = "",
    count: int = 1,
    reps: int = 1,
    offset: int = 0,
    param: int = 0,
    buffer: bytes = b"",
    payload: bytes = b"",
    field_types: bytes = b"",
    values: list[Value] | None = None,
) -> None:
    workloads.append(
        Workload(
            id=identifier,
            category=category,
            group=group,
            size_label=size_label,
            op=op,
            type_code=type_code,
            endian=endian,
            format=format_string,
            count=count,
            reps=reps,
            offset=offset,
            param=param,
            buffer=buffer,
            payload=payload,
            field_types=field_types,
            values=list(values or []),
        )
    )


def _typed_cycle(field_types: bytes, seed: int) -> list[Value]:
    values: list[Value] = []
    for index, code in enumerate(field_types):
        name = CODE_TYPES[code]
        value_seed = (seed + index * 37) % 97
        if name in {"u8", "u16", "u32", "u64"}:
            maximum = {
                "u8": 200,
                "u16": 50000,
                "u32": 1000000,
                "u64": 1000000000000,
            }[name]
            values.append(v_uint((value_seed * 7919) % maximum))
        elif name in {"i8", "i16", "i32", "i64"}:
            limit = {
                "i8": 100,
                "i16": 30000,
                "i32": 1000000,
                "i64": 1000000000000,
            }[name]
            magnitude = (value_seed * 104729) % limit
            values.append(v_int(magnitude if index % 2 == 0 else -magnitude))
        elif name in {"f16", "f32", "f64"}:
            values.append(v_float(round(-20.0 + value_seed * 0.25, 4)))
        else:
            values.append(v_bool(value_seed % 2 == 0))
    return values


def _format_workloads(workloads: list[Workload]) -> None:
    sensor_values = _spec_values(SENSOR_VALUES_SPEC)
    telemetry_values = _spec_values(TELEMETRY_VALUES_SPEC)
    large_values = _spec_values(LARGE_RECORD_VALUES_SPEC)
    all_widths_values = _spec_values(ALL_WIDTHS_VALUES_SPEC)
    records = [
        ("sensor", SENSOR_FORMAT, sensor_values, (100, 10000, 100000)),
        ("telemetry", TELEMETRY_FORMAT, telemetry_values, (10000,)),
        ("large-record", LARGE_RECORD_FORMAT, large_values, (10000,)),
        ("all-widths", ALL_WIDTHS_FORMAT, all_widths_values, (100,)),
    ]
    size_labels = {100: "small", 10000: "medium", 100000: "large"}

    for name, format_string, values, counts in records:
        base_buffer = pack_format_bytes(format_string, values)
        for count in counts:
            label = size_labels[count]
            reps = max(1, 5000 // count)
            for category in (
                "module_pack",
                "format_pack",
                "module_unpack",
                "format_unpack",
            ):
                op_label = category.replace("_", "-")
                buffer = base_buffer if "unpack" in category else b""
                _add(
                    workloads,
                    f"record-{name}-{op_label}-{label}",
                    category,
                    "records",
                    label,
                    format_string=format_string,
                    count=count,
                    reps=reps,
                    buffer=buffer,
                    values=values,
                )
        if name != "sensor":
            continue
        for count in counts:
            label = size_labels[count]
            reps = max(1, 5000 // count)
            for category in (
                "module_pack_into",
                "format_pack_into",
                "module_unpack_from",
                "format_unpack_from",
            ):
                op_label = category.replace("_", "-")
                _add(
                    workloads,
                    f"record-{name}-{op_label}-{label}",
                    category,
                    "buffers",
                    label,
                    format_string=format_string,
                    count=count,
                    reps=reps,
                    offset=8,
                    buffer=base_buffer if "unpack" in category else b"",
                    values=values,
                )
        for count in counts:
            label = size_labels[count]
            reps = max(1, 2000 // count)
            for category in ("module_iter_unpack", "format_iter_unpack"):
                op_label = category.replace("_", "-")
                _add(
                    workloads,
                    f"record-{name}-{op_label}-{label}",
                    category,
                    "iteration",
                    label,
                    format_string=format_string,
                    count=count,
                    reps=reps,
                    buffer=base_buffer,
                    values=values,
                )

    for name, format_string, values in (
        ("sensor", SENSOR_FORMAT, sensor_values),
        ("telemetry", TELEMETRY_FORMAT, telemetry_values),
        ("large-record", LARGE_RECORD_FORMAT, large_values),
    ):
        _add(
            workloads,
            f"calcsize-{name}",
            "calcsize",
            "parsing",
            "small",
            format_string=format_string,
            count=1,
            reps=2000,
        )
        _add(
            workloads,
            f"format-construct-{name}",
            "format_construct",
            "parsing",
            "small",
            format_string=format_string,
            count=1,
            reps=2000,
            values=values,
        )

    string_cases = [
        ("fixed", ">4s", [v_bytes(b"abcd")], 1000, 10),
        ("large", ">4096s", [v_bytes(bytes(i % 251 for i in range(4096)))], 100, 2),
        ("pascal", ">8p", [v_bytes(b"lab-01")], 1000, 10),
        ("chars", ">3c", [v_bytes(b"A"), v_bytes(b"B"), v_bytes(b"C")], 1000, 10),
        ("padding", ">x3xi2h", [v_int(-2), v_int(3), v_int(-4)], 1000, 10),
        (
            "mixed",
            ">2h4s3p?xI",
            [
                v_int(-2),
                v_int(300),
                v_bytes(b"abcd"),
                v_bytes(b"ok"),
                v_bool(True),
                v_uint(12345),
            ],
            1000,
            10,
        ),
    ]
    for name, format_string, values, count, reps in string_cases:
        base_buffer = pack_format_bytes(format_string, values)
        label = "large" if name == "large" else "small"
        _add(
            workloads,
            f"strings-{name}-pack",
            "format_pack",
            "strings",
            label,
            format_string=format_string,
            count=count,
            reps=reps,
            values=values,
        )
        _add(
            workloads,
            f"strings-{name}-unpack",
            "format_unpack",
            "strings",
            label,
            format_string=format_string,
            count=count,
            reps=reps,
            buffer=base_buffer,
            values=values,
        )


def _scalar_workloads(workloads: list[Workload]) -> None:
    scalar_values = {
        "u8": v_uint(0xAB),
        "u16": v_uint(0x1234),
        "u32": v_uint(0x11223344),
        "u64": v_uint(0x0123456789ABCDEF),
        "i8": v_int(-42),
        "i16": v_int(-12345),
        "i32": v_int(-123456789),
        "i64": v_int(-(1 << 40)),
        "f16": v_float(1.5),
        "f32": v_float(-2.25),
        "f64": v_float(3.125),
        "bool": v_bool(True),
    }
    for name, value in scalar_values.items():
        code = TYPE_CODES[name]
        for endian, suffix in ((0, "little"), (1, "big")):
            base = typed_struct_bytes(endian, bytes([code]), [value])
            _add(
                workloads,
                f"scalar-write-{name}-{suffix}",
                "scalar_write",
                "scalar",
                "small",
                type_code=code,
                endian=endian,
                count=1,
                reps=10000,
                values=[value],
            )
            _add(
                workloads,
                f"scalar-read-{name}-{suffix}",
                "scalar_read",
                "scalar",
                "small",
                type_code=code,
                endian=endian,
                count=1,
                reps=10000,
                buffer=base,
                values=[value],
            )

    mixed_types = bytes(
        [
            TYPE_CODES["u8"],
            TYPE_CODES["i16"],
            TYPE_CODES["u32"],
            TYPE_CODES["f64"],
            TYPE_CODES["bool"],
        ]
    )
    mixed_values = [v_uint(7), v_int(-300), v_uint(987654), v_float(3.5), v_bool(True)]
    for endian, suffix in ((0, "little"), (1, "big")):
        base = typed_struct_bytes(endian, mixed_types, mixed_values)
        _add(
            workloads,
            f"scalar-write-mixed-{suffix}",
            "scalar_write",
            "scalar",
            "small",
            endian=endian,
            count=1,
            reps=5000,
            field_types=mixed_types,
            values=mixed_values,
        )
        _add(
            workloads,
            f"scalar-read-mixed-{suffix}",
            "scalar_read",
            "scalar",
            "small",
            endian=endian,
            count=1,
            reps=5000,
            buffer=base,
            field_types=mixed_types,
            values=mixed_values,
        )


def _writer_workloads(workloads: list[Workload]) -> None:
    sensor_values = _spec_values(SENSOR_VALUES_SPEC)
    for endian, suffix in ((0, "little"), (1, "big")):
        _add(
            workloads,
            f"writer-single-u32-{suffix}",
            "writer",
            "writer",
            "small",
            op=W_SCALAR,
            type_code=TYPE_CODES["u32"],
            endian=endian,
            count=1,
            reps=10000,
            values=[v_uint(0x11223344)],
        )
        _add(
            workloads,
            f"writer-repeated-u16-{suffix}",
            "writer",
            "writer",
            "small",
            op=W_SCALAR,
            type_code=TYPE_CODES["u16"],
            endian=endian,
            count=1000,
            reps=20,
            values=[v_uint(0x1234)],
        )
        _add(
            workloads,
            f"writer-mixed-sensor-{suffix}",
            "writer",
            "writer",
            "small",
            op=W_MIXED,
            endian=endian,
            count=1000,
            reps=10,
            field_types=SENSOR_FIELD_TYPES,
            values=sensor_values,
        )

    payload_1k = bytes((index * 17 + 3) % 256 for index in range(1024))
    payload_64k = bytes((index * 29 + 11) % 256 for index in range(65536))
    _add(
        workloads,
        "writer-bulk-bytes-1k",
        "writer",
        "writer",
        "medium",
        op=W_BULK,
        count=1000,
        reps=2,
        payload=payload_1k,
    )
    _add(
        workloads,
        "writer-bulk-bytes-64k",
        "writer",
        "writer",
        "large",
        op=W_BULK,
        count=16,
        reps=2,
        payload=payload_64k,
    )
    _add(
        workloads,
        "writer-zeros-1k",
        "writer",
        "writer",
        "medium",
        op=W_ZEROS,
        count=1000,
        reps=2,
        param=1024,
    )

    cycle_types = bytes(
        [
            TYPE_CODES["u8"],
            TYPE_CODES["u16"],
            TYPE_CODES["u32"],
            TYPE_CODES["u64"],
            TYPE_CODES["i8"],
            TYPE_CODES["i16"],
            TYPE_CODES["i32"],
            TYPE_CODES["i64"],
            TYPE_CODES["f16"],
            TYPE_CODES["f32"],
            TYPE_CODES["f64"],
            TYPE_CODES["bool"],
        ]
    )
    for name, field_count, reps in (
        ("small", 6, 500),
        ("medium", 24, 100),
        ("large", 96, 20),
    ):
        field_types = bytes(cycle_types[index % len(cycle_types)] for index in range(field_count))
        values = _typed_cycle(field_types, field_count)
        for op, mode in (
            (W_CONSTRUCT_DEFAULT, "default"),
            (W_CONSTRUCT_CAP, "cap"),
        ):
            _add(
                workloads,
                f"writer-construct-{name}-{mode}",
                "writer",
                "writer",
                name,
                op=op,
                endian=0,
                count=1,
                reps=reps,
                field_types=field_types,
                values=values,
            )


def _reader_workloads(workloads: list[Workload]) -> None:
    for endian, suffix in ((0, "little"), (1, "big")):
        scalar_bytes = typed_struct_bytes(endian, bytes([TYPE_CODES["u32"]]), [v_uint(0x11223344)])
        _add(
            workloads,
            f"reader-single-u32-{suffix}",
            "reader",
            "reader",
            "small",
            op=R_SCALAR,
            type_code=TYPE_CODES["u32"],
            endian=endian,
            count=1,
            reps=10000,
            buffer=scalar_bytes,
            values=[v_uint(0x11223344)],
        )
        repeated_bytes = typed_struct_bytes(endian, bytes([TYPE_CODES["u16"]]), [v_uint(0x1234)])
        _add(
            workloads,
            f"reader-repeated-u16-{suffix}",
            "reader",
            "reader",
            "small",
            op=R_SCALAR,
            type_code=TYPE_CODES["u16"],
            endian=endian,
            count=1000,
            reps=20,
            buffer=repeated_bytes,
            values=[v_uint(0x1234)],
        )

    sensor_values = _spec_values(SENSOR_VALUES_SPEC)
    for name, count, endian, reps, label in (
        ("small", 100, 0, 20, "small"),
        ("medium", 10000, 0, 1, "medium"),
        ("large", 100000, 0, 1, "large"),
        ("medium-big", 10000, 1, 1, "medium"),
    ):
        base = typed_struct_bytes(endian, SENSOR_FIELD_TYPES, sensor_values)
        _add(
            workloads,
            f"reader-mixed-sensor-{name}",
            "reader",
            "reader",
            label,
            op=R_MIXED,
            endian=endian,
            count=count,
            reps=reps,
            buffer=base,
            field_types=SENSOR_FIELD_TYPES,
            values=sensor_values,
        )

    cursor_buffer = bytes((index * 13 + 5) % 256 for index in range(256))
    _add(
        workloads,
        "reader-cursor-seek-reset",
        "reader",
        "reader",
        "small",
        op=R_CURSOR,
        count=1000,
        reps=20,
        buffer=cursor_buffer,
    )
    _add(
        workloads,
        "reader-remaining-end",
        "reader",
        "reader",
        "small",
        op=R_REMAINING,
        count=1000,
        reps=20,
        buffer=cursor_buffer,
    )


def build_workloads() -> list[Workload]:
    workloads: list[Workload] = []
    _scalar_workloads(workloads)
    _writer_workloads(workloads)
    _reader_workloads(workloads)
    _format_workloads(workloads)
    return workloads


# ---------------------------------------------------------------------------
# Binary dataset format (big-endian)
# ---------------------------------------------------------------------------


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _blob_text(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return _u32(len(encoded)) + encoded


def _blob_bytes(value: bytes) -> bytes:
    return _u32(len(value)) + value


def _encode_value(value: Value) -> bytes:
    if value.kind == "int":
        number = int(value.value)
        return bytes([KIND_INT]) + struct.pack(">Q", number & UINT64_MASK)
    if value.kind == "uint":
        number = int(value.value)
        if not 0 <= number <= UINT64_MASK:
            raise ValueError(f"uint value out of range: {number}")
        return bytes([KIND_UINT]) + struct.pack(">Q", number)
    if value.kind == "float":
        return bytes([KIND_FLOAT]) + struct.pack(">d", float(value.value))
    if value.kind == "bool":
        return bytes([KIND_BOOL, 1 if value.value else 0])
    if value.kind == "bytes":
        raw = bytes(value.value)
        return bytes([KIND_BYTES]) + _blob_bytes(raw)
    raise ValueError(f"unknown value kind: {value.kind!r}")


def _encode_values(values: list[Value]) -> bytes:
    return _u32(len(values)) + b"".join(_encode_value(value) for value in values)


def encode_workload(workload: Workload) -> bytes:
    body = bytearray()
    body += _blob_text(workload.id)
    body += bytes(
        [
            CATEGORY_CODES[workload.category],
            workload.op,
            workload.type_code,
            workload.endian,
        ]
    )
    body += _blob_text(workload.group)
    body += _blob_text(workload.size_label)
    body += _blob_text(workload.format)
    body += _i64(workload.count)
    body += _i64(workload.reps)
    body += _i64(workload.offset)
    body += _i64(workload.param)
    body += _blob_bytes(workload.buffer)
    body += _blob_bytes(workload.payload)
    body += _blob_bytes(workload.field_types)
    body += _encode_values(workload.values)
    return _u32(len(body)) + bytes(body)


def write_dataset(workloads: list[Workload], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = DATASET_MAGIC + b"".join(encode_workload(workload) for workload in workloads)
    path.write_bytes(data)


def _read_u32(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from(">I", data, offset)[0], offset + 4


def _read_i64(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from(">q", data, offset)[0], offset + 8


def _read_text(data: bytes, offset: int) -> tuple[str, int]:
    size, offset = _read_u32(data, offset)
    end = offset + size
    return data[offset:end].decode("utf-8"), end


def _read_bytes(data: bytes, offset: int) -> tuple[bytes, int]:
    size, offset = _read_u32(data, offset)
    end = offset + size
    return data[offset:end], end


def _decode_value(data: bytes, offset: int) -> tuple[Value, int]:
    tag = data[offset]
    offset += 1
    if tag == KIND_INT:
        bits = struct.unpack_from(">Q", data, offset)[0]
        offset += 8
        return Value("int", struct.unpack(">q", struct.pack(">Q", bits))[0]), offset
    if tag == KIND_UINT:
        value = struct.unpack_from(">Q", data, offset)[0]
        return Value("uint", value), offset + 8
    if tag == KIND_FLOAT:
        value = struct.unpack_from(">d", data, offset)[0]
        return Value("float", value), offset + 8
    if tag == KIND_BOOL:
        return Value("bool", data[offset] != 0), offset + 1
    if tag == KIND_BYTES:
        raw, offset = _read_bytes(data, offset)
        return Value("bytes", raw), offset
    raise ValueError(f"unknown value tag {tag}")


def _decode_values(data: bytes, offset: int) -> tuple[list[Value], int]:
    count, offset = _read_u32(data, offset)
    values: list[Value] = []
    for _ in range(count):
        value, offset = _decode_value(data, offset)
        values.append(value)
    return values, offset


def decode_workload(body: bytes) -> Workload:
    offset = 0
    identifier, offset = _read_text(body, offset)
    category = CODE_CATEGORIES[body[offset]]
    op = body[offset + 1]
    type_code = body[offset + 2]
    endian = body[offset + 3]
    offset += 4
    group, offset = _read_text(body, offset)
    size_label, offset = _read_text(body, offset)
    format_string, offset = _read_text(body, offset)
    count, offset = _read_i64(body, offset)
    reps, offset = _read_i64(body, offset)
    explicit_offset, offset = _read_i64(body, offset)
    param, offset = _read_i64(body, offset)
    buffer, offset = _read_bytes(body, offset)
    payload, offset = _read_bytes(body, offset)
    field_types, offset = _read_bytes(body, offset)
    values, offset = _decode_values(body, offset)
    if offset != len(body):
        raise ValueError(f"trailing bytes in workload {identifier!r}")
    return Workload(
        id=identifier,
        category=category,
        group=group,
        size_label=size_label,
        op=op,
        type_code=type_code,
        endian=endian,
        format=format_string,
        count=count,
        reps=reps,
        offset=explicit_offset,
        param=param,
        buffer=buffer,
        payload=payload,
        field_types=field_types,
        values=values,
    )


def read_dataset(path: Path) -> list[Workload]:
    data = path.read_bytes()
    if not data.startswith(DATASET_MAGIC):
        raise ValueError(f"{path}: bad dataset magic")
    offset = len(DATASET_MAGIC)
    workloads: list[Workload] = []
    while offset < len(data):
        size, offset = _read_u32(data, offset)
        body = data[offset : offset + size]
        offset += size
        workloads.append(decode_workload(body))
    return workloads


def units_per_call(workload: Workload) -> tuple[int, str]:
    """Return (units, unit_name) processed by one timed operation call."""
    category = workload.category
    if category == "scalar_write":
        return (1, "record") if workload.type_code == 0 else (1, "scalar")
    if category == "scalar_read":
        return (1, "record") if workload.type_code == 0 else (1, "scalar")
    if category == "writer":
        if workload.op == W_SCALAR:
            return workload.count, "scalar"
        if workload.op == W_MIXED:
            return workload.count, "record"
        if workload.op == W_BULK:
            return workload.count * len(workload.payload), "byte"
        if workload.op == W_ZEROS:
            return workload.count * workload.param, "byte"
        return 1, "record"
    if category == "reader":
        if workload.op == R_SCALAR:
            return workload.count, "scalar"
        if workload.op == R_MIXED:
            return workload.count, "record"
        return workload.count, "iteration"
    if category in {"calcsize", "format_construct"}:
        return 1, "parse"
    return workload.count, "record"
