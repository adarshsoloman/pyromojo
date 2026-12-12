"""Typed framed transport and CPython 3.12.3 oracle helpers for Difflib."""

from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
ORACLE_ENV = "PYROMOJO_DIFFLIB_ORACLE"
RUNNER = Path(__file__).with_name("reference_runner.py")

OPS = {
    "blocks": 1,
    "opcodes": 2,
    "grouped": 3,
    "ratios": 4,
    "find": 5,
    "close": 6,
    "unified": 7,
    "context": 8,
    "set_seq1": 9,
    "set_seq2": 10,
    "set_seqs": 11,
}
KINDS = {"int": 0, "string": 1}
STATUS_OK = 0
STATUS_ERROR = 1


@dataclass
class Case:
    op: str
    kind: str
    a: list[Any] = field(default_factory=list)
    b: list[Any] = field(default_factory=list)
    a2: list[Any] = field(default_factory=list)
    b2: list[Any] = field(default_factory=list)
    autojunk: bool = True
    use_junk: bool = False
    junk: Any = 0
    n: int = 3
    cutoff: float = 0.6
    alo: int = 0
    ahi: int = -1
    blo: int = 0
    bhi: int = -1
    fromfile: str = ""
    tofile: str = ""
    fromfiledate: str = ""
    tofiledate: str = ""
    lineterm: str = "\n"
    possibilities: list[str] = field(default_factory=list)
    label: str = ""
    category: str = ""
    seed: int | None = None
    index: int | None = None

    def describe(self) -> str:
        return (
            f"category={self.category!r} label={self.label!r} op={self.op} "
            f"kind={self.kind} seed={self.seed!r} index={self.index!r} "
            f"a={self.a!r} b={self.b!r} a2={self.a2!r} b2={self.b2!r} "
            f"autojunk={self.autojunk} use_junk={self.use_junk} junk={self.junk!r} "
            f"n={self.n} cutoff={self.cutoff!r} bounds=({self.alo},{self.ahi},"
            f"{self.blo},{self.bhi}) fromfile={self.fromfile!r} tofile={self.tofile!r} "
            f"fromfiledate={self.fromfiledate!r} tofiledate={self.tofiledate!r} "
            f"lineterm={self.lineterm!r} possibilities={self.possibilities!r}"
        )


def _pack_value(kind: str, value: Any) -> bytes:
    if kind == "int":
        return struct.pack(">q", int(value))
    encoded = str(value).encode("utf-8")
    return struct.pack(">I", len(encoded)) + encoded


def _pack_values(kind: str, values: list[Any]) -> bytes:
    return b"".join(_pack_value(kind, value) for value in values)


