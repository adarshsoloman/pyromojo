"""Deterministic CSV benchmark workloads and binary dataset codec.

The dataset is generated once by exact CPython 3.12.3 and consumed unchanged
by both the native Mojo and CPython benchmark drivers. Payloads are generated
deterministically from recorded seeds/profiles so every run is reproducible.
"""

from __future__ import annotations

import csv
import io
import random
import struct
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

MAGIC = b"PMC5SV01"

OP_PARSE = 1
OP_WRITE = 2

FLAG_HAS_QUOTE = 1
FLAG_HAS_ESCAPE = 2
FLAG_DOUBLEQUOTE = 4
FLAG_SKIPINITIALSPACE = 8
FLAG_STRICT = 16

DEFAULT_FIELD_SIZE_LIMIT = 131072

SCALING_ROWS = [10, 100, 1000, 10000, 50000, 100000, 250000, 500000, 1000000]

PARSE_SCALING_SEED = 0x5C510001
PARSE_PROFILE_SEED = 0x5C510002
WRITE_SCALING_SEED = 0x5C520001
WRITE_PROFILE_SEED = 0x5C520002


@dataclass(frozen=True)
class Dialect:
    delimiter: str = ","
    quotechar: str = '"'
    has_quotechar: bool = True
    escapechar: str = ""
    has_escapechar: bool = False
    doublequote: bool = True
    skipinitialspace: bool = False
    lineterminator: str = "\r\n"
    quoting: int = 0
    strict: bool = False
    field_size_limit: int = DEFAULT_FIELD_SIZE_LIMIT

    def flags(self) -> int:
        value = 0
        if self.has_quotechar:
            value |= FLAG_HAS_QUOTE
        if self.has_escapechar:
            value |= FLAG_HAS_ESCAPE
        if self.doublequote:
            value |= FLAG_DOUBLEQUOTE
        if self.skipinitialspace:
            value |= FLAG_SKIPINITIALSPACE
        if self.strict:
            value |= FLAG_STRICT
        return value

    def cp_kwargs(self) -> dict[str, Any]:
        return {
            "delimiter": self.delimiter,
            "quotechar": self.quotechar if self.has_quotechar else None,
            "escapechar": self.escapechar if self.has_escapechar else None,
            "doublequote": self.doublequote,
            "skipinitialspace": self.skipinitialspace,
            "lineterminator": self.lineterminator,
            "quoting": self.quoting,
            "strict": self.strict,
        }

    def is_default(self) -> bool:
        return self == Dialect()

    def options(self) -> dict[str, Any]:
        if self.is_default():
            return {}
        defaults = Dialect()
        result: dict[str, Any] = {}
        for name in (
            "delimiter",
            "quotechar",
            "has_quotechar",
            "escapechar",
            "has_escapechar",
            "doublequote",
            "skipinitialspace",
            "lineterminator",
            "quoting",
            "strict",
            "field_size_limit",
        ):
            value = getattr(self, name)
            if value != getattr(defaults, name):
                result[name] = value
        return result


@dataclass
class Workload:
    id: str
    profile: str
    operation: str
    op: int
    dialect: Dialect
    reps: int
    warmups: int
    samples: int
    payload_index: int = 0
    payload: bytes = b""
    row_count: int = 0
    seed: int = 0
    input_bytes: int = 0

    @property
    def payload_bytes(self) -> int:
        return len(self.payload)

    @property
    def flags(self) -> int:
        return self.dialect.flags()


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _enc_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return _u32(len(raw)) + raw


def _enc_dialect(dialect: Dialect) -> bytes:
    return (
        bytes([dialect.flags()])
        + _enc_string(dialect.delimiter)
        + _enc_string(dialect.quotechar)
        + _enc_string(dialect.escapechar)
        + _enc_string(dialect.lineterminator)
        + _i64(dialect.quoting)
        + _i64(dialect.field_size_limit)
    )


def _random_name(rng: random.Random) -> str:
    names = [
        "alpha",
        "beta",
        "gamma",
        "delta",
        "caf\u00e9",
        "\u6771\u4eac",
        "\U0001f600data",
        "e\u0301clair",
    ]
    return names[rng.randrange(len(names))]


