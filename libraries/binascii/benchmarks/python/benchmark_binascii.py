"""CPython 3.12.3 validation/timing driver for the binascii benchmark dataset.

Run with the exact oracle interpreter:

    /usr/bin/python3.12 benchmark_binascii.py <dataset.bin> [--validate]

Timing mode prints one ``WORKLOAD`` line per workload with batch samples and
single-call latency samples. Validation mode writes a deterministic binary
stream of exact output bytes for comparison against the Mojo driver.
"""

from __future__ import annotations

import binascii
import struct
import sys
import time
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import workloads as W  # noqa: E402

VALIDATION_MAGIC = b"PMBINV01"


def is_crc(workload: W.Workload) -> bool:
    return workload.op in (W.OP_CRC32, W.OP_CRC_HQX)


def compute_bytes(workload: W.Workload) -> bytes:
    data = workload.data
    op = workload.op
    flags = workload.flags
    if op == W.OP_B2A_HEX:
        return binascii.b2a_hex(data)
    if op == W.OP_HEXLIFY:
        return binascii.hexlify(data)
    if op == W.OP_B2A_HEX_SEP:
        return binascii.b2a_hex(data, bytes([workload.option2]), workload.option1)
    if op == W.OP_A2B_HEX:
        return binascii.a2b_hex(data)
    if op == W.OP_UNHEXLIFY:
        return binascii.unhexlify(data)
    if op == W.OP_B2A_BASE64:
        return binascii.b2a_base64(data, newline=bool(flags & W.FLAG_NEWLINE))
    if op == W.OP_A2B_BASE64:
        return binascii.a2b_base64(data, strict_mode=bool(flags & W.FLAG_STRICT))
    if op == W.OP_B2A_UU:
        return binascii.b2a_uu(data, backtick=bool(flags & W.FLAG_BACKTICK))
    if op == W.OP_A2B_UU:
        return binascii.a2b_uu(data)
    if op == W.OP_B2A_QP:
        return binascii.b2a_qp(
            data,
            quotetabs=bool(flags & W.FLAG_QUOTETABS),
            istext=bool(flags & W.FLAG_ISTEXT),
            header=bool(flags & W.FLAG_HEADER),
        )
    if op == W.OP_A2B_QP:
        return binascii.a2b_qp(data, header=bool(flags & W.FLAG_HEADER))
    raise ValueError(f"unknown byte operation {op}")


def compute_crc(workload: W.Workload) -> int:
    if workload.op == W.OP_CRC32:
        return binascii.crc32(workload.data, workload.option1)
    if workload.op == W.OP_CRC_HQX:
        return binascii.crc_hqx(workload.data, workload.option1)
    raise ValueError(f"unknown checksum operation {workload.op}")


def prepare_callable(workload: W.Workload):
    data = workload.data
    flags = workload.flags
    op = workload.op
    if op == W.OP_B2A_HEX:
        return partial(binascii.b2a_hex, data)
    if op == W.OP_HEXLIFY:
        return partial(binascii.hexlify, data)
    if op == W.OP_B2A_HEX_SEP:
        return partial(binascii.b2a_hex, data, bytes([workload.option2]), workload.option1)
    if op == W.OP_A2B_HEX:
        return partial(binascii.a2b_hex, data)
    if op == W.OP_UNHEXLIFY:
        return partial(binascii.unhexlify, data)
    if op == W.OP_B2A_BASE64:
        return partial(binascii.b2a_base64, data, newline=bool(flags & W.FLAG_NEWLINE))
    if op == W.OP_A2B_BASE64:
        return partial(binascii.a2b_base64, data, strict_mode=bool(flags & W.FLAG_STRICT))
    if op == W.OP_B2A_UU:
        return partial(binascii.b2a_uu, data, backtick=bool(flags & W.FLAG_BACKTICK))
    if op == W.OP_A2B_UU:
        return partial(binascii.a2b_uu, data)
    if op == W.OP_B2A_QP:
        return partial(
            binascii.b2a_qp,
            data,
            quotetabs=bool(flags & W.FLAG_QUOTETABS),
            istext=bool(flags & W.FLAG_ISTEXT),
            header=bool(flags & W.FLAG_HEADER),
        )
    if op == W.OP_A2B_QP:
        return partial(binascii.a2b_qp, data, header=bool(flags & W.FLAG_HEADER))
    if op == W.OP_CRC32:
        return partial(binascii.crc32, data, workload.option1)
    if op == W.OP_CRC_HQX:
        return partial(binascii.crc_hqx, data, workload.option1)
    raise ValueError(f"unknown operation {op}")


def measure_bytes(workload: W.Workload, call) -> tuple[int, int, list[int], list[int]]:
    checksum = 0
    out_len = 0
    reps = workload.reps
    for _ in range(workload.warmups):
        for _ in range(reps):
            result = call()
            out_len = len(result)
            checksum += out_len
    samples: list[int] = []
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(reps):
            result = call()
            out_len = len(result)
            acc += out_len
        stop = time.perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    latencies: list[int] = []
    for _ in range(workload.latency_samples):
        start = time.perf_counter_ns()
        result = call()
        stop = time.perf_counter_ns()
        out_len = len(result)
        checksum += out_len
        latencies.append(stop - start)
    return checksum, out_len, samples, latencies


def measure_crc(workload: W.Workload, call) -> tuple[int, int, list[int], list[int]]:
    checksum = 0
    out_len = 4 if workload.op == W.OP_CRC32 else 2
    reps = workload.reps
    for _ in range(workload.warmups):
        for _ in range(reps):
            checksum += call()
    samples: list[int] = []
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(reps):
            acc += call()
        stop = time.perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    latencies: list[int] = []
    for _ in range(workload.latency_samples):
        start = time.perf_counter_ns()
        value = call()
        stop = time.perf_counter_ns()
        checksum += value
        latencies.append(stop - start)
    return checksum, out_len, samples, latencies


def validate(workloads: list[W.Workload], stream) -> None:
    stream.write(VALIDATION_MAGIC)
    stream.write(struct.pack(">I", len(workloads)))
    for workload in workloads:
        if is_crc(workload):
            value = compute_crc(workload)
            if workload.op == W.OP_CRC32:
                result = struct.pack(">I", value)
            else:
                result = struct.pack(">H", value)
        else:
            result = compute_bytes(workload)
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
            "usage: benchmark_binascii.py <dataset.bin> [--validate]",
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
        call = prepare_callable(workload)
        if is_crc(workload):
            checksum, out_len, samples, latencies = measure_crc(workload, call)
        else:
            checksum, out_len, samples, latencies = measure_bytes(workload, call)
        sample_text = " ".join(str(value) for value in samples)
        latency_text = " ".join(str(value) for value in latencies)
        print(
            f"WORKLOAD {workload.id} {checksum} {out_len} "
            f"{len(samples)} {sample_text} {len(latencies)} {latency_text}",
            flush=True,
        )
    print("END", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
