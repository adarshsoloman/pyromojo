"""CPython 3.12.3 timing driver for the Difflib benchmark dataset.

Run with the exact oracle interpreter:

    /usr/bin/python3.12 benchmark_difflib.py <dataset.bin>

It reads the shared binary dataset, performs warm-ups and timed samples, and
prints one ``WORKLOAD`` line per workload. Statistics are computed by the
orchestrator so both implementations use identical formulas.
"""

from __future__ import annotations

import difflib
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import workloads as W  # noqa: E402

SAMPLES = 7
WARMUPS = 5


def _sequences(workload: W.Workload) -> tuple[list, list, list]:
    if workload.value_kind == "int":
        return workload.a, workload.b, workload.a2
    if workload.value_kind == "char":
        return W.format_char(workload.a), W.format_char(workload.b), W.format_char(workload.a2)
    if workload.value_kind == "text":
        crlf = bool(workload.flags & W.FLAG_CRLF)
        last = bool(workload.flags & W.FLAG_LAST_NO_NEWLINE)
        return (
            W.format_text(workload.a, crlf, last),
            W.format_text(workload.b, crlf, last),
            [],
        )
    raise ValueError(workload.value_kind)


def _op_value(matcher: difflib.SequenceMatcher, category: str, n: int) -> int:
    if category == "find":
        match = matcher.find_longest_match()
        return match.a + match.b + match.size
    if category == "blocks":
        blocks = matcher.get_matching_blocks()
        return len(blocks) + (blocks[-1].size if blocks else 0)
    if category == "opcodes":
        codes = matcher.get_opcodes()
        return len(codes) + (codes[-1][4] if codes else 0)
    if category == "grouped":
        groups = list(matcher.get_grouped_opcodes(n))
        return len(groups) + (len(groups[0]) if groups else 0)
    if category == "ratio":
        return int(matcher.ratio() * 1_000_000.0)
    if category == "quick_ratio":
        return int(matcher.quick_ratio() * 1_000_000.0)
    if category == "real_quick_ratio":
        return int(matcher.real_quick_ratio() * 1_000_000.0)
    if category == "construct":
        return int(matcher.real_quick_ratio() * 1_000_000.0)
    raise ValueError(category)


def _measure_matcher(workload: W.Workload) -> tuple[list[int], int]:
    a, b, a2 = _sequences(workload)
    if workload.flags & W.FLAG_USE_JUNK:
        junk = W.ALPHABET[workload.junk]
        isjunk = lambda value: value == junk  # noqa: E731
    else:
        isjunk = None
    autojunk = bool(workload.flags & W.FLAG_AUTOJUNK)
    category = workload.category
    n = workload.n
    reps = workload.reps
    samples: list[int] = []
    checksum = 0

    if workload.scenario == "cold":
        for _ in range(WARMUPS):
            for _ in range(reps):
                matcher = difflib.SequenceMatcher(isjunk, a, b, autojunk)
                checksum += _op_value(matcher, category, n)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                matcher = difflib.SequenceMatcher(isjunk, a, b, autojunk)
                acc += _op_value(matcher, category, n)
            samples.append(time.perf_counter_ns() - start)
            checksum += acc
    elif workload.scenario == "reuse":
        matcher = difflib.SequenceMatcher(isjunk, a, b, autojunk)
        for _ in range(WARMUPS):
            for rep in range(reps):
                matcher.set_seq1(a2 if rep % 2 == 0 else a)
                checksum += _op_value(matcher, category, n)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for rep in range(reps):
                matcher.set_seq1(a2 if rep % 2 == 0 else a)
                acc += _op_value(matcher, category, n)
            samples.append(time.perf_counter_ns() - start)
            checksum += acc
    else:
        matcher = difflib.SequenceMatcher(isjunk, a, b, autojunk)
        checksum += _op_value(matcher, category, n)  # prime caches
        for _ in range(WARMUPS):
            for _ in range(reps):
                checksum += _op_value(matcher, category, n)
        for _ in range(SAMPLES):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(reps):
                acc += _op_value(matcher, category, n)
            samples.append(time.perf_counter_ns() - start)
            checksum += acc
    return samples, checksum


def _measure_text(workload: W.Workload) -> tuple[list[int], int]:
    a, b, _ = _sequences(workload)
    function = difflib.unified_diff if workload.category == "unified" else difflib.context_diff
    args = (
        a,
        b,
        workload.fromfile,
        workload.tofile,
        workload.fromfiledate,
        workload.tofiledate,
        workload.n,
        workload.lineterm,
    )
    samples: list[int] = []
    checksum = 0
    for _ in range(WARMUPS):
        for _ in range(workload.reps):
            lines = list(function(*args))
            checksum += len(lines)
    for _ in range(SAMPLES):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            lines = list(function(*args))
            acc += len(lines)
        samples.append(time.perf_counter_ns() - start)
        checksum += acc
    return samples, checksum


def _measure_close(workload: W.Workload) -> tuple[list[int], int]:
    word = W.tokens_to_string(workload.word)
    possibilities = [W.tokens_to_string(candidate) for candidate in workload.possibilities]
    samples: list[int] = []
    checksum = 0
    for _ in range(WARMUPS):
        for _ in range(workload.reps):
            result = difflib.get_close_matches(word, possibilities, workload.n, workload.cutoff)
            checksum += len(result)
    for _ in range(SAMPLES):
        start = time.perf_counter_ns()
        acc = 0
        for _ in range(workload.reps):
            result = difflib.get_close_matches(word, possibilities, workload.n, workload.cutoff)
            acc += len(result)
        samples.append(time.perf_counter_ns() - start)
        checksum += acc
    return samples, checksum


def _measure(workload: W.Workload) -> tuple[list[int], int]:
    if workload.category == "close":
        return _measure_close(workload)
    if workload.category in {"unified", "context"}:
        return _measure_text(workload)
    return _measure_matcher(workload)


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        print(f"benchmark driver requires CPython 3.12.3, got {sys.version}", file=sys.stderr)
        return 2
    if len(sys.argv) != 2:
        print("usage: benchmark_difflib.py <dataset.bin>", file=sys.stderr)
        return 2
    workloads = W.read_dataset(Path(sys.argv[1]))
    print("IMPL python", flush=True)
    print(f"VERSION {sys.version.split()[0]}", flush=True)
    for workload in workloads:
        samples, checksum = _measure(workload)
        joined = " ".join(str(sample) for sample in samples)
        print(f"WORKLOAD {workload.id} {checksum} {len(samples)} {joined}", flush=True)
    print("END", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
