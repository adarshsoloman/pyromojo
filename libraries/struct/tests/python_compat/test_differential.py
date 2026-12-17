"""Systematic differential coverage of the supported struct API subset."""

from __future__ import annotations

import struct as py_struct
from pathlib import Path
from typing import Any

from support.checks import run_and_compare
from support.generators import SIGNED_RANGES, UNSIGNED_RANGES
from support.serialization import (
    Case,
    bool_value,
    bytes_value,
    float_bits,
    float_value,
    int_value,
    uint_value,
)


def _float_bits(value: float) -> dict[str, Any]:
    return {"kind": "float", "bits": py_struct.pack(">d", value).hex()}


def test_module_and_struct_format_api_parity(struct_cli: Path) -> None:
    format_string = "<2h4s"
    values = [int_value(1), int_value(-2), bytes_value(b"abcd")]
    data = bytes.fromhex("0100feff61626364")
    filler = bytes([0xAA]) * 12
    cases = [
        Case(op="calcsize", format=format_string, label="module calcsize"),
        Case(op="format_info", format=format_string, label="StructFormat info"),
        Case(op="pack", format=format_string, values=values, label="module pack"),
        Case(
            op="format_pack",
            format=format_string,
            values=values,
            label="StructFormat.pack",
        ),
        Case(op="unpack", format=format_string, buffer=data, label="module unpack"),
        Case(
            op="format_unpack",
            format=format_string,
            buffer=data,
            label="StructFormat.unpack",
        ),
        Case(
            op="unpack_from",
            format=format_string,
            buffer=b"\xaa\xbb" + data,
            offset=2,
            label="module unpack_from",
        ),
        Case(
            op="format_unpack_from",
            format=format_string,
            buffer=b"\xaa\xbb" + data,
            offset=2,
            label="StructFormat.unpack_from",
        ),
        Case(
            op="pack_into",
            format=format_string,
            buffer=filler,
            offset=2,
            values=values,
            label="module pack_into",
        ),
        Case(
            op="format_pack_into",
            format=format_string,
            buffer=filler,
            offset=2,
            values=values,
            label="StructFormat.pack_into",
        ),
        Case(
            op="iter_unpack",
            format=">h",
            buffer=bytes.fromhex("00010002"),
            label="module iter_unpack",
        ),
        Case(
            op="format_iter_unpack",
            format=">h",
            buffer=bytes.fromhex("00010002"),
            label="StructFormat.iter_unpack",
        ),
    ]
    run_and_compare(struct_cli, cases)


def test_all_supported_prefixes(struct_cli: Path) -> None:
    fields = "bBhHiIlLqQefd"
    python_values = [-1, 2, -3, 4, -5, 6, -7, 8, -9, 10, 1.5, -2.25, 3.125]
    values = [
        int_value(-1),
        uint_value(2),
        int_value(-3),
        uint_value(4),
        int_value(-5),
        uint_value(6),
        int_value(-7),
        uint_value(8),
        int_value(-9),
        uint_value(10),
        float_value(1.5),
        float_value(-2.25),
        float_value(3.125),
    ]
    cases: list[Case] = []
    for prefix in "=<>!":
        format_string = prefix + fields
        cases.append(Case(op="calcsize", format=format_string))
        cases.append(Case(op="pack", format=format_string, values=values))
        cases.append(
            Case(
                op="unpack",
                format=format_string,
                buffer=py_struct.pack(format_string, *python_values),
            )
        )
    run_and_compare(struct_cli, cases)


