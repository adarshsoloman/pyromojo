"""CPython 3.12.3 benchmark driver for hashlib.

Run with the exact oracle interpreter:

    /usr/bin/python3.12 benchmark_cpython.py [--validate] < workloads.bin

Timing mode self-times `hashlib` operations with ``time.perf_counter_ns``.
Validation mode emits exact digest bytes for comparison with the native Mojo
driver. Dataset I/O, parsing, and prepared-input generation are outside timed
regions.
"""

from __future__ import annotations

import hashlib
import struct
import sys
import time
from pathlib import Path

BENCHMARK_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BENCHMARK_ROOT))

import workloads as W  # noqa: E402

VALIDATION_MAGIC = b"PMHLV001"

HASH_CTORS = {
    "md5": hashlib.md5,
    "sha1": hashlib.sha1,
    "sha224": hashlib.sha224,
    "sha256": hashlib.sha256,
    "sha384": hashlib.sha384,
    "sha512": hashlib.sha512,
    "sha3_224": hashlib.sha3_224,
    "sha3_256": hashlib.sha3_256,
    "sha3_384": hashlib.sha3_384,
    "sha3_512": hashlib.sha3_512,
    "shake_128": hashlib.shake_128,
    "shake_256": hashlib.shake_256,
    "blake2b": hashlib.blake2b,
    "blake2s": hashlib.blake2s,
}


def require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(
            "benchmark_cpython.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version_info[:3]} at {sys.executable}"
        )


def pattern_bytes(size: int) -> bytes:
    return W.pattern_bytes(size)


def is_shake(algorithm: str) -> bool:
    return algorithm in ("shake_128", "shake_256")


def blake2_options(algorithm: str, config_id: int) -> dict[str, object]:
    if config_id == 0:
        return {}
    if config_id == 1:
        return {"key": pattern_bytes(32)}
    if config_id == 2:
        return {"digest_size": 20}
    if config_id == 3:
        return {"salt": pattern_bytes(8), "person": pattern_bytes(8)}
    if config_id == 4:
        return {
            "fanout": 2,
            "depth": 3,
            "leaf_size": 100,
            "node_offset": 5,
            "node_depth": 1,
            "inner_size": 16,
            "last_node": True,
        }
    raise ValueError(f"unknown BLAKE2 config id {config_id}")


def make_ctor(workload: W.Workload):
    algorithm = workload.algorithm
    if workload.category in (W.CAT_BLAKE2_CONFIG, W.CAT_BLAKE2_INCREMENTAL):
        cls = hashlib.blake2b if algorithm == "blake2b" else hashlib.blake2s
        if workload.config_id == 0:
            return cls
        options = blake2_options(algorithm, workload.config_id)
        return lambda c=cls, kw=options: c(**kw)
    if algorithm == "sha512_224":
        return lambda: hashlib.new("sha512_224")
    if algorithm == "sha512_256":
        return lambda: hashlib.new("sha512_256")
    return HASH_CTORS[algorithm]


def digest_hash(h, workload: W.Workload) -> bytes:
    if is_shake(workload.algorithm):
        return h.digest(workload.output_length)
    return h.digest()


def digest_checksum(digest: bytes) -> int:
    total = len(digest)
    if digest:
        total += digest[0] + digest[-1]
    return total


def update_chunks(h, view: memoryview, chunk_size: int) -> None:
    if chunk_size <= 0:
        h.update(view)
        return
    offset = 0
    total = len(view)
    while offset < total:
        end = offset + chunk_size
        if end > total:
            end = total
        h.update(view[offset:end])
        offset = end


def execute_digest(workload: W.Workload, ctor, input_data: bytes) -> bytes:
    h = ctor()
    if workload.category in (W.CAT_INCREMENTAL, W.CAT_BLAKE2_INCREMENTAL):
        update_chunks(h, memoryview(input_data), workload.chunk_size)
    else:
        h.update(input_data)
    return digest_hash(h, workload)


def measure_digest(workload: W.Workload, ctor, input_data: bytes):
    samples: list[int] = []
    latencies: list[int] = []
    checksum = 0
    out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            digest = execute_digest(workload, ctor, input_data)
            out_len = len(digest)
            checksum += digest_checksum(digest)
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            digest = execute_digest(workload, ctor, input_data)
            out_len = len(digest)
            acc += digest_checksum(digest)
        stop = time.perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        start = time.perf_counter_ns()
        digest = execute_digest(workload, ctor, input_data)
        stop = time.perf_counter_ns()
        out_len = len(digest)
        checksum += digest_checksum(digest)
        latencies.append(stop - start)
    return samples, latencies, checksum, out_len


def measure_e2e(workload: W.Workload, ctor):
    samples: list[int] = []
    latencies: list[int] = []
    checksum = 0
    out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            input_data = pattern_bytes(workload.input_size)
            h = ctor()
            h.update(input_data)
            digest = digest_hash(h, workload)
            out_len = len(digest)
            checksum += digest_checksum(digest)
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            input_data = pattern_bytes(workload.input_size)
            h = ctor()
            h.update(input_data)
            digest = digest_hash(h, workload)
            out_len = len(digest)
            acc += digest_checksum(digest)
        stop = time.perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        start = time.perf_counter_ns()
        input_data = pattern_bytes(workload.input_size)
        h = ctor()
        h.update(input_data)
        digest = digest_hash(h, workload)
        stop = time.perf_counter_ns()
        out_len = len(digest)
        checksum += digest_checksum(digest)
        latencies.append(stop - start)
    return samples, latencies, checksum, out_len