def iter_rows(profile: str, count: int, seed: int) -> Iterator[list[str]]:
    """Yield deterministic logical rows for a workload profile."""
    rng = random.Random(seed)
    for i in range(count):
        if profile == "simple":
            yield [f"row{i}", f"alpha{i % 10}", f"beta{i % 7}", "gamma"]
        elif profile == "numeric":
            yield [
                str(i),
                f"{i}.25",
                f"{i % 1000}.5",
                f"{-i % 100000}.0",
                "1e-3",
                "42",
            ]
        elif profile == "wide":
            yield [f"c{j}_{i % 97}" for j in range(24)]
        elif profile == "narrow":
            yield [f"single_field_{i}_{rng.randrange(1000)}"]
        elif profile == "long":
            yield [
                f"long{i}_" + ("abcdefghij" * 20),
                f"second_field_{i}_" + ("0123456789" * 8),
            ]
        elif profile == "quoted":
            first = f"plain{i}"
            second = (
                f"value {i}, with comma"
                if i % 3 == 0
                else f'quote "q{i}" text'
                if i % 5 == 0
                else f'row {i} "quoted"'
            )
            third = f"line {i}\nsecond line" if i % 4 == 0 else f"tail {i}, value"
            yield [first, second, third]
        elif profile == "escaped":
            yield [
                f"path\\part{i}",
                f'a,b{i}"q',
                f"line{i}\nnext",
                f"plain{i}",
            ]
        elif profile == "embedded_newline":
            yield [
                f"start{i}",
                f"line one {i}\nline two {i}",
                f"crlf {i}\r\nnext {i}",
                f"end{i}",
            ]
        elif profile == "unicode":
            yield [
                f"caf\u00e9{i}",
                "\u6771\u4eac\u90fd" + str(i),
                "\U0001f600\U0001f680" + str(i),
                "e\u0301clair" + str(i),
            ]
        elif profile == "mixed":
            name = _random_name(rng)
            note = f"note{i}"
            if i % 17 == 0:
                note = f"comma {i}, value"
            elif i % 23 == 0:
                note = f'quote {i} "q"'
            elif i % 41 == 0:
                note = f"multi {i}\nsecond"
            elif i % 29 == 0:
                note = ""
            yield [str(i), name, note]
        elif profile == "semicolon":
            yield [f"row{i}", "alpha;beta" if i % 4 == 0 else f"value{i}", "tail"]
        elif profile == "unicode_delim":
            yield [
                f"\u03b1\u03b2{i}",
                f"\u6771\u4eac\u00a7{i}" if i % 5 == 0 else f"plain{i}",
                "\U0001f600",
            ]
        elif profile == "skipspace":
            yield [f"  a{i}", f"   b{i % 7}", "c", f" d{i}"]
        elif profile == "write_simple":
            yield [f"row{i}", f"value{i % 97}", f"text{i % 13}"]
        elif profile == "write_delimiters":
            yield [f"a,b{i}", f"row{i}", f"x,y,z{i % 11}"]
        elif profile == "write_quotes":
            yield [f'quote "q{i}"', f'row{i} "x"', f"a,b{i}"]
        elif profile == "write_newlines":
            yield [f"line one {i}\nline two", f"crlf {i}\r\nend", f"tail{i}"]
        elif profile == "write_unicode":
            yield [
                f"caf\u00e9{i}",
                "\u6771\u4eac\u90fd" + str(i),
                "\U0001f600\U0001f680" + str(i),
                "e\u0301" + str(i),
            ]
        elif profile == "write_empty":
            yield [
                "" if i % 2 == 0 else f"a{i}",
                "" if i % 3 == 0 else f"b{i}",
                "" if i % 5 == 0 else "c",
                "d" if i % 7 == 0 else "",
            ]
        elif profile == "write_wide":
            yield [f"field{j}_{i % 31}" for j in range(24)]
        elif profile == "write_tricky":
            yield [
                f"a,b{i}",
                f'quote "q{i}"',
                f"line {i}\nnext",
                f"slash\\x{i}",
                "\u03b1\u6771\U0001f600" if i % 4 == 0 else f"plain{i}",
                "" if i % 6 == 0 else f"tail{i}",
            ]
        else:
            raise ValueError(f"unknown row profile: {profile}")


def _dialect_for_parse_profile(profile: str) -> Dialect:
    if profile == "escaped":
        return Dialect(quoting=3, has_escapechar=True, escapechar="\\")
    if profile == "skipspace":
        return Dialect(skipinitialspace=True)
    if profile == "semicolon":
        return Dialect(delimiter=";")
    if profile == "unicode_delim":
        return Dialect(delimiter="\u00a7", quotechar="\u00ab", quoting=1)
    return Dialect()