def _pack_string(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return struct.pack(">I", len(encoded)) + encoded


def encode_case(case: Case) -> bytes:
    if case.op not in OPS or case.kind not in KINDS:
        raise ValueError(case.describe())
    flags = 0
    if case.use_junk:
        flags |= 1
    if case.autojunk:
        flags |= 2
    body = bytearray(struct.pack(">BBB", OPS[case.op], KINDS[case.kind], flags))
    body += struct.pack(">IIII", len(case.a), len(case.b), len(case.a2), len(case.b2))
    body += struct.pack(">qd", case.n, case.cutoff)
    body += struct.pack(">qqqq", case.alo, case.ahi, case.blo, case.bhi)
    body += _pack_values(case.kind, case.a)
    body += _pack_values(case.kind, case.b)
    body += _pack_values(case.kind, case.a2)
    body += _pack_values(case.kind, case.b2)
    body += _pack_value(case.kind, case.junk)
    for value in (case.fromfile, case.tofile, case.fromfiledate, case.tofiledate, case.lineterm):
        body += _pack_string(value)
    body += struct.pack(">I", len(case.possibilities))
    for value in case.possibilities:
        body += _pack_string(value)
    return struct.pack(">I", len(body)) + bytes(body)


def _read_u32(payload: bytes, offset: int) -> tuple[int, int]:
    if offset + 4 > len(payload):
        raise AssertionError("truncated u32 in native response")
    return struct.unpack_from(">I", payload, offset)[0], offset + 4


def _read_i64(payload: bytes, offset: int) -> tuple[int, int]:
    if offset + 8 > len(payload):
        raise AssertionError("truncated i64 in native response")
    return struct.unpack_from(">q", payload, offset)[0], offset + 8


def _read_f64(payload: bytes, offset: int) -> tuple[float, int]:
    if offset + 8 > len(payload):
        raise AssertionError("truncated f64 in native response")
    return struct.unpack_from(">d", payload, offset)[0], offset + 8


def _read_string(payload: bytes, offset: int) -> tuple[str, int]:
    size, offset = _read_u32(payload, offset)
    end = offset + size
    if end > len(payload):
        raise AssertionError("truncated UTF-8 string in native response")
    return payload[offset:end].decode("utf-8"), end


def _read_blocks(payload: bytes, offset: int) -> tuple[list[list[int]], int]:
    count, offset = _read_u32(payload, offset)
    blocks = []
    for _ in range(count):
        a, offset = _read_i64(payload, offset)
        b, offset = _read_i64(payload, offset)
        size, offset = _read_i64(payload, offset)
        blocks.append([a, b, size])
    return blocks, offset


def _read_opcodes(payload: bytes, offset: int) -> tuple[list[list[Any]], int]:
    tags = {0: "equal", 1: "replace", 2: "delete", 3: "insert"}
    count, offset = _read_u32(payload, offset)
    codes = []
    for _ in range(count):
        if offset >= len(payload):
            raise AssertionError("truncated opcode tag")
        tag = tags.get(payload[offset])
        offset += 1
        if tag is None:
            raise AssertionError("unknown native opcode tag")
        i1, offset = _read_i64(payload, offset)
        i2, offset = _read_i64(payload, offset)
        j1, offset = _read_i64(payload, offset)
        j2, offset = _read_i64(payload, offset)
        codes.append([tag, i1, i2, j1, j2])
    return codes, offset


def _read_groups(payload: bytes, offset: int) -> tuple[list[list[list[Any]]], int]:
    count, offset = _read_u32(payload, offset)
    groups = []
    for _ in range(count):
        group, offset = _read_opcodes(payload, offset)
        groups.append(group)
    return groups, offset


def _read_strings(payload: bytes, offset: int) -> tuple[list[str], int]:
    count, offset = _read_u32(payload, offset)
    values = []
    for _ in range(count):
        value, offset = _read_string(payload, offset)
        values.append(value)
    return values, offset


def _decode_payload(op: str, payload: bytes, callback: bool = False) -> Any:
    offset = 0
    if callback:
        blocks, offset = _read_blocks(payload, offset)
        codes, offset = _read_opcodes(payload, offset)
        groups, offset = _read_groups(payload, offset)
        ratios = []
        for _ in range(3):
            value, offset = _read_f64(payload, offset)
            ratios.append(value)
        if offset != len(payload):
            raise AssertionError("trailing bytes in callback response")
        return {"blocks": blocks, "opcodes": codes, "grouped": groups, "ratios": ratios}
    if op in {"blocks", "find"}:
        if op == "blocks":
            value, offset = _read_blocks(payload, offset)
        else:
            a, offset = _read_i64(payload, offset)
            b, offset = _read_i64(payload, offset)
            size, offset = _read_i64(payload, offset)
            value = [a, b, size]
    elif op == "opcodes":
        value, offset = _read_opcodes(payload, offset)
    elif op == "grouped":
        value = []
        count, offset = _read_u32(payload, offset)
        for _ in range(count):
            group, offset = _read_opcodes(payload, offset)
            value.append(group)
    elif op == "ratios":
        value = []
        for _ in range(3):
            item, offset = _read_f64(payload, offset)
            value.append(item)
    elif op in {"close", "unified", "context"}:
        value, offset = _read_strings(payload, offset)
    elif op in {"set_seq1", "set_seq2", "set_seqs"}:
        blocks, offset = _read_blocks(payload, offset)
        codes, offset = _read_opcodes(payload, offset)
        ratio, offset = _read_f64(payload, offset)
        value = {"blocks": blocks, "opcodes": codes, "ratio": ratio}
    else:
        raise AssertionError(f"unknown operation {op!r}")
    if offset != len(payload):
        raise AssertionError(f"trailing bytes in {op} response")
    return value


def _parse_frames(data: bytes) -> list[tuple[int, bytes]]:
    frames = []
    offset = 0
    while offset < len(data):
        size, offset = _read_u32(data, offset)
        if size < 1 or offset + size > len(data):
            raise AssertionError("truncated native response frame")
        status = data[offset]
        frames.append((status, data[offset + 1 : offset + size]))
        offset += size
    return frames


def run_native(cli: Path, cases: list[Case], callback: bool = False) -> list[Any]:
    request = b"".join(encode_case(case) for case in cases)
    result = subprocess.run(
        [str(cli)],
        input=request,
        capture_output=True,
        timeout=600,
    )
    if result.returncode != 0:
        stderr = result.stderr.decode(errors="replace")
        raise AssertionError(f"native CLI crashed with exit {result.returncode}: {stderr}")
    frames = _parse_frames(result.stdout)
    if len(frames) != len(cases):
        raise AssertionError(f"expected {len(cases)} frames, got {len(frames)}")
    results = []
    for case, (status, payload) in zip(cases, frames, strict=True):
        if status == STATUS_ERROR:
            results.append({"error": payload.decode("utf-8")})
        else:
            results.append(_decode_payload(case.op, payload, callback))
    return results


def find_oracle() -> Path:
    candidates = [os.environ.get(ORACLE_ENV), "/usr/bin/python3.12", sys.executable]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(candidate)
        if not path.exists():
            continue
        check = subprocess.run(
            [str(path), "-c", "import sys; print('.'.join(map(str, sys.version_info[:3])))"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if check.returncode == 0 and check.stdout.strip() == "3.12.3":
            return path
    raise RuntimeError("exact CPython 3.12.3 oracle not found; set PYROMOJO_DIFFLIB_ORACLE")


def run_reference(cases: list[Case]) -> tuple[dict[str, Any], list[Any]]:
    oracle = find_oracle()
    payload = json.dumps([case.__dict__ for case in cases], ensure_ascii=False)
    result = subprocess.run(
        [str(oracle), str(RUNNER)],
        input=payload,
        capture_output=True,
        text=True,
        timeout=600,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"CPython reference runner failed with exit {result.returncode}:\n{result.stderr}"
        )
    response = json.loads(result.stdout)
    return response["environment"], response["results"]


def format_mismatch(case: Case, expected: Any, actual: Any) -> str:
    return (
        "Difflib differential mismatch\n"
        f"{case.describe()}\n"
        f"CPython expected: {expected!r}\n"
        f"Mojo actual:      {actual!r}"
    )
