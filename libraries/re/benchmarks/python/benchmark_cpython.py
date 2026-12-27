"""CPython 3.12.3 regex benchmark/validation driver.

Run only with exact CPython 3.12.3:

    /usr/bin/python3.12 benchmark_cpython.py dataset.bin [--validate]

Timing mode prints one ``WORKLOAD id checksum sample_count samples...`` line
per benchmark (nanoseconds). Validation mode writes a canonical binary result
stream to stdout for exact comparison with the Mojo driver. Dataset loading,
input preparation, and pattern compilation outside timed regions follow the
documented methodology; compile workloads time cold ``re.compile`` with
``re.purge()`` outside the timed interval.
"""

from __future__ import annotations

import re
import struct
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

BENCH = Path(__file__).resolve().parents[1]
if str(BENCH) not in sys.path:
    sys.path.insert(0, str(BENCH))

import workloads as W  # noqa: E402


@dataclass(frozen=True)
class Record:
    id: str
    op: int
    flags: int
    pattern: str
    payload_index: int
    arg1: int
    arg2: int
    repl: str
    reps: int
    warmups: int
    samples: int


class Dataset:
    def __init__(self, data: bytes):
        if len(data) < 12 or data[:8] != W.DATASET_MAGIC:
            raise ValueError("dataset: bad magic")
        self.data = data
        self.offset = 8
        payload_count = self._u32()
        self.payload_offsets: list[tuple[int, int]] = []
        for _ in range(payload_count):
            size = self._u32()
            if self.offset + size > len(data):
                raise ValueError("dataset: truncated payload")
            self.payload_offsets.append((self.offset, size))
            self.offset += size
        workload_count = self._u32()
        self.records: list[Record] = []
        for _ in range(workload_count):
            self.records.append(self._record())
        if self.offset != len(data):
            raise ValueError("dataset: trailing bytes")

    def _u32(self) -> int:
        if self.offset + 4 > len(self.data):
            raise ValueError("dataset: truncated u32")
        value = struct.unpack_from(">I", self.data, self.offset)[0]
        self.offset += 4
        return value

    def _u8(self) -> int:
        if self.offset >= len(self.data):
            raise ValueError("dataset: truncated u8")
        value = self.data[self.offset]
        self.offset += 1
        return value

    def _i64(self) -> int:
        if self.offset + 8 > len(self.data):
            raise ValueError("dataset: truncated i64")
        value = struct.unpack_from(">q", self.data, self.offset)[0]
        self.offset += 8
        return value

    def _string(self) -> str:
        size = self._u32()
        if self.offset + size > len(self.data):
            raise ValueError("dataset: truncated string")
        raw = self.data[self.offset : self.offset + size]
        self.offset += size
        return raw.decode("utf-8")

    def _record(self) -> Record:
        return Record(
            id=self._string(),
            op=self._u8(),
            flags=self._i64(),
            pattern=self._string(),
            payload_index=self._i64(),
            arg1=self._i64(),
            arg2=self._i64(),
            repl=self._string(),
            reps=self._i64(),
            warmups=self._i64(),
            samples=self._i64(),
        )

    def payload(self, record: Record) -> str | None:
        if record.payload_index < 0:
            return None
        if record.payload_index >= len(self.payload_offsets):
            raise ValueError("dataset: bad payload index")
        offset, size = self.payload_offsets[record.payload_index]
        return self.data[offset : offset + size].decode("utf-8")


class Encoder:
    def __init__(self) -> None:
        self.out = bytearray()

    def i64(self, value: int) -> None:
        self.out += struct.pack(">q", value)

    def string(self, value: str) -> None:
        raw = value.encode("utf-8")
        self.i64(len(raw))
        self.out += raw

    def opt_string(self, value: str | None) -> None:
        if value is None:
            self.i64(0)
        else:
            self.i64(1)
            self.string(value)