def _rows_profile_for_parse(profile: str) -> str:
    if profile == "semicolon":
        return "semicolon"
    if profile == "unicode_delim":
        return "unicode_delim"
    if profile == "strict":
        return "quoted"
    if profile == "skipspace":
        return "skipspace"
    return profile


def _encode_rows_payload(rows_profile: str, count: int, seed: int) -> tuple[bytes, int]:
    out = bytearray(_u32(count))
    cell_bytes = 0
    for row in iter_rows(rows_profile, count, seed):
        out += _u32(len(row))
        for field in row:
            raw = field.encode("utf-8")
            cell_bytes += len(raw)
            out += _u32(len(raw))
            out += raw
    return bytes(out), cell_bytes


def _encode_parse_payload(rows_profile: str, count: int, seed: int, dialect: Dialect) -> bytes:
    stream = io.StringIO(newline="")
    kwargs = dialect.cp_kwargs()
    writer = csv.writer(stream, **kwargs)
    for row in iter_rows(rows_profile, count, seed):
        writer.writerow(row)
    return stream.getvalue().encode("utf-8")


def sampling_profile(row_count: int, payload_bytes: int) -> tuple[int, int, int]:
    """Return (reps, warmups, samples) per run for a workload."""
    if row_count <= 20:
        return 100, 3, 7
    if row_count <= 200:
        return 50, 3, 7
    if row_count <= 2000:
        return 10, 2, 7
    if row_count <= 20000:
        return 3, 2, 7
    if row_count <= 100000:
        return 1, 1, 7
    if row_count <= 300000:
        return 1, 1, 5
    return 1, 1, 3


