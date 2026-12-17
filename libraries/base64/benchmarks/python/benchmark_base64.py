"""CPython 3.12.3 timing/validation driver for the base64 benchmark dataset.

Run with the exact oracle interpreter:

    /usr/bin/python3.12 benchmark_base64.py <dataset.bin> [--validate]

Timing mode prints one ``WORKLOAD`` line per workload; statistics are computed
by the orchestrator so both implementations use identical formulas. Validation
mode writes a deterministic binary stream of exact output bytes for comparison
against the Mojo driver.
"""

from __future__ import annotations

import base64
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import workloads as W  # noqa: E402

VALIDATION_MAGIC = b"PMB64V01"


def compute(workload: W.Workload) -> bytes:
    """Execute one workload through CPython's standard-library base64."""
    data = workload.data
    op = workload.op
    flags = workload.flags
    if op == W.OP_B16ENCODE:
        return base64.b16encode(data)
    if op == W.OP_B16DECODE:
        return base64.b16decode(data, casefold=bool(flags & W.FLAG_CASEFOLD))
    if op == W.OP_B32ENCODE:
        return base64.b32encode(data)
    if op == W.OP_B32DECODE:
        kwargs: dict = {}
        if flags & W.FLAG_CASEFOLD:
            kwargs["casefold"] = True
        if flags & W.FLAG_MAP01:
            kwargs["map01"] = workload.map01
        return base64.b32decode(data, **kwargs)
    if op == W.OP_B32HEXENCODE:
        return base64.b32hexencode(data)
    if op == W.OP_B32HEXDECODE:
        return base64.b32hexdecode(data, casefold=bool(flags & W.FLAG_CASEFOLD))
    if op == W.OP_B64ENCODE:
        altchars = workload.altchars if flags & W.FLAG_ALTCHARS else None
        return base64.b64encode(data, altchars=altchars)
    if op == W.OP_B64DECODE:
        altchars = workload.altchars if flags & W.FLAG_ALTCHARS else None
        return base64.b64decode(
            data,
            altchars=altchars,
            validate=bool(flags & W.FLAG_VALIDATE),
        )
    if op == W.OP_STANDARD_B64ENCODE:
        return base64.standard_b64encode(data)
    if op == W.OP_STANDARD_B64DECODE:
        return base64.standard_b64decode(data)
    if op == W.OP_URLSAFE_B64ENCODE:
        return base64.urlsafe_b64encode(data)
    if op == W.OP_URLSAFE_B64DECODE:
        return base64.urlsafe_b64decode(data)
    if op == W.OP_ENCODEBYTES:
        return base64.encodebytes(data)
    if op == W.OP_DECODEBYTES:
        return base64.decodebytes(data)
    if op == W.OP_B85ENCODE:
        return base64.b85encode(data, pad=bool(flags & W.FLAG_PAD))
    if op == W.OP_B85DECODE:
        return base64.b85decode(data)
    if op == W.OP_A85ENCODE:
        return base64.a85encode(
            data,
            foldspaces=bool(flags & W.FLAG_FOLDSPACES),
            wrapcol=workload.wrapcol,
            pad=bool(flags & W.FLAG_PAD),
            adobe=bool(flags & W.FLAG_ADOBE),
        )
    if op == W.OP_A85DECODE:
        ignorechars = workload.ignorechars if flags & W.FLAG_IGNORECHARS else b" \t\n\r\v"
        return base64.a85decode(
            data,
            foldspaces=bool(flags & W.FLAG_FOLDSPACES),
            adobe=bool(flags & W.FLAG_ADOBE),
            ignorechars=ignorechars,
        )
    raise ValueError(f"unknown operation {op}")


def guard(result: bytes) -> int:
    n = len(result)
    if n == 0:
        return 0
    return n + result[0] + result[n // 2] * 17 + result[-1] * 97


def measure(workload: W.Workload) -> tuple[int, int, list[int]]:
    checksum = 0
    out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            result = compute(workload)
            checksum += guard(result)
            out_len = len(result)
    samples: list[int] = []
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            result = compute(workload)
            acc += guard(result)
            out_len = len(result)
        samples.append(time.perf_counter_ns() - start)
        checksum += acc
    return checksum, out_len, samples


def validate(workloads: list[W.Workload], stream) -> None:
    stream.write(VALIDATION_MAGIC)
    stream.write(struct.pack(">I", len(workloads)))
    for workload in workloads:
        result = compute(workload)
        identifier = workload.id.encode("utf-8")
        stream.write(struct.pack(">I", len(identifier)))
        stream.write(identifier)
        stream.write(struct.pack(">I", len(result)))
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
            "usage: benchmark_base64.py <dataset.bin> [--validate]",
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
        checksum, out_len, samples = measure(workload)
        joined = " ".join(str(sample) for sample in samples)
        print(
            f"WORKLOAD {workload.id} {checksum} {out_len} {len(samples)} {joined}",
            flush=True,
        )
    print("END", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
