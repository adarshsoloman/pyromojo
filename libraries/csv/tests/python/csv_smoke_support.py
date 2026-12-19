"""Binary-safe framing and pinned-toolchain helpers for CSV smoke tests."""

from __future__ import annotations

import os
import struct
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
CLI_SOURCE = ROOT / "libraries/csv/tests/python/cli/csv_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/csv/mojo"
EXPECTED_MOJO_VERSION = "Mojo 1.2.0 (2016d0cd)"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
EXPECTED_ORACLE_VERSION = "3.12.3"

STATUS_OK = 0
STATUS_ERROR = 1

OP_PARSE = 1
OP_WRITE = 2
OP_GET_DIALECT = 3
OP_LIST_DIALECTS = 4

DFLAG_HAS_QUOTE = 1
DFLAG_HAS_ESCAPE = 2
DFLAG_DOUBLEQUOTE = 4
DFLAG_SKIPINITIALSPACE = 8
DFLAG_STRICT = 16

MAX_FRAME_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True)
class DialectSpec:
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
    field_size_limit: int = 131072


DEFAULT_DIALECT = DialectSpec()


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _enc_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return _u32(len(raw)) + raw


def _flags(dialect: DialectSpec) -> int:
    flags = 0
    if dialect.has_quotechar:
        flags |= DFLAG_HAS_QUOTE
    if dialect.has_escapechar:
        flags |= DFLAG_HAS_ESCAPE
    if dialect.doublequote:
        flags |= DFLAG_DOUBLEQUOTE
    if dialect.skipinitialspace:
        flags |= DFLAG_SKIPINITIALSPACE
    if dialect.strict:
        flags |= DFLAG_STRICT
    return flags


def _encode_dialect(dialect: DialectSpec) -> bytes:
    return (
        bytes([_flags(dialect)])
        + _enc_string(dialect.delimiter)
        + _enc_string(dialect.quotechar)
        + _enc_string(dialect.escapechar)
        + _enc_string(dialect.lineterminator)
        + _i64(dialect.quoting)
        + _i64(dialect.field_size_limit)
    )


def _frame(body: bytes) -> bytes:
    return _u32(len(body)) + body


def encode_parse_request(text: str, dialect: DialectSpec = DEFAULT_DIALECT) -> bytes:
    body = bytes([OP_PARSE]) + _encode_dialect(dialect) + _enc_string(text)
    return _frame(body)


def encode_write_request(
    rows: Iterable[Iterable[str]], dialect: DialectSpec = DEFAULT_DIALECT
) -> bytes:
    materialized = [list(row) for row in rows]
    body = bytearray([OP_WRITE])
    body += _encode_dialect(dialect)
    body += _u32(len(materialized))
    for row in materialized:
        body += _u32(len(row))
        for field in row:
            body += _enc_string(field)
    return _frame(bytes(body))


def encode_get_dialect_request(name: str) -> bytes:
    body = bytes([OP_GET_DIALECT]) + _encode_dialect(DialectSpec()) + _enc_string(name)
    return _frame(body)


def encode_list_dialects_request() -> bytes:
    body = bytes([OP_LIST_DIALECTS]) + _encode_dialect(DialectSpec())
    return _frame(body)


def parse_responses(data: bytes) -> list[tuple[int, bytes]]:
    responses: list[tuple[int, bytes]] = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError(f"truncated response frame header at {offset}")
        length = struct.unpack_from(">I", data, offset)[0]
        offset += 4
        if length < 5:
            raise AssertionError(f"response frame too short: {length}")
        if len(data) - offset < length:
            raise AssertionError(
                f"truncated response body: need {length}, have {len(data) - offset}"
            )
        body = data[offset : offset + length]
        offset += length
        status = body[0]
        payload_length = struct.unpack_from(">I", body, 1)[0]
        if payload_length != len(body) - 5:
            raise AssertionError(f"bad payload length {payload_length} for body {len(body)}")
        responses.append((status, body[5:]))
    return responses


