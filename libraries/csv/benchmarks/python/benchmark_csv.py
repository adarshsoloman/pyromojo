"""CPython 3.12.3 validation/timing driver for the CSV benchmark dataset.

Run only with exact CPython 3.12.3:

    /usr/bin/python3.12 benchmark_csv.py <dataset.bin> [--validate]

Timing mode prints one ``WORKLOAD`` line per workload using self-timing after
input preparation; validation mode writes a deterministic binary stream of
exact canonical outputs for byte comparison against the Mojo driver.
"""

from __future__ import annotations

import csv
import io
import struct
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import workloads as W  # noqa: E402

VALIDATION_MAGIC = b"PMC5VAL1"


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _decode_rows(payload: bytes) -> list[list[str]]:
    offset = 0

    def read_u32() -> int:
        nonlocal offset
        if offset + 4 > len(payload):
            raise ValueError("write payload: truncated u32")
        value = struct.unpack_from(">I", payload, offset)[0]
        offset += 4
        return value

    def read_string() -> str:
        nonlocal offset
        size = read_u32()
        if offset + size > len(payload):
            raise ValueError("write payload: truncated string")
        raw = payload[offset : offset + size]
        offset += size
        return raw.decode("utf-8")

    row_count = read_u32()
    rows: list[list[str]] = []
    for _ in range(row_count):
        field_count = read_u32()
        rows.append([read_string() for _ in range(field_count)])
    if offset != len(payload):
        raise ValueError("write payload: trailing bytes")
    return rows


def _serialize_rows(rows: list[list[str]]) -> bytes:
    out = bytearray(_u32(len(rows)))
    for row in rows:
        out += _u32(len(row))
        for field in row:
            raw = field.encode("utf-8")
            out += _u32(len(raw))
            out += raw
    return bytes(out)


def compute(workload: W.Workload) -> bytes:
    """Return canonical validation bytes for one workload."""
    if workload.op == W.OP_PARSE:
        text = workload.payload.decode("utf-8")
        kwargs = workload.dialect.cp_kwargs()
        previous_limit = csv.field_size_limit()
        try:
            csv.field_size_limit(workload.dialect.field_size_limit)
            stream = io.StringIO(text, newline="")
            rows = [list(row) for row in csv.reader(stream, **kwargs)]
        finally:
            csv.field_size_limit(previous_limit)
        return _serialize_rows(rows)
    if workload.op == W.OP_WRITE:
        rows = _decode_rows(workload.payload)
        kwargs = workload.dialect.cp_kwargs()
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, **kwargs)
        writer.writerows(rows)
        return stream.getvalue().encode("utf-8")
    raise ValueError(f"unknown operation {workload.op}")


def _parse_guard(rows: list[list[str]]) -> int:
    count = len(rows)
    if count == 0:
        return 0
    value = count * 1000003 + len(rows[0])
    value = value * 1000003 + len(rows[count - 1])
    return value


def _write_guard(text: str) -> int:
    return len(text)


def measure(workload: W.Workload) -> tuple[int, list[int]]:
    checksum = 0
    samples: list[int] = []
    if workload.op == W.OP_PARSE:
        text = workload.payload.decode("utf-8")
        kwargs = workload.dialect.cp_kwargs()
        previous_limit = csv.field_size_limit()
        try:
            csv.field_size_limit(workload.dialect.field_size_limit)

            def run_once() -> list[list[str]]:
                stream = io.StringIO(text, newline="")
                return [list(row) for row in csv.reader(stream, **kwargs)]

            for _ in range(workload.warmups):
                for _ in range(workload.reps):
                    checksum += _parse_guard(run_once())
            for _ in range(workload.samples):
                start = time.perf_counter_ns()
                acc = 0
                for _ in range(workload.reps):
                    acc += _parse_guard(run_once())
                samples.append(time.perf_counter_ns() - start)
                checksum += acc
        finally:
            csv.field_size_limit(previous_limit)
    elif workload.op == W.OP_WRITE:
        rows = _decode_rows(workload.payload)
        kwargs = workload.dialect.cp_kwargs()

        def run_once_write() -> str:
            stream = io.StringIO(newline="")
            writer = csv.writer(stream, **kwargs)
            writer.writerows(rows)
            return stream.getvalue()

        for _ in range(workload.warmups):
            for _ in range(workload.reps):
                checksum += _write_guard(run_once_write())
        for _ in range(workload.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(workload.reps):
                acc += _write_guard(run_once_write())
            samples.append(time.perf_counter_ns() - start)
            checksum += acc
    else:
        raise ValueError(f"unknown operation {workload.op}")
    return checksum, samples


def validate(workloads: list[W.Workload], stream: Any) -> None:
    stream.write(VALIDATION_MAGIC)
    stream.write(_u32(len(workloads)))
    for workload in workloads:
        result = compute(workload)
        identifier = workload.id.encode("utf-8")
        stream.write(_u32(len(identifier)))
        stream.write(identifier)
        stream.write(_u32(len(result)))
        stream.write(result)
    stream.flush()


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        print(
            f"benchmark driver requires CPython 3.12.3, got {sys.version}",
            file=sys.stderr,
        )
        return 2
    if len(sys.argv) not in (2, 3):
        print(
            "usage: benchmark_csv.py <dataset.bin> [--validate]",
            file=sys.stderr,
        )
        return 2
    validate_only = len(sys.argv) == 3 and sys.argv[2] == "--validate"
    if len(sys.argv) == 3 and not validate_only:
        print(f"unknown option: {sys.argv[2]}", file=sys.stderr)
        return 2
    workloads = W.read_dataset(Path(sys.argv[1]))
    if validate_only:
        validate(workloads, sys.stdout.buffer)
        return 0
    print("IMPL python", flush=True)
    print(f"VERSION {sys.version.split()[0]}", flush=True)
    for workload in workloads:
        checksum, samples = measure(workload)
        joined = " ".join(str(sample) for sample in samples)
        print(
            f"WORKLOAD {workload.id} {checksum} {len(samples)} {joined}",
            flush=True,
        )
    print("END", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
