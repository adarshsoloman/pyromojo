"""Deterministic benchmark workload definitions and binary dataset I/O."""

from __future__ import annotations

import fnmatch
import struct
from dataclasses import dataclass
from pathlib import Path

MAGIC = b"PMHLD001"

CAT_ONE_SHOT = 1
CAT_ONE_SHOT_E2E = 2
CAT_INCREMENTAL = 3
CAT_SHAKE_OUTPUT = 4
CAT_SHAKE_ABSORPTION = 5
CAT_BLAKE2_CONFIG = 6
CAT_BLAKE2_INCREMENTAL = 7
CAT_REPEATED_DIGEST = 8
CAT_CONSTRUCT_EMPTY = 9
CAT_COPY = 10
CAT_REPEATED_FRESH = 11

CATEGORY_NAMES = {
    CAT_ONE_SHOT: "one_shot",
    CAT_ONE_SHOT_E2E: "one_shot_end_to_end",
    CAT_INCREMENTAL: "incremental",
    CAT_SHAKE_OUTPUT: "shake_output",
    CAT_SHAKE_ABSORPTION: "shake_absorption",
    CAT_BLAKE2_CONFIG: "blake2_config",
    CAT_BLAKE2_INCREMENTAL: "blake2_incremental",
    CAT_REPEATED_DIGEST: "repeated_digest",
    CAT_CONSTRUCT_EMPTY: "construct_empty",
    CAT_COPY: "copy",
    CAT_REPEATED_FRESH: "repeated_fresh",
}

ALGORITHMS = (
    "md5",
    "sha1",
    "sha224",
    "sha256",
    "sha384",
    "sha512",
    "sha512_224",
    "sha512_256",
    "sha3_224",
    "sha3_256",
    "sha3_384",
    "sha3_512",
    "shake_128",
    "shake_256",
    "blake2b",
    "blake2s",
)

SHAKE_ALGORITHMS = ("shake_128", "shake_256")
BLAKE2_ALGORITHMS = ("blake2b", "blake2s")

INPUT_SIZES = (
    0,
    16,
    64,
    256,
    1024,
    4096,
    16384,
    65536,
    262144,
    1048576,
    4194304,
    16777216,
)

E2E_SIZES = (16, 256, 4096, 65536)
CHUNK_SIZES = (1, 16, 64, 256, 1024, 4096, 16384, 65536)
SHAKE_OUTPUT_LENGTHS = (
    0,
    16,
    32,
    64,
    128,
    256,
    1024,
    4096,
    16384,
    65536,
    262144,
    1048576,
)
BLAKE2_CONFIG_IDS = (0, 1, 2, 3, 4)
BLAKE2_CONFIG_NAMES = {
    0: "default",
    1: "keyed",
    2: "custom_digest_size",
    3: "salt_person",
    4: "tree",
}
BLAKE2_CONFIG_SIZES = (0, 64, 4096, 65536, 1048576)
BLAKE2_INCREMENTAL_CHUNKS = (64, 4096, 16384)
COPY_STATE_SIZES = (0, 16, 65536)
FIXED_INPUT_SIZE = 65536


@dataclass(frozen=True)
class Workload:
    id: str
    category: int
    algorithm: str
    config_id: int
    input_size: int
    chunk_size: int
    output_length: int
    reps: int
    warmups: int
    samples: int
    latency_samples: int


def pattern_bytes(size: int) -> bytes:
    """Deterministic non-zero representative binary input."""
    return bytes(((index * 31 + 7) & 0xFF) for index in range(size))


def _basic_params(size: int) -> tuple[int, int, int, int]:
    if size <= 64:
        return (500, 2, 7, 20)
    if size <= 256:
        return (200, 2, 7, 20)
    if size <= 1024:
        return (50, 2, 7, 10)
    if size <= 4096:
        return (20, 1, 5, 5)
    if size <= 16384:
        return (10, 1, 5, 5)
    if size <= 65536:
        return (5, 1, 5, 5)
    if size <= 262144:
        return (3, 1, 5, 3)
    if size <= 1048576:
        return (2, 1, 5, 2)
    return (1, 1, 3, 1)


def _e2e_params(size: int) -> tuple[int, int, int, int]:
    if size <= 64:
        return (200, 2, 7, 10)
    if size <= 256:
        return (100, 2, 7, 10)
    if size <= 1024:
        return (30, 2, 7, 5)
    if size <= 4096:
        return (10, 1, 5, 5)
    return (5, 1, 5, 5)


def _incremental_params(chunk_size: int) -> tuple[int, int, int, int]:
    if chunk_size <= 256:
        return (1, 1, 3, 1)
    if chunk_size <= 4096:
        return (2, 1, 5, 2)
    return (5, 1, 5, 2)


