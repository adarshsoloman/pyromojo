"""Request encoding shared by the ipaddress differential test harness.

Requests use the same framed binary protocol as the private smoke-test CLI:
a 4-byte big-endian body length followed by a body whose first byte is the
opcode and whose remaining bytes are the arguments. Response framing is
parsed elsewhere; this module only builds requests for the Phase 3 opcodes.
"""

from __future__ import annotations

import struct

MAX_FRAME_BYTES = 16 * 1024 * 1024
SENTINEL_PREFIX = -9999

OP_ADDRESS_PARSE = 9
OP_ADDRESS_EXPLODED = 10
OP_ADDRESS_REVERSE = 11
OP_ADDRESS_INT = 12
OP_ADDRESS_PACKED = 13
OP_ADDRESS_CMP = 14
OP_ADDRESS_EMBEDDED = 15
OP_NETWORK_PARSE = 16
OP_NETWORK_TYPED = 17
OP_NETWORK_HOSTS = 18
OP_NETWORK_SUBNETS = 19
OP_NETWORK_SUPERNET = 20
OP_NETWORK_EXCLUDE = 21
OP_NETWORK_RELATION = 22
OP_NETWORK_CONTAINS = 23
OP_NETWORK_CMP = 24
OP_NETWORK_REVERSE = 25
OP_NETWORK_EXPLODED = 26
OP_INTERFACE_PARSE = 27
OP_INTERFACE_IP = 28
OP_INTERFACE_WITH = 29
OP_INTERFACE_REVERSE = 30
OP_INTERFACE_CMP = 31
OP_SUMMARIZE_V = 32
OP_COLLAPSE_V = 33
OP_PACKED_V = 34
OP_FACTORY_ADDRESS = 35
OP_FACTORY_NETWORK = 36
OP_FACTORY_INTERFACE = 37
OP_TAGGED_CMP = 38
OP_TAGGED_AS = 39
OP_REPEAT = 40

LINES_KINDS = frozenset(
    {
        "network_hosts",
        "network_subnets",
        "network_exclude",
        "summarize",
        "collapse",
    }
)


def _frame(op: int, payload: bytes) -> bytes:
    body = bytes([op]) + payload
    if len(body) > MAX_FRAME_BYTES:
        raise ValueError("differential request exceeds frame limit")
    return struct.pack(">I", len(body)) + body


def _string(text: str) -> bytes:
    data = text.encode("utf-8")
    return struct.pack(">I", len(data)) + data


def _bool(value: bool) -> bytes:
    return bytes([1 if value else 0])


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _u8(value: int) -> bytes:
    return bytes([value])


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _integer_bytes(version: int, value_hex: str) -> bytes:
    data = bytes.fromhex(value_hex)
    expected = 4 if version == 4 else 16
    if len(data) != expected:
        raise ValueError("integer payload must be 4 or 16 bytes")
    return data