class PayloadReader:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.offset = 0

    def read_u32(self) -> int:
        if len(self.payload) - self.offset < 4:
            raise AssertionError("truncated response u32")
        value = struct.unpack_from(">I", self.payload, self.offset)[0]
        self.offset += 4
        return value

    def read_i64(self) -> int:
        if len(self.payload) - self.offset < 8:
            raise AssertionError("truncated response i64")
        value = struct.unpack_from(">q", self.payload, self.offset)[0]
        self.offset += 8
        return value

    def read_string(self) -> str:
        length = self.read_u32()
        if length > len(self.payload) - self.offset:
            raise AssertionError("truncated response string")
        raw = self.payload[self.offset : self.offset + length]
        self.offset += length
        return raw.decode("utf-8")

    def read_rows(self) -> list[list[str]]:
        row_count = self.read_u32()
        rows: list[list[str]] = []
        for _ in range(row_count):
            field_count = self.read_u32()
            rows.append([self.read_string() for _ in range(field_count)])
        self.finish()
        return rows

    def read_text(self) -> str:
        text = self.read_string()
        self.finish()
        return text

    def read_dialect(self) -> DialectSpec:
        if self.offset >= len(self.payload):
            raise AssertionError("truncated dialect flags")
        flags = self.payload[self.offset]
        self.offset += 1
        delimiter = self.read_string()
        quotechar = self.read_string()
        escapechar = self.read_string()
        lineterminator = self.read_string()
        quoting = self.read_i64()
        self.finish()
        return DialectSpec(
            delimiter=delimiter,
            quotechar=quotechar,
            has_quotechar=bool(flags & DFLAG_HAS_QUOTE),
            escapechar=escapechar,
            has_escapechar=bool(flags & DFLAG_HAS_ESCAPE),
            doublequote=bool(flags & DFLAG_DOUBLEQUOTE),
            skipinitialspace=bool(flags & DFLAG_SKIPINITIALSPACE),
            lineterminator=lineterminator,
            quoting=quoting,
            strict=bool(flags & DFLAG_STRICT),
        )

    def read_names(self) -> list[str]:
        count = self.read_u32()
        names = [self.read_string() for _ in range(count)]
        self.finish()
        return names

    def finish(self) -> None:
        if self.offset != len(self.payload):
            raise AssertionError(f"trailing response bytes: {len(self.payload) - self.offset}")


def decode_error(payload: bytes) -> str:
    return payload.decode("utf-8")


def mojo_environment() -> dict[str, str]:
    if not MOJO.is_file():
        raise AssertionError(f"pinned Mojo compiler missing: {MOJO}")
    if not MODULAR_HOME.is_dir():
        raise AssertionError(f"pinned MODULAR_HOME missing: {MODULAR_HOME}")
    environment = os.environ.copy()
    environment["MODULAR_HOME"] = str(MODULAR_HOME)
    return environment


def check_pinned_toolchain() -> str:
    probe = subprocess.run(
        [str(MOJO), "--version"],
        capture_output=True,
        text=True,
        timeout=30,
        env=mojo_environment(),
    )
    version = (probe.stdout + probe.stderr).strip()
    if probe.returncode != 0 or version != EXPECTED_MOJO_VERSION:
        raise AssertionError(
            f"need pinned {EXPECTED_MOJO_VERSION} at {MOJO}; got {version!r} "
            f"(exit {probe.returncode})"
        )
    return version


def check_oracle_python() -> str:
    probe = subprocess.run(
        [
            str(ORACLE_PYTHON),
            "-c",
            "import sys; print('.'.join(map(str, sys.version_info[:3])))",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    version = probe.stdout.strip()
    if probe.returncode != 0 or version != EXPECTED_ORACLE_VERSION:
        raise AssertionError(
            f"need CPython {EXPECTED_ORACLE_VERSION} at {ORACLE_PYTHON}; "
            f"got {version!r} (exit {probe.returncode})"
        )
    return version


def build_cli(output: Path) -> Path:
    check_pinned_toolchain()
    result = subprocess.run(
        [
            str(MOJO),
            "build",
            str(CLI_SOURCE),
            "-I",
            str(PACKAGE_INCLUDE),
            "-o",
            str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
        env=mojo_environment(),
    )
    if result.returncode != 0:
        raise AssertionError(
            "failed to build CSV development CLI\n"
            f"exit: {result.returncode}\n"
            f"stdout:\n{result.stdout[-4000:]}\n"
            f"stderr:\n{result.stderr[-4000:]}"
        )
    if result.stderr.strip():
        raise AssertionError(f"CSV CLI build produced stderr:\n{result.stderr[-4000:]}")
    return output


def run_cli(binary: Path, frames: Iterable[bytes]) -> list[tuple[int, bytes]]:
    payload = b"".join(frames)
    result = subprocess.run(
        [str(binary)],
        input=payload,
        capture_output=True,
        timeout=120,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"CSV CLI exited {result.returncode}\n"
            f"stderr:\n{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    if result.stderr:
        raise AssertionError(
            f"CSV CLI wrote to stderr:\n{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    return parse_responses(result.stdout)