def build_workloads() -> list[Workload]:
    workloads: list[Workload] = []
    cache: dict[tuple, bytes] = {}

    def payload_for(
        op: int,
        profile: str,
        rows_profile: str,
        count: int,
        seed: int,
        dialect: Dialect | None,
    ) -> tuple[bytes, int]:
        key = (op, profile, rows_profile, count, seed, dialect if op == OP_PARSE else None)
        if key in cache:
            payload = cache[key]
            if op == OP_PARSE:
                return payload, len(payload)
            cell_bytes = 0
            # Recompute semantic cell bytes cheaply for cached write payloads.
            for row in iter_rows(rows_profile, count, seed):
                for field in row:
                    cell_bytes += len(field.encode("utf-8"))
            return payload, cell_bytes
        if op == OP_PARSE:
            assert dialect is not None
            payload = _encode_parse_payload(rows_profile, count, seed, dialect)
            input_bytes = len(payload)
        else:
            payload, input_bytes = _encode_rows_payload(rows_profile, count, seed)
        cache[key] = payload
        return payload, input_bytes

    def add_parse(
        identifier: str,
        profile: str,
        rows_profile: str,
        count: int,
        seed: int,
        dialect: Dialect,
    ) -> None:
        payload, input_bytes = payload_for(OP_PARSE, profile, rows_profile, count, seed, dialect)
        reps, warmups, samples = sampling_profile(count, len(payload))
        workloads.append(
            Workload(
                id=identifier,
                profile=profile,
                operation="parse_csv",
                op=OP_PARSE,
                dialect=dialect,
                reps=reps,
                warmups=warmups,
                samples=samples,
                payload=payload,
                row_count=count,
                seed=seed,
                input_bytes=input_bytes,
            )
        )

    def add_write(
        identifier: str,
        profile: str,
        rows_profile: str,
        count: int,
        seed: int,
        dialect: Dialect,
    ) -> None:
        payload, input_bytes = payload_for(OP_WRITE, profile, rows_profile, count, seed, None)
        reps, warmups, samples = sampling_profile(count, len(payload))
        workloads.append(
            Workload(
                id=identifier,
                profile=profile,
                operation="write_csv",
                op=OP_WRITE,
                dialect=dialect,
                reps=reps,
                warmups=warmups,
                samples=samples,
                payload=payload,
                row_count=count,
                seed=seed,
                input_bytes=input_bytes,
            )
        )

    # Parsing scaling: realistic mixed profile from 10 to 1,000,000 rows.
    for count in SCALING_ROWS:
        add_parse(
            f"parse-mixed-{count}",
            "scaling-mixed",
            "mixed",
            count,
            PARSE_SCALING_SEED,
            Dialect(),
        )

    # Parsing workload profiles at representative medium sizes.
    parse_profiles = [
        ("parse-simple", "simple", "simple", 10000, "simple"),
        ("parse-numeric", "numeric", "numeric", 10000, "numeric"),
        ("parse-wide", "wide", "wide", 2000, "wide"),
        ("parse-narrow", "narrow", "narrow", 20000, "narrow"),
        ("parse-long", "long", "long", 2000, "long"),
        ("parse-quoted", "quoted", "quoted", 5000, "quoted"),
        ("parse-escaped", "escaped", "escaped", 5000, "escaped"),
        (
            "parse-embedded-newline",
            "embedded_newline",
            "embedded_newline",
            4000,
            "embedded_newline",
        ),
        ("parse-unicode", "unicode", "unicode", 8000, "unicode"),
        ("parse-skipinitialspace", "skipspace", "skipspace", 5000, "skipspace"),
        ("parse-strict", "strict", "quoted", 5000, "strict"),
        ("parse-custom-delimiter", "semicolon", "semicolon", 5000, "semicolon"),
        (
            "parse-unicode-delimiter",
            "unicode_delim",
            "unicode_delim",
            3000,
            "unicode_delim",
        ),
    ]
    for identifier, profile, rows_profile, count, seed_key in parse_profiles:
        dialect = _dialect_for_parse_profile(profile)
        if profile == "strict":
            dialect = Dialect(strict=True)
        seed = PARSE_PROFILE_SEED ^ (sum(ord(ch) for ch in seed_key) << 8)
        add_parse(identifier, profile, rows_profile, count, seed, dialect)

    # Field-size-limit workload (valid fields below limit, limit exercised).
    add_parse(
        "parse-field-limit",
        "field-limit",
        "simple",
        5000,
        PARSE_PROFILE_SEED ^ 0x1234,
        Dialect(field_size_limit=128),
    )

    # Writing scaling: simple rows from 10 to 1,000,000 rows.
    for count in SCALING_ROWS:
        add_write(
            f"write-simple-{count}",
            "scaling-simple",
            "write_simple",
            count,
            WRITE_SCALING_SEED,
            Dialect(),
        )

    # Writing profile/option matrix (payloads shared across options).
    write_cases: list[tuple[str, str, str, int, Dialect]] = [
        ("write-delimiters-minimal", "simple", "write_delimiters", 6000, Dialect()),
        ("write-quotes-minimal", "quotes", "write_quotes", 6000, Dialect()),
        ("write-newlines-minimal", "newlines", "write_newlines", 3000, Dialect()),
        ("write-unicode-minimal", "unicode", "write_unicode", 8000, Dialect()),
        ("write-empty-minimal", "empty", "write_empty", 6000, Dialect()),
        (
            "write-empty-all",
            "empty-all",
            "write_empty",
            6000,
            Dialect(quoting=1),
        ),
        ("write-wide-minimal", "wide", "write_wide", 2000, Dialect()),
        ("write-tricky-minimal", "tricky-minimal", "write_tricky", 4000, Dialect()),
        (
            "write-tricky-all",
            "tricky-all",
            "write_tricky",
            4000,
            Dialect(quoting=1),
        ),
        (
            "write-tricky-dqfalse-esc",
            "tricky-dqfalse-esc",
            "write_tricky",
            4000,
            Dialect(has_escapechar=True, escapechar="\\", doublequote=False),
        ),
        (
            "write-tricky-qnone-esc",
            "tricky-qnone-esc",
            "write_tricky",
            4000,
            Dialect(quoting=3, has_escapechar=True, escapechar="\\"),
        ),
        (
            "write-tricky-noquote-qnone-esc",
            "tricky-noquote-qnone-esc",
            "write_tricky",
            4000,
            Dialect(quoting=3, has_quotechar=False, has_escapechar=True, escapechar="\\"),
        ),
        (
            "write-escaped-qnone-esc",
            "escaped-qnone-esc",
            "escaped",
            4000,
            Dialect(quoting=3, has_escapechar=True, escapechar="\\"),
        ),
        (
            "write-simple-noquote-qnone-esc",
            "simple-noquote-qnone-esc",
            "write_simple",
            4000,
            Dialect(quoting=3, has_quotechar=False, has_escapechar=True, escapechar="\\"),
        ),
        (
            "write-tricky-lf",
            "tricky-lf",
            "write_tricky",
            3000,
            Dialect(lineterminator="\n"),
        ),
        (
            "write-tricky-multi-lt",
            "tricky-multi-lt",
            "write_tricky",
            3000,
            Dialect(lineterminator="XYZ"),
        ),
        (
            "write-space-skipfinal",
            "space-skipfinal",
            "write_empty",
            3000,
            Dialect(delimiter=" ", skipinitialspace=True, quoting=1),
        ),
        (
            "write-unicode-controls",
            "unicode-controls",
            "write_unicode",
            3000,
            Dialect(
                delimiter="\u00a7",
                quotechar="\u00ab",
                has_escapechar=True,
                escapechar="\\",
                quoting=1,
            ),
        ),
    ]
    for identifier, profile, rows_profile, count, dialect in write_cases:
        seed = WRITE_PROFILE_SEED ^ (sum(ord(ch) for ch in rows_profile) << 7)
        add_write(identifier, profile, rows_profile, count, seed, dialect)

    return workloads


