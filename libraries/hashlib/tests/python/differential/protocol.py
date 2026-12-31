"""Shared binary request/response protocol for hashlib test drivers.

This module is imported by both the Python 3.12.3 oracle driver and the
PyroMojo-side differential runner. All binary data is length-prefixed; no
binary payload is decoded as text.
"""

from __future__ import annotations

import json
import struct

MAX_FRAME_BYTES = 64 * 1024 * 1024
STATUS_OK = 0
STATUS_ERROR = 1

OP_HASH_ONESHOT = 1
OP_HASH_INCREMENTAL = 2
OP_ALGORITHMS = 3
OP_METADATA = 4
OP_GENERIC_ONESHOT = 5
OP_GENERIC_INCREMENTAL = 6
OP_COPY_BRANCH = 7

SPEC_NAME = 0
SPEC_BLAKE2B = 1
SPEC_BLAKE2S = 2


def _frame(body: bytes) -> bytes:
    if len(body) > MAX_FRAME_BYTES:
        raise ValueError("request frame exceeds protocol limit")
    return struct.pack(">I", len(body)) + body


def encode_algorithms_request(flag: int) -> bytes:
    return _frame(struct.pack(">BB", OP_ALGORITHMS, flag))


def encode_legacy_hash_request(
    op: int,
    name: str,
    chunks: list[bytes],
    *,
    mode: int = 0,
    length: int = 0,
) -> bytes:
    name_bytes = name.encode("ascii")
    parts = [
        struct.pack(">BBqI", op, mode, length, len(name_bytes)),
        name_bytes,
        struct.pack(">I", len(chunks)),
    ]
    for chunk in chunks:
        parts.append(struct.pack(">I", len(chunk)))
        parts.append(chunk)
    return _frame(b"".join(parts))


def encode_spec(
    *,
    kind: int = SPEC_NAME,
    name: str | None = None,
    options: dict[str, object] | None = None,
) -> bytes:
    if kind == SPEC_NAME:
        assert name is not None
        name_bytes = name.encode("ascii")
        return struct.pack(">BI", kind, len(name_bytes)) + name_bytes
    assert options is not None
    fields = [
        int(options.get("digest_size", 64 if kind == SPEC_BLAKE2B else 32)),
        int(options.get("fanout", 1)),
        int(options.get("depth", 1)),
        int(options.get("leaf_size", 0)),
        int(options.get("node_offset", 0)),
        int(options.get("node_depth", 0)),
        int(options.get("inner_size", 0)),
    ]
    last_node = 1 if options.get("last_node", False) else 0
    parts = [
        struct.pack(
            ">BqqqqQqqB",
            kind,
            fields[0],
            fields[1],
            fields[2],
            fields[3],
            fields[4],
            fields[5],
            fields[6],
            last_node,
        )
    ]
    for key in ("key", "salt", "person"):
        value = options.get(key, b"")
        assert isinstance(value, bytes)
        parts.append(struct.pack(">I", len(value)) + value)
    return b"".join(parts)


def _encode_chunks(chunks: list[bytes]) -> bytes:
    parts = [struct.pack(">I", len(chunks))]
    for chunk in chunks:
        parts.append(struct.pack(">I", len(chunk)))
        parts.append(chunk)
    return b"".join(parts)


def encode_metadata_request(spec: bytes) -> bytes:
    return _frame(struct.pack(">B", OP_METADATA) + spec)


def encode_generic_hash_request(
    op: int,
    spec: bytes,
    chunks: list[bytes],
    *,
    mode: int = 0,
    length: int = 0,
) -> bytes:
    body = bytearray(struct.pack(">B", op))
    body.extend(spec)
    body.extend(struct.pack(">Bq", mode, length))
    body.extend(_encode_chunks(chunks))
    return _frame(bytes(body))


def encode_copy_branch_request(
    spec: bytes,
    prefix: list[bytes],
    left: list[bytes],
    right: list[bytes],
    *,
    mode: int = 0,
    length: int = 0,
    reverse: bool = False,
) -> bytes:
    body = bytearray(struct.pack(">B", OP_COPY_BRANCH))
    body.extend(spec)
    body.extend(struct.pack(">Bq", mode, length))
    body.extend(_encode_chunks(prefix))
    body.extend(_encode_chunks(left))
    body.extend(_encode_chunks(right))
    body.extend(struct.pack(">B", 1 if reverse else 0))
    return _frame(bytes(body))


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


def decode_digest_sequence(payload: bytes, count: int = 1) -> list[tuple[bytes, str]]:
    offset = 0
    pairs: list[tuple[bytes, str]] = []
    for _ in range(count):
        if len(payload) - offset < 4:
            raise AssertionError("digest payload truncated")
        raw_len = struct.unpack_from(">I", payload, offset)[0]
        offset += 4
        if len(payload) - offset < raw_len + 4:
            raise AssertionError("digest payload truncated")
        raw = payload[offset : offset + raw_len]
        offset += raw_len
        hex_len = struct.unpack_from(">I", payload, offset)[0]
        offset += 4
        if len(payload) - offset < hex_len:
            raise AssertionError("hex digest payload truncated")
        hex_text = payload[offset : offset + hex_len].decode("ascii")
        offset += hex_len
        pairs.append((raw, hex_text))
    if offset != len(payload):
        raise AssertionError("trailing digest payload bytes")
    return pairs


def decode_digest_pair(payload: bytes) -> tuple[bytes, str]:
    return decode_digest_sequence(payload, 1)[0]


def decode_metadata(payload: bytes) -> tuple[str, int, int]:
    if len(payload) < 4:
        raise AssertionError("metadata payload truncated")
    name_len = struct.unpack_from(">I", payload, 0)[0]
    if len(payload) < 4 + name_len + 16:
        raise AssertionError("metadata payload truncated")
    name = payload[4 : 4 + name_len].decode("ascii")
    digest_size, block_size = struct.unpack_from(">QQ", payload, 4 + name_len)
    return name, digest_size, block_size


def decode_algorithm_list(payload: bytes) -> list[str]:
    text = payload.decode("ascii")
    return text.splitlines() if text else []


def decode_oracle_error(payload: bytes) -> dict[str, object]:
    try:
        value = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {"type": "Unknown", "message": payload.decode("utf-8", "replace")}
    if not isinstance(value, dict):
        return {"type": "Unknown", "message": str(value)}
    return value


def decode_mojo_error(payload: bytes) -> str:
    return payload.decode("utf-8", "replace")
