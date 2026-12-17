"""Harness protocol and error-normalization checks."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.serialization import (  # noqa: E402
    Case,
    classify_reference_error,
    encode_batch,
    native_category,
    native_error_detail,
    parse_frames,
    reference_error_detail,
)


def test_request_framing_roundtrip_empty_and_case() -> None:
    assert encode_batch([]) == b""
    case = Case("b64decode", data=b"YQ==", validate=True, label="x")
    payload = encode_batch([case])
    assert len(payload) > 4
    import struct

    (length,) = struct.unpack_from(">I", payload, 0)
    assert length == len(payload) - 4


def test_parse_frames_rejects_malformed_frames() -> None:
    with pytest.raises(AssertionError, match="truncated response frame header"):
        parse_frames(b"\x00\x01")
    with pytest.raises(AssertionError, match="truncated response frame body"):
        parse_frames(b"\x00\x00\x00\x05\x00\x00\x00")
    with pytest.raises(AssertionError, match="payload length mismatch"):
        parse_frames(b"\x00\x00\x00\x06\x00\x00\x00\x00\x00\x00")


def test_error_categories_and_reference_classification() -> None:
    assert native_category("padding: incorrect padding") == "padding"
    assert native_category("unknown: bad") == "error"
    assert native_category("no colon") == "error"
    assert classify_reference_error("b64decode", "Error", "Incorrect padding") == "padding"
    assert classify_reference_error("b16decode", "Error", "Odd-length string") == "length"
    assert classify_reference_error("b32decode", "Error", "Non-base32 digit found") == "alphabet"
    assert (
        classify_reference_error(
            "b85decode", "ValueError", "base85 overflow in hunk starting at byte 0"
        )
        == "overflow"
    )
    assert classify_reference_error("b64decode", "AssertionError", "b'*'") == "value"
    assert (
        classify_reference_error(
            "a85decode", "ValueError", "Ascii85 encoded byte sequences must end with b'~>'"
        )
        == "padding"
    )
    assert (
        reference_error_detail("b64decode", "binascii.Error", "Leading padding not allowed")
        == "padding:leading"
    )
    assert (
        reference_error_detail("b64decode", "binascii.Error", "Excess data after padding")
        == "padding:excess"
    )
    assert (
        reference_error_detail("b85decode", "ValueError", "bad base85 character at position 7")
        == "alphabet:b85_bad_char:7"
    )
    assert native_error_detail("padding: leading padding not allowed") == "padding:leading"
    assert (
        native_error_detail("alphabet: bad base85 character at position 7")
        == "alphabet:b85_bad_char:7"
    )
    assert native_error_detail("overflow: base85 overflow in hunk starting at byte 10") == (
        "overflow:b85_hunk:10"
    )
    assert native_error_detail("value: map01 must have length 1") == "value:map01"