def _region(length: int, pos: int, endpos: int) -> tuple[int, int]:
    if pos < 0:
        p = 0
    elif pos > length:
        p = length
    else:
        p = pos
    if endpos == -1:
        e = length
    elif endpos < 0:
        e = 0
    elif endpos > length:
        e = length
    else:
        e = endpos
    return p, e


def _ordered_groupindex(pattern_obj: re.Pattern[str]) -> list[tuple[str, int]]:
    items = list(pattern_obj.groupindex.items())
    items.sort(key=lambda pair: pair[1])
    return items


def match_record(m: re.Match[str] | None) -> dict[str, Any] | None:
    if m is None:
        return None
    ordered = _ordered_groupindex(m.re)
    groupdict = {name: m.group(name) for name, _ in ordered}
    return {
        "span": list(m.span()),
        "group": m.group(0),
        "groups": [None if g is None else g for g in m.groups()],
        "groupdict": groupdict,
        "lastindex": -1 if m.lastindex is None else m.lastindex,
        "lastgroup": m.lastgroup,
        "pos": m.pos,
        "endpos": m.endpos,
        "regs": [list(reg) for reg in m.regs],
    }


def encode_match(encoder: Encoder, record: dict[str, Any] | None) -> None:
    if record is None:
        encoder.i64(0)
        return
    encoder.i64(1)
    encoder.i64(record["span"][0])
    encoder.i64(record["span"][1])
    encoder.opt_string(record["group"])
    groups = record["groups"]
    encoder.i64(len(groups))
    for value in groups:
        encoder.opt_string(value)
    groupdict = record["groupdict"]
    encoder.i64(len(groupdict))
    for name, value in groupdict.items():
        encoder.string(name)
        encoder.opt_string(value)
    encoder.i64(record["lastindex"])
    encoder.opt_string(record["lastgroup"])
    encoder.i64(record["pos"])
    encoder.i64(record["endpos"])
    regs = record["regs"]
    encoder.i64(len(regs))
    for start, end in regs:
        encoder.i64(start)
        encoder.i64(end)


def adapt_findall(raw: list[Any], groups: int) -> list[list[str]]:
    rows: list[list[str]] = []
    for item in raw:
        if groups in (0, 1):
            rows.append(["" if item is None else item])
        else:
            rows.append(["" if value is None else value for value in item])
    return rows


def encode_pattern(encoder: Encoder, compiled: re.Pattern[str]) -> None:
    encoder.string(compiled.pattern)
    encoder.i64(compiled.flags)
    encoder.i64(compiled.groups)
    ordered = _ordered_groupindex(compiled)
    encoder.i64(len(ordered))
    for name, gid in ordered:
        encoder.string(name)
        encoder.i64(gid)