def measure_repeated_digest(workload: W.Workload, ctor, input_data: bytes):
    base = ctor()
    base.update(input_data)
    samples: list[int] = []
    latencies: list[int] = []
    checksum = 0
    out_len = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            digest = digest_hash(base, workload)
            out_len = len(digest)
            checksum += digest_checksum(digest)
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            digest = digest_hash(base, workload)
            out_len = len(digest)
            acc += digest_checksum(digest)
        stop = time.perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        start = time.perf_counter_ns()
        digest = digest_hash(base, workload)
        stop = time.perf_counter_ns()
        out_len = len(digest)
        checksum += digest_checksum(digest)
        latencies.append(stop - start)
    return samples, latencies, checksum, out_len


def measure_construct(workload: W.Workload, ctor):
    samples: list[int] = []
    latencies: list[int] = []
    checksum = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            h = ctor()
            checksum += len(h.name) + h.digest_size + h.block_size
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            h = ctor()
            acc += len(h.name) + h.digest_size + h.block_size
        stop = time.perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        start = time.perf_counter_ns()
        h = ctor()
        stop = time.perf_counter_ns()
        checksum += len(h.name) + h.digest_size + h.block_size
        latencies.append(stop - start)
    return samples, latencies, checksum, 0


def measure_copy(workload: W.Workload, ctor, input_data: bytes):
    base = ctor()
    base.update(input_data)
    samples: list[int] = []
    latencies: list[int] = []
    checksum = 0
    for _ in range(workload.warmups):
        for _ in range(workload.reps):
            copied = base.copy()
            checksum += len(copied.name) + copied.digest_size + copied.block_size
    for _ in range(workload.samples):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            copied = base.copy()
            acc += len(copied.name) + copied.digest_size + copied.block_size
        stop = time.perf_counter_ns()
        samples.append(stop - start)
        checksum += acc
    for _ in range(workload.latency_samples):
        start = time.perf_counter_ns()
        copied = base.copy()
        stop = time.perf_counter_ns()
        checksum += len(copied.name) + copied.digest_size + copied.block_size
        latencies.append(stop - start)
    return samples, latencies, checksum, 0


def validation_digest(workload: W.Workload, ctor, get_input) -> bytes:
    if workload.category == W.CAT_CONSTRUCT_EMPTY:
        return digest_hash(ctor(), workload)
    input_data = get_input(workload.input_size)
    if workload.category == W.CAT_COPY:
        base = ctor()
        base.update(input_data)
        return digest_hash(base.copy(), workload)
    if workload.category == W.CAT_REPEATED_DIGEST:
        base = ctor()
        base.update(input_data)
        return digest_hash(base, workload)
    return execute_digest(workload, ctor, input_data)


def write_validation(workloads: list[W.Workload], cache: dict[int, bytes]) -> None:
    stream = sys.stdout.buffer
    stream.write(VALIDATION_MAGIC)
    stream.write(struct.pack(">I", len(workloads)))
    for workload in workloads:
        ctor = make_ctor(workload)
        digest = validation_digest(workload, ctor, lambda size: cache[size])
        identifier = workload.id.encode("utf-8")
        stream.write(struct.pack(">I", len(identifier)))
        stream.write(identifier)
        stream.write(struct.pack(">I", len(digest)))
        stream.write(digest)
    stream.flush()


def main() -> int:
    require_oracle()
    validate_only = "--validate" in sys.argv[1:]
    if len(sys.argv) > 2 or (len(sys.argv) == 2 and sys.argv[1] != "--validate"):
        print(
            "usage: benchmark_cpython.py [--validate] < workloads.bin",
            file=sys.stderr,
        )
        return 2
    dataset = sys.stdin.buffer.read()
    # Parse via workloads reader using a temporary in-memory-free approach.
    import tempfile

    with tempfile.NamedTemporaryFile(prefix="hashlib-bench-", suffix=".bin") as temp:
        temp.write(dataset)
        temp.flush()
        workloads = W.read_dataset(Path(temp.name))

    input_cache: dict[int, bytes] = {}

    def get_input(size: int) -> bytes:
        if size not in input_cache:
            input_cache[size] = pattern_bytes(size)
        return input_cache[size]

    if validate_only:
        for workload in workloads:
            if workload.category != W.CAT_CONSTRUCT_EMPTY:
                get_input(workload.input_size)
        write_validation(workloads, input_cache)
        return 0

    print("IMPL python")
    print(f"VERSION {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")
    for workload in workloads:
        ctor = make_ctor(workload)
        if workload.category == W.CAT_CONSTRUCT_EMPTY:
            samples, latencies, checksum, out_len = measure_construct(workload, ctor)
        elif workload.category == W.CAT_ONE_SHOT_E2E:
            samples, latencies, checksum, out_len = measure_e2e(workload, ctor)
        else:
            input_data = get_input(workload.input_size)
            if workload.category == W.CAT_REPEATED_DIGEST:
                samples, latencies, checksum, out_len = measure_repeated_digest(
                    workload, ctor, input_data
                )
            elif workload.category == W.CAT_COPY:
                samples, latencies, checksum, out_len = measure_copy(workload, ctor, input_data)
            else:
                samples, latencies, checksum, out_len = measure_digest(workload, ctor, input_data)
        sample_text = " ".join(str(value) for value in samples)
        latency_text = " ".join(str(value) for value in latencies)
        print(
            f"WORKLOAD {workload.id} {out_len} {checksum} "
            f"{len(samples)} {sample_text} {len(latencies)} {latency_text}",
            flush=True,
        )
    print("END", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
