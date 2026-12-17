"""Error-contract and documented-deviation tests for native struct."""

from __future__ import annotations

from pathlib import Path

from support.checks import assert_native_error_category, run_and_compare
from support.mojo_runner import run_native
from support.oracle import run_reference
from support.serialization import (
    PACK_INTO_OPS,
    Case,
    bytes_value,
    compare_case,
    float_value,
    int_value,
    native_category,
    uint_value,
)


def _filler(length: int, byte: int) -> bytes:
    return bytes([byte]) * length


def test_invalid_formats_rejected_with_expected_categories(struct_cli: Path) -> None:
    invalid = [
        (">z", "format"),
        (">2z", "format"),
        (">iZ", "format"),
        ("<i!", "format"),
        ("<?@", "format"),
        (">0", "format"),
        (">123", "format"),
        (">i 2", "format"),
        (">i0", "format"),
        (">02", "format"),
        (">2 i", "format"),
        (">3\tx", "format"),
        (">\x7f", "format"),
        (">é", "format"),
        (">999999999999999999999i", "size"),
        (">9223372036854775807i", "size"),
        (">100000000000000000000000s", "size"),
    ]
    cases = [Case(op="calcsize", format=fmt) for fmt, _ in invalid]
    categories = [category for _, category in invalid]
    assert_native_error_category(struct_cli, cases, categories)
    run_and_compare(struct_cli, cases)


def test_deferred_native_formats_are_rejected(struct_cli: Path) -> None:
    formats = ["i", "@i", "n", "@n", ">n", ">N", ">P", "<P", ">0n"]
    cases = [Case(op="calcsize", format=fmt) for fmt in formats]
    actual = run_native(struct_cli, cases)
    for case, result in zip(cases, actual, strict=True):
        assert not result["ok"], case.describe()
        message = str(result["error_message"])
        assert native_category(message) == "format", (case.describe(), message)
        assert "deferred" in message or "native" in message, (
            case.describe(),
            message,
        )

    _, expected = run_reference(cases)
    outcomes = {case.format: result["ok"] for case, result in zip(cases, expected, strict=True)}
    assert outcomes["i"] is True
    assert outcomes["@i"] is True
    assert outcomes["n"] is True
    assert outcomes["@n"] is True
    for format_string in [">n", ">N", ">P", "<P", ">0n"]:
        assert outcomes[format_string] is False


def test_value_errors_and_argument_contract(struct_cli: Path) -> None:
    cases = [
        Case(op="pack", format=">b", values=[int_value(128)]),
        Case(op="pack", format=">b", values=[int_value(-129)]),
        Case(op="pack", format=">B", values=[uint_value(256)]),
        Case(op="pack", format=">B", values=[int_value(-1)]),
        Case(op="pack", format=">Q", values=[int_value(-1)]),
        Case(op="pack", format=">h", values=[int_value(32768)]),
        Case(op="pack", format=">H", values=[uint_value(65536)]),
        Case(op="pack", format=">i", values=[int_value(2**31)]),
        Case(op="pack", format=">I", values=[uint_value(2**32)]),
        Case(op="pack", format=">l", values=[int_value(2**31)]),
        Case(op="pack", format=">L", values=[uint_value(2**32)]),
        # Int64/UInt64 StructValue inputs cannot represent values outside the
        # full 64-bit q/Q ranges; narrower overflow coverage is above.
        Case(op="pack", format=">e", values=[float_value(65520.0)]),
        Case(op="pack", format=">e", values=[float_value(-65520.0)]),
        Case(op="pack", format=">f", values=[float_value(3.4028235677973366e38)]),
        Case(op="pack", format=">f", values=[float_value(1e39)]),
        Case(op="pack", format=">i", values=[float_value(1.0)]),
        Case(op="pack", format=">i", values=[bytes_value(b"x")]),
        Case(op="pack", format=">4s", values=[int_value(1)]),
        Case(op="pack", format=">4p", values=[int_value(1)]),
        Case(op="pack", format=">c", values=[bytes_value(b"ab")]),
        Case(op="pack", format=">c", values=[bytes_value(b"")]),
        Case(op="pack", format=">i", values=[]),
        Case(
            op="pack",
            format=">i",
            values=[int_value(1), int_value(2)],
        ),
        Case(op="pack", format=">4s", values=[]),
        Case(op="pack", format=">2i", values=[int_value(1)]),
    ]
    assert_native_error_category(struct_cli, cases, ["value"] * len(cases))
    run_and_compare(struct_cli, cases)