def _shake_output_params(output_length: int) -> tuple[int, int, int, int]:
    if output_length <= 64:
        return (200, 2, 7, 20)
    if output_length <= 1024:
        return (50, 2, 7, 10)
    if output_length <= 16384:
        return (10, 1, 5, 5)
    if output_length <= 65536:
        return (3, 1, 5, 3)
    if output_length <= 262144:
        return (2, 1, 5, 2)
    return (1, 1, 3, 1)


def make_workloads() -> list[Workload]:
    workloads: list[Workload] = []

    for size in INPUT_SIZES:
        reps, warmups, samples, latencies = _basic_params(size)
        for algorithm in ALGORITHMS:
            workloads.append(
                Workload(
                    id=f"one_shot/{algorithm}/size_{size}",
                    category=CAT_ONE_SHOT,
                    algorithm=algorithm,
                    config_id=0,
                    input_size=size,
                    chunk_size=0,
                    output_length=32 if algorithm in SHAKE_ALGORITHMS else 0,
                    reps=reps,
                    warmups=warmups,
                    samples=samples,
                    latency_samples=latencies,
                )
            )

    for size in E2E_SIZES:
        reps, warmups, samples, latencies = _e2e_params(size)
        for algorithm in ALGORITHMS:
            workloads.append(
                Workload(
                    id=f"one_shot_end_to_end/{algorithm}/size_{size}",
                    category=CAT_ONE_SHOT_E2E,
                    algorithm=algorithm,
                    config_id=0,
                    input_size=size,
                    chunk_size=0,
                    output_length=32 if algorithm in SHAKE_ALGORITHMS else 0,
                    reps=reps,
                    warmups=warmups,
                    samples=samples,
                    latency_samples=latencies,
                )
            )

    for chunk_size in CHUNK_SIZES:
        reps, warmups, samples, latencies = _incremental_params(chunk_size)
        for algorithm in ALGORITHMS:
            workloads.append(
                Workload(
                    id=f"incremental/{algorithm}/chunk_{chunk_size}",
                    category=CAT_INCREMENTAL,
                    algorithm=algorithm,
                    config_id=0,
                    input_size=FIXED_INPUT_SIZE,
                    chunk_size=chunk_size,
                    output_length=32 if algorithm in SHAKE_ALGORITHMS else 0,
                    reps=reps,
                    warmups=warmups,
                    samples=samples,
                    latency_samples=latencies,
                )
            )

    for output_length in SHAKE_OUTPUT_LENGTHS:
        reps, warmups, samples, latencies = _shake_output_params(output_length)
        for algorithm in SHAKE_ALGORITHMS:
            workloads.append(
                Workload(
                    id=f"shake_output/{algorithm}/out_{output_length}",
                    category=CAT_SHAKE_OUTPUT,
                    algorithm=algorithm,
                    config_id=0,
                    input_size=64,
                    chunk_size=0,
                    output_length=output_length,
                    reps=reps,
                    warmups=warmups,
                    samples=samples,
                    latency_samples=latencies,
                )
            )

    for size in INPUT_SIZES:
        reps, warmups, samples, latencies = _basic_params(size)
        for algorithm in SHAKE_ALGORITHMS:
            workloads.append(
                Workload(
                    id=f"shake_absorption/{algorithm}/size_{size}",
                    category=CAT_SHAKE_ABSORPTION,
                    algorithm=algorithm,
                    config_id=0,
                    input_size=size,
                    chunk_size=0,
                    output_length=32,
                    reps=reps,
                    warmups=warmups,
                    samples=samples,
                    latency_samples=latencies,
                )
            )

    for size in BLAKE2_CONFIG_SIZES:
        reps, warmups, samples, latencies = _basic_params(size)
        for algorithm in BLAKE2_ALGORITHMS:
            for config_id in BLAKE2_CONFIG_IDS:
                workloads.append(
                    Workload(
                        id=(
                            f"blake2_config/{algorithm}/"
                            f"config_{config_id}_{BLAKE2_CONFIG_NAMES[config_id]}"
                            f"/size_{size}"
                        ),
                        category=CAT_BLAKE2_CONFIG,
                        algorithm=algorithm,
                        config_id=config_id,
                        input_size=size,
                        chunk_size=0,
                        output_length=0,
                        reps=reps,
                        warmups=warmups,
                        samples=samples,
                        latency_samples=latencies,
                    )
                )

    for chunk_size in BLAKE2_INCREMENTAL_CHUNKS:
        reps, warmups, samples, latencies = _incremental_params(chunk_size)
        for algorithm in BLAKE2_ALGORITHMS:
            workloads.append(
                Workload(
                    id=f"blake2_incremental/{algorithm}/chunk_{chunk_size}",
                    category=CAT_BLAKE2_INCREMENTAL,
                    algorithm=algorithm,
                    config_id=1,
                    input_size=FIXED_INPUT_SIZE,
                    chunk_size=chunk_size,
                    output_length=0,
                    reps=reps,
                    warmups=warmups,
                    samples=samples,
                    latency_samples=latencies,
                )
            )

    for algorithm in ALGORITHMS:
        workloads.append(
            Workload(
                id=f"repeated_digest/{algorithm}/size_{FIXED_INPUT_SIZE}",
                category=CAT_REPEATED_DIGEST,
                algorithm=algorithm,
                config_id=0,
                input_size=FIXED_INPUT_SIZE,
                chunk_size=0,
                output_length=32 if algorithm in SHAKE_ALGORITHMS else 0,
                reps=20,
                warmups=1,
                samples=5,
                latency_samples=5,
            )
        )

    for algorithm in ALGORITHMS:
        workloads.append(
            Workload(
                id=f"construct_empty/{algorithm}",
                category=CAT_CONSTRUCT_EMPTY,
                algorithm=algorithm,
                config_id=0,
                input_size=0,
                chunk_size=0,
                output_length=32 if algorithm in SHAKE_ALGORITHMS else 0,
                reps=1000,
                warmups=2,
                samples=7,
                latency_samples=20,
            )
        )

    for state_size in COPY_STATE_SIZES:
        for algorithm in ALGORITHMS:
            workloads.append(
                Workload(
                    id=f"copy/{algorithm}/state_{state_size}",
                    category=CAT_COPY,
                    algorithm=algorithm,
                    config_id=0,
                    input_size=state_size,
                    chunk_size=0,
                    output_length=32 if algorithm in SHAKE_ALGORITHMS else 0,
                    reps=200,
                    warmups=2,
                    samples=7,
                    latency_samples=20,
                )
            )

    for algorithm in ALGORITHMS:
        workloads.append(
            Workload(
                id=f"repeated_fresh/{algorithm}/size_{FIXED_INPUT_SIZE}",
                category=CAT_REPEATED_FRESH,
                algorithm=algorithm,
                config_id=0,
                input_size=FIXED_INPUT_SIZE,
                chunk_size=0,
                output_length=32 if algorithm in SHAKE_ALGORITHMS else 0,
                reps=10,
                warmups=1,
                samples=5,
                latency_samples=3,
            )
        )

    seen: set[str] = set()
    for workload in workloads:
        if workload.id in seen:
            raise AssertionError(f"duplicate workload id: {workload.id}")
        seen.add(workload.id)
    return workloads


