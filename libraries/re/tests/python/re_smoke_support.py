"""Binary-framing and pinned-toolchain helpers for mojo_re smoke tests."""

from __future__ import annotations

import os
import struct
import subprocess
from collections.abc import Iterable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
CLI_SOURCE = ROOT / "libraries/re/tests/python/cli/re_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/re/mojo"
EXPECTED_MOJO_VERSION = "Mojo 1.2.0 (2016d0cd)"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
EXPECTED_ORACLE_VERSION = "3.12.3"

STATUS_OK = 0
STATUS_ERROR = 1

OP_SEARCH = 1
OP_MATCH = 2
OP_FULLMATCH = 3
OP_FINDALL = 4
OP_FINDITER = 5
OP_SPLIT = 6
OP_SUB = 7
OP_SUBN = 8
OP_ESCAPE = 9
OP_COMPILE = 10
OP_EXPAND = 11
OP_GROUP_NAMED = 12
OP_GROUP_INDEX = 13

FLAG_IGNORECASE = 2
FLAG_MULTILINE = 8
FLAG_DOTALL = 16
FLAG_VERBOSE = 64
FLAG_ASCII = 256

MAX_FRAME_BYTES = 64 * 1024 * 1024


def _enc_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return struct.pack(">I", len(raw)) + raw


def encode_request(
    op: int,
    pattern: str = "",
    *,
    flags: int = 0,
    string: str = "",
    arg1: int = 0,
    arg2: int = -1,
    repl: str = "",
) -> bytes:
    body = (
        bytes([op])
        + _enc_string(pattern)
        + struct.pack(">q", flags)
        + _enc_string(string)
        + struct.pack(">q", arg1)
        + struct.pack(">q", arg2)
        + _enc_string(repl)
    )
    if len(body) > MAX_FRAME_BYTES:
        raise ValueError("smoke request exceeds frame limit")
    return struct.pack(">I", len(body)) + body


def parse_responses(data: bytes) -> list[tuple[int, str]]:
    responses: list[tuple[int, str]] = []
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
        responses.append((status, body[5:].decode("utf-8")))
    if offset != len(data):
        raise AssertionError(f"trailing response bytes: {len(data) - offset}")
    return responses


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
            "failed to build re development CLI\n"
            f"exit: {result.returncode}\n"
            f"stdout:\n{result.stdout[-4000:]}\n"
            f"stderr:\n{result.stderr[-4000:]}"
        )
    if result.stderr.strip():
        raise AssertionError(f"re CLI build produced stderr:\n{result.stderr[-4000:]}")
    if not output.is_file():
        raise AssertionError(f"re CLI binary missing after build: {output}")
    return output


def run_cli(binary: Path, frames: Iterable[bytes]) -> list[tuple[int, str]]:
    payload = b"".join(frames)
    result = subprocess.run(
        [str(binary)],
        input=payload,
        capture_output=True,
        timeout=120,
        env=mojo_environment(),
    )
    if result.returncode != 0:
        raise AssertionError(
            f"re CLI exited {result.returncode}\n"
            f"stderr:\n{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    if result.stderr:
        raise AssertionError(
            f"re CLI wrote stderr:\n{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    return parse_responses(result.stdout)