def test_pack_into_rejections_are_atomic(struct_cli: Path) -> None:
    cases = [
        Case(
            op="pack_into",
            format=">i",
            buffer=_filler(8, 0xAA),
            offset=0,
            values=[int_value(2**40)],
        ),
        Case(
            op="pack_into",
            format=">i",
            buffer=_filler(8, 0xAA),
            offset=0,
            values=[float_value(1.0)],
        ),
        Case(
            op="pack_into",
            format=">h",
            buffer=_filler(1, 0xBB),
            offset=0,
            values=[int_value(0x1234)],
        ),
        Case(
            op="pack_into",
            format=">h",
            buffer=_filler(4, 0xCC),
            offset=3,
            values=[int_value(0x1234)],
        ),
        Case(
            op="pack_into",
            format=">4s",
            buffer=_filler(2, 0xDD),
            offset=0,
            values=[bytes_value(b"ab")],
        ),
        Case(
            op="pack_into",
            format=">c",
            buffer=_filler(1, 0xEE),
            offset=0,
            values=[bytes_value(b"ab")],
        ),
        Case(
            op="format_pack_into",
            format=">i",
            buffer=_filler(8, 0x11),
            offset=0,
            values=[int_value(2**40)],
        ),
    ]
    run_and_compare(struct_cli, cases)
    actual = run_native(struct_cli, cases)
    for case, result in zip(cases, actual, strict=True):
        assert case.op in PACK_INTO_OPS
        assert result["ok"], case.describe()
        assert result["value"]["error"] is not None, case.describe()
        assert result["value"]["buffer"] == case.buffer.hex(), (
            "destination changed on rejected pack_into",
            case.describe(),
            result,
        )


def test_buffer_and_iteration_errors(struct_cli: Path) -> None:
    cases = [
        Case(op="unpack", format=">i", buffer=b"\x00\x01\x02"),
        Case(op="unpack", format=">i", buffer=bytes.fromhex("0102030405")),
        Case(op="format_unpack", format=">i", buffer=b"\x00"),
        Case(
            op="unpack_from",
            format=">i",
            buffer=_filler(8, 0x00),
            offset=6,
        ),
        Case(op="unpack_from", format=">i", buffer=b"\x00\x00", offset=0),
        Case(
            op="format_unpack_from",
            format=">i",
            buffer=b"",
            offset=0,
        ),
        Case(
            op="pack_into",
            format=">i",
            buffer=b"\x00\x00",
            offset=0,
            values=[int_value(1)],
        ),
        Case(
            op="pack_into",
            format=">h",
            buffer=_filler(4, 0x00),
            offset=3,
            values=[int_value(1)],
        ),
        Case(
            op="format_pack_into",
            format=">i",
            buffer=b"",
            offset=0,
            values=[int_value(1)],
        ),
        Case(
            op="iter_unpack",
            format=">h",
            buffer=bytes.fromhex("000100"),
        ),
        Case(op="format_iter_unpack", format=">h", buffer=b"\x00"),
        Case(op="iter_unpack", format=">0s", buffer=b""),
        Case(op="iter_unpack", format="<0i", buffer=b""),
        Case(op="iter_unpack", format=">0p", buffer=b""),
        Case(op="iter_unpack", format="", buffer=b""),
    ]
    assert_native_error_category(struct_cli, cases, ["buffer"] * len(cases))
    run_and_compare(struct_cli, cases)