def test_every_supported_format_code(struct_cli: Path) -> None:
    cases: list[Case] = [
        Case(op="pack", format=">3x"),
        Case(op="unpack", format=">3x", buffer=b"\x00\x00\x00"),
        Case(op="pack", format=">c", values=[bytes_value(b"Q")]),
        Case(op="unpack", format=">c", buffer=b"Q"),
        Case(
            op="pack",
            format=">2c",
            values=[bytes_value(b"A"), bytes_value(b"B")],
        ),
        Case(op="unpack", format=">2c", buffer=b"AB"),
        Case(op="pack", format=">?", values=[bool_value(True)]),
        Case(op="pack", format=">?", values=[bool_value(False)]),
        Case(op="unpack", format=">?", buffer=b"\x00"),
        Case(op="unpack", format=">?", buffer=b"\x02"),
        Case(op="unpack", format=">?", buffer=b"\xff"),
    ]

    for code, (minimum, maximum) in SIGNED_RANGES.items():
        cases.extend(
            [
                Case(op="pack", format=">" + code, values=[int_value(minimum)]),
                Case(op="pack", format=">" + code, values=[int_value(maximum)]),
                Case(op="pack", format=">" + code, values=[int_value(0)]),
                Case(op="pack", format=">" + code, values=[int_value(-1)]),
                Case(
                    op="unpack",
                    format=">" + code,
                    buffer=py_struct.pack(">" + code, minimum),
                ),
                Case(
                    op="unpack",
                    format=">" + code,
                    buffer=py_struct.pack(">" + code, maximum),
                ),
            ]
        )
    for code, (_, maximum) in UNSIGNED_RANGES.items():
        cases.extend(
            [
                Case(op="pack", format=">" + code, values=[uint_value(0)]),
                Case(op="pack", format=">" + code, values=[uint_value(maximum)]),
                Case(
                    op="unpack",
                    format=">" + code,
                    buffer=py_struct.pack(">" + code, 0),
                ),
                Case(
                    op="unpack",
                    format=">" + code,
                    buffer=py_struct.pack(">" + code, maximum),
                ),
            ]
        )

    half_values = [0.0, -0.0, 1.0, -1.5, 65504.0, 2.0**-24, 2.0**-25]
    for value in half_values:
        cases.append(Case(op="pack", format=">e", values=[_float_bits(value)]))
        cases.append(
            Case(
                op="unpack",
                format=">e",
                buffer=py_struct.pack(">e", value),
            )
        )
    cases.extend(
        [
            Case(op="pack", format=">e", values=[float_bits("7c00")]),
            Case(op="pack", format=">e", values=[float_bits("fc00")]),
            Case(op="pack", format=">e", values=[float_bits("7e00")]),
            Case(op="unpack", format=">e", buffer=bytes.fromhex("7c00")),
            Case(op="unpack", format=">e", buffer=bytes.fromhex("fc00")),
            Case(op="unpack", format=">e", buffer=bytes.fromhex("7e00")),
        ]
    )

    single_values = [0.0, -0.0, 1.5, -2.25, 3.4028235e38, 1.401298464324817e-45]
    for value in single_values:
        cases.append(Case(op="pack", format=">f", values=[_float_bits(value)]))
        cases.append(Case(op="unpack", format=">f", buffer=py_struct.pack(">f", value)))
    cases.extend(
        [
            Case(op="pack", format=">f", values=[float_bits("7f800000")]),
            Case(op="unpack", format=">f", buffer=bytes.fromhex("7fc00001")),
        ]
    )

    double_values = [0.0, -0.0, 1.5, 5e-324, 1.7976931348623157e308]
    for value in double_values:
        cases.append(Case(op="pack", format=">d", values=[_float_bits(value)]))
        cases.append(Case(op="unpack", format=">d", buffer=py_struct.pack(">d", value)))
    cases.extend(
        [
            Case(op="pack", format=">d", values=[float_bits("7ff0000000000000")]),
            Case(op="unpack", format=">d", buffer=bytes.fromhex("7ff8000000000000")),
        ]
    )

    for payload in [b"", b"ab", b"abcd", b"abcdef"]:
        cases.append(Case(op="pack", format=">4s", values=[bytes_value(payload)]))
    cases.extend(
        [
            Case(op="pack", format=">0s", values=[bytes_value(b"abc")]),
            Case(op="unpack", format=">0s", buffer=b""),
            Case(op="unpack", format=">4s", buffer=b"ab\x00\x00"),
            Case(op="unpack", format=">4s", buffer=b"\xff\x00\xaa\x11"),
        ]
    )

    for format_string, payload in [
        (">0p", b"ab"),
        (">p", b"ab"),
        (">2p", b"ab"),
        (">5p", b"ab"),
        (">5p", b"abcdef"),
        (">5p", b""),
    ]:
        cases.append(
            Case(
                op="pack",
                format=format_string,
                values=[bytes_value(payload)],
            )
        )
    cases.extend(
        [
            Case(op="unpack", format=">p", buffer=b"\x00"),
            Case(op="unpack", format=">2p", buffer=bytes.fromhex("0161")),
            Case(op="unpack", format=">5p", buffer=bytes.fromhex("ff61626364")),
            Case(op="unpack", format=">5p", buffer=bytes.fromhex("0561626364")),
        ]
    )
    run_and_compare(struct_cli, cases)


