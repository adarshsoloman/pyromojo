"""Lightweight smoke tests for the native mojo_binascii package.

These use the private framed CLI built from the native Mojo implementation and
hardcoded expectations captured from CPython 3.12.3. They are not the Phase 3
full differential suite.
"""

from __future__ import annotations

from pathlib import Path

from smoke_support import (
    FLAG_BACKTICK,
    FLAG_HEADER,
    FLAG_ISTEXT,
    FLAG_NEWLINE,
    FLAG_QUOTETABS,
    FLAG_SEP_PRESENT,
    FLAG_STRICT,
    OP_A2B_BASE64,
    OP_A2B_HEX,
    OP_A2B_QP,
    OP_A2B_UU,
    OP_B2A_BASE64,
    OP_B2A_HEX,
    OP_B2A_QP,
    OP_B2A_UU,
    OP_CRC32,
    OP_CRC_HQX,
    OP_HEXLIFY,
    OP_UNHEXLIFY,
    assert_error_contains,
    assert_ok,
    encode_request,
    run_cli,
)


def test_hex_smoke(binascii_cli: Path) -> None:
    requests = [
        encode_request(OP_B2A_HEX, bytes(range(256))),
        encode_request(OP_HEXLIFY, b"abcdef", flags=FLAG_SEP_PRESENT, option1=2, option2=ord(":")),
        encode_request(OP_B2A_HEX, b"abc", flags=FLAG_SEP_PRESENT, option1=0, option2=ord(":")),
        encode_request(OP_A2B_HEX, b"00FFab"),
        encode_request(OP_UNHEXLIFY, b"616263"),
        encode_request(OP_A2B_HEX, b"0"),
        encode_request(OP_A2B_HEX, b"0g"),
        encode_request(OP_B2A_HEX, b"abc", flags=FLAG_SEP_PRESENT, option1=2**31, option2=ord(":")),
    ]
    responses = run_cli(binascii_cli, requests)
    assert len(responses) == 8
    assert responses[0][0] == 0 and responses[0][1] == bytes(range(256)).hex().encode()
    assert_ok(
        responses[1:5],
        [
            b"6162:6364:6566",
            b"616263",
            b"\x00\xff\xab",
            b"abc",
        ],
    )
    assert_error_contains(
        responses[5:],
        ["length: odd-length string", "alphabet: non-hexadecimal", "overflow: bytes_per_sep"],
    )


def test_base64_smoke(binascii_cli: Path) -> None:
    requests = [
        encode_request(OP_B2A_BASE64, b"foo", flags=FLAG_NEWLINE),
        encode_request(OP_B2A_BASE64, b"foo", flags=0),
        encode_request(OP_B2A_BASE64, b"", flags=FLAG_NEWLINE),
        encode_request(OP_A2B_BASE64, b"YQ==", flags=FLAG_STRICT),
        encode_request(OP_A2B_BASE64, b"Y!Q==", flags=0),
        encode_request(OP_A2B_BASE64, b"Y!Q==", flags=FLAG_STRICT),
        encode_request(OP_A2B_BASE64, b"YQ==YQ==", flags=0),
        encode_request(OP_A2B_BASE64, b"YQ==YQ==", flags=FLAG_STRICT),
        encode_request(OP_A2B_BASE64, b"YR==", flags=FLAG_STRICT),
        encode_request(OP_A2B_BASE64, b"AAAAA", flags=0),
        encode_request(OP_A2B_BASE64, b"YQ", flags=0),
    ]
    responses = run_cli(binascii_cli, requests)
    assert_ok(
        [responses[i] for i in [0, 1, 2, 3, 4, 6, 8]],
        [
            b"Zm9v\n",
            b"Zm9v",
            b"\n",
            b"a",
            b"a",
            b"a",
            b"a",
        ],
    )
    assert_error_contains(
        [responses[i] for i in [5, 7, 9, 10]],
        [
            "alphabet: only base64 data is allowed",
            "padding: excess data after padding",
            "number of data characters (5)",
            "padding: incorrect padding",
        ],
    )