def test_mixed_valid_and_invalid_batch_continues(struct_cli: Path) -> None:
    cases = [
        Case(op="calcsize", format=">i"),
        Case(op="pack", format=">b", values=[int_value(200)]),
        Case(op="pack", format=">h", values=[int_value(-2)]),
        Case(op="unpack", format=">i", buffer=b"\x00"),
        Case(op="iter_unpack", format=">h", buffer=bytes.fromhex("00010002")),
    ]
    run_and_compare(struct_cli, cases)


def test_native_allocation_guard(struct_cli: Path) -> None:
    cases = [
        Case(
            op="pack",
            format=">2000000000s",
            values=[bytes_value(b"")],
        )
    ]
    assert_native_error_category(struct_cli, cases, ["size"])


def test_zero_pascal_unpack_deviation(struct_cli: Path) -> None:
    unpack_cases = [
        Case(
            op="unpack",
            format=">0p",
            deviation="zero_pascal_unpack",
        ),
        Case(
            op="unpack_from",
            format=">0p",
            buffer=_filler(3, 0x11),
            offset=1,
            deviation="zero_pascal_unpack",
        ),
        Case(
            op="format_unpack_from",
            format=">0p",
            buffer=b"",
            offset=0,
            deviation="zero_pascal_unpack",
        ),
    ]
    _, expected = run_reference(unpack_cases)
    actual = run_native(struct_cli, unpack_cases)
    for case, expected_result, actual_result in zip(unpack_cases, expected, actual, strict=True):
        compare_case(case, expected_result, actual_result)
        assert actual_result["ok"] is True
        assert actual_result["value"] == [{"kind": "bytes", "hex": ""}]

    pack_cases = [
        Case(
            op="pack_into",
            format=">0p",
            buffer=_filler(4, 0xAA),
            offset=0,
            values=[bytes_value(b"")],
            deviation="zero_pascal_pack_into",
        ),
        Case(
            op="format_pack_into",
            format=">0p",
            buffer=_filler(4, 0xBB),
            offset=1,
            values=[bytes_value(b"")],
            deviation="zero_pascal_pack_into",
        ),
    ]
    _, expected = run_reference(pack_cases)
    actual = run_native(struct_cli, pack_cases)
    for case, expected_result, actual_result in zip(pack_cases, expected, actual, strict=True):
        compare_case(case, expected_result, actual_result)
        assert actual_result["ok"] is True
        assert actual_result["value"]["error"] is None
        assert actual_result["value"]["buffer"] == case.buffer.hex()


def test_negative_offset_deviation(struct_cli: Path) -> None:
    cases = [
        Case(
            op="unpack_from",
            format=">i",
            buffer=_filler(8, 0x00),
            offset=-4,
            deviation="negative_offset",
        ),
        Case(
            op="format_unpack_from",
            format=">i",
            buffer=_filler(8, 0x00),
            offset=-4,
            deviation="negative_offset",
        ),
        Case(
            op="pack_into",
            format=">i",
            buffer=_filler(8, 0x00),
            offset=-4,
            values=[int_value(1)],
            deviation="negative_offset",
        ),
        Case(
            op="format_pack_into",
            format=">i",
            buffer=_filler(8, 0x00),
            offset=-4,
            values=[int_value(1)],
            deviation="negative_offset",
        ),
    ]
    _, expected = run_reference(cases)
    actual = run_native(struct_cli, cases)
    for case, expected_result, actual_result in zip(cases, expected, actual, strict=True):
        compare_case(case, expected_result, actual_result)
        if case.op in PACK_INTO_OPS:
            assert actual_result["ok"] is True
            error = actual_result["value"]["error"]
            assert error is not None
            assert native_category(error["message"]) == "offset"
            assert actual_result["value"]["buffer"] == case.buffer.hex()
        else:
            assert actual_result["ok"] is False
            assert native_category(actual_result["error_message"]) == "offset"
