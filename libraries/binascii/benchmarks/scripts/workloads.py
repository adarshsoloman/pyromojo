"""Deterministic benchmark workloads and binary dataset format for binascii.

Payload generation uses a small Lehmer generator independent of Python's
``random`` module. Valid encoded inputs for decoder workloads are produced by
CPython 3.12.3's ``binascii`` module in ``generate_dataset.py``. Both timing
drivers (Mojo 1.2.0 and CPython 3.12.3) read the same serialized dataset.
"""

from __future__ import annotations

import binascii
import struct
from dataclasses import dataclass
from pathlib import Path

DATASET_MAGIC = b"PMBIN001"

# Family names for reporting.
FAMILY_BY_OP = {
    1: "hex",
    2: "hex",
    3: "hex",
    4: "hex",
    5: "hex",
    6: "base64",
    7: "base64",
    8: "uu",
    9: "uu",
    10: "quoted_printable",
    11: "quoted_printable",
    12: "checksum",
    13: "checksum",
}

PATTERN_CODES = {
    "random": 0,
    "ascii": 1,
    "utf8": 2,
    "nonprintable": 3,
    "escaping": 4,
}
CODE_PATTERNS = {code: name for name, code in PATTERN_CODES.items()}

OP_B2A_HEX = 1
OP_HEXLIFY = 2
OP_B2A_HEX_SEP = 3
OP_A2B_HEX = 4
OP_UNHEXLIFY = 5
OP_B2A_BASE64 = 6
OP_A2B_BASE64 = 7
OP_B2A_UU = 8
OP_A2B_UU = 9
OP_B2A_QP = 10
OP_A2B_QP = 11
OP_CRC32 = 12
OP_CRC_HQX = 13

OP_NAMES = {
    OP_B2A_HEX: "b2a_hex",
    OP_HEXLIFY: "hexlify",
    OP_B2A_HEX_SEP: "b2a_hex",
    OP_A2B_HEX: "a2b_hex",
    OP_UNHEXLIFY: "unhexlify",
    OP_B2A_BASE64: "b2a_base64",
    OP_A2B_BASE64: "a2b_base64",
    OP_B2A_UU: "b2a_uu",
    OP_A2B_UU: "a2b_uu",
    OP_B2A_QP: "b2a_qp",
    OP_A2B_QP: "a2b_qp",
    OP_CRC32: "crc32",
    OP_CRC_HQX: "crc_hqx",
}

# Option flags shared with the Mojo driver.
FLAG_NEWLINE = 1
FLAG_STRICT = 2
FLAG_QUOTETABS = 4
FLAG_ISTEXT = 8
FLAG_HEADER = 16
FLAG_BACKTICK = 32
FLAG_SEP_PRESENT = 64

SIZES = (16, 256, 4096, 65536, 1048576)
PATTERNS = ("random", "ascii", "utf8", "nonprintable", "escaping")
OPTION_SIZE = 4096
UU_PAYLOAD_SIZES = (16, 45)
LATENCY_SAMPLES = 31


@dataclass
class Workload:
    id: str
    op: int
    pattern: str
    flags: int
    reps: int
    warmups: int
    samples: int
    latency_samples: int
    size: int
    payload_bytes: int
    option1: int
    option2: int
    data: bytes = b""
    input_index: int = 0

    @property
    def operation(self) -> str:
        return OP_NAMES[self.op]

    @property
    def family(self) -> str:
        return FAMILY_BY_OP[self.op]

    def options(self) -> dict:
        options: dict = {}
        if self.flags & FLAG_SEP_PRESENT:
            if 32 <= self.option2 < 127:
                options["sep"] = chr(self.option2)
            else:
                options["sep_hex"] = f"0x{self.option2:02x}"
            options["bytes_per_sep"] = self.option1
        if self.op == OP_B2A_BASE64:
            options["newline"] = bool(self.flags & FLAG_NEWLINE)
        elif self.op == OP_A2B_BASE64:
            options["strict_mode"] = bool(self.flags & FLAG_STRICT)
        elif self.op == OP_B2A_UU:
            options["backtick"] = bool(self.flags & FLAG_BACKTICK)
        elif self.op == OP_B2A_QP:
            options["quotetabs"] = bool(self.flags & FLAG_QUOTETABS)
            options["istext"] = bool(self.flags & FLAG_ISTEXT)
            options["header"] = bool(self.flags & FLAG_HEADER)
        elif self.op == OP_A2B_QP:
            options["header"] = bool(self.flags & FLAG_HEADER)
        elif self.op in (OP_CRC32, OP_CRC_HQX) and self.option1 != 0:
            options["init"] = self.option1
        if self.op in (OP_B2A_UU, OP_A2B_UU):
            options["uu_payload_bytes"] = self.payload_bytes
        return options