def evaluate(record: Record, payload: str | None) -> bytes:
    encoder = Encoder()
    op = record.op
    pattern = record.pattern
    flags = record.flags
    if op == W.OP_PREPARE_ONLY:
        return b""
    if op == W.OP_COMPILE:
        compiled = re.compile(pattern, flags)
        encode_pattern(encoder, compiled)
        return bytes(encoder.out)
    if op == W.OP_ESCAPE:
        encoder.string(re.escape(pattern))
        return bytes(encoder.out)
    text = "" if payload is None else payload
    if op == W.OP_COMPILE_SEARCH:
        compiled = re.compile(pattern, flags)
        encode_match(encoder, match_record(compiled.search(text)))
        return bytes(encoder.out)
    compiled = re.compile(pattern, flags)
    if op in (W.OP_SEARCH, W.OP_MATCH, W.OP_FULLMATCH):
        pos, endpos = _region(len(text), record.arg1, record.arg2)
        if endpos < pos:
            encode_match(encoder, None)
        elif op == W.OP_SEARCH:
            encode_match(encoder, match_record(compiled.search(text, pos, endpos)))
        elif op == W.OP_MATCH:
            encode_match(encoder, match_record(compiled.match(text, pos, endpos)))
        else:
            encode_match(encoder, match_record(compiled.fullmatch(text, pos, endpos)))
        return bytes(encoder.out)
    if op == W.OP_FINDALL:
        pos, endpos = _region(len(text), record.arg1, record.arg2)
        if endpos < pos:
            rows: list[list[str]] = []
        else:
            raw = list(compiled.findall(text, pos, endpos))
            rows = adapt_findall(raw, compiled.groups)
        encoder.i64(len(rows))
        for row in rows:
            encoder.i64(len(row))
            for value in row:
                encoder.string(value)
        return bytes(encoder.out)
    if op == W.OP_FINDITER:
        pos, endpos = _region(len(text), record.arg1, record.arg2)
        matches = [] if endpos < pos else list(compiled.finditer(text, pos, endpos))
        encoder.i64(len(matches))
        for match in matches:
            encode_match(encoder, match_record(match))
        return bytes(encoder.out)
    if op == W.OP_SPLIT:
        parts = compiled.split(text, record.arg1)
        encoder.i64(len(parts))
        for part in parts:
            encoder.opt_string(part)
        return bytes(encoder.out)
    if op == W.OP_SUB:
        encoder.string(compiled.sub(record.repl, text, record.arg1))
        return bytes(encoder.out)
    if op == W.OP_SUBN:
        output, count = compiled.subn(record.repl, text, record.arg1)
        encoder.string(output)
        encoder.i64(count)
        return bytes(encoder.out)
    raise ValueError(f"unknown operation {op}")


def _match_guard(m: re.Match[str] | None) -> int:
    if m is None:
        return 0
    lastindex = -1 if m.lastindex is None else m.lastindex
    return 1 + (m.end() - m.start()) * 1000003 + (lastindex + 1)


def _utf8_len(text: str) -> int:
    return len(text.encode("utf-8"))


