"""Binary-safe protocol and error normalization for base64 differential tests."""

from __future__ import annotations

import re
import struct
from dataclasses import dataclass
from typing import Any

STATUS_OK = 0
STATUS_ERROR = 1

OPS = {
    "b16encode": 1,
    "b16decode": 2,
    "b32encode": 3,
    "b32decode": 4,
    "b32hexencode": 5,
    "b32hexdecode": 6,
    "b64encode": 7,
    "b64decode": 8,
    "standard_b64encode": 9,
    "standard_b64decode": 10,
    "urlsafe_b64encode": 11,
    "urlsafe_b64decode": 12,
    "encodebytes": 13,
    "decodebytes": 14,
    "b85encode": 15,
    "b85decode": 16,
    "a85encode": 17,
    "a85decode": 18,
}

FLAG_VALIDATE = 1
FLAG_CASEFOLD = 2
FLAG_PAD = 4
FLAG_FOLDSPACES = 8
FLAG_ADOBE = 16
FLAG_IGNORECHARS_PRESENT = 32
FLAG_ALTCHARS_PRESENT = 64
FLAG_MAP01_PRESENT = 128

CATEGORY_PREFIXES = {"alphabet", "padding", "length", "overflow", "value", "size"}


@dataclass
class Case:
    op: str
    data: bytes = b""
    altchars: bytes | None = None
    map01: bytes | None = None
    ignorechars: bytes | None = None
    validate: bool = False
    casefold: bool = False
    pad: bool = False
    foldspaces: bool = False
    adobe: bool = False
    wrapcol: int = 0
    label: str = ""
    category: str = ""
    seed: int | None = None
    index: int | None = None
    notes: str = ""
    deviation: str = ""

    def flags(self) -> int:
        flags = 0
        if self.validate:
            flags |= FLAG_VALIDATE
        if self.casefold:
            flags |= FLAG_CASEFOLD
        if self.pad:
            flags |= FLAG_PAD
        if self.foldspaces:
            flags |= FLAG_FOLDSPACES
        if self.adobe:
            flags |= FLAG_ADOBE
        if self.ignorechars is not None:
            flags |= FLAG_IGNORECHARS_PRESENT
        if self.altchars is not None:
            flags |= FLAG_ALTCHARS_PRESENT
        if self.map01 is not None:
            flags |= FLAG_MAP01_PRESENT
        return flags

    def describe(self) -> str:
        detail = (
            f"category={self.category!r} label={self.label!r} op={self.op!r} "
            f"data_hex={self.data.hex()!r} altchars={self.altchars!r} "
            f"map01={self.map01!r} ignorechars={self.ignorechars!r} "
            f"validate={self.validate} casefold={self.casefold} pad={self.pad} "
            f"foldspaces={self.foldspaces} adobe={self.adobe} "
            f"wrapcol={self.wrapcol} seed={self.seed!r} index={self.index!r}"
        )
        if self.deviation:
            detail += f" deviation={self.deviation!r}"
        return detail

    def to_reference_json(self) -> dict[str, Any]:
        return {
            "op": self.op,
            "data_hex": self.data.hex(),
            "altchars_hex": self.altchars.hex() if self.altchars is not None else None,
            "map01_hex": self.map01.hex() if self.map01 is not None else None,
            "ignorechars_hex": (self.ignorechars.hex() if self.ignorechars is not None else None),
            "validate": self.validate,
            "casefold": self.casefold,
            "pad": self.pad,
            "foldspaces": self.foldspaces,
            "adobe": self.adobe,
            "wrapcol": self.wrapcol,
            "label": self.label,
            "category": self.category,
            "seed": self.seed,
            "index": self.index,
        }

    def to_golden(self) -> dict[str, Any]:
        return {
            "op": self.op,
            "data_hex": self.data.hex(),
            "altchars_hex": self.altchars.hex() if self.altchars is not None else None,
            "map01_hex": self.map01.hex() if self.map01 is not None else None,
            "ignorechars_hex": (self.ignorechars.hex() if self.ignorechars is not None else None),
            "validate": self.validate,
            "casefold": self.casefold,
            "pad": self.pad,
            "foldspaces": self.foldspaces,
            "adobe": self.adobe,
            "wrapcol": self.wrapcol,
            "label": self.label,
            "category": self.category,
            "notes": self.notes,
            "deviation": self.deviation,
        }

    @staticmethod
    def from_golden(entry: dict[str, Any]) -> Case:
        return Case(
            op=entry["op"],
            data=bytes.fromhex(entry["data_hex"]),
            altchars=(
                bytes.fromhex(entry["altchars_hex"]) if entry["altchars_hex"] is not None else None
            ),
            map01=(bytes.fromhex(entry["map01_hex"]) if entry["map01_hex"] is not None else None),
            ignorechars=(
                bytes.fromhex(entry["ignorechars_hex"])
                if entry["ignorechars_hex"] is not None
                else None
            ),
            validate=entry["validate"],
            casefold=entry["casefold"],
            pad=entry["pad"],
            foldspaces=entry["foldspaces"],
            adobe=entry["adobe"],
            wrapcol=entry["wrapcol"],
            label=entry.get("label", ""),
            category=entry.get("category", ""),
            notes=entry.get("notes", ""),
            deviation=entry.get("deviation", ""),
        )