def test_offsets_and_buffer_boundaries(struct_cli: Path) -> None:
    cases: list[Case] = []
    for buffer_length in [0, 1, 3, 4, 5, 8]:
        buffer = bytes(range(buffer_length))
        for offset in [0, 1, 2, 3, 4, 5]:
            cases.append(
                Case(
                    op="unpack_from",
                    format=">i",
                    buffer=buffer,
                    offset=offset,
                )
            )
    for buffer_length in [0, 2, 4, 8]:
        for offset in [0, 1, 3, 4, 5]:
            cases.append(
                Case(
                    op="pack_into",
                    format=">i",
                    buffer=bytes([0xAA]) * buffer_length,
                    offset=offset,
                    values=[int_value(0x01020304)],
                )
            )
    cases.extend(
        [
            Case(op="unpack", format=">i", buffer=b""),
            Case(op="unpack", format=">i", buffer=b"\x00\x01\x02"),
            Case(op="unpack", format=">i", buffer=bytes.fromhex("0102030405")),
            Case(op="unpack_from", format=">0s", buffer=b""),
            Case(op="unpack_from", format=">0s", buffer=b"abc", offset=3),
            Case(op="unpack_from", format=">0s", buffer=b"abc", offset=4),
            Case(
                op="pack_into",
                format=">0s",
                buffer=b"abc",
                offset=1,
                values=[bytes_value(b"")],
            ),
            Case(
                op="pack_into",
                format=">i",
                buffer=bytes([0x55]) * 4,
                offset=0,
                values=[int_value(2**40)],
            ),
            Case(op="unpack", format="", buffer=b""),
            Case(op="unpack_from", format="", buffer=b"abc", offset=1),
        ]
    )
    run_and_compare(struct_cli, cases)


def test_iteration_records(struct_cli: Path) -> None:
    cases = [
        Case(op="iter_unpack", format=">h", buffer=b""),
        Case(op="iter_unpack", format=">h", buffer=bytes.fromhex("0001")),
        Case(
            op="iter_unpack",
            format=">h",
            buffer=bytes.fromhex("00010002ffff"),
        ),
        Case(
            op="format_iter_unpack",
            format="<i",
            buffer=bytes.fromhex("01000000feffffff"),
        ),
        Case(
            op="iter_unpack",
            format=">4s",
            buffer=bytes.fromhex("6162636465666768"),
        ),
        Case(op="iter_unpack", format=">h", buffer=bytes.fromhex("000100")),
        Case(op="iter_unpack", format=">0s", buffer=b""),
        Case(op="iter_unpack", format="<0i", buffer=b""),
        Case(op="iter_unpack", format=">0p", buffer=b""),
        Case(op="iter_unpack", format="", buffer=b""),
        Case(
            op="format_iter_unpack",
            format=">0s",
            buffer=bytes.fromhex("0000"),
        ),
    ]
    run_and_compare(struct_cli, cases)


def test_parser_whitespace_and_invalid_formats(struct_cli: Path) -> None:
    valid = [
        "",
        "   ",
        ">",
        "= ",
        "> i",
        ">i  ",
        ">\ti",
        ">02i",
        ">3i 2h",
        ">0i",
        ">0s",
        ">0p",
        ">i i",
    ]
    invalid = [
        ">z",
        ">2z",
        ">iZ",
        "<i!",
        "<?@",
        ">0",
        ">123",
        ">i 2",
        ">i0",
        ">02",
        ">2 i",
        ">3\tx",
        ">é",
        ">\x7f",
        ">999999999999999999999i",
        ">9223372036854775807i",
        ">100000000000000000000000s",
    ]
    cases = [Case(op="calcsize", format=fmt) for fmt in valid + invalid]
    run_and_compare(struct_cli, cases)
