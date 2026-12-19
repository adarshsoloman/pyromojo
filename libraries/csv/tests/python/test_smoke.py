"""Small Phase 2 smoke tests for the native mojo_csv package and dev CLI.

These smoke tests use binary-safe framing and a few hardcoded expectations
observed in Phase 1 against CPython 3.12.3. They are not the Phase 3
differential campaign and do not prove CPython compatibility.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from csv_smoke_support import (
    STATUS_OK,
    DialectSpec,
    PayloadReader,
    build_cli,
    check_oracle_python,
    check_pinned_toolchain,
    decode_error,
    encode_get_dialect_request,
    encode_list_dialects_request,
    encode_parse_request,
    encode_write_request,
    run_cli,
)


@pytest.fixture(scope="session")
def csv_cli(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_cli(tmp_path_factory.mktemp("csv_cli") / "csv_cli")


def test_environment_uses_pinned_toolchain_and_oracle() -> None:
    assert check_pinned_toolchain() == "Mojo 1.2.0 (2016d0cd)"
    assert check_oracle_python() == "3.12.3"


def test_parse_smoke_examples(csv_cli: Path) -> None:
    cases = [
        ("", []),
        ("\n", [[]]),
        ("a,b\r\n", [["a", "b"]]),
        (
            'a,b\r\n"c,d","e""f"\r\n',
            [["a", "b"], ["c,d", 'e"f']],
        ),
        ("\n\n", [[], []]),
        ("α,β\n😀,x\n", [["α", "β"], ["😀", "x"]]),
        ("a\x00b,c\n", [["a\x00b", "c"]]),
        (
            '"a\nb",c\r\n',
            [["a\nb", "c"]],
        ),
    ]
    responses = run_cli(
        csv_cli,
        [encode_parse_request(text) for text, _ in cases],
    )
    assert len(responses) == len(cases)
    for (status, payload), (text, expected) in zip(responses, cases, strict=True):
        assert status == STATUS_OK, f"parse failed for {text!r}: {decode_error(payload)}"
        assert PayloadReader(payload).read_rows() == expected


def test_strict_and_field_limit_errors(csv_cli: Path) -> None:
    strict = DialectSpec(strict=True)
    responses = run_cli(
        csv_cli,
        [
            encode_parse_request('"a"x\n', strict),
            encode_parse_request("abc\n", DialectSpec(field_size_limit=2)),
            encode_parse_request("ab\n", DialectSpec(field_size_limit=2)),
            encode_parse_request("a\n", DialectSpec(delimiter=";;")),
            encode_parse_request("a\n", DialectSpec(quoting=2)),
        ],
    )
    assert responses[0][0] == 1 and decode_error(responses[0][1]).startswith("parse:")
    assert responses[1][0] == 1 and decode_error(responses[1][1]).startswith("limit:")
    assert responses[2][0] == STATUS_OK
    assert PayloadReader(responses[2][1]).read_rows() == [["ab"]]
    assert responses[3][0] == 1 and decode_error(responses[3][1]).startswith("dialect:")
    assert responses[4][0] == 1 and decode_error(responses[4][1]).startswith("value:")


def test_write_smoke_examples(csv_cli: Path) -> None:
    minimal_escape = DialectSpec(
        quoting=3,
        has_escapechar=True,
        escapechar="\\",
    )
    cases = [
        ([], DialectSpec(), ""),
        ([[]], DialectSpec(), "\r\n"),
        ([[""]], DialectSpec(), '""\r\n'),
        ([["", ""]], DialectSpec(), ",\r\n"),
        ([["a", "b"]], DialectSpec(), "a,b\r\n"),
        (
            [["a,b", 'c"d']],
            DialectSpec(quoting=1),
            '"a,b","c""d"\r\n',
        ),
        (
            [["a,b", 'c"d']],
            minimal_escape,
            'a\\,b,c\\"d\r\n',
        ),
        (
            [["α", "β"], ["😀", "x"]],
            DialectSpec(),
            "α,β\r\n😀,x\r\n",
        ),
        (
            [["a\nb", "c"]],
            DialectSpec(lineterminator="|"),
            '"a\nb",c|',
        ),
    ]
    responses = run_cli(
        csv_cli,
        [encode_write_request(rows, dialect) for rows, dialect, _ in cases],
    )
    assert len(responses) == len(cases)
    for (status, payload), (_, _, expected) in zip(responses, cases, strict=True):
        assert status == STATUS_OK, f"write failed: {decode_error(payload)}"
        assert PayloadReader(payload).read_text() == expected

    responses = run_cli(
        csv_cli,
        [
            encode_write_request([["a,b"]], DialectSpec(quoting=3)),
            encode_write_request([["a"]], DialectSpec(quoting=3)),
        ],
    )
    assert responses[0][0] == 1
    assert decode_error(responses[0][1]).startswith("value:")
    assert responses[1][0] == STATUS_OK
    assert PayloadReader(responses[1][1]).read_text() == "a\r\n"


def test_dialect_smoke_queries(csv_cli: Path) -> None:
    responses = run_cli(
        csv_cli,
        [
            encode_get_dialect_request("excel-tab"),
            encode_get_dialect_request("unix"),
            encode_get_dialect_request("missing"),
            encode_list_dialects_request(),
        ],
    )
    assert responses[0][0] == STATUS_OK
    tab = PayloadReader(responses[0][1]).read_dialect()
    assert tab.delimiter == "\t"
    assert tab.quoting == 0
    assert responses[1][0] == STATUS_OK
    unix = PayloadReader(responses[1][1]).read_dialect()
    assert unix.lineterminator == "\n"
    assert unix.quoting == 1
    assert responses[2][0] == 1
    assert decode_error(responses[2][1]).startswith("dialect:")
    assert responses[3][0] == STATUS_OK
    assert PayloadReader(responses[3][1]).read_names() == [
        "excel",
        "excel-tab",
        "unix",
    ]


def test_cli_framing_is_binary_safe_and_strict(csv_cli: Path) -> None:
    # Batch: empty text, newline-bearing fields, NUL, Unicode, empty row.
    requests = [
        encode_parse_request(""),
        encode_parse_request('"a\nb","c\x00d"\r\n'),
        encode_write_request([["a\nb", "\x00", "😀"]]),
    ]
    responses = run_cli(csv_cli, requests)
    assert len(responses) == 3
    assert responses[0] == (STATUS_OK, b"\x00\x00\x00\x00")
    assert PayloadReader(responses[1][1]).read_rows() == [["a\nb", "c\x00d"]]
    assert PayloadReader(responses[2][1]).read_text() == '"a\nb",\x00,😀\r\n'

    # Truncated header/body and malformed requests produce error frames,
    # never crashes or silent empty results.
    truncated_header = b"\x00\x00"
    truncated_body = (10).to_bytes(4, "big") + b"short"
    oversized_header = (64 * 1024 * 1024 + 1).to_bytes(4, "big")
    for bad_frame in (truncated_header, truncated_body, oversized_header):
        responses = run_cli(csv_cli, [bad_frame])
        assert len(responses) == 1
        assert responses[0][0] == 1
        assert decode_error(responses[0][1])

    # A frame with a valid dialect header but missing the required text payload
    # is an error, distinct from an explicit empty-string payload.
    valid_empty_request = encode_parse_request("")
    missing_payload_body = valid_empty_request[4:-4]
    missing_payload_frame = len(missing_payload_body).to_bytes(4, "big") + missing_payload_body
    responses = run_cli(
        csv_cli,
        [missing_payload_frame, valid_empty_request],
    )
    assert responses[0][0] == 1
    assert decode_error(responses[0][1]).startswith("request:")
    assert responses[1][0] == STATUS_OK
    assert PayloadReader(responses[1][1]).read_rows() == []

    # Unknown opcode returns an error frame and the process still exits cleanly.
    unknown_body = bytes([250]) + bytes(4)
    responses = run_cli(
        csv_cli,
        [len(unknown_body).to_bytes(4, "big") + unknown_body],
    )
    assert responses[0][0] == 1
    assert decode_error(responses[0][1]).startswith("request:")