def measure(record: Record, payload: str | None) -> tuple[int, list[int]]:
    op = record.op
    pattern = record.pattern
    flags = record.flags
    if op == W.OP_PREPARE_ONLY:
        if payload is None:
            return 0, [0]
        return _utf8_len(payload), [0]
    checksum = 0
    samples: list[int] = []
    if op == W.OP_COMPILE:
        if record.reps != 1:
            raise ValueError("compile workloads require reps=1 for cold timing")
        pattern_bytes = len(pattern.encode("utf-8"))

        def compile_once() -> int:
            re.purge()
            compiled = re.compile(pattern, flags)
            return compiled.groups * 1000003 + pattern_bytes

        for _ in range(record.warmups):
            checksum += compile_once()
        for _ in range(record.samples):
            re.purge()
            start = time.perf_counter_ns()
            compiled = re.compile(pattern, flags)
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += compiled.groups * 1000003 + pattern_bytes
        return checksum, samples

    if op == W.OP_ESCAPE:
        text = pattern

        def escape_once() -> int:
            return _utf8_len(re.escape(text))

        for _ in range(record.warmups):
            for _ in range(record.reps):
                checksum += escape_once()
        for _ in range(record.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(record.reps):
                acc += escape_once()
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return checksum, samples

    text = "" if payload is None else payload
    if op == W.OP_COMPILE_SEARCH:
        if record.reps != 1:
            raise ValueError("compile_search workloads require reps=1 for cold timing")

        def compile_search_once() -> int:
            re.purge()
            compiled = re.compile(pattern, flags)
            return _match_guard(compiled.search(text))

        for _ in range(record.warmups):
            checksum += compile_search_once()
        for _ in range(record.samples):
            re.purge()
            start = time.perf_counter_ns()
            compiled = re.compile(pattern, flags)
            matched = compiled.search(text)
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += _match_guard(matched)
        return checksum, samples

    compiled = re.compile(pattern, flags)
    if op in (W.OP_SEARCH, W.OP_MATCH, W.OP_FULLMATCH):
        pos, endpos = _region(len(text), record.arg1, record.arg2)

        def match_once() -> int:
            if endpos < pos:
                return _match_guard(None)
            if op == W.OP_SEARCH:
                return _match_guard(compiled.search(text, pos, endpos))
            if op == W.OP_MATCH:
                return _match_guard(compiled.match(text, pos, endpos))
            return _match_guard(compiled.fullmatch(text, pos, endpos))

        for _ in range(record.warmups):
            for _ in range(record.reps):
                checksum += match_once()
        for _ in range(record.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(record.reps):
                acc += match_once()
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return checksum, samples

    if op == W.OP_FINDALL:
        pos, endpos = _region(len(text), record.arg1, record.arg2)

        def findall_once() -> int:
            if endpos < pos:
                return 0
            return len(compiled.findall(text, pos, endpos))

        for _ in range(record.warmups):
            for _ in range(record.reps):
                checksum += findall_once()
        for _ in range(record.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(record.reps):
                acc += findall_once()
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return checksum, samples

    if op == W.OP_FINDITER:
        pos, endpos = _region(len(text), record.arg1, record.arg2)

        def finditer_once() -> int:
            if endpos < pos:
                return 0
            return len(list(compiled.finditer(text, pos, endpos)))

        for _ in range(record.warmups):
            for _ in range(record.reps):
                checksum += finditer_once()
        for _ in range(record.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(record.reps):
                acc += finditer_once()
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return checksum, samples

    if op == W.OP_SPLIT:

        def split_once() -> int:
            return len(compiled.split(text, record.arg1))

        for _ in range(record.warmups):
            for _ in range(record.reps):
                checksum += split_once()
        for _ in range(record.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(record.reps):
                acc += split_once()
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return checksum, samples

    if op == W.OP_SUB:

        def sub_once() -> int:
            return _utf8_len(compiled.sub(record.repl, text, record.arg1))

        for _ in range(record.warmups):
            for _ in range(record.reps):
                checksum += sub_once()
        for _ in range(record.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(record.reps):
                acc += sub_once()
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return checksum, samples

    if op == W.OP_SUBN:

        def subn_once() -> int:
            output, count = compiled.subn(record.repl, text, record.arg1)
            return _utf8_len(output) * 1000003 + count

        for _ in range(record.warmups):
            for _ in range(record.reps):
                checksum += subn_once()
        for _ in range(record.samples):
            start = time.perf_counter_ns()
            acc = 0
            for _ in range(record.reps):
                acc += subn_once()
            stop = time.perf_counter_ns()
            samples.append(stop - start)
            checksum += acc
        return checksum, samples

    raise ValueError(f"unknown operation {op}")


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        print(
            "benchmark_cpython.py requires CPython 3.12.3, got " + sys.version,
            file=sys.stderr,
        )
        return 2
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] != "--validate"):
        print(
            "usage: benchmark_cpython.py <dataset.bin> [--validate]",
            file=sys.stderr,
        )
        return 2
    validate_only = len(sys.argv) == 3 and sys.argv[2] == "--validate"
    dataset = Dataset(Path(sys.argv[1]).read_bytes())
    if validate_only:
        out = bytearray(W.VALIDATION_MAGIC)
        out += struct.pack(">q", len(dataset.records))
        for record in dataset.records:
            result = evaluate(record, dataset.payload(record))
            id_raw = record.id.encode("utf-8")
            out += struct.pack(">q", len(id_raw)) + id_raw
            out += struct.pack(">q", len(result)) + result
        sys.stdout.buffer.write(out)
        sys.stdout.buffer.flush()
        return 0
    print("IMPL cpython")
    print("VERSION 3.12.3")
    for record in dataset.records:
        checksum, samples = measure(record, dataset.payload(record))
        values = " ".join(str(value) for value in samples)
        print(f"WORKLOAD {record.id} {checksum} {len(samples)} {values}".rstrip())
    print("END")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
