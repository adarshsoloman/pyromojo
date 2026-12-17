"""Deterministic benchmark workloads and binary dataset format for base64.

This module is the single source of truth for benchmark inputs. Payload
generation uses a small Lehmer generator independent of Python's ``random``
module. Valid encoded inputs for decoder workloads are produced only by
``generate_dataset.py`` running under the exact CPython 3.12.3 oracle. The
orchestrator serializes the workload matrix once; both timing drivers (Mojo
1.2.0 and CPython 3.12.3) read the same file.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

DATASET_MAGIC = b"PMB64B01"

# Codec families (report grouping).
CODEC_CODES = {
    "base16": 0,
    "base32": 1,
    "base32hex": 2,
    "base64": 3,
    "multiline": 4,
    "base85": 5,
    "ascii85": 6,
}
CODE_CODECS = {code: name for name, code in CODEC_CODES.items()}

PATTERN_CODES = {
    "random": 0,
    "zeros": 1,
    "repeated": 2,
    "sequential": 3,
    "text": 4,
    "spaces": 5,
}
CODE_PATTERNS = {code: name for name, code in PATTERN_CODES.items()}

# Operation codes mirror the public API and the differential test CLI.
OP_B16ENCODE = 1
OP_B16DECODE = 2
OP_B32ENCODE = 3
OP_B32DECODE = 4
OP_B32HEXENCODE = 5
OP_B32HEXDECODE = 6
OP_B64ENCODE = 7
OP_B64DECODE = 8
OP_STANDARD_B64ENCODE = 9
OP_STANDARD_B64DECODE = 10
OP_URLSAFE_B64ENCODE = 11
OP_URLSAFE_B64DECODE = 12
OP_ENCODEBYTES = 13
OP_DECODEBYTES = 14
OP_B85ENCODE = 15
OP_B85DECODE = 16
OP_A85ENCODE = 17
OP_A85DECODE = 18

OP_NAMES = {
    OP_B16ENCODE: "b16encode",
    OP_B16DECODE: "b16decode",
    OP_B32ENCODE: "b32encode",
    OP_B32DECODE: "b32decode",
    OP_B32HEXENCODE: "b32hexencode",
    OP_B32HEXDECODE: "b32hexdecode",
    OP_B64ENCODE: "b64encode",
    OP_B64DECODE: "b64decode",
    OP_STANDARD_B64ENCODE: "standard_b64encode",
    OP_STANDARD_B64DECODE: "standard_b64decode",
    OP_URLSAFE_B64ENCODE: "urlsafe_b64encode",
    OP_URLSAFE_B64DECODE: "urlsafe_b64decode",
    OP_ENCODEBYTES: "encodebytes",
    OP_DECODEBYTES: "decodebytes",
    OP_B85ENCODE: "b85encode",
    OP_B85DECODE: "b85decode",
    OP_A85ENCODE: "a85encode",
    OP_A85DECODE: "a85decode",
}

# Option flags shared with the Mojo driver.
FLAG_VALIDATE = 1
FLAG_CASEFOLD = 2
FLAG_PAD = 4
FLAG_FOLDSPACES = 8
FLAG_ADOBE = 16
FLAG_IGNORECHARS = 32
FLAG_ALTCHARS = 64
FLAG_MAP01 = 128

SIZES = (16, 256, 4096, 65536, 1048576, 8388608)
PATTERNS = ("random", "zeros", "repeated", "sequential", "text")
OPTION_SIZE = 4096


@dataclass
class Workload:
    id: str
    codec: str
    op: int
    pattern: str
    flags: int = 0
    reps: int = 1
    warmups: int = 5
    samples: int = 7
    wrapcol: int = 0
    size: int = 0
    altchars: bytes = b""
    map01: bytes = b""
    ignorechars: bytes = b""
    data: bytes = b""
    input_index: int = 0

    @property
    def operation(self) -> str:
        return OP_NAMES[self.op]

    def options(self) -> dict:
        options: dict = {}
        if self.flags & FLAG_VALIDATE:
            options["validate"] = True
        if self.flags & FLAG_CASEFOLD:
            options["casefold"] = True
        if self.flags & FLAG_PAD:
            options["pad"] = True
        if self.flags & FLAG_FOLDSPACES:
            options["foldspaces"] = True
        if self.flags & FLAG_ADOBE:
            options["adobe"] = True
        if self.flags & FLAG_IGNORECHARS:
            options["ignorechars"] = self.ignorechars.decode("latin-1")
        if self.flags & FLAG_ALTCHARS:
            options["altchars"] = self.altchars.decode("latin-1")
        if self.flags & FLAG_MAP01:
            options["map01"] = self.map01.decode("latin-1")
        if self.wrapcol:
            options["wrapcol"] = self.wrapcol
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
    elif pattern == "zeros":
        payload = b"\x00" * size
    elif pattern == "repeated":
        unit = bytes((0xA5, 0x5A, 0x3C, 0xC3, 0xF0, 0x0F))
        payload = (unit * ((size + len(unit) - 1) // len(unit)))[:size]
    elif pattern == "sequential":
        unit = bytes(range(256))
        payload = (unit * ((size + 255) // 256))[:size]
    elif pattern == "text":
        unit = b"The quick brown fox jumps over the lazy dog.\n"
        payload = (unit * ((size + len(unit) - 1) // len(unit)))[:size]
    elif pattern == "spaces":
        payload = b" " * size
    else:
        raise ValueError(f"unknown payload pattern {pattern!r}")
    _PAYLOAD_CACHE[key] = payload
    return payload


def sampling_profile(size: int) -> tuple[int, int, int]:
    """Return (reps, warmups, samples) for a payload size."""
    if size <= 16:
        return 4096, 5, 7
    if size <= 256:
        return 512, 5, 7
    if size <= 4096:
        return 64, 5, 7
    if size <= 65536:
        return 4, 5, 7
    if size <= 1048576:
        return 1, 2, 5
    return 1, 1, 3


def _add(
    workloads: list[Workload],
    identifier: str,
    codec: str,
    op: int,
    pattern: str,
    data: bytes,
    size: int,
    *,
    flags: int = 0,
    wrapcol: int = 0,
    altchars: bytes = b"",
    map01: bytes = b"",
    ignorechars: bytes = b"",
    reps: int | None = None,
    warmups: int | None = None,
    samples: int | None = None,
) -> None:
    default_reps, default_warmups, default_samples = sampling_profile(size)
    workloads.append(
        Workload(
            id=identifier,
            codec=codec,
            op=op,
            pattern=pattern,
            flags=flags,
            reps=reps if reps is not None else default_reps,
            warmups=warmups if warmups is not None else default_warmups,
            samples=samples if samples is not None else default_samples,
            wrapcol=wrapcol,
            size=size,
            altchars=altchars,
            map01=map01,
            ignorechars=ignorechars,
            data=data,
        )
    )


def _insert_every(data: bytes, separator: bytes, step: int) -> bytes:
    return separator.join(data[index : index + step] for index in range(0, len(data), step))


_MAP01_TABLE = bytes(
    ord("0") if value == ord("O") else ord("1") if value == ord("L") else value
    for value in range(256)
)


def _map01_input(encoded: bytes) -> bytes:
    """Rewrite O/L as 0/1 so map01 translation is exercised on valid input."""
    return encoded.translate(_MAP01_TABLE)


def build_workloads() -> list[Workload]:
    """Build the deterministic workload matrix using the CPython 3.12.3 oracle."""
    import base64

    workloads: list[Workload] = []

    core = [
        ("b16-encode", "base16", OP_B16ENCODE, lambda raw: raw),
        (
            "b16-decode",
            "base16",
            OP_B16DECODE,
            lambda raw: base64.b16encode(raw),
        ),
        ("b32-encode", "base32", OP_B32ENCODE, lambda raw: raw),
        (
            "b32-decode",
            "base32",
            OP_B32DECODE,
            lambda raw: base64.b32encode(raw),
        ),
        ("b32hex-encode", "base32hex", OP_B32HEXENCODE, lambda raw: raw),
        (
            "b32hex-decode",
            "base32hex",
            OP_B32HEXDECODE,
            lambda raw: base64.b32hexencode(raw),
        ),
        ("b64-encode", "base64", OP_B64ENCODE, lambda raw: raw),
        (
            "b64-decode",
            "base64",
            OP_B64DECODE,
            lambda raw: base64.b64encode(raw),
        ),
        ("standard-b64-encode", "base64", OP_STANDARD_B64ENCODE, lambda raw: raw),
        (
            "standard-b64-decode",
            "base64",
            OP_STANDARD_B64DECODE,
            lambda raw: base64.standard_b64encode(raw),
        ),
        ("urlsafe-b64-encode", "base64", OP_URLSAFE_B64ENCODE, lambda raw: raw),
        (
            "urlsafe-b64-decode",
            "base64",
            OP_URLSAFE_B64DECODE,
            lambda raw: base64.urlsafe_b64encode(raw),
        ),
        ("encodebytes", "multiline", OP_ENCODEBYTES, lambda raw: raw),
        (
            "decodebytes",
            "multiline",
            OP_DECODEBYTES,
            lambda raw: base64.encodebytes(raw),
        ),
        ("b85-encode", "base85", OP_B85ENCODE, lambda raw: raw),
        (
            "b85-decode",
            "base85",
            OP_B85DECODE,
            lambda raw: base64.b85encode(raw),
        ),
        ("a85-encode", "ascii85", OP_A85ENCODE, lambda raw: raw),
        (
            "a85-decode",
            "ascii85",
            OP_A85DECODE,
            lambda raw: base64.a85encode(raw),
        ),
    ]

    # Scaling series: every public core API at six payload sizes, random bytes.
    for prefix, codec, op, input_for in core:
        for size in SIZES:
            raw = make_payload("random", size)
            _add(
                workloads,
                f"{prefix}-random-{size}",
                codec,
                op,
                "random",
                input_for(raw),
                size,
            )

    # Payload pattern coverage at 4 KiB for every core API.
    for prefix, codec, op, input_for in core:
        for pattern in PATTERNS:
            if pattern == "random":
                continue
            raw = make_payload(pattern, OPTION_SIZE)
            _add(
                workloads,
                f"{prefix}-{pattern}-{OPTION_SIZE}",
                codec,
                op,
                pattern,
                input_for(raw),
                OPTION_SIZE,
            )

    # Option coverage at 4 KiB.
    raw = make_payload("random", OPTION_SIZE)
    spaces = make_payload("spaces", OPTION_SIZE)

    _add(
        workloads,
        f"b16-decode-casefold-{OPTION_SIZE}",
        "base16",
        OP_B16DECODE,
        "random",
        base64.b16encode(raw).lower(),
        OPTION_SIZE,
        flags=FLAG_CASEFOLD,
    )
    _add(
        workloads,
        f"b32-decode-casefold-{OPTION_SIZE}",
        "base32",
        OP_B32DECODE,
        "random",
        base64.b32encode(raw).lower(),
        OPTION_SIZE,
        flags=FLAG_CASEFOLD,
    )
    _add(
        workloads,
        f"b32-decode-map01-{OPTION_SIZE}",
        "base32",
        OP_B32DECODE,
        "random",
        _map01_input(base64.b32encode(raw)),
        OPTION_SIZE,
        flags=FLAG_MAP01,
        map01=b"L",
    )
    _add(
        workloads,
        f"b32-decode-map01-casefold-{OPTION_SIZE}",
        "base32",
        OP_B32DECODE,
        "random",
        _map01_input(base64.b32encode(raw)),
        OPTION_SIZE,
        flags=FLAG_MAP01 | FLAG_CASEFOLD,
        map01=b"l",
    )
    _add(
        workloads,
        f"b32hex-decode-casefold-{OPTION_SIZE}",
        "base32hex",
        OP_B32HEXDECODE,
        "random",
        base64.b32hexencode(raw).lower(),
        OPTION_SIZE,
        flags=FLAG_CASEFOLD,
    )
    _add(
        workloads,
        f"b64-decode-strict-{OPTION_SIZE}",
        "base64",
        OP_B64DECODE,
        "random",
        base64.b64encode(raw),
        OPTION_SIZE,
        flags=FLAG_VALIDATE,
    )
    _add(
        workloads,
        f"b64-decode-whitespace-{OPTION_SIZE}",
        "base64",
        OP_B64DECODE,
        "random",
        _insert_every(base64.b64encode(raw), b"\n ", 64),
        OPTION_SIZE,
    )
    _add(
        workloads,
        f"b64-encode-altchars-{OPTION_SIZE}",
        "base64",
        OP_B64ENCODE,
        "random",
        raw,
        OPTION_SIZE,
        flags=FLAG_ALTCHARS,
        altchars=b"*$",
    )
    _add(
        workloads,
        f"b64-decode-altchars-{OPTION_SIZE}",
        "base64",
        OP_B64DECODE,
        "random",
        base64.b64encode(raw, altchars=b"*$"),
        OPTION_SIZE,
        flags=FLAG_ALTCHARS,
        altchars=b"*$",
    )
    _add(
        workloads,
        f"b85-encode-pad-{OPTION_SIZE}",
        "base85",
        OP_B85ENCODE,
        "random",
        raw,
        OPTION_SIZE,
        flags=FLAG_PAD,
    )
    _add(
        workloads,
        f"a85-encode-pad-{OPTION_SIZE}",
        "ascii85",
        OP_A85ENCODE,
        "random",
        raw,
        OPTION_SIZE,
        flags=FLAG_PAD,
    )
    _add(
        workloads,
        f"a85-encode-wrap76-{OPTION_SIZE}",
        "ascii85",
        OP_A85ENCODE,
        "random",
        raw,
        OPTION_SIZE,
        wrapcol=76,
    )
    _add(
        workloads,
        f"a85-encode-adobe-{OPTION_SIZE}",
        "ascii85",
        OP_A85ENCODE,
        "random",
        raw,
        OPTION_SIZE,
        flags=FLAG_ADOBE,
    )
    _add(
        workloads,
        f"a85-encode-adobe-wrap76-{OPTION_SIZE}",
        "ascii85",
        OP_A85ENCODE,
        "random",
        raw,
        OPTION_SIZE,
        flags=FLAG_ADOBE,
        wrapcol=76,
    )
    _add(
        workloads,
        f"a85-encode-foldspaces-{OPTION_SIZE}",
        "ascii85",
        OP_A85ENCODE,
        "spaces",
        spaces,
        OPTION_SIZE,
        flags=FLAG_FOLDSPACES,
    )
    _add(
        workloads,
        f"a85-decode-adobe-{OPTION_SIZE}",
        "ascii85",
        OP_A85DECODE,
        "random",
        base64.a85encode(raw, adobe=True),
        OPTION_SIZE,
        flags=FLAG_ADOBE,
    )
    _add(
        workloads,
        f"a85-decode-foldspaces-{OPTION_SIZE}",
        "ascii85",
        OP_A85DECODE,
        "spaces",
        base64.a85encode(spaces, foldspaces=True),
        OPTION_SIZE,
        flags=FLAG_FOLDSPACES,
    )
    _add(
        workloads,
        f"a85-decode-adobe-foldspaces-{OPTION_SIZE}",
        "ascii85",
        OP_A85DECODE,
        "spaces",
        base64.a85encode(spaces, adobe=True, foldspaces=True),
        OPTION_SIZE,
        flags=FLAG_ADOBE | FLAG_FOLDSPACES,
    )
    _add(
        workloads,
        f"a85-decode-ignorechars-{OPTION_SIZE}",
        "ascii85",
        OP_A85DECODE,
        "random",
        _insert_every(base64.a85encode(raw), b"~", 61),
        OPTION_SIZE,
        flags=FLAG_IGNORECHARS,
        ignorechars=b"~",
    )
    _add(
        workloads,
        f"a85-decode-whitespace-{OPTION_SIZE}",
        "ascii85",
        OP_A85DECODE,
        "random",
        _insert_every(base64.a85encode(raw), b"\n\t ", 64),
        OPTION_SIZE,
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
                CODEC_CODES[workload.codec],
                workload.op,
                PATTERN_CODES[workload.pattern],
                workload.flags,
            ]
        )
        body += _i64(workload.reps)
        body += _i64(workload.warmups)
        body += _i64(workload.samples)
        body += _i64(workload.wrapcol)
        body += _i64(workload.size)
        body += _i64(index[workload.data])
        body += _blob(workload.altchars)
        body += _blob(workload.map01)
        body += _blob(workload.ignorechars)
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
        codec_code = body[cursor]
        op = body[cursor + 1]
        pattern_code = body[cursor + 2]
        flags = body[cursor + 3]
        cursor += 4
        reps, cursor = _read_i64(body, cursor)
        warmups, cursor = _read_i64(body, cursor)
        samples, cursor = _read_i64(body, cursor)
        wrapcol, cursor = _read_i64(body, cursor)
        size, cursor = _read_i64(body, cursor)
        input_index, cursor = _read_i64(body, cursor)
        altchars, cursor = _read_blob(body, cursor)
        map01, cursor = _read_blob(body, cursor)
        ignorechars, cursor = _read_blob(body, cursor)
        if cursor != len(body):
            raise ValueError(f"trailing bytes in workload {identifier!r}")
        workloads.append(
            Workload(
                id=identifier.decode("utf-8"),
                codec=CODE_CODECS[codec_code],
                op=op,
                pattern=CODE_PATTERNS[pattern_code],
                flags=flags,
                reps=reps,
                warmups=warmups,
                samples=samples,
                wrapcol=wrapcol,
                size=size,
                altchars=altchars,
                map01=map01,
                ignorechars=ignorechars,
                data=payloads[input_index],
                input_index=input_index,
            )
        )
    return workloads
