"""Targeted handcrafted differential tests against CPython 3.12.3."""

from __future__ import annotations

from pathlib import Path

from csv_diff_support import (
    assert_equivalent,
    assert_scope_rejected,
    dialect_to_dict,
    native_outcomes,
    oracle_outcomes,
    request_frame,
)
from csv_smoke_support import DialectSpec


def _differential(cli: Path, cases: list[tuple[str, str, DialectSpec | None, dict]]) -> list:
    frames = [request_frame(op, dialect, **request) for _, op, dialect, request in cases]
    ops = [op for _, op, _, _ in cases]
    native = native_outcomes(cli, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    for (label, op, dialect, request), native_outcome, oracle_outcome in zip(
        cases, native, oracle, strict=True
    ):
        context = f"{label} op={op}"
        if dialect is not None:
            context += f" dialect={dialect_to_dict(dialect)!r}"
        context += f" request={request!r}"
        assert_equivalent(native_outcome, oracle_outcome, op, context=context)
    return native


def test_default_field_size_limit_boundaries(csv_cli_binary: Path) -> None:
    cases = [
        (
            "default-limit-exact",
            "parse",
            DialectSpec(),
            {"text": "a" * 131072 + "\n"},
        ),
        (
            "default-limit-exophase",
            "parse",
            DialectSpec(),
            {"text": "a" * 131073 + "\n"},
        ),
        (
            "default-limit-astral-exact",
            "parse",
            DialectSpec(),
            {"text": "😀" * 131072 + "\n"},
        ),
        (
            "default-limit-astral-exceeded",
            "parse",
            DialectSpec(),
            {"text": "😀" * 131073 + "\n"},
        ),
    ]
    native = _differential(csv_cli_binary, cases)
    assert native[0].ok and native[1].error.startswith("limit:")
    assert native[2].ok and native[3].error.startswith("limit:")


def test_cpython_observed_parser_quirks(csv_cli_binary: Path) -> None:
    escape = DialectSpec(has_escapechar=True, escapechar="\\")
    cases = [
        ("quote-in-unquoted", "parse", None, {"text": 'a"b,c\n'}),
        (
            "strict-quote-in-unquoted",
            "parse",
            DialectSpec(strict=True),
            {"text": 'a"b,c\n'},
        ),
        (
            "strict-after-quote",
            "parse",
            DialectSpec(strict=True),
            {"text": '"a"b,c\n'},
        ),
        (
            "strict-after-quote-space",
            "parse",
            DialectSpec(strict=True),
            {"text": '"a" ,b\n'},
        ),
        (
            "nonstrict-after-quote",
            "parse",
            None,
            {"text": '"a"b,c\n'},
        ),
        (
            "dqfalse-suppresses-strict",
            "parse",
            DialectSpec(doublequote=False, strict=True),
            {"text": '"a"x,b\n'},
        ),
        (
            "strict-unterminated-quote",
            "parse",
            DialectSpec(strict=True),
            {"text": '"a\n'},
        ),
        (
            "nonstrict-unterminated-quote",
            "parse",
            None,
            {"text": '"a\nb'},
        ),
        (
            "trailing-escape-eof",
            "parse",
            escape,
            {"text": "a\\"},
        ),
        (
            "escaped-lf",
            "parse",
            escape,
            {"text": "a\\\nb\n"},
        ),
        (
            "escaped-crlf",
            "parse",
            escape,
            {"text": "a\\\r\nb\n"},
        ),
        (
            "escaped-cr",
            "parse",
            escape,
            {"text": "a\\\rb\n"},
        ),
        (
            "escaped-crlf-strict-eof",
            "parse",
            DialectSpec(has_escapechar=True, escapechar="\\", strict=True),
            {"text": "a\\\r\nb"},
        ),
        ("blank-lines", "parse", None, {"text": "\n\r\n\r"}),
        (
            "reader-ignores-lineterminator",
            "parse",
            DialectSpec(lineterminator="|"),
            {"text": "a,b\nc,d\n"},
        ),
        (
            "skipinitialspace-first-field",
            "parse",
            DialectSpec(skipinitialspace=True),
            {"text": "  a,  b\n"},
        ),
        (
            "space-delimiter-single-empty",
            "write",
            DialectSpec(delimiter=" ", skipinitialspace=True),
            {"rows": [[""]]},
        ),
        (
            "space-delimiter-quote-none-empty-error",
            "write",
            DialectSpec(delimiter=" ", skipinitialspace=True, quoting=3),
            {"rows": [["", ""]]},
        ),
        (
            "single-empty-quote-none-error",
            "write",
            DialectSpec(quoting=3),
            {"rows": [[""]]},
        ),
        (
            "need-escape-error",
            "write",
            DialectSpec(quoting=3),
            {"rows": [["a,b"]]},
        ),
        (
            "lineterminator-chars-special",
            "write",
            DialectSpec(lineterminator="XYZ"),
            {"rows": [["aXb", "Y"]]},
        ),
        (
            "empty-lineterminator",
            "write",
            DialectSpec(lineterminator=""),
            {"rows": [["a", "b"], []]},
        ),
        (
            "quote-none-still-escapes-quotechar",
            "write",
            DialectSpec(quoting=3, has_escapechar=True, escapechar="\\"),
            {"rows": [['a"b']]},
        ),
    ]
    _differential(csv_cli_binary, cases)


def test_deferred_and_unsupported_modes_rejected(csv_cli_binary: Path) -> None:
    cases = [
        (
            f"mode-{mode}-parse",
            "parse",
            DialectSpec(quoting=mode),
            {"text": "1,2\n"},
        )
        for mode in (2, 4, 5)
    ] + [
        (
            f"mode-{mode}-write",
            "write",
            DialectSpec(quoting=mode),
            {"rows": [["a", "1"]]},
        )
        for mode in (2, 4, 5)
    ]
    frames = [request_frame(op, dialect, **request) for _, op, dialect, request in cases]
    ops = [op for _, op, _, _ in cases]
    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    for (label, _, _, _), native_outcome, _ in zip(cases, native, oracle, strict=True):
        assert_scope_rejected(native_outcome, context=label)


def test_dialect_queries_and_validation_order(csv_cli_binary: Path) -> None:
    cases = [
        ("get-excel", "get_dialect", None, {"name": "excel"}),
        ("get-excel-tab", "get_dialect", None, {"name": "excel-tab"}),
        ("get-unix", "get_dialect", None, {"name": "unix"}),
        ("get-unknown", "get_dialect", None, {"name": "missing"}),
        ("get-empty", "get_dialect", None, {"name": ""}),
        ("list", "list_dialects", None, {}),
        (
            "invalid-delimiter-before-unsupported-mode",
            "parse",
            DialectSpec(delimiter=";;", quoting=2),
            {"text": "a\n"},
        ),
    ]
    native = _differential(csv_cli_binary, cases)
    assert native[0].value == {
        "delimiter": ",",
        "quotechar": '"',
        "has_quotechar": True,
        "escapechar": "",
        "has_escapechar": False,
        "doublequote": True,
        "skipinitialspace": False,
        "lineterminator": "\r\n",
        "quoting": 0,
        "strict": False,
    }
    assert native[1].value["delimiter"] == "\t"
    assert native[2].value["lineterminator"] == "\n"
    assert native[2].value["quoting"] == 1
    assert native[3].error.startswith("dialect:")
    assert native[5].value == ["excel", "excel-tab", "unix"]
    assert native[6].error.startswith("dialect:")