def test_uu_smoke(binascii_cli: Path) -> None:
    requests = [
        encode_request(OP_B2A_UU, b"abc"),
        encode_request(OP_B2A_UU, b"", flags=FLAG_BACKTICK),
        encode_request(OP_B2A_UU, b" "),
        encode_request(OP_B2A_UU, b"x" * 46),
        encode_request(OP_A2B_UU, b"#86)C\n"),
        encode_request(OP_A2B_UU, b""),
        encode_request(OP_A2B_UU, b"#86"),
        encode_request(OP_A2B_UU, b"#86\nC"),
        encode_request(OP_A2B_UU, b"#86)C\t"),
        encode_request(OP_A2B_UU, b"#\t"),
    ]
    responses = run_cli(binascii_cli, requests)
    assert_ok(
        [responses[i] for i in [0, 1, 2, 4, 5, 6, 7]],
        [
            b"#86)C\n",
            b"`\n",
            b"!(   \n",
            b"abc",
            b"\x00" * 32,
            b"a`\x00",
            b"a`#",
        ],
    )
    assert_error_contains(
        [responses[i] for i in [3, 8, 9]],
        [
            "length: at most 45 bytes at once",
            "length: trailing garbage",
            "alphabet: illegal char",
        ],
    )


def test_quoted_printable_smoke(binascii_cli: Path) -> None:
    requests = [
        encode_request(OP_B2A_QP, b"abc def", flags=0),
        encode_request(OP_B2A_QP, b"abc def", flags=FLAG_HEADER),
        encode_request(OP_B2A_QP, b"abc def", flags=FLAG_QUOTETABS),
        encode_request(OP_B2A_QP, b"abc \n", flags=FLAG_ISTEXT),
        encode_request(OP_B2A_QP, b"abc \n", flags=FLAG_ISTEXT | FLAG_HEADER),
        encode_request(OP_B2A_QP, b"abc \n", flags=0),
        encode_request(OP_B2A_QP, b".", flags=FLAG_ISTEXT),
        encode_request(OP_B2A_QP, b".\x00", flags=FLAG_ISTEXT),
        encode_request(OP_B2A_QP, b"a" * 77, flags=FLAG_ISTEXT),
        encode_request(OP_A2B_QP, b"a=62c", flags=0),
        encode_request(OP_A2B_QP, b"abc=\rX\nY", flags=0),
        encode_request(OP_A2B_QP, b"==41", flags=0),
        encode_request(OP_A2B_QP, b"a_b", flags=FLAG_HEADER),
        encode_request(OP_A2B_QP, b"=4=41", flags=0),
    ]
    responses = run_cli(binascii_cli, requests)
    assert_ok(
        responses,
        [
            b"abc def",
            b"abc_def",
            b"abc=20def",
            b"abc=20\n",
            b"abc_\n",
            b"abc =0A",
            b"=2E",
            b"=2E=00",
            b"a" * 75 + b"=\n" + b"aa",
            b"abc",
            b"abcY",
            b"=41",
            b"a b",
            b"=4A",
        ],
    )


def test_checksum_smoke(binascii_cli: Path) -> None:
    requests = [
        encode_request(OP_CRC32, b"123456789", option1=0),
        encode_request(OP_CRC32, b"abc", option1=1),
        encode_request(OP_CRC32, b"", option1=0xFFFFFFFF),
        encode_request(OP_CRC_HQX, b"123456789", option1=0),
        encode_request(OP_CRC_HQX, b"123456789", option1=65535),
        encode_request(OP_CRC_HQX, b"abc", option1=0),
        encode_request(OP_CRC_HQX, b"", option1=0),
    ]
    responses = run_cli(binascii_cli, requests)
    assert_ok(
        responses,
        [3421780262, 887499765, 0xFFFFFFFF, 12739, 10673, 40406, 0],
    )