def _encode_bytes(data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + data


def encode_request(case: Case) -> bytes:
    if case.op not in OPS:
        raise ValueError(f"unknown op: {case.op!r}")
    body = bytearray([OPS[case.op], case.flags()])
    body += struct.pack(">q", case.wrapcol)
    body += _encode_bytes(case.altchars if case.altchars is not None else b"")
    body += _encode_bytes(case.map01 if case.map01 is not None else b"")
    body += _encode_bytes(case.ignorechars if case.ignorechars is not None else b"")
    body += _encode_bytes(case.data)
    return struct.pack(">I", len(body)) + body


def encode_batch(cases: list[Case]) -> bytes:
    return b"".join(encode_request(case) for case in cases)


def parse_frames(data: bytes) -> list[tuple[int, bytes]]:
    frames: list[tuple[int, bytes]] = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError(f"truncated response frame header at offset {offset}")
        (length,) = struct.unpack_from(">I", data, offset)
        offset += 4
        if len(data) - offset < length:
            raise AssertionError(
                f"truncated response frame body at offset {offset}: "
                f"need {length} bytes, have {len(data) - offset}"
            )
        body = data[offset : offset + length]
        offset += length
        if len(body) < 5:
            raise AssertionError("response frame body too short")
        status = body[0]
        (payload_len,) = struct.unpack_from(">I", body, 1)
        if payload_len != len(body) - 5:
            raise AssertionError(
                f"response payload length mismatch: declared {payload_len}, actual {len(body) - 5}"
            )
        frames.append((status, body[5:]))
    return frames


def decode_response(status: int, payload: bytes) -> dict[str, Any]:
    if status == STATUS_OK:
        return {"ok": True, "value": payload}
    if status == STATUS_ERROR:
        return {"ok": False, "error_message": payload.decode("utf-8", "replace")}
    raise AssertionError(f"unknown response status: {status}")


def native_category(message: str) -> str:
    if ":" not in message:
        return "error"
    prefix = message.split(":", 1)[0].strip()
    return prefix if prefix in CATEGORY_PREFIXES else "error"


def _extract_number(message: str, pattern: str) -> str | None:
    match = re.search(pattern, message)
    return match.group(1) if match else None


def reference_error_detail(op: str, error_type: str, message: str) -> str:
    """Normalize a CPython error to a stable condition detail."""
    if error_type == "AssertionError":
        if op in {"b64encode", "b64decode"}:
            return "value:altchars"
        if op == "b32decode":
            return "value:map01"
        return "value:general"
    if "Incorrect padding" in message:
        return "padding:incorrect"
    if "Leading padding not allowed" in message:
        return "padding:leading"
    if "Discontinuous padding not allowed" in message:
        return "padding:discontinuous"
    if "Excess data after padding" in message:
        return "padding:excess"
    if "Invalid base64-encoded string" in message:
        return "length:base64_data_count"
    if "Only base64 data is allowed" in message:
        return "alphabet:base64_strict"
    if "Non-base16 digit found" in message:
        return "alphabet:base16"
    if "Non-base32 digit found" in message:
        return "alphabet:base32"
    if "Odd-length string" in message:
        return "length:base16_odd"
    if "bad base85 character at position" in message:
        position = _extract_number(message, r"position (\d+)")
        return (
            f"alphabet:b85_bad_char:{position}" if position is not None else "alphabet:b85_bad_char"
        )
    if "base85 overflow in hunk starting at byte" in message:
        hunk = _extract_number(message, r"starting at byte (\d+)")
        return f"overflow:b85_hunk:{hunk}" if hunk is not None else "overflow:b85_hunk"
    if "Ascii85 overflow" in message:
        return "overflow:ascii85"
    if "z inside Ascii85 5-tuple" in message:
        return "alphabet:ascii85_z_inside"
    if "y inside Ascii85 5-tuple" in message:
        return "alphabet:ascii85_y_inside"
    if "Non-Ascii85 digit found" in message:
        return "alphabet:ascii85_non_digit"
    if "must end with b'~>'" in message:
        return "padding:ascii85_adobe_suffix"
    return f"unknown:{error_type}:{message[:80]}"


def native_error_detail(message: str) -> str:
    """Normalize a Mojo error message to the same condition detail vocabulary."""
    lower = message.strip().lower()
    if "altchars must have length 2" in lower:
        return "value:altchars"
    if "map01 must have length 1" in lower:
        return "value:map01"
    if "incorrect padding" in lower:
        return "padding:incorrect"
    if "leading padding not allowed" in lower:
        return "padding:leading"
    if "discontinuous padding not allowed" in lower:
        return "padding:discontinuous"
    if "excess data after padding" in lower:
        return "padding:excess"
    if "ascii85 stream must end with ~>" in lower:
        return "padding:ascii85_adobe_suffix"
    if "invalid base64-encoded string" in lower:
        return "length:base64_data_count"
    if "odd-length string" in lower:
        return "length:base16_odd"
    if "only base64 data is allowed" in lower:
        return "alphabet:base64_strict"
    if "non-base16 digit found" in lower:
        return "alphabet:base16"
    if "non-base32 digit found" in lower:
        return "alphabet:base32"
    if "bad base85 character at position" in lower:
        position = _extract_number(message, r"position (\d+)")
        return (
            f"alphabet:b85_bad_char:{position}" if position is not None else "alphabet:b85_bad_char"
        )
    if "base85 overflow in hunk starting at byte" in lower:
        hunk = _extract_number(message, r"starting at byte (\d+)")
        return f"overflow:b85_hunk:{hunk}" if hunk is not None else "overflow:b85_hunk"
    if "ascii85 overflow" in lower:
        return "overflow:ascii85"
    if "z inside ascii85 5-tuple" in lower:
        return "alphabet:ascii85_z_inside"
    if "y inside ascii85 5-tuple" in lower:
        return "alphabet:ascii85_y_inside"
    if "non-ascii85 digit found" in lower:
        return "alphabet:ascii85_non_digit"
    if lower.startswith("size:"):
        return "size:" + lower.split(":", 1)[1].strip()
    if lower.startswith("buffer:"):
        return "buffer:" + lower.split(":", 1)[1].strip()
    return f"unknown:{native_category(message)}"


def classify_reference_error(op: str, error_type: str, message: str) -> str:
    if error_type == "AssertionError":
        return "value"
    if "must end with b'~>'" in message:
        return "padding"
    if "Incorrect padding" in message:
        return "padding"
    if "Leading padding not allowed" in message:
        return "padding"
    if "Discontinuous padding not allowed" in message:
        return "padding"
    if "Excess data after padding" in message:
        return "padding"
    if "Odd-length string" in message:
        return "length"
    if "Invalid base64-encoded string" in message:
        return "length"
    if "overflow" in message.lower():
        return "overflow"
    if (
        "Non-base32 digit found" in message
        or "Non-base16 digit found" in message
        or "Only base64 data is allowed" in message
        or "bad base85 character" in message
        or "Non-Ascii85 digit found" in message
        or "inside Ascii85 5-tuple" in message
    ):
        return "alphabet"
    return "error"


def compare_case(case: Case, reference: dict[str, Any], native: dict[str, Any]) -> None:
    if reference["ok"]:
        if not native["ok"]:
            raise AssertionError(
                f"native rejected a valid case: {native['error_message']!r}\n" + case.describe()
            )
        expected = bytes.fromhex(reference["value_hex"])
        actual = native["value"]
        if expected != actual:
            raise AssertionError(
                f"output mismatch\nexpected={expected.hex()!r} "
                f"actual={actual.hex()!r}\n" + case.describe()
            )
        return

    if native["ok"]:
        raise AssertionError(
            "native accepted an invalid case: "
            f"expected {reference['error_type']}: {reference['error_message']!r}, "
            f"got {native['value'].hex()!r}\n" + case.describe()
        )
    expected_category = reference.get("expected_category") or classify_reference_error(
        case.op, reference["error_type"], reference["error_message"]
    )
    actual_category = native_category(native["error_message"])
    if actual_category != expected_category:
        raise AssertionError(
            f"error category mismatch: expected {expected_category!r} "
            f"({reference['error_type']}: {reference['error_message']!r}), "
            f"got {actual_category!r} ({native['error_message']!r})\n" + case.describe()
        )
    expected_detail = reference_error_detail(
        case.op, reference["error_type"], reference["error_message"]
    )
    actual_detail = native_error_detail(native["error_message"])
    if actual_detail != expected_detail:
        raise AssertionError(
            f"error detail mismatch: expected {expected_detail!r} "
            f"({reference['error_type']}: {reference['error_message']!r}), "
            f"got {actual_detail!r} ({native['error_message']!r})\n" + case.describe()
        )