def encode_case(kind: str, args: dict[str, object]) -> bytes:
    """Build a framed request for a differential case kind."""
    if kind == "address_parse":
        return _frame(
            OP_ADDRESS_PARSE,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "address_exploded":
        return _frame(
            OP_ADDRESS_EXPLODED,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "address_reverse":
        return _frame(
            OP_ADDRESS_REVERSE,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "address_int":
        version = int(args["version"])
        return _frame(
            OP_ADDRESS_INT,
            _u8(version) + _integer_bytes(version, str(args["value_hex"])),
        )
    if kind == "address_packed":
        raw = bytes.fromhex(str(args["packed_hex"]))
        return _frame(
            OP_ADDRESS_PACKED,
            _u8(int(args["version"])) + _u32(len(raw)) + raw,
        )
    if kind == "address_cmp":
        return _frame(
            OP_ADDRESS_CMP,
            _u8(int(args["version"])) + _string(str(args["a"])) + _string(str(args["b"])),
        )
    if kind == "address_embedded":
        return _frame(OP_ADDRESS_EMBEDDED, _string(str(args["text"])))
    if kind == "network_parse":
        return _frame(
            OP_NETWORK_PARSE,
            _u8(int(args["version"])) + _string(str(args["text"])) + _bool(bool(args["strict"])),
        )
    if kind == "network_typed":
        return _frame(
            OP_NETWORK_TYPED,
            _u8(int(args["version"]))
            + _string(str(args["address"]))
            + _i64(int(args["prefix"]))
            + _bool(bool(args["strict"])),
        )
    if kind == "network_hosts":
        return _frame(
            OP_NETWORK_HOSTS,
            _u8(int(args["version"])) + _string(str(args["text"])) + _u32(int(args["limit"])),
        )
    if kind == "network_subnets":
        new_prefix = args["new_prefix"]
        encoded_prefix = SENTINEL_PREFIX if new_prefix is None else int(new_prefix)
        return _frame(
            OP_NETWORK_SUBNETS,
            _u8(int(args["version"]))
            + _string(str(args["text"]))
            + _i64(encoded_prefix)
            + _u32(int(args["limit"])),
        )
    if kind == "network_supernet":
        new_prefix = args["new_prefix"]
        encoded_prefix = SENTINEL_PREFIX if new_prefix is None else int(new_prefix)
        return _frame(
            OP_NETWORK_SUPERNET,
            _u8(int(args["version"])) + _string(str(args["text"])) + _i64(encoded_prefix),
        )
    if kind == "network_exclude":
        return _frame(
            OP_NETWORK_EXCLUDE,
            _u8(int(args["version"])) + _string(str(args["text"])) + _string(str(args["other"])),
        )
    if kind == "network_relation":
        relation = str(args["relation"])
        mapping = {"overlaps": 0, "subnet_of": 1, "supernet_of": 2}
        return _frame(
            OP_NETWORK_RELATION,
            _u8(int(args["version"]))
            + _string(str(args["a"]))
            + _string(str(args["b"]))
            + _u8(mapping[relation]),
        )
    if kind == "network_contains":
        return _frame(
            OP_NETWORK_CONTAINS,
            _u8(int(args["version"]))
            + _string(str(args["network"]))
            + _string(str(args["address"])),
        )
    if kind == "network_cmp":
        return _frame(
            OP_NETWORK_CMP,
            _u8(int(args["version"])) + _string(str(args["a"])) + _string(str(args["b"])),
        )
    if kind == "network_reverse":
        return _frame(
            OP_NETWORK_REVERSE,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "network_exploded":
        return _frame(
            OP_NETWORK_EXPLODED,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "interface_parse":
        return _frame(
            OP_INTERFACE_PARSE,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "interface_ip":
        return _frame(
            OP_INTERFACE_IP,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "interface_with":
        return _frame(
            OP_INTERFACE_WITH,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "interface_reverse":
        return _frame(
            OP_INTERFACE_REVERSE,
            _u8(int(args["version"])) + _string(str(args["text"])),
        )
    if kind == "interface_cmp":
        return _frame(
            OP_INTERFACE_CMP,
            _u8(int(args["version"])) + _string(str(args["a"])) + _string(str(args["b"])),
        )
    if kind == "summarize":
        return _frame(
            OP_SUMMARIZE_V,
            _u8(int(args["version"])) + _string(str(args["first"])) + _string(str(args["last"])),
        )
    if kind == "collapse":
        networks = [str(item) for item in args["networks"]]
        payload = bytearray(_u8(int(args["version"])) + _u32(len(networks)))
        for network in networks:
            payload.extend(_string(network))
        return _frame(OP_COLLAPSE_V, bytes(payload))
    if kind == "packed_convert":
        version = int(args["version"])
        return _frame(
            OP_PACKED_V,
            _u8(version) + _integer_bytes(version, str(args["value_hex"])),
        )
    if kind == "factory_address":
        return _frame(OP_FACTORY_ADDRESS, _string(str(args["text"])))
    if kind == "factory_network":
        return _frame(
            OP_FACTORY_NETWORK,
            _string(str(args["text"])) + _bool(bool(args["strict"])),
        )
    if kind == "factory_interface":
        return _frame(OP_FACTORY_INTERFACE, _string(str(args["text"])))
    if kind == "tagged_cmp":
        mapping = {"address": 0, "network": 1, "interface": 2}
        return _frame(
            OP_TAGGED_CMP,
            _u8(mapping[str(args["subject"])]) + _string(str(args["a"])) + _string(str(args["b"])),
        )
    if kind == "tagged_as":
        mapping = {"address": 0, "network": 1, "interface": 2}
        return _frame(
            OP_TAGGED_AS,
            _u8(mapping[str(args["subject"])]) + _string(str(args["text"])),
        )
    if kind == "repeat":
        mapping = {"address": 0, "network": 1, "interface": 2}
        return _frame(
            OP_REPEAT,
            _u8(mapping[str(args["subject"])])
            + _u8(int(args["version"]))
            + _string(str(args["text"]))
            + _u32(int(args["count"])),
        )
    raise ValueError(f"no request encoder for case kind {kind!r}")


def parse_responses(data: bytes) -> list[tuple[int, bytes]]:
    """Parse concatenated framed CLI responses."""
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
