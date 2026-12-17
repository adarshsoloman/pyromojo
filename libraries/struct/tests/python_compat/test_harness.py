"""Harness-level correctness checks for the differential test support."""

from __future__ import annotations

import pytest
from support.serialization import (
    Case,
    cpython_error_category,
    encode_request,
    float_bits_equal,
    int_value,
    uint_value,
    values_equal,
)


def test_integer_value_constructors_enforce_protocol_ranges() -> None:
    assert int_value(-(2**63))["value"] == -(2**63)
    assert int_value(2**63 - 1)["value"] == 2**63 - 1
    assert uint_value(0)["value"] == 0
    assert uint_value(2**64 - 1)["value"] == 2**64 - 1

    for bad_int in [2**63, -(2**63) - 1]:
        with pytest.raises(ValueError, match="Int64"):
            int_value(bad_int)
    for bad_uint in [-1, 2**64]:
        with pytest.raises(ValueError, match="UInt64"):
            uint_value(bad_uint)


def test_protocol_encoder_rejects_unrepresentable_values() -> None:
    with pytest.raises(ValueError, match="Int64"):
        encode_request(
            Case(
                op="pack",
                format=">q",
                values=[{"kind": "int", "value": 2**63}],
            )
        )
    with pytest.raises(ValueError, match="UInt64"):
        encode_request(
            Case(
                op="pack",
                format=">Q",
                values=[{"kind": "uint", "value": -1}],
            )
        )


def test_nan_comparison_policy_and_error_categories() -> None:
    canonical_nan = "7ff8000000000000"
    payload_nan = "7ff8000000000001"
    negative_nan = "fff8000000000000"
    assert float_bits_equal(canonical_nan, payload_nan)
    assert not float_bits_equal(canonical_nan, negative_nan)
    assert not float_bits_equal(canonical_nan, "3ff0000000000000")

    assert values_equal(
        {"kind": "float", "bits": canonical_nan},
        {"kind": "float", "bits": payload_nan},
    )
    assert not values_equal(
        {"kind": "float", "bits": canonical_nan},
        {"kind": "float", "bits": negative_nan},
    )

    assert cpython_error_category("error", "bad char in struct format") == "format"
    assert cpython_error_category("error", "total struct size too long") == "size"
    assert (
        cpython_error_category("error", "pack_into requires a buffer of at least 4 bytes")
        == "buffer"
    )
    assert cpython_error_category("error", "ubyte format requires 0 <= number <= 255") == "value"
    assert (
        cpython_error_category("SystemError", "Negative size passed to PyBytes") == "systemerror-0p"
    )
