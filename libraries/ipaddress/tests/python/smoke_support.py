"""Framed CLI and pinned-toolchain helpers for mojo_ipaddress smoke tests."""

from __future__ import annotations

import os
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
CLI_SOURCE = ROOT / "libraries/ipaddress/tests/python/cli/ipaddress_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/ipaddress/mojo"
EXPECTED_MOJO_VERSION = "Mojo 1.2.0 (2016d0cd)"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
EXPECTED_ORACLE_VERSION = "3.12.3"

MAX_FRAME_BYTES = 16 * 1024 * 1024
STATUS_OK = 0
STATUS_ERROR = 1

OP_ADDRESS = 1
OP_NETWORK = 2
OP_CONTAINS = 3
OP_SUBNETS = 4
OP_HOSTS = 5
OP_SUMMARIZE = 6
OP_COLLAPSE = 7
OP_INTERFACE = 8

FLAG_PRIVATE = 1
FLAG_GLOBAL = 2
FLAG_RESERVED = 4
FLAG_LOOPBACK = 8
FLAG_LINK_LOCAL = 16
FLAG_MULTICAST = 32
FLAG_UNSPECIFIED = 64
FLAG_SITE_LOCAL = 128


def _string(text: str) -> bytes:
    data = text.encode("ascii")
    return struct.pack(">I", len(data)) + data


def _request(op: int, payload: bytes = b"") -> bytes:
    body = bytes([op]) + payload
    if len(body) > MAX_FRAME_BYTES:
        raise ValueError("smoke request exceeds frame limit")
    return struct.pack(">I", len(body)) + body


def encode_address_request(text: str) -> bytes:
    return _request(OP_ADDRESS, _string(text))


def encode_network_request(text: str, *, strict: bool = True) -> bytes:
    return _request(OP_NETWORK, _string(text) + bytes([1 if strict else 0]))


def encode_contains_request(network: str, address: str) -> bytes:
    return _request(OP_CONTAINS, _string(network) + _string(address))


def encode_subnets_request(
    network: str, *, new_prefix: int | None = None, limit: int = 16
) -> bytes:
    value = -1 if new_prefix is None else new_prefix
    payload = _string(network) + struct.pack(">qI", value, limit)
    return _request(OP_SUBNETS, payload)


def encode_hosts_request(network: str, *, limit: int = 16) -> bytes:
    return _request(OP_HOSTS, _string(network) + struct.pack(">I", limit))


def encode_summarize_request(first: str, last: str) -> bytes:
    return _request(OP_SUMMARIZE, _string(first) + _string(last))


def encode_collapse_request(networks: list[str]) -> bytes:
    payload = struct.pack(">I", len(networks))
    for network in networks:
        payload += _string(network)
    return _request(OP_COLLAPSE, payload)


def encode_interface_request(text: str) -> bytes:
    return _request(OP_INTERFACE, _string(text))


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
        raise AssertionError(f"failed to build ipaddress CLI:\n{result.stdout}\n{result.stderr}")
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
            f"ipaddress CLI failed with exit {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')}"
        )
    return parse_responses(result.stdout)


def ok_fields(response: tuple[int, bytes]) -> dict[str, str]:
    status, payload = response
    assert status == STATUS_OK, payload.decode("utf-8", "replace")
    fields: dict[str, str] = {}
    for line in payload.decode("ascii").splitlines():
        key, _, value = line.partition("=")
        fields[key] = value
    return fields


def ok_lines(response: tuple[int, bytes]) -> list[str]:
    status, payload = response
    assert status == STATUS_OK, payload.decode("utf-8", "replace")
    text = payload.decode("ascii")
    return text.splitlines() if text else []


def error_text(response: tuple[int, bytes]) -> str:
    status, payload = response
    assert status == STATUS_ERROR
    return payload.decode("utf-8", "replace")
