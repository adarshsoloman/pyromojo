"""Binary CLI protocol, canonical values, and comparison helpers for struct.

The protocol is length-prefixed big-endian binary frames. Each request body
starts with an operation byte and a UTF-8 format string; values use explicit
kind tags and float values carry binary64 bits so NaN and signed zero survive
serialization. The CLI response frames are decoded into canonical dictionaries
that match the JSON returned by the CPython oracle runner.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Any

STATUS_OK = 0
STATUS_ERROR = 1

OPS = {
    "calcsize": 1,
    "pack": 2,
    "unpack": 3,
    "pack_into": 4,
    "unpack_from": 5,
    "iter_unpack": 6,
    "format_info": 7,
    "format_pack": 8,
    "format_unpack": 9,
    "format_pack_into": 10,
    "format_unpack_from": 11,
    "format_iter_unpack": 12,
}
OP_CODES = {code: name for name, code in OPS.items()}

PACK_INTO_OPS = {"pack_into", "format_pack_into"}
PACK_OPS = {"pack", "format_pack"}
UNPACK_OPS = {"unpack", "format_unpack"}
UNPACK_FROM_OPS = {"unpack_from", "format_unpack_from"}
ITER_OPS = {"iter_unpack", "format_iter_unpack"}
FORMAT_OPS = {
    "format_info",
    "format_pack",
    "format_pack_into",
    "format_unpack",
    "format_unpack_from",
    "format_iter_unpack",
}

TAG_INT = 0
TAG_UINT = 1
TAG_FLOAT = 2
TAG_BOOL = 3
TAG_BYTES = 4

UINT64_MASK = (1 << 64) - 1
INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1


@dataclass
class Case:
    op: str
    format: str
    values: list[dict[str, Any]] = field(default_factory=list)
    buffer: bytes = b""
    offset: int = 0
    label: str = ""
    category: str = ""
    seed: int | None = None
    index: int | None = None
    notes: str = ""
    deviation: str = ""

    def describe(self) -> str:
        detail = (
            f"category={self.category!r} label={self.label!r} op={self.op!r} "
            f"format={self.format!r} values={self.values!r} "
            f"buffer_hex={self.buffer.hex()!r} offset={self.offset} "
            f"seed={self.seed!r} index={self.index!r}"
        )
        if self.deviation:
            detail += f" deviation={self.deviation!r}"
        return detail

    def to_reference_json(self) -> dict[str, Any]:
        return {
            "op": self.op,
            "format": self.format,
            "values": self.values,
            "buffer_hex": self.buffer.hex(),
            "offset": self.offset,
            "label": self.label,
            "category": self.category,
            "seed": self.seed,
            "index": self.index,
        }


def int_value(value: int) -> dict[str, Any]:
    number = int(value)
    if number < INT64_MIN or number > INT64_MAX:
        raise ValueError(f"signed value out of Int64 range for the binary protocol: {number}")
    return {"kind": "int", "value": number}


def uint_value(value: int) -> dict[str, Any]:
    number = int(value)
    if number < 0 or number > UINT64_MASK:
        raise ValueError(f"unsigned value out of UInt64 range for the binary protocol: {number}")
    return {"kind": "uint", "value": number}


def float_value(value: float) -> dict[str, Any]:
    return {"kind": "float", "bits": struct.pack(">d", value).hex()}


def float_bits(bits: str | int) -> dict[str, Any]:
    if isinstance(bits, int):
        return {"kind": "float", "bits": f"{bits & UINT64_MASK:016x}"}
    return {"kind": "float", "bits": f"{int(bits, 16) & UINT64_MASK:016x}"}


def bool_value(value: bool) -> dict[str, Any]:
    return {"kind": "bool", "value": bool(value)}


def bytes_value_hex(hex_string: str) -> dict[str, Any]:
    return {"kind": "bytes", "hex": bytes.fromhex(hex_string).hex()}


def bytes_value(data: bytes | bytearray) -> dict[str, Any]:
    return {"kind": "bytes", "hex": bytes(data).hex()}


def _encode_string(text: str) -> bytes:
    raw = text.encode("utf-8")
    return struct.pack(">I", len(raw)) + raw


def _encode_bytes(data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + data


def _encode_value(value: dict[str, Any]) -> bytes:
    kind = value["kind"]
    if kind == "int":
        number = int(value["value"])
        if number < INT64_MIN or number > INT64_MAX:
            raise ValueError(f"signed value out of Int64 range for the binary protocol: {number}")
        return bytes([TAG_INT]) + struct.pack(">Q", number & UINT64_MASK)
    if kind == "uint":
        number = int(value["value"])
        if number < 0 or number > UINT64_MASK:
            raise ValueError(
                f"unsigned value out of UInt64 range for the binary protocol: {number}"
            )
        return bytes([TAG_UINT]) + struct.pack(">Q", number)
    if kind == "float":
        return bytes([TAG_FLOAT]) + struct.pack(">Q", int(value["bits"], 16))
    if kind == "bool":
        return bytes([TAG_BOOL, 1 if value["value"] else 0])
    if kind == "bytes":
        raw = bytes.fromhex(value["hex"])
        return bytes([TAG_BYTES]) + _encode_bytes(raw)
    raise ValueError(f"unknown value kind: {kind!r}")


def _encode_values(values: list[dict[str, Any]]) -> bytes:
    return struct.pack(">I", len(values)) + b"".join(_encode_value(value) for value in values)


def encode_request(case: Case) -> bytes:
    """Encode one case as a framed binary CLI request."""
    if case.op not in OPS:
        raise ValueError(f"unknown op: {case.op!r}")
    body = bytearray([OPS[case.op]])
    body += _encode_string(case.format)
    if case.op in PACK_OPS or case.op in ("pack",):
        body += _encode_values(case.values)
    elif case.op in UNPACK_OPS or case.op in ITER_OPS:
        body += _encode_bytes(case.buffer)
    elif case.op in PACK_INTO_OPS:
        body += _encode_bytes(case.buffer)
        body += struct.pack(">q", case.offset)
        body += _encode_values(case.values)
    elif case.op in UNPACK_FROM_OPS:
        body += _encode_bytes(case.buffer)
        body += struct.pack(">q", case.offset)
    elif case.op in ("calcsize", "format_info"):
        pass
    else:
        raise ValueError(f"unhandled op: {case.op!r}")
    return struct.pack(">I", len(body)) + bytes(body)


def encode_batch(cases: list[Case]) -> bytes:
    return b"".join(encode_request(case) for case in cases)


def parse_frames(payload: bytes) -> list[tuple[int, bytes]]:
    frames: list[tuple[int, bytes]] = []
    offset = 0
    while offset < len(payload):
        if len(payload) - offset < 4:
            raise AssertionError("truncated response frame header")
        (length,) = struct.unpack_from(">I", payload, offset)
        offset += 4
        if length < 1 or len(payload) - offset < length:
            raise AssertionError("truncated or empty response frame")
        body = payload[offset : offset + length]
        offset += length
        frames.append((body[0], body[1:]))
    return frames


class _Cursor:
    def __init__(self, payload: bytes) -> None:
        self.payload = payload
        self.offset = 0

    def _take(self, count: int) -> bytes:
        end = self.offset + count
        if count < 0 or end > len(self.payload):
            raise AssertionError("truncated CLI response payload")
        chunk = self.payload[self.offset : end]
        self.offset = end
        return chunk

    def u8(self) -> int:
        return self._take(1)[0]

    def u32(self) -> int:
        return struct.unpack(">I", self._take(4))[0]

    def u64(self) -> int:
        return struct.unpack(">Q", self._take(8))[0]

    def string(self) -> str:
        size = self.u32()
        return self._take(size).decode("utf-8")

    def bytes(self) -> bytes:
        size = self.u32()
        return self._take(size)

    def value(self) -> dict[str, Any]:
        tag = self.u8()
        if tag == TAG_INT:
            bits = self.u64()
            signed = bits - (1 << 64) if bits & (1 << 63) else bits
            return {"kind": "int", "value": signed}
        if tag == TAG_UINT:
            return {"kind": "uint", "value": self.u64()}
        if tag == TAG_FLOAT:
            return {"kind": "float", "bits": f"{self.u64():016x}"}
        if tag == TAG_BOOL:
            return {"kind": "bool", "value": self.u8() != 0}
        if tag == TAG_BYTES:
            return {"kind": "bytes", "hex": self.bytes().hex()}
        raise AssertionError(f"unknown CLI value tag: {tag}")

    def values(self) -> list[dict[str, Any]]:
        count = self.u32()
        return [self.value() for _ in range(count)]

    def records(self) -> list[list[dict[str, Any]]]:
        count = self.u32()
        return [self.values() for _ in range(count)]

    def at_end(self) -> bool:
        return self.offset == len(self.payload)


def decode_response(op: str, status: int, payload: bytes) -> dict[str, Any]:
    cursor = _Cursor(payload)
    if status == STATUS_ERROR:
        message = payload.decode("utf-8")
        return {"ok": False, "error_type": "Error", "error_message": message}

    if status != STATUS_OK:
        raise AssertionError(f"unexpected CLI status {status} for {op}")

    if op in PACK_INTO_OPS:
        message = cursor.string()
        buffer = cursor.bytes()
        if not cursor.at_end():
            raise AssertionError(f"trailing bytes in {op} response")
        error = None if message == "" else {"type": "Error", "message": message}
        return {"ok": True, "value": {"error": error, "buffer": buffer.hex()}}

    if op == "calcsize":
        result: Any = cursor.u64()
    elif op in PACK_OPS:
        result = cursor.bytes().hex()
    elif op in UNPACK_OPS or op in UNPACK_FROM_OPS:
        result = cursor.values()
    elif op in ITER_OPS:
        result = cursor.records()
    elif op == "format_info":
        format_text = cursor.string()
        size = cursor.u64()
        field_count = cursor.u32()
        fields: list[dict[str, int]] = []
        for _ in range(field_count):
            fields.append(
                {
                    "symbol": cursor.u8(),
                    "count": cursor.u64(),
                    "offset": cursor.u64(),
                    "size": cursor.u64(),
                    "alignment": cursor.u64(),
                }
            )
        result = {"format": format_text, "size": size, "fields": fields}
    else:
        raise AssertionError(f"unhandled op {op!r}")

    if not cursor.at_end():
        raise AssertionError(f"trailing bytes in {op} response")
    return {"ok": True, "value": result}


def native_category(message: str) -> str:
    prefix = message.split(":", 1)[0].strip()
    if prefix in {"format", "value", "buffer", "offset", "size"}:
        return prefix
    return f"unknown({prefix})"


def cpython_error_category(error_type: str, message: str) -> str:
    lowered = message.lower()
    if error_type == "UnicodeEncodeError" and "'ascii' codec" in lowered:
        return "format"
    if error_type == "SystemError" and "negative size" in lowered:
        return "systemerror-0p"
    if error_type == "OverflowError" and "float too large" in lowered:
        return "value"
    if error_type in {"struct.error", "error", "TypeError"}:
        if "total struct size too long" in lowered:
            return "size"
        if (
            "bad char in struct format" in lowered
            or "repeat count given without format specifier" in lowered
            or "bad format" in lowered
            or "embedded null" in lowered
        ):
            return "format"
        if (
            "requires a buffer of" in lowered
            or "iterative unpacking requires" in lowered
            or "cannot iteratively unpack" in lowered
        ):
            return "buffer"
        if "not enough data to unpack" in lowered or "no space to pack" in lowered:
            return "offset"
        if (
            "format requires" in lowered
            or "pack expected" in lowered
            or "argument for 's'" in lowered
            or "argument for 'p'" in lowered
            or "required argument is not an integer" in lowered
            or "bytes-like object" in lowered
            or "bytes object of length 1" in lowered
            or "char format requires" in lowered
        ):
            return "value"
    return f"unknown({error_type})"


def _is_nan_bits(bits: int) -> bool:
    return ((bits >> 52) & 0x7FF) == 0x7FF and (bits & ((1 << 52) - 1)) != 0


def float_bits_equal(expected_bits: str, actual_bits: str) -> bool:
    expected = int(expected_bits, 16)
    actual = int(actual_bits, 16)
    if expected == actual:
        return True
    if _is_nan_bits(expected) and _is_nan_bits(actual):
        # NaN payloads are not preserved across CPython's Python-float
        # boundary; compare NaN classification and sign.
        return (expected >> 63) == (actual >> 63)
    return False


def values_equal(expected: Any, actual: Any) -> bool:
    if isinstance(expected, list) and isinstance(actual, list):
        return len(expected) == len(actual) and all(
            values_equal(left, right) for left, right in zip(expected, actual, strict=True)
        )
    if isinstance(expected, dict) and isinstance(actual, dict):
        if (
            expected.get("kind") == "float"
            and actual.get("kind") == "float"
            and "bits" in expected
            and "bits" in actual
        ):
            return float_bits_equal(expected["bits"], actual["bits"])
        if expected.keys() != actual.keys():
            return False
        return all(values_equal(expected[key], actual[key]) for key in expected)
    return expected == actual


def _normalized_error(source: str, result: dict[str, Any]) -> str:
    if source == "cpython":
        return cpython_error_category(
            str(result.get("error_type", "")), str(result.get("error_message", ""))
        )
    return native_category(str(result.get("error_message", "")))


def mismatch_message(case: Case, expected: Any, actual: Any) -> str:
    return (
        "differential mismatch\n"
        f"{case.describe()}\n"
        f"CPython expected: {expected!r}\n"
        f"native actual:    {actual!r}"
    )


def compare_case(case: Case, expected: dict[str, Any], actual: dict[str, Any]) -> None:
    """Compare one oracle result against one native result or raise."""
    if case.deviation:
        _compare_deviation(case, expected, actual)
        return
    if case.op in PACK_INTO_OPS:
        if not expected.get("ok") or not actual.get("ok"):
            raise AssertionError(mismatch_message(case, expected, actual))
        expected_value = expected["value"]
        actual_value = actual["value"]
        expected_error = expected_value["error"]
        actual_error = actual_value["error"]
        if (expected_error is None) != (actual_error is None):
            raise AssertionError(mismatch_message(case, expected, actual))
        if expected_error is not None:
            expected_category = cpython_error_category(
                str(expected_error.get("type", "")),
                str(expected_error.get("message", "")),
            )
            actual_category = native_category(str(actual_error.get("message", "")))
            if expected_category != actual_category:
                raise AssertionError(mismatch_message(case, expected, actual))
            if actual_value["buffer"] != case.buffer.hex():
                raise AssertionError(
                    "pack_into mutated its destination on a rejected call\n"
                    + mismatch_message(case, expected, actual)
                )
            return
        if expected_value["buffer"] != actual_value["buffer"]:
            raise AssertionError(mismatch_message(case, expected, actual))
        return

    expected_ok = bool(expected.get("ok"))
    actual_ok = bool(actual.get("ok"))
    if expected_ok != actual_ok:
        raise AssertionError(mismatch_message(case, expected, actual))
    if not expected_ok:
        expected_category = _normalized_error("cpython", expected)
        actual_category = _normalized_error("native", actual)
        if expected_category != actual_category:
            raise AssertionError(
                f"error category mismatch: CPython={expected_category!r} "
                f"native={actual_category!r}\n" + mismatch_message(case, expected, actual)
            )
        return
    if not values_equal(expected["value"], actual["value"]):
        raise AssertionError(mismatch_message(case, expected, actual))


def _compare_deviation(case: Case, expected: dict[str, Any], actual: dict[str, Any]) -> None:
    """Check an intentionally documented deviation without hiding surprises."""
    if case.deviation == "deferred_native":
        if not expected.get("ok") or actual.get("ok"):
            raise AssertionError(mismatch_message(case, expected, actual))
        message = str(actual.get("error_message", ""))
        if native_category(message) != "format" or "native" not in message.lower():
            raise AssertionError(mismatch_message(case, expected, actual))
        return
    if case.deviation == "deferred_native_code":
        if expected.get("ok") or actual.get("ok"):
            raise AssertionError(mismatch_message(case, expected, actual))
        if _normalized_error("cpython", expected) != _normalized_error("native", actual):
            raise AssertionError(mismatch_message(case, expected, actual))
        return
    if case.deviation == "zero_pascal_unpack":
        if expected.get("ok") or not actual.get("ok"):
            raise AssertionError(mismatch_message(case, expected, actual))
        if _normalized_error("cpython", expected) != "systemerror-0p":
            raise AssertionError(mismatch_message(case, expected, actual))
        if actual.get("value") != [{"kind": "bytes", "hex": ""}]:
            raise AssertionError(mismatch_message(case, expected, actual))
        return
    if case.deviation == "zero_pascal_pack_into":
        if not expected.get("ok") or not actual.get("ok"):
            raise AssertionError(mismatch_message(case, expected, actual))
        if expected["value"]["error"] is not None:
            raise AssertionError(mismatch_message(case, expected, actual))
        if actual["value"]["error"] is not None:
            raise AssertionError(mismatch_message(case, expected, actual))
        if actual["value"]["buffer"] != case.buffer.hex():
            raise AssertionError(
                "native pack_into wrote bytes for a zero-size 0p field\n"
                + mismatch_message(case, expected, actual)
            )
        expected_buffer = bytearray(case.buffer)
        if len(expected_buffer) > case.offset:
            expected_buffer[case.offset] = 0xFF
        if expected["value"]["buffer"] != bytes(expected_buffer).hex():
            raise AssertionError(mismatch_message(case, expected, actual))
        return
    if case.deviation == "negative_offset":
        if case.op in PACK_INTO_OPS:
            if not expected.get("ok") or not actual.get("ok"):
                raise AssertionError(mismatch_message(case, expected, actual))
            if expected["value"]["error"] is not None:
                raise AssertionError(mismatch_message(case, expected, actual))
            error = actual["value"]["error"]
            if error is None:
                raise AssertionError(mismatch_message(case, expected, actual))
            if native_category(str(error.get("message", ""))) != "offset":
                raise AssertionError(mismatch_message(case, expected, actual))
            if actual["value"]["buffer"] != case.buffer.hex():
                raise AssertionError(
                    "pack_into mutated its destination on a rejected call\n"
                    + mismatch_message(case, expected, actual)
                )
            return
        if not expected.get("ok") or actual.get("ok"):
            raise AssertionError(mismatch_message(case, expected, actual))
        if _normalized_error("native", actual) != "offset":
            raise AssertionError(mismatch_message(case, expected, actual))
        return
    if case.deviation == "allocation_guard_note":
        if not values_equal(expected.get("value"), actual.get("value")):
            raise AssertionError(mismatch_message(case, expected, actual))
        return
    raise AssertionError(
        f"unknown documented deviation {case.deviation!r}\n"
        + mismatch_message(case, expected, actual)
    )