class Rng:
    """Small deterministic Lehmer generator (mod 2^31-1, mul 48271)."""

    _MOD = 2147483647
    _MUL = 48271

    def __init__(self, seed: int):
        self.state = seed % self._MOD or 1

    def next(self) -> int:
        self.state = (self.state * self._MUL) % self._MOD
        return self.state


_PAYLOAD_CACHE: dict[tuple[str, int], bytes] = {}
_UTF8_UNITS = (
    b"a",
    "\u00e9".encode(),
    "\u03bb".encode(),
    "\u6f22".encode(),
    "\U0001f642".encode(),
    "\u00e9".encode(),
)
_NONPRINTABLE_UNIT = bytes(
    [0x00, 0x01, 0x02, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x1F, 0x7F, 0x80, 0x81, 0xFE, 0xFF]
)
_ESCAPING_UNIT = b"= _.\t\r\n\x00\xff\x80\"'\\ "


def _repeat_to_size(unit: bytes, size: int) -> bytes:
    return (unit * ((size + len(unit) - 1) // len(unit)))[:size]


def make_payload(pattern: str, size: int) -> bytes:
    """Return a deterministic payload of the requested pattern and length."""
    key = (pattern, size)
    cached = _PAYLOAD_CACHE.get(key)
    if cached is not None:
        return cached
    if pattern == "random":
        rng = Rng((0x9E3779B9 ^ size) & 0x7FFFFFFF)
        buffer = bytearray(size)
        for index in range(size):
            buffer[index] = rng.next() & 0xFF
        payload = bytes(buffer)
    elif pattern == "ascii":
        payload = _repeat_to_size(b"The quick brown fox jumps over the lazy dog.\n", size)
    elif pattern == "utf8":
        buffer = bytearray()
        index = 0
        while True:
            unit = _UTF8_UNITS[index % len(_UTF8_UNITS)]
            if len(buffer) + len(unit) > size:
                break
            buffer.extend(unit)
            index += 1
        if len(buffer) < size:
            buffer.extend(b" " * (size - len(buffer)))
        payload = bytes(buffer)
    elif pattern == "nonprintable":
        payload = _repeat_to_size(_NONPRINTABLE_UNIT, size)
    elif pattern == "escaping":
        payload = _repeat_to_size(_ESCAPING_UNIT, size)
    else:
        raise ValueError(f"unknown payload pattern {pattern!r}")
    _PAYLOAD_CACHE[key] = payload
    return payload


def sampling_profile(size: int) -> tuple[int, int, int]:
    """Return (reps, warmups, samples) for an operand input size."""
    if size <= 16:
        return 4096, 5, 7
    if size <= 256:
        return 512, 5, 7
    if size <= 4096:
        return 64, 5, 7
    if size <= 65536:
        return 4, 5, 7
    return 1, 2, 5


def _encoded_operand(op: int, flags: int, pattern: str, input_size: int) -> tuple[bytes, int]:
    """Build a valid encoded operand for decoder ops (CPython 3.12.3 oracle)."""
    if op in (OP_A2B_HEX, OP_UNHEXLIFY):
        payload_length = input_size // 2
        payload = make_payload(pattern, payload_length)
        data = binascii.hexlify(payload)
        assert len(data) == input_size
        return data, payload_length
    if op == OP_A2B_BASE64:
        payload_length = (input_size // 4) * 3
        payload = make_payload(pattern, payload_length)
        data = binascii.b2a_base64(payload, newline=False)
        assert len(data) == input_size
        return data, payload_length
    if op == OP_A2B_QP:
        payload = make_payload(pattern, input_size)
        data = binascii.b2a_qp(payload, header=bool(flags & FLAG_HEADER))
        if len(data) >= input_size:
            data = data[:input_size]
        else:
            data = data + b"a" * (input_size - len(data))
        assert len(data) == input_size
        return data, len(payload)
    raise ValueError(f"op {op} has no encoded operand builder")


def _add(
    workloads: list[Workload],
    identifier: str,
    op: int,
    pattern: str,
    flags: int,
    data: bytes,
    payload_bytes: int,
    *,
    option1: int = 0,
    option2: int = 0,
) -> None:
    if any(existing.id == identifier for existing in workloads):
        raise ValueError(f"duplicate workload id {identifier!r}")
    reps, warmups, samples = sampling_profile(len(data))
    workloads.append(
        Workload(
            id=identifier,
            op=op,
            pattern=pattern,
            flags=flags,
            reps=reps,
            warmups=warmups,
            samples=samples,
            latency_samples=LATENCY_SAMPLES,
            size=len(data),
            payload_bytes=payload_bytes,
            option1=option1,
            option2=option2,
            data=data,
        )
    )


def _standard_operand(op: int, flags: int, pattern: str, size: int) -> tuple[bytes, int]:
    decoder_ops = (OP_A2B_HEX, OP_UNHEXLIFY, OP_A2B_BASE64, OP_A2B_QP)
    if op in decoder_ops:
        return _encoded_operand(op, flags, pattern, size)
    return make_payload(pattern, size), size


def build_workloads() -> list[Workload]:
    """Build the deterministic workload matrix using CPython 3.12.3 inputs."""
    workloads: list[Workload] = []

    standard_core = [
        ("b2a_hex", OP_B2A_HEX, 0, 1, 0),
        ("hexlify", OP_HEXLIFY, 0, 1, 0),
        ("b2a_hex_sep", OP_B2A_HEX_SEP, FLAG_SEP_PRESENT, 2, ord(":")),
        ("a2b_hex", OP_A2B_HEX, 0, 0, 0),
        ("unhexlify", OP_UNHEXLIFY, 0, 0, 0),
        ("b2a_base64", OP_B2A_BASE64, FLAG_NEWLINE, 0, 0),
        ("a2b_base64_perm", OP_A2B_BASE64, 0, 0, 0),
        ("a2b_base64_strict", OP_A2B_BASE64, FLAG_STRICT, 0, 0),
        ("b2a_qp_text", OP_B2A_QP, FLAG_ISTEXT, 0, 0),
        ("b2a_qp_header", OP_B2A_QP, FLAG_ISTEXT | FLAG_HEADER, 0, 0),
        ("b2a_qp_binary_qt", OP_B2A_QP, FLAG_QUOTETABS, 0, 0),
        ("a2b_qp", OP_A2B_QP, 0, 0, 0),
        ("a2b_qp_header", OP_A2B_QP, FLAG_HEADER, 0, 0),
        ("crc32", OP_CRC32, 0, 0, 0),
        ("crc_hqx", OP_CRC_HQX, 0, 0, 0),
    ]
    for label, op, flags, option1, option2 in standard_core:
        for size in SIZES:
            data, payload_bytes = _standard_operand(op, flags, "random", size)
            _add(
                workloads,
                f"{label}-random-{len(data)}",
                op,
                "random",
                flags,
                data,
                payload_bytes,
                option1=option1,
                option2=option2,
            )
        for pattern in ("ascii", "utf8", "nonprintable", "escaping"):
            data, payload_bytes = _standard_operand(op, flags, pattern, OPTION_SIZE)
            _add(
                workloads,
                f"{label}-{pattern}-{len(data)}",
                op,
                pattern,
                flags,
                data,
                payload_bytes,
                option1=option1,
                option2=option2,
            )

    for label, op in (("b2a_uu", OP_B2A_UU), ("a2b_uu", OP_A2B_UU)):
        for pattern in PATTERNS:
            payload_sizes = UU_PAYLOAD_SIZES if pattern == "random" else (45,)
            for payload_size in payload_sizes:
                payload = make_payload(pattern, payload_size)
                data = payload if op == OP_B2A_UU else binascii.b2a_uu(payload)
                _add(
                    workloads,
                    f"{label}-{pattern}-{len(data)}",
                    op,
                    pattern,
                    0,
                    data,
                    payload_size,
                )

    option_payload = make_payload("random", OPTION_SIZE)
    _add(
        workloads,
        f"b2a_base64_nonl-random-{len(option_payload)}",
        OP_B2A_BASE64,
        "random",
        0,
        option_payload,
        OPTION_SIZE,
    )
    uu_option = make_payload("random", 45)
    _add(
        workloads,
        "b2a_uu_backtick-random-45",
        OP_B2A_UU,
        "random",
        FLAG_BACKTICK,
        uu_option,
        45,
    )
    _add(
        workloads,
        f"b2a_qp_header_binary_qt-random-{len(option_payload)}",
        OP_B2A_QP,
        "random",
        FLAG_HEADER | FLAG_QUOTETABS,
        option_payload,
        OPTION_SIZE,
    )
    _add(
        workloads,
        f"crc32_initmax-random-{len(option_payload)}",
        OP_CRC32,
        "random",
        0,
        option_payload,
        OPTION_SIZE,
        option1=0xFFFFFFFF,
    )
    _add(
        workloads,
        f"crc_hqx_initmax-random-{len(option_payload)}",
        OP_CRC_HQX,
        "random",
        0,
        option_payload,
        OPTION_SIZE,
        option1=0xFFFF,
    )
    return workloads


# ---------------------------------------------------------------------------
# Binary dataset format (big-endian)
# ---------------------------------------------------------------------------


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _blob(value: bytes) -> bytes:
    return _u32(len(value)) + value


def write_dataset(workloads: list[Workload], path: Path) -> None:
    payloads: list[bytes] = []
    index: dict[bytes, int] = {}
    for workload in workloads:
        if workload.data not in index:
            index[workload.data] = len(payloads)
            payloads.append(workload.data)
    parts = [DATASET_MAGIC, _u32(len(payloads))]
    for payload in payloads:
        parts.append(_blob(payload))
    for workload in workloads:
        body = bytearray()
        body += _blob(workload.id.encode("utf-8"))
        body += bytes(
            [
                workload.op,
                PATTERN_CODES[workload.pattern],
                workload.flags,
                0,
            ]
        )
        body += _i64(workload.reps)
        body += _i64(workload.warmups)
        body += _i64(workload.samples)
        body += _i64(workload.latency_samples)
        body += _i64(workload.size)
        body += _i64(workload.payload_bytes)
        body += _i64(workload.option1)
        body += _i64(workload.option2)
        body += _i64(index[workload.data])
        parts.append(_u32(len(body)) + bytes(body))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(parts))


def _read_u32(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from(">I", data, offset)[0], offset + 4


def _read_i64(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from(">q", data, offset)[0], offset + 8


def _read_blob(data: bytes, offset: int) -> tuple[bytes, int]:
    size, offset = _read_u32(data, offset)
    end = offset + size
    return data[offset:end], end


def read_dataset(path: Path) -> list[Workload]:
    data = path.read_bytes()
    if not data.startswith(DATASET_MAGIC):
        raise ValueError(f"{path}: bad dataset magic")
    offset = len(DATASET_MAGIC)
    count, offset = _read_u32(data, offset)
    payloads: list[bytes] = []
    for _ in range(count):
        size, offset = _read_u32(data, offset)
        payloads.append(data[offset : offset + size])
        offset += size
    workloads: list[Workload] = []
    while offset < len(data):
        frame_size, offset = _read_u32(data, offset)
        end = offset + frame_size
        body = data[offset:end]
        offset = end
        cursor = 0
        identifier, cursor = _read_blob(body, cursor)
        op = body[cursor]
        pattern_code = body[cursor + 1]
        flags = body[cursor + 2]
        cursor += 4
        reps, cursor = _read_i64(body, cursor)
        warmups, cursor = _read_i64(body, cursor)
        samples, cursor = _read_i64(body, cursor)
        latency_samples, cursor = _read_i64(body, cursor)
        size, cursor = _read_i64(body, cursor)
        payload_bytes, cursor = _read_i64(body, cursor)
        option1, cursor = _read_i64(body, cursor)
        option2, cursor = _read_i64(body, cursor)
        input_index, cursor = _read_i64(body, cursor)
        if cursor != len(body):
            raise ValueError(f"trailing bytes in workload {identifier!r}")
        workloads.append(
            Workload(
                id=identifier.decode("utf-8"),
                op=op,
                pattern=CODE_PATTERNS[pattern_code],
                flags=flags,
                reps=reps,
                warmups=warmups,
                samples=samples,
                latency_samples=latency_samples,
                size=size,
                payload_bytes=payload_bytes,
                option1=option1,
                option2=option2,
                data=payloads[input_index],
                input_index=input_index,
            )
        )
    return workloads
