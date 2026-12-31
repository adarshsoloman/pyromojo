#!/usr/bin/env python3
"""CPython 3.12.3 `hashlib` oracle driver for hashlib differential tests.

This script refuses to run under any interpreter other than CPython 3.12.3 and
implements the binary request protocol shared with the native Mojo test CLI.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys

import protocol


def require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(
            "oracle_driver.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version_info[:3]} at {sys.executable}"
        )


def read_exact(stream, count: int) -> bytes:
    data = stream.read(count)
    if len(data) != count:
        raise EOFError("truncated request")
    return data


def read_u8(view: memoryview, offset: int) -> tuple[int, int]:
    if offset >= len(view):
        raise ValueError("request: truncated u8")
    return view[offset], offset + 1


def read_u32(view: memoryview, offset: int) -> tuple[int, int]:
    if offset > len(view) or len(view) - offset < 4:
        raise ValueError("request: truncated u32")
    return struct.unpack_from(">I", view, offset)[0], offset + 4


def read_i64(view: memoryview, offset: int) -> tuple[int, int]:
    if offset > len(view) or len(view) - offset < 8:
        raise ValueError("request: truncated i64")
    return struct.unpack_from(">q", view, offset)[0], offset + 8


def read_u64(view: memoryview, offset: int) -> tuple[int, int]:
    if offset > len(view) or len(view) - offset < 8:
        raise ValueError("request: truncated u64")
    return struct.unpack_from(">Q", view, offset)[0], offset + 8


def read_bytes(view: memoryview, offset: int) -> tuple[bytes, int]:
    size, offset = read_u32(view, offset)
    if offset > len(view) or size > len(view) - offset:
        raise ValueError("request: truncated bytes")
    return bytes(view[offset : offset + size]), offset + size


def read_chunks(view: memoryview, offset: int) -> tuple[list[bytes], int]:
    count, offset = read_u32(view, offset)
    chunks: list[bytes] = []
    for _ in range(count):
        chunk, offset = read_bytes(view, offset)
        chunks.append(chunk)
    return chunks, offset


def read_spec(view: memoryview, offset: int):
    kind, offset = read_u8(view, offset)
    if kind == protocol.SPEC_NAME:
        name_bytes, offset = read_bytes(view, offset)
        name = name_bytes.decode("ascii")
        return hashlib.new(name), offset
    if kind not in (protocol.SPEC_BLAKE2B, protocol.SPEC_BLAKE2S):
        raise ValueError("request: unknown hash spec kind")

    digest_size, offset = read_i64(view, offset)
    fanout, offset = read_i64(view, offset)
    depth, offset = read_i64(view, offset)
    leaf_size, offset = read_i64(view, offset)
    node_offset, offset = read_u64(view, offset)
    node_depth, offset = read_i64(view, offset)
    inner_size, offset = read_i64(view, offset)
    last_node, offset = read_u8(view, offset)
    key, offset = read_bytes(view, offset)
    salt, offset = read_bytes(view, offset)
    person, offset = read_bytes(view, offset)
    options = {
        "digest_size": digest_size,
        "fanout": fanout,
        "depth": depth,
        "leaf_size": leaf_size,
        "node_offset": node_offset,
        "node_depth": node_depth,
        "inner_size": inner_size,
        "last_node": bool(last_node),
        "key": key,
        "salt": salt,
        "person": person,
    }
    if kind == protocol.SPEC_BLAKE2B:
        return hashlib.blake2b(**options), offset
    return hashlib.blake2s(**options), offset


def encode_digest_pair(digest: bytes, hex_text: str) -> bytes:
    raw_hex = hex_text.encode("ascii")
    return struct.pack(">I", len(digest)) + digest + struct.pack(">I", len(raw_hex)) + raw_hex


def digest_result(h, mode: int, length: int) -> bytes:
    if mode == 1:
        digest = h.digest(length)
        hex_text = h.hexdigest(length)
    else:
        digest = h.digest()
        hex_text = h.hexdigest()
    return encode_digest_pair(digest, hex_text)


def handle_algorithms(view: memoryview, offset: int) -> bytes:
    flag, offset = read_u8(view, offset)
    if offset != len(view):
        raise ValueError("request: trailing bytes")
    if flag == 0:
        names = sorted(hashlib.algorithms_guaranteed)
    elif flag == 1:
        names = sorted(hashlib.algorithms_available)
    else:
        raise ValueError("request: unknown algorithm list flag")
    return "\n".join(names).encode("ascii")


def handle_legacy_hash(view: memoryview, offset: int, opcode: int) -> bytes:
    mode, offset = read_u8(view, offset)
    length, offset = read_i64(view, offset)
    name_bytes, offset = read_bytes(view, offset)
    name = name_bytes.decode("ascii")
    chunks, offset = read_chunks(view, offset)
    if offset != len(view):
        raise ValueError("request: trailing bytes")
    if mode not in (0, 1):
        raise ValueError("request: unknown hash mode")
    if opcode == protocol.OP_HASH_ONESHOT:
        if len(chunks) != 1:
            raise ValueError("request: one-shot hash requires one chunk")
        h = hashlib.new(name, chunks[0])
    else:
        h = hashlib.new(name)
        for chunk in chunks:
            h.update(chunk)
    if mode == 1:
        return h.digest(length)
    return h.digest()


def handle_metadata(view: memoryview, offset: int) -> bytes:
    h, offset = read_spec(view, offset)
    if offset != len(view):
        raise ValueError("request: trailing bytes")
    name_bytes = h.name.encode("ascii")
    return (
        struct.pack(">I", len(name_bytes))
        + name_bytes
        + struct.pack(">QQ", h.digest_size, h.block_size)
    )


def handle_generic_hash(view: memoryview, offset: int) -> bytes:
    h, offset = read_spec(view, offset)
    mode, offset = read_u8(view, offset)
    length, offset = read_i64(view, offset)
    chunks, offset = read_chunks(view, offset)
    if offset != len(view):
        raise ValueError("request: trailing bytes")
    if mode not in (0, 1):
        raise ValueError("request: unknown hash mode")
    for chunk in chunks:
        h.update(chunk)
    return digest_result(h, mode, length)


def handle_copy_branch(view: memoryview, offset: int) -> bytes:
    original, offset = read_spec(view, offset)
    mode, offset = read_u8(view, offset)
    length, offset = read_i64(view, offset)
    prefix, offset = read_chunks(view, offset)
    left, offset = read_chunks(view, offset)
    right, offset = read_chunks(view, offset)
    reverse, offset = read_u8(view, offset)
    if offset != len(view):
        raise ValueError("request: trailing bytes")
    if mode not in (0, 1):
        raise ValueError("request: unknown hash mode")
    for chunk in prefix:
        original.update(chunk)
    left_hash = original.copy()
    right_hash = original.copy()
    for chunk in left:
        left_hash.update(chunk)
    for chunk in right:
        right_hash.update(chunk)
    payload = bytearray()
    if reverse == 0:
        payload.extend(digest_result(left_hash, mode, length))
        payload.extend(digest_result(right_hash, mode, length))
    else:
        payload.extend(digest_result(right_hash, mode, length))
        payload.extend(digest_result(left_hash, mode, length))
    return bytes(payload)


def handle_request(body: bytes) -> bytes:
    view = memoryview(body)
    opcode, offset = read_u8(view, 0)
    if opcode == protocol.OP_ALGORITHMS:
        return handle_algorithms(view, offset)
    if opcode in (protocol.OP_HASH_ONESHOT, protocol.OP_HASH_INCREMENTAL):
        return handle_legacy_hash(view, offset, opcode)
    if opcode == protocol.OP_METADATA:
        return handle_metadata(view, offset)
    if opcode in (
        protocol.OP_GENERIC_ONESHOT,
        protocol.OP_GENERIC_INCREMENTAL,
    ):
        return handle_generic_hash(view, offset)
    if opcode == protocol.OP_COPY_BRANCH:
        return handle_copy_branch(view, offset)
    raise ValueError(f"request: unknown opcode {opcode}")


def send_frame(status: int, payload: bytes) -> None:
    body = struct.pack(">BI", status, len(payload)) + payload
    sys.stdout.buffer.write(struct.pack(">I", len(body)) + body)


def main() -> int:
    require_oracle()
    stream = sys.stdin.buffer
    while True:
        header = stream.read(4)
        if not header:
            break
        if len(header) != 4:
            send_frame(protocol.STATUS_ERROR, b"framing error: truncated header")
            break
        length = struct.unpack(">I", header)[0]
        body = read_exact(stream, length)
        try:
            payload = handle_request(body)
            send_frame(protocol.STATUS_OK, payload)
        except Exception as exc:  # noqa: BLE001 - oracle reports typed errors
            error = json.dumps(
                {"type": type(exc).__name__, "message": str(exc)},
                ensure_ascii=True,
            ).encode("utf-8")
            send_frame(protocol.STATUS_ERROR, error)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
