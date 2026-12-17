"""Adversarial safety, option-extreme, and malformed-frame tests."""

from __future__ import annotations

import struct
import subprocess
import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.campaign import assert_campaign_ok, run_campaign  # noqa: E402
from support.random_cases import malformed_cases  # noqa: E402
from support.serialization import Case, encode_request, parse_frames  # noqa: E402

ALL_OPS = [
    "b16encode",
    "b16decode",
    "b32encode",
    "b32decode",
    "b32hexencode",
    "b32hexdecode",
    "b64encode",
    "b64decode",
    "standard_b64encode",
    "standard_b64decode",
    "urlsafe_b64encode",
    "urlsafe_b64decode",
    "encodebytes",
    "decodebytes",
    "b85encode",
    "b85decode",
    "a85encode",
    "a85decode",
]

SINGLE_BYTES = [b"", b"\x00", b"\x01", b" ", b"=", b"A", b"\x7f", b"\x80", b"\xff"]


def _cases(items: list[tuple[str, bytes, dict[str, object]]], prefix: str) -> list[Case]:
    return [
        Case(
            op=op,
            data=data,
            label=f"{prefix}_{index}_{op}",
            category="adversarial",
            seed=20261280,
            index=index,
            **options,
        )
        for index, (op, data, options) in enumerate(items)
    ]


def test_empty_and_single_byte_inputs_match_cpython(base64_cli: Path) -> None:
    items: list[tuple[str, bytes, dict[str, object]]] = []
    for op in ALL_OPS:
        for data in SINGLE_BYTES:
            items.append((op, data, {}))
    cases = _cases(items, "single_byte")
    result = run_campaign(base64_cli, cases)
    assert_campaign_ok(result, expected_total=len(cases))


def test_extreme_option_values_match_cpython(base64_cli: Path) -> None:
    items: list[tuple[str, bytes, dict[str, object]]] = []
    wrapcols = [
        -(2**63),
        -(10**9),
        -100,
        -10,
        -5,
        -2,
        -1,
        0,
        1,
        2,
        3,
        5,
        10,
        100,
        10**9,
        2**63 - 1,
    ]
    encode_payloads = [b"", b"abc", bytes((index * 37 + 11) % 256 for index in range(57))]
    for wrapcol in wrapcols:
        for adobe in (False, True):
            for payload_index, data in enumerate(encode_payloads):
                items.append(
                    (
                        "a85encode",
                        data,
                        {
                            "wrapcol": wrapcol,
                            "adobe": adobe,
                            "pad": bool(payload_index % 2),
                            "foldspaces": bool(adobe),
                        },
                    )
                )
    ignore_sets = [
        None,
        b"",
        b" \t\n\r\v",
        b"\f",
        bytes(range(256)),
        b"zy!u",
        b"\x00\xff",
    ]
    decode_texts = [
        b"",
        b"!!!!",
        b"z",
        b"y",
        b"a b\nc\td\re\vf\x0cg",
        b"<~!!!!~>",
        b"<~z~>",
        b"abcx",
    ]
    for ignorechars in ignore_sets:
        for adobe in (False, True):
            for foldspaces in (False, True):
                for text in decode_texts:
                    items.append(
                        (
                            "a85decode",
                            text,
                            {
                                "ignorechars": ignorechars,
                                "adobe": adobe,
                                "foldspaces": foldspaces,
                            },
                        )
                    )

    alt_values = [
        None,
        b"",
        b"*",
        b"***",
        b"****",
        b"*$",
        b"=*",
        b"*=",
        b"==",
        b"+/",
        b"\x00\xff",
        bytes(range(3)),
    ]
    alt_payloads = [b"", b"ab", b"\xfb\xff\xbe"]
    for altchars in alt_values:
        for data in alt_payloads:
            items.append(("b64encode", data, {"altchars": altchars}))
            for validate in (False, True):
                items.append(
                    (
                        "b64decode",
                        data,
                        {"altchars": altchars, "validate": validate},
                    )
                )
    map01_values = [None, b"", b"I", b"L", b"LL", b"!!!", b"=", b"\x00", b"\xff"]
    map01_payloads = [b"", b"ME======", b"abc", b"M1023456", b"abcdefg1"]
    for map01 in map01_values:
        for data in map01_payloads:
            for casefold in (False, True):
                items.append(
                    (
                        "b32decode",
                        data,
                        {"map01": map01, "casefold": casefold},
                    )
                )
    cases = _cases(items, "extreme_options")
    result = run_campaign(base64_cli, cases, chunk_size=1000)
    assert_campaign_ok(result, expected_total=len(cases))


