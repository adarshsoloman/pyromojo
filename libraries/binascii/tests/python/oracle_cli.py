#!/usr/bin/env python3
"""CPython 3.12.3 `binascii` oracle using the private framed test protocol.

This script is executed with the pinned oracle interpreter
`/usr/bin/python3.12`.  It reads length-prefixed binary requests on stdin and
writes length-prefixed binary responses on stdout, mirroring the framing
consumed by the private Mojo CLI (`cli/binascii_cli.mojo`).

The oracle never imports Mojo and uses only the Python standard library.  It
refuses to run on any interpreter other than CPython 3.12.3.
"""

from __future__ import annotations

import binascii
import struct
import sys

ORACLE_VERSION = "3.12.3"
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


def _require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        sys.stderr.write(
            "oracle_cli.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version_info[:3]} at {sys.executable}\n"
        )
        raise SystemExit(2)


def _has(flags: int, flag: int) -> bool:
    return (flags & flag) != 0


def _encode_error(exc: BaseException) -> bytes:
    return f"{type(exc).__name__}: {exc}".encode()


def _call(op: int, flags: int, option1: int, option2: int, data: bytes) -> bytes:
    if op == OP_A2B_UU:
        return binascii.a2b_uu(data)
    if op == OP_B2A_UU:
        return binascii.b2a_uu(data, backtick=_has(flags, FLAG_BACKTICK))
    if op == OP_A2B_BASE64:
        return binascii.a2b_base64(data, strict_mode=_has(flags, FLAG_STRICT))
    if op == OP_B2A_BASE64:
        return binascii.b2a_base64(data, newline=_has(flags, FLAG_NEWLINE))
    if op == OP_A2B_QP:
        return binascii.a2b_qp(data, header=_has(flags, FLAG_HEADER))
    if op == OP_B2A_QP:
        return binascii.b2a_qp(
            data,
            quotetabs=_has(flags, FLAG_QUOTETABS),
            istext=_has(flags, FLAG_ISTEXT),
            header=_has(flags, FLAG_HEADER),
        )
    if op == OP_A2B_HEX:
        return binascii.a2b_hex(data)
    if op == OP_UNHEXLIFY:
        return binascii.unhexlify(data)
    if op in (OP_B2A_HEX, OP_HEXLIFY):
        function = binascii.b2a_hex if op == OP_B2A_HEX else binascii.hexlify
        if _has(flags, FLAG_SEP_PRESENT):
            return function(data, bytes([option2]), option1)
        return function(data, bytes_per_sep=option1)
    if op == OP_CRC32:
        return struct.pack(">I", binascii.crc32(data, option1))
    if op == OP_CRC_HQX:
        return struct.pack(">I", binascii.crc_hqx(data, option1))
    raise ValueError(f"unknown opcode {op}")


def _write_frame(status: int, payload: bytes) -> None:
    frame = struct.pack(">IBI", 5 + len(payload), status, len(payload)) + payload
    sys.stdout.buffer.write(frame)


def _read_exact(stream, count: int) -> bytes:
    chunks = []
    remaining = count
    while remaining > 0:
        chunk = stream.read(remaining)
        if not chunk:
            break
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def main() -> int:
    _require_oracle()
    stdin = sys.stdin.buffer
    while True:
        header = _read_exact(stdin, 4)
        if not header:
            return 0
        if len(header) != 4:
            _write_frame(STATUS_ERROR, b"oracle: truncated header")
            return 0
        (length,) = struct.unpack(">I", header)
        if length > MAX_FRAME_BYTES:
            _write_frame(STATUS_ERROR, b"oracle: frame length exceeds limit")
            return 0
        body = _read_exact(stdin, length)
        if len(body) != length:
            _write_frame(STATUS_ERROR, b"oracle: truncated body")
            return 0
        if len(body) < 22:
            _write_frame(STATUS_ERROR, b"oracle: request too short")
            return 0
        op, flags, option1, option2, data_length = struct.unpack(">BBqqI", body[:22])
        data = body[22:]
        if len(data) != data_length:
            _write_frame(STATUS_ERROR, b"oracle: request data length mismatch")
            return 0
        try:
            payload = _call(op, flags, option1, option2, data)
        except Exception as exc:  # noqa: BLE001 - oracle records exception type/message
            _write_frame(STATUS_ERROR, _encode_error(exc))
        else:
            _write_frame(STATUS_OK, payload)
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    raise SystemExit(main())