def filter_workloads(workloads: list[Workload], patterns: list[str] | None) -> list[Workload]:
    """Return workloads whose id matches any of the supplied glob patterns."""
    if not patterns:
        return list(workloads)
    selected = [
        workload
        for workload in workloads
        if any(fnmatch.fnmatchcase(workload.id, pattern) for pattern in patterns)
    ]
    if not selected:
        raise ValueError(f"no workloads match patterns: {patterns}")
    return selected


def write_dataset(path: Path, workloads: list[Workload]) -> None:
    with path.open("wb") as stream:
        stream.write(MAGIC)
        stream.write(struct.pack(">I", len(workloads)))
        for workload in workloads:
            identifier = workload.id.encode("utf-8")
            algorithm = workload.algorithm.encode("ascii")
            stream.write(struct.pack(">I", len(identifier)))
            stream.write(identifier)
            stream.write(struct.pack(">BB", workload.category, workload.config_id))
            stream.write(struct.pack(">I", len(algorithm)))
            stream.write(algorithm)
            stream.write(
                struct.pack(
                    ">QQQQQQQ",
                    workload.input_size,
                    workload.chunk_size,
                    workload.output_length,
                    workload.reps,
                    workload.warmups,
                    workload.samples,
                    workload.latency_samples,
                )
            )


def read_dataset(path: Path) -> list[Workload]:
    data = path.read_bytes()
    if data[:8] != MAGIC:
        raise ValueError("bad workload dataset magic")
    offset = 8
    count = struct.unpack_from(">I", data, offset)[0]
    offset += 4
    workloads: list[Workload] = []
    for _ in range(count):
        id_len = struct.unpack_from(">I", data, offset)[0]
        offset += 4
        identifier = data[offset : offset + id_len].decode("utf-8")
        offset += id_len
        category, config_id = struct.unpack_from(">BB", data, offset)
        offset += 2
        alg_len = struct.unpack_from(">I", data, offset)[0]
        offset += 4
        algorithm = data[offset : offset + alg_len].decode("ascii")
        offset += alg_len
        values = struct.unpack_from(">QQQQQQQ", data, offset)
        offset += 56
        workloads.append(
            Workload(
                id=identifier,
                category=category,
                algorithm=algorithm,
                config_id=config_id,
                input_size=values[0],
                chunk_size=values[1],
                output_length=values[2],
                reps=values[3],
                warmups=values[4],
                samples=values[5],
                latency_samples=values[6],
            )
        )
    if offset != len(data):
        raise ValueError("trailing workload dataset bytes")
    return workloads