def test_invalid_alphabet_and_padding_edges_match_cpython(base64_cli: Path) -> None:
    items: list[tuple[str, bytes, dict[str, object]]] = []
    b16_inputs = [
        b"G0",
        b"0G",
        b"G4",
        b"4G",
        b"\x00G",
        b"G\x00",
        b"G\xff",
        b"\xffG",
        b"012G4567",
        b"0123456G",
        b"0\n1",
        b"0 1",
    ]
    for text in b16_inputs:
        for casefold in (False, True):
            items.append(("b16decode", text, {"casefold": casefold}))
    b32_inputs = [
        b"!=======",
        b"=======!",
        b"ME=====!",
        b"M!ZXW6===",
        b"!ME=====",
        b"ME\n=====",
        b"ME =====",
        b"\x00=======",
        b"\xff=======",
        b"=" * 8,
        b"=" * 7 + b"!",
        b"!",
        b"A",
    ]
    for text in b32_inputs:
        for casefold in (False, True):
            items.append(("b32decode", text, {"casefold": casefold}))
            items.append(("b32hexdecode", text, {"casefold": casefold}))
        items.append(("b32decode", text, {"map01": b"I"}))
    b64_inputs = [
        b"!YQ==",
        b"YQ==!",
        b"Y!Q=",
        b"\xffYQ==",
        b"YQ==\xff",
        b"=YQ==",
        b"==YQ==",
        b"====",
        b"=",
        b"Y=Q=",
        b"YQ=Q",
        b"YQ===",
        b"YWJj====",
        b"YQ==\n",
        b"\nYQ==",
        b"Y W J j",
        b"YWJjZ",
        b"YQ",
        b"YQ=",
    ]
    for text in b64_inputs:
        for validate in (False, True):
            items.append(("b64decode", text, {"validate": validate}))
            items.append(("decodebytes", text, {}))
    b85_inputs = [
        b'"',
        b'0000"',
        b'"0000',
        b'000"0',
        b"\x00",
        b"\xff",
        b" ",
        b"\n",
        b"00000 ",
        b"|",
        b"|NsC1",
        b"~",
        b"~~~~~",
        b"}}}}}",
        b"{{",
        b"!",
        b"0000!",
    ]
    for text in b85_inputs:
        items.append(("b85decode", text, {}))
    a85_inputs = [
        (b"abcx", {}),
        (b"xabc", {}),
        (b"a\x00bc", {}),
        (b"a\xffbc", {}),
        (b"a z bc", {}),
        (b"aaaay", {"foldspaces": True}),
        (b"y", {}),
        (b"y", {"foldspaces": True}),
        (b"s", {}),
        (b"s8W-!", {}),
        (b"uuuuu", {}),
        (b"<~!!!!~>", {"adobe": True}),
        (b"<~>", {"adobe": True}),
        (b"<~!!!!~>", {}),
        (b"rr", {"adobe": True}),
        (b"<~!!!!", {"adobe": True}),
        (b"!!!!", {"adobe": True}),
        (b"a b\nc", {"ignorechars": b""}),
        (b"a b\nc", {"ignorechars": b" "}),
    ]
    for text, options in a85_inputs:
        items.append(("a85decode", text, options))
    cases = _cases(items, "edge_errors")
    result = run_campaign(base64_cli, cases, chunk_size=1000)
    assert_campaign_ok(result, expected_total=len(cases))


def _request_body(
    opcode: int = 1,
    flags: int = 0,
    wrapcol: int = 0,
    altchars: bytes = b"",
    map01: bytes = b"",
    ignorechars: bytes = b"",
    data: bytes = b"",
) -> bytes:
    body = bytearray(struct.pack(">BBq", opcode, flags, wrapcol))
    for field in (altchars, map01, ignorechars, data):
        body += struct.pack(">I", len(field))
        body += field
    return bytes(body)


