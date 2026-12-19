"""Adversarial framing, malformed-input, and failure-isolation tests."""

from __future__ import annotations

import struct
from pathlib import Path

from csv_diff_support import (
    assert_equivalent,
    native_outcomes,
    oracle_outcomes,
    request_frame,
)
from csv_smoke_support import (
    STATUS_OK,
    DialectSpec,
    decode_error,
    encode_parse_request,
    run_cli,
)

OP_PARSE = 1
OP_WRITE = 2

MAX_FRAME_BYTES = 64 * 1024 * 1024


def _frame(body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + body


def test_malformed_cli_frames_return_errors_without_crashing(csv_cli_binary: Path) -> None:
    valid_parse = encode_parse_request("ok\n")
    bad_frames = [
        b"\x00\x00",  # truncated length header
        struct.pack(">I", 10) + b"short",  # truncated body
        struct.pack(">I", MAX_FRAME_BYTES + 1),  # oversized declaration
        _frame(bytes([250])),  # unknown opcode
        _frame(bytes([OP_PARSE])),  # missing dialect header
        _frame(bytes([OP_PARSE]) + b"\x00" * 4 + bytes(4)),  # truncated dialect
        valid_parse[4:-2],  # truncated string length prefix
        valid_parse[:-1],  # truncated string bytes
        _frame((valid_parse[4:]) + b"trailing"),  # trailing request bytes
        _frame(
            bytes([OP_WRITE, 0])
            + struct.pack(">I", 0) * 4
            + struct.pack(">q", 0) * 2
            + struct.pack(">I", 0xFFFFFFFF)
        ),  # huge row count
    ]
    for index, bad in enumerate(bad_frames):
        responses = run_cli(csv_cli_binary, [bad])
        assert len(responses) == 1, f"bad frame {index}: expected one response"
        status, payload = responses[0]
        assert status != STATUS_OK, f"bad frame {index}: unexpectedly succeeded"
        assert decode_error(payload), f"bad frame {index}: empty error payload"

    # Invalid UTF-8 in a string field must be rejected deterministically.
    body = bytearray([OP_PARSE, 0])
    for value in (",", '"', "", "", "\r\n"):
        encoded = value.encode("utf-8")
        body += struct.pack(">I", len(encoded)) + encoded
    body += struct.pack(">q", 0) + struct.pack(">q", 131072)
    bad_text = b"\xff\xfe"
    body += struct.pack(">I", len(bad_text)) + bad_text
    responses = run_cli(csv_cli_binary, [_frame(bytes(body))])
    assert len(responses) == 1
    assert responses[0][0] != STATUS_OK

    # A valid request after a request-level error in the same stream succeeds.
    responses = run_cli(csv_cli_binary, [bad_frames[3], valid_parse])
    assert len(responses) == 2
    assert responses[0][0] != STATUS_OK
    assert responses[1] == (
        STATUS_OK,
        struct.pack(">I", 1) + struct.pack(">I", 1) + struct.pack(">I", 2) + b"ok",
    )


def test_error_isolation_across_batch_requests(csv_cli_binary: Path) -> None:
    frames = [
        request_frame("parse", DialectSpec(delimiter=";;"), text="a\n"),
        request_frame("parse", DialectSpec(strict=True), text='"a"x\n'),
        request_frame("parse", DialectSpec(field_size_limit=1), text="ab\n"),
        request_frame("parse", DialectSpec(quoting=2), text="1,2\n"),
        request_frame("write", DialectSpec(quoting=3), rows=[["a,b"]]),
        request_frame("parse", DialectSpec(), text="a,b\n"),
        request_frame("write", DialectSpec(), rows=[["x,y", "z"]]),
        request_frame("get_dialect", name="missing"),
        request_frame("get_dialect", name="unix"),
        request_frame("list_dialects"),
    ]
    ops = [
        "parse",
        "parse",
        "parse",
        "parse",
        "write",
        "parse",
        "write",
        "get_dialect",
        "get_dialect",
        "list_dialects",
    ]
    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    assert not native[0].ok and native[0].error.startswith("dialect:")
    assert not native[1].ok and native[1].error.startswith("parse:")
    assert not native[2].ok and native[2].error.startswith("limit:")
    assert not native[3].ok and native[3].error.startswith("value:")
    assert not native[4].ok and native[4].error.startswith("value:")
    assert native[5].ok and native[5].value == [["a", "b"]]
    assert native[6].ok and native[6].value == '"x,y",z\r\n'
    assert not native[7].ok and native[7].error.startswith("dialect:")
    assert native[8].ok and native[8].value["lineterminator"] == "\n"
    assert native[9].ok and native[9].value == ["excel", "excel-tab", "unix"]
    for index in (0, 1, 2, 5, 6, 7, 8, 9):
        assert_equivalent(native[index], oracle[index], ops[index], context=f"batch[{index}]")


def test_adversarial_parser_and_writer_edge_cases(csv_cli_binary: Path) -> None:
    repeated_quotes = '"' * 400
    repeated_escapes = "\\" * 400
    many_fields = "," * 2000 + "\n"
    many_rows = "a,b\n" * 2000
    embedded_newline = '"' + ("x\n" * 200) + '",y\n'
    escape = DialectSpec(has_escapechar=True, escapechar="\\")
    cases = [
        ("repeated-quotes", "parse", DialectSpec(), {"text": repeated_quotes}),
        (
            "repeated-quotes-strict",
            "parse",
            DialectSpec(strict=True),
            {"text": repeated_quotes},
        ),
        ("repeated-escapes", "parse", escape, {"text": repeated_escapes}),
        (
            "repeated-escapes-strict",
            "parse",
            DialectSpec(has_escapechar=True, escapechar="\\", strict=True),
            {"text": repeated_escapes},
        ),
        ("many-empty-fields", "parse", DialectSpec(), {"text": many_fields}),
        ("many-rows", "parse", DialectSpec(), {"text": many_rows}),
        ("embedded-newline", "parse", DialectSpec(), {"text": embedded_newline}),
        (
            "many-rows-write",
            "write",
            DialectSpec(),
            {"rows": [["a", "b"]] * 2000},
        ),
        (
            "nul-and-unicode",
            "write",
            DialectSpec(),
            {"rows": [["\x00", "\U0001f600", "\u0301"], ["a\nb", "c\rd", "e\x00f"]]},
        ),
        (
            "nul-and-unicode-parse",
            "parse",
            DialectSpec(),
            {"text": '"\x00","\U0001f600","e\u0301"\r\n'},
        ),
        (
            "delimiter-equals-quote",
            "parse",
            DialectSpec(delimiter='"', quotechar='"'),
            {"text": '"a"b"c"\n'},
        ),
        (
            "escape-equals-quote",
            "parse",
            DialectSpec(quotechar='"', has_escapechar=True, escapechar='"'),
            {"text": '"a""b"\n'},
        ),
    ]
    frames = [request_frame(op, dialect, **request) for _, op, dialect, request in cases]
    ops = [op for _, op, _, _ in cases]
    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    for (label, op, _, request), native_outcome, oracle_outcome in zip(
        cases, native, oracle, strict=True
    ):
        assert_equivalent(
            native_outcome,
            oracle_outcome,
            op,
            context=f"adversarial {label} request={request!r}",
        )
