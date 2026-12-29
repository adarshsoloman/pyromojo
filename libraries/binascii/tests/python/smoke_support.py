"""Framed CLI and pinned-toolchain helpers for mojo_binascii smoke tests."""

from __future__ import annotations

import os
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
CLI_SOURCE = ROOT / "libraries/binascii/tests/python/cli/binascii_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/binascii/mojo"
EXPECTED_MOJO_VERSION = "Mojo 1.2.0 (2016d0cd)"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
EXPECTED_ORACLE_VERSION = "3.12.3"

MAX_FRAME_BYTES = 64 * 1024 * 1024
STATUS_OK = 0
STATUS_ERROR = 1

OP_A2B_UU = 1
OP_B2A_UU = 2
OP_A2B_BASE64 = 3
OP_B2A_BASE64 = 4
OP_A2B_QP = 5
OP_B2A_QP = 6
OP_A2B_HEX = 7
OP_B2A_HEX = 8
OP_HEXLIFY = 9
OP_UNHEXLIFY = 10
OP_CRC32 = 11
OP_CRC_HQX = 12

FLAG_NEWLINE = 1
FLAG_STRICT = 2
FLAG_QUOTETABS = 4
FLAG_ISTEXT = 8
FLAG_HEADER = 16
FLAG_SEP_PRESENT = 32
FLAG_BACKTICK = 64


def encode_request(
    op: int,
    data: bytes = b"",
    *,
    flags: int = 0,
    option1: int = 0,
    option2: int = 0,
) -> bytes:
    body = struct.pack(">BBqqI", op, flags, option1, option2, len(data)) + data
    if len(body) > MAX_FRAME_BYTES:
        raise ValueError("smoke request exceeds frame limit")
    return struct.pack(">I", len(body)) + body


def parse_responses(data: bytes) -> list[tuple[int, bytes]]:
    responses: list[tuple[int, bytes]] = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError(f"truncated response header at {offset}")
        length = struct.unpack_from(">I", data, offset)[0]
        offset += 4
        if length < 5 or len(data) - offset < length:
            raise AssertionError("invalid response frame length")
        body = data[offset : offset + length]
        offset += length
        status = body[0]
        payload_length = struct.unpack_from(">I", body, 1)[0]
        if payload_length != len(body) - 5:
            raise AssertionError("response payload length mismatch")
        responses.append((status, body[5:]))
    if offset != len(data):
        raise AssertionError("trailing response bytes")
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
        raise AssertionError(f"need pinned {EXPECTED_MOJO_VERSION} at {MOJO}; got {version!r}")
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
            f"need CPython {EXPECTED_ORACLE_VERSION} at {ORACLE_PYTHON}; got {version!r}"
        )
    return version


def build_cli(output: Path) -> Path:
    check_pinned_toolchain()
    output.parent.mkdir(parents=True, exist_ok=True)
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
        env=mojo_environment(),
        text=True,
        capture_output=True,
        timeout=300,
    )
    if result.returncode != 0:
        raise AssertionError(f"failed to build binascii CLI:\n{result.stdout}\n{result.stderr}")
    return output


def run_cli(cli: Path, requests: list[bytes]) -> list[tuple[int, bytes]]:
    result = subprocess.run(
        [str(cli)],
        input=b"".join(requests),
        capture_output=True,
        timeout=120,
        cwd=ROOT,
        env=mojo_environment(),
    )
    if result.returncode != 0:
        raise AssertionError(
            f"binascii CLI failed with exit {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')}"
        )
    return parse_responses(result.stdout)


def assert_ok(responses: list[tuple[int, bytes]], expected: list[bytes | int]) -> None:
    assert len(responses) == len(expected)
    for index, ((status, payload), want) in enumerate(zip(responses, expected, strict=True)):
        assert status == STATUS_OK, f"case {index} errored: {payload!r}"
        if isinstance(want, int):
            assert len(payload) == 4, f"case {index} bad int payload length"
            assert int.from_bytes(payload, "big") == want, f"case {index} int mismatch"
        else:
            assert payload == want, f"case {index} mismatch: {payload!r} != {want!r}"


def assert_error_contains(responses: list[tuple[int, bytes]], fragments: list[str]) -> None:
    assert len(responses) == len(fragments)
    for index, ((status, payload), fragment) in enumerate(zip(responses, fragments, strict=True)):
        assert status == STATUS_ERROR, f"case {index} unexpectedly succeeded: {payload!r}"
        message = payload.decode("utf-8", "replace")
        assert fragment in message, f"case {index} error {message!r} lacks {fragment!r}"