def _frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def _run_raw(binary: Path, payload: bytes) -> list[tuple[int, bytes]]:
    result = subprocess.run(
        [str(binary)],
        input=payload,
        capture_output=True,
        timeout=60,
    )
    assert result.returncode == 0, (
        f"CLI crashed on raw input {payload[:80]!r}: "
        f"exit={result.returncode}\nstdout={result.stdout[:1000]!r}\n"
        f"stderr={result.stderr[:1000]!r}"
    )
    assert result.stderr == b"", f"CLI wrote stderr: {result.stderr[:1000]!r}"
    return parse_frames(result.stdout)


def test_malformed_cli_frames_are_handled_gracefully(base64_cli: Path) -> None:
    assert _run_raw(base64_cli, b"") == []

    truncated_header = _run_raw(base64_cli, b"\x00\x01")
    assert len(truncated_header) == 1
    status, message = truncated_header[0]
    assert status == 1
    assert b"framing error" in message

    truncated_body = _run_raw(base64_cli, struct.pack(">I", 10) + b"abc")
    assert len(truncated_body) == 1
    assert truncated_body[0][0] == 1
    assert b"truncated body" in truncated_body[0][1]

    oversized = _run_raw(base64_cli, struct.pack(">I", 64 * 1024 * 1024 + 1))
    assert len(oversized) == 1
    assert oversized[0][0] == 1
    assert b"frame length exceeds limit" in oversized[0][1]

    empty_body = _run_raw(base64_cli, _frame(b""))
    assert len(empty_body) == 1
    assert empty_body[0][0] == 1
    assert b"empty body" in empty_body[0][1]

    unknown_opcode = _run_raw(base64_cli, _frame(_request_body(opcode=255)))
    assert len(unknown_opcode) == 1
    assert unknown_opcode[0][0] == 1
    assert b"unknown opcode" in unknown_opcode[0][1]

    trailing = _run_raw(base64_cli, _frame(_request_body() + b"\x00"))
    assert len(trailing) == 1
    assert trailing[0][0] == 1
    assert b"trailing bytes" in trailing[0][1]

    truncated_field = _run_raw(base64_cli, _frame(b"\x01\x00"))
    assert len(truncated_field) == 1
    assert truncated_field[0][0] == 1
    assert b"truncated" in truncated_field[0][1]

    valid = encode_request(Case("b64encode", data=b"foo"))
    mixed = _run_raw(base64_cli, valid + b"\x00\x01")
    assert len(mixed) == 2
    assert mixed[0][0] == 0
    assert mixed[0][1] == b"Zm9v"
    assert mixed[1][0] == 1
    assert b"truncated header" in mixed[1][1]

    request_error_then_ok = _run_raw(base64_cli, _frame(b"") + valid)
    assert len(request_error_then_ok) == 2
    assert request_error_then_ok[0][0] == 1
    assert request_error_then_ok[1][0] == 0
    assert request_error_then_ok[1][1] == b"Zm9v"


def test_repeated_malformed_inputs_are_deterministic(base64_cli: Path) -> None:
    source = []
    for family in ["base16", "base32", "base64", "multiline", "base85", "ascii85"]:
        source.extend(malformed_cases(family, 20261290, 25))
    repeated = []
    for round_index in range(10):
        for case in source:
            repeated.append(
                Case(
                    op=case.op,
                    data=case.data,
                    altchars=case.altchars,
                    map01=case.map01,
                    ignorechars=case.ignorechars,
                    validate=case.validate,
                    casefold=case.casefold,
                    pad=case.pad,
                    foldspaces=case.foldspaces,
                    adobe=case.adobe,
                    wrapcol=case.wrapcol,
                    label=f"{case.label}_repeat_{round_index}",
                    category="adversarial_repeat",
                    seed=20261290,
                    index=case.index,
                )
            )
    result = run_campaign(base64_cli, repeated, chunk_size=500)
    assert_campaign_ok(result, expected_total=len(repeated))