def write_dataset(workloads: list[Workload], path: Path) -> None:
    payloads: list[bytes] = []
    payload_index: dict[int, int] = {}
    for workload in workloads:
        key = id(workload.payload)
        if key not in payload_index:
            payload_index[key] = len(payloads)
            payloads.append(workload.payload)
        workload.payload_index = payload_index[key]

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as stream:
        stream.write(MAGIC)
        stream.write(_u32(len(payloads)))
        for payload in payloads:
            stream.write(_u32(len(payload)))
            stream.write(payload)
        stream.write(_u32(len(workloads)))
        for workload in workloads:
            stream.write(_enc_string(workload.id))
            stream.write(_enc_string(workload.profile))
            stream.write(bytes([workload.op]))
            stream.write(_enc_dialect(workload.dialect))
            stream.write(_i64(workload.reps))
            stream.write(_i64(workload.warmups))
            stream.write(_i64(workload.samples))
            stream.write(_i64(workload.payload_index))
            stream.write(_i64(workload.row_count))
            stream.write(_i64(workload.seed))
            stream.write(_i64(workload.input_bytes))


class _Reader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.offset = 0

    def read(self, size: int) -> bytes:
        if size < 0 or self.offset + size > len(self.data):
            raise ValueError("dataset: truncated data")
        chunk = self.data[self.offset : self.offset + size]
        self.offset += size
        return chunk

    def u8(self) -> int:
        return self.read(1)[0]

    def u32(self) -> int:
        return struct.unpack(">I", self.read(4))[0]

    def i64(self) -> int:
        return struct.unpack(">q", self.read(8))[0]

    def string(self) -> str:
        return self.read(self.u32()).decode("utf-8")


def _decode_dialect(reader: _Reader) -> Dialect:
    flags = reader.u8()
    delimiter = reader.string()
    quotechar = reader.string()
    escapechar = reader.string()
    lineterminator = reader.string()
    quoting = reader.i64()
    field_size_limit = reader.i64()
    return Dialect(
        delimiter=delimiter,
        quotechar=quotechar,
        has_quotechar=bool(flags & FLAG_HAS_QUOTE),
        escapechar=escapechar,
        has_escapechar=bool(flags & FLAG_HAS_ESCAPE),
        doublequote=bool(flags & FLAG_DOUBLEQUOTE),
        skipinitialspace=bool(flags & FLAG_SKIPINITIALSPACE),
        lineterminator=lineterminator,
        quoting=quoting,
        strict=bool(flags & FLAG_STRICT),
        field_size_limit=field_size_limit,
    )


def read_dataset(path: Path) -> list[Workload]:
    reader = _Reader(path.read_bytes())
    if reader.read(len(MAGIC)) != MAGIC:
        raise ValueError("dataset: bad magic")
    payload_count = reader.u32()
    payloads = [reader.read(reader.u32()) for _ in range(payload_count)]
    workload_count = reader.u32()
    workloads: list[Workload] = []
    for _ in range(workload_count):
        identifier = reader.string()
        profile = reader.string()
        op = reader.u8()
        dialect = _decode_dialect(reader)
        reps = reader.i64()
        warmups = reader.i64()
        samples = reader.i64()
        payload_index = reader.i64()
        row_count = reader.i64()
        seed = reader.i64()
        input_bytes = reader.i64()
        if payload_index < 0 or payload_index >= len(payloads):
            raise ValueError(f"dataset: bad payload index for {identifier}")
        workloads.append(
            Workload(
                id=identifier,
                profile=profile,
                operation="parse_csv" if op == OP_PARSE else "write_csv",
                op=op,
                dialect=dialect,
                reps=reps,
                warmups=warmups,
                samples=samples,
                payload_index=payload_index,
                payload=payloads[payload_index],
                row_count=row_count,
                seed=seed,
                input_bytes=input_bytes,
            )
        )
    if reader.offset != len(reader.data):
        raise ValueError("dataset: trailing bytes")
    return workloads
