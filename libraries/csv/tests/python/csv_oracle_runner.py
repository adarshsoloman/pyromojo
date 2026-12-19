"""Framed CPython 3.12.3 oracle subprocess for CSV differential tests.

Run only with /usr/bin/python3.12. Reads the same binary-safe framed requests
used by the native development CLI from stdin and writes framed responses to
stdout: 4-byte body length, status byte, 4-byte payload length, payload.
Success payloads use the native wire format; error payloads are UTF-8 JSON
error records produced by csv_oracle.error_record.
"""

from __future__ import annotations

import json
import struct
import sys
from typing import Any

from csv_oracle import execute, require_oracle

STATUS_OK = 0
STATUS_ERROR = 1

DFLAG_HAS_QUOTE = 1
DFLAG_HAS_ESCAPE = 2
DFLAG_DOUBLEQUOTE = 4
DFLAG_SKIPINITIALSPACE = 8
DFLAG_STRICT = 16

MAX_FRAME_BYTES = 64 * 1024 * 1024


class Reader:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.offset = 0

    def read_u8(self) -> int:
        if self.offset >= len(self.payload):
            raise ValueError("truncated request u8")
        value = self.payload[self.offset]
        self.offset += 1
        return value

    def read_u32(self) -> int:
        if len(self.payload) - self.offset < 4:
            raise ValueError("truncated request u32")
        value = struct.unpack_from(">I", self.payload, self.offset)[0]
        self.offset += 4
        return value

    def read_i64(self) -> int:
        if len(self.payload) - self.offset < 8:
            raise ValueError("truncated request i64")
        value = struct.unpack_from(">q", self.payload, self.offset)[0]
        self.offset += 8
        return value

    def read_string(self) -> str:
        length = self.read_u32()
        if length > len(self.payload) - self.offset:
            raise ValueError("truncated request string")
        raw = self.payload[self.offset : self.offset + length]
        self.offset += length
        return raw.decode("utf-8")

    def finish(self) -> None:
        if self.offset != len(self.payload):
            raise ValueError("trailing request bytes")


def _decode_dialect(reader: Reader) -> dict[str, Any]:
    flags = reader.read_u8()
    return {
        "delimiter": reader.read_string(),
        "quotechar": reader.read_string(),
        "has_quotechar": bool(flags & DFLAG_HAS_QUOTE),
        "escapechar": reader.read_string(),
        "has_escapechar": bool(flags & DFLAG_HAS_ESCAPE),
        "doublequote": bool(flags & DFLAG_DOUBLEQUOTE),
        "skipinitialspace": bool(flags & DFLAG_SKIPINITIALSPACE),
        "lineterminator": reader.read_string(),
        "quoting": reader.read_i64(),
        "strict": bool(flags & DFLAG_STRICT),
        "field_size_limit": reader.read_i64(),
    }


def decode_request(body: bytes) -> dict[str, Any]:
    reader = Reader(body)
    opcode = reader.read_u8()
    dialect = _decode_dialect(reader)
    if opcode == 1:
        request = {"op": "parse", "dialect": dialect, "text": reader.read_string()}
    elif opcode == 2:
        row_count = reader.read_u32()
        rows: list[list[str]] = []
        for _ in range(row_count):
            field_count = reader.read_u32()
            rows.append([reader.read_string() for _ in range(field_count)])
        request = {"op": "write", "dialect": dialect, "rows": rows}
    elif opcode == 3:
        request = {
            "op": "get_dialect",
            "dialect": dialect,
            "name": reader.read_string(),
        }
    elif opcode == 4:
        request = {"op": "list_dialects", "dialect": dialect}
    else:
        raise ValueError(f"unknown request opcode {opcode}")
    reader.finish()
    return request


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return _u32(len(raw)) + raw


def _dialect_payload(dialect: dict[str, Any]) -> bytes:
    flags = 0
    if dialect["has_quotechar"]:
        flags |= DFLAG_HAS_QUOTE
    if dialect["has_escapechar"]:
        flags |= DFLAG_HAS_ESCAPE
    if dialect["doublequote"]:
        flags |= DFLAG_DOUBLEQUOTE
    if dialect["skipinitialspace"]:
        flags |= DFLAG_SKIPINITIALSPACE
    if dialect["strict"]:
        flags |= DFLAG_STRICT
    return (
        bytes([flags])
        + _string(dialect["delimiter"])
        + _string(dialect["quotechar"])
        + _string(dialect["escapechar"])
        + _string(dialect["lineterminator"])
        + _i64(int(dialect["quoting"]))
    )


def encode_success_payload(op: str, result: dict[str, Any]) -> bytes:
    if op == "parse":
        rows = result["rows"]
        output = bytearray(_u32(len(rows)))
        for row in rows:
            output += _u32(len(row))
            for field in row:
                if isinstance(field, str):
                    output += _string(field)
                else:
                    raise ValueError(
                        f"oracle parse returned non-str field {type(field).__name__}: {field!r}"
                    )
        return bytes(output)
    if op == "write":
        return _string(result["text"])
    if op == "get_dialect":
        return _dialect_payload(result["dialect"])
    if op == "list_dialects":
        names = result["names"]
        output = bytearray(_u32(len(names)))
        for name in names:
            output += _string(name)
        return bytes(output)
    raise ValueError(f"unknown operation {op!r}")


def encode_response_frame(status: int, payload: bytes) -> bytes:
    body = bytes([status]) + _u32(len(payload)) + payload
    return _u32(len(body)) + body


def _read_exact(source: Any, size: int) -> bytes | None:
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = source.read(remaining)
        if not chunk:
            if not chunks:
                return None
            raise ValueError("truncated frame body")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def main() -> int:
    require_oracle()
    source = sys.stdin.buffer
    sink = sys.stdout.buffer
    while True:
        header = _read_exact(source, 4)
        if header is None:
            return 0
        length = struct.unpack(">I", header)[0]
        if length > MAX_FRAME_BYTES:
            error = {
                "status": "error",
                "error_type": "builtins.ValueError",
                "error_name": "ValueError",
                "message": "framing error: frame length exceeds limit",
            }
            payload = json.dumps(error, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            sink.write(encode_response_frame(STATUS_ERROR, payload))
            sink.flush()
            return 0
        body = _read_exact(source, length)
        if body is None:
            raise ValueError("truncated frame body after header")
        try:
            request = decode_request(body)
        except Exception as exc:
            error = {
                "status": "error",
                "error_type": "builtins.ValueError",
                "error_name": "ValueError",
                "message": f"request: {exc}",
            }
            payload = json.dumps(error, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            sink.write(encode_response_frame(STATUS_ERROR, payload))
            sink.flush()
            continue
        result = execute(request)
        if result["status"] == "ok":
            try:
                payload = encode_success_payload(request["op"], result)
            except Exception as exc:
                error = {
                    "status": "error",
                    "error_type": "builtins.ValueError",
                    "error_name": "ValueError",
                    "message": f"response: {exc}",
                }
                payload = json.dumps(error, ensure_ascii=False, separators=(",", ":")).encode(
                    "utf-8"
                )
                sink.write(encode_response_frame(STATUS_ERROR, payload))
            else:
                sink.write(encode_response_frame(STATUS_OK, payload))
        else:
            payload = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            sink.write(encode_response_frame(STATUS_ERROR, payload))
        sink.flush()


if __name__ == "__main__":
    raise SystemExit(main())
