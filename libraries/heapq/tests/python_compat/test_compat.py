"""Differential operation sequences against Python 3.12's heapq module."""

from __future__ import annotations

import random
from pathlib import Path

from heapq_support import INT64_MAX, INT64_MIN, Operation, run_and_compare


def test_api_edges_and_empty_errors(heapq_cli: Path) -> None:
    operations: list[Operation] = [
        ("heapify", []),
        ("heappushpop", -3),
        ("heappop", None),
        ("heapreplace", 5),
        ("heappush", 4),
        ("heappush", -2),
        ("heappush", 4),
        ("heappush", 0),
        ("heappushpop", -10),
        ("heappushpop", -2),
        ("heappushpop", 3),
        ("heappop", None),
        ("heapreplace", 12),
        ("heapify", [8, 7, 6, 5, 4, 3, 2, 1]),
        ("heappushpop", 9),
        ("heapreplace", -9),
        ("heapify", [1]),
        ("heapreplace", INT64_MIN),
        ("heapreplace", INT64_MAX),
        ("heappop", None),
        ("heappop", None),
        ("heapify", [INT64_MAX, INT64_MIN, 0, -1, 1, INT64_MIN, INT64_MAX]),
        ("heappush", INT64_MIN),
        ("heappush", INT64_MAX),
        ("heappushpop", INT64_MAX),
        ("heapreplace", INT64_MIN),
    ]
    run_and_compare(heapq_cli, operations, context="edge cases")


def _random_int64(rng: random.Random) -> int:
    bucket = rng.randrange(100)
    if bucket < 25:
        return rng.choice((-2, -1, 0, 0, 0, 0, 1, 2))
    if bucket < 40:
        return rng.randint(-10, 10)
    if bucket < 55:
        return rng.randint(-100_000, 0)
    if bucket < 75:
        return rng.randint(-1_000_000, 1_000_000)
    if bucket < 90:
        return rng.randint(-(1 << 60), 1 << 60)
    return rng.choice((INT64_MIN, INT64_MIN + 1, -1, 0, 1, INT64_MAX - 1, INT64_MAX))


def _million_operation_sequence(seed: int) -> list[Operation]:
    rng = random.Random(seed)
    operations: list[Operation] = []
    for step in range(10_000):
        if step % 128 == 0:
            values = [_random_int64(rng) for _ in range(rng.randrange(33))]
            operations.append(("heapify", values))
            continue

        choice = rng.randrange(100)
        if choice < 29:
            operations.append(("heappush", _random_int64(rng)))
        elif choice < 52:
            operations.append(("heappop", None))
        elif choice < 76:
            operations.append(("heappushpop", _random_int64(rng)))
        elif choice < 96:
            operations.append(("heapreplace", _random_int64(rng)))
        else:
            values = [_random_int64(rng) for _ in range(rng.randrange(33))]
            operations.append(("heapify", values))
    return operations


def test_seeded_randomized_operation_sequences(heapq_cli: Path) -> None:
    rng = random.Random(20261201)
    operations: list[Operation] = []
    ordinary_values = [-7, -3, -1, 0, 0, 0, 1, 3, 7]

    for step in range(2_000):
        if step % 47 == 0:
            values = [rng.choice(ordinary_values) for _ in range(rng.randrange(65))]
            if step == 0:
                values.extend([INT64_MIN, INT64_MAX])
            operations.append(("heapify", values))
            continue

        operation = rng.choice(("heappush", "heappop", "heappushpop", "heapreplace"))
        if operation == "heappop":
            operations.append((operation, None))
        else:
            if rng.randrange(100) == 0:
                item = rng.choice((INT64_MIN, INT64_MAX))
            else:
                item = rng.choice(ordinary_values)
            operations.append((operation, item))

    run_and_compare(heapq_cli, operations, context="seed=20261201")


def test_adversarial_sift_paths_and_large_heap(heapq_cli: Path) -> None:
    operations: list[Operation] = [
        ("heapify", [0, 5, 3]),
        ("heapreplace", 10),
        ("heapify", [0, 1, 1]),
        ("heapreplace", 2),
        ("heapify", [0, 1]),
        ("heapreplace", 9),
        ("heapify", [0, 1, 2]),
        ("heapreplace", 1),
        ("heapify", list(range(2048, 0, -1))),
        ("heappush", INT64_MIN),
        ("heappush", INT64_MAX),
        ("heappushpop", 0),
        ("heapreplace", INT64_MAX),
    ]
    operations.extend(("heappop", None) for _ in range(2050))
    run_and_compare(heapq_cli, operations, context="adversarial-sift-paths")


def test_million_seeded_randomized_operations(heapq_cli: Path) -> None:
    total_operations = 0
    for seed_offset in range(100):
        seed = 51202600 + seed_offset
        operations = _million_operation_sequence(seed)
        assert len(operations) == 10_000
        run_and_compare(heapq_cli, operations, context=f"seed={seed}")
        total_operations += len(operations)
    assert total_operations == 1_000_000
