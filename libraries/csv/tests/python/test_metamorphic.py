"""Metamorphic and property-based differential tests."""

from __future__ import annotations

import random
from pathlib import Path

from csv_diff_support import (
    assert_equivalent,
    dialect_to_dict,
    native_outcomes,
    oracle_outcomes,
    request_frame,
)
from csv_smoke_support import DialectSpec, run_cli

ROUNDTRIP_SEED = 0x4E7A
ROUNDTRIP_ROW_SETS = 120
QUOTE_EQUIVALENCE_COUNT = 60
LINE_ENDINGS_SEED = 0x4E7B
LINE_ENDINGS_COUNT = 60
DETERMINISM_ROUNDS = 5


def _tricky_alphabet(dialect: DialectSpec) -> list[str]:
    values = [
        "a",
        "b",
        "0",
        ",",
        ";",
        "'",
        '"',
        "\\",
        "\n",
        "\r",
        " ",
        "\x00",
        "\u00e9",
        "\U0001f600",
        "e\u0301",
    ]
    for control in (
        dialect.delimiter,
        dialect.quotechar,
        dialect.escapechar,
        dialect.lineterminator,
    ):
        if control:
            values.extend(list(control))
    return list(dict.fromkeys(values))


def _roundtrip_dialects() -> list[DialectSpec]:
    return [
        DialectSpec(),
        DialectSpec(quoting=1),
        DialectSpec(has_escapechar=True, escapechar="\\"),
        DialectSpec(quoting=1, has_escapechar=True, escapechar="\\"),
        DialectSpec(delimiter=";", quotechar="'", lineterminator="\n"),
        DialectSpec(
            has_escapechar=True,
            escapechar="\\",
            doublequote=False,
        ),
        DialectSpec(quoting=3, has_escapechar=True, escapechar="\\"),
        DialectSpec(
            delimiter="\U0001f600",
            quotechar="\u00ab",
            has_escapechar=True,
            escapechar="\\",
            quoting=1,
        ),
    ]


def test_write_parse_roundtrip_metamorphic(csv_cli_binary: Path) -> None:
    rng = random.Random(ROUNDTRIP_SEED)
    dialect_choices = _roundtrip_dialects()
    cases: list[tuple[DialectSpec, list[list[str]]]] = []
    for index in range(ROUNDTRIP_ROW_SETS):
        dialect = dialect_choices[index % len(dialect_choices)]
        alphabet = _tricky_alphabet(dialect)
        rows: list[list[str]] = []
        for _ in range(rng.randint(0, 4)):
            row: list[str] = []
            for _ in range(rng.randint(0, 4)):
                row.append("".join(rng.choice(alphabet) for _ in range(rng.randint(0, 6))))
            rows.append(row)
        if dialect.quoting == 3:
            rows = [row if row != [""] else ["x"] for row in rows]
        cases.append((dialect, rows))

    write_frames = [request_frame("write", dialect, rows=rows) for dialect, rows in cases]
    write_ops = ["write"] * len(cases)
    native_write = native_outcomes(csv_cli_binary, write_frames, write_ops)
    oracle_write = oracle_outcomes(write_frames, write_ops)
    texts: list[str] = []
    for index, ((dialect, rows), native_outcome, oracle_outcome) in enumerate(
        zip(cases, native_write, oracle_write, strict=True)
    ):
        context = (
            f"metamorphic-write seed={ROUNDTRIP_SEED:#x} case={index} "
            f"dialect={dialect_to_dict(dialect)!r} rows={rows!r}"
        )
        assert_equivalent(native_outcome, oracle_outcome, "write", context=context)
        assert native_outcome.ok and oracle_outcome.ok, (
            f"{context}: domain write rejected: native={native_outcome}; oracle={oracle_outcome}"
        )
        texts.append(oracle_outcome.value)

    parse_frames = [
        request_frame("parse", dialect, text=text)
        for (dialect, _), text in zip(cases, texts, strict=True)
    ]
    parse_ops = ["parse"] * len(cases)
    native_parse = native_outcomes(csv_cli_binary, parse_frames, parse_ops)
    oracle_parse = oracle_outcomes(parse_frames, parse_ops)
    for index, ((dialect, rows), text, native_outcome, oracle_outcome) in enumerate(
        zip(cases, texts, native_parse, oracle_parse, strict=True)
    ):
        context = (
            f"metamorphic-parse seed={ROUNDTRIP_SEED:#x} case={index} "
            f"dialect={dialect_to_dict(dialect)!r} text={text!r}"
        )
        assert_equivalent(native_outcome, oracle_outcome, "parse", context=context)
        assert oracle_outcome.ok and native_outcome.ok, (
            f"{context}: domain parse rejected: native={native_outcome}; oracle={oracle_outcome}"
        )
        assert oracle_outcome.value == rows, (
            f"{context}: CPython round-trip property failed: {oracle_outcome.value!r} != {rows!r}"
        )
        assert native_outcome.value == rows, (
            f"{context}: native round-trip property failed: {native_outcome.value!r} != {rows!r}"
        )


def test_quote_all_equivalence_metamorphic(csv_cli_binary: Path) -> None:
    rng = random.Random(ROUNDTRIP_SEED + 1)
    base_dialects = [
        DialectSpec(),
        DialectSpec(has_escapechar=True, escapechar="\\"),
        DialectSpec(delimiter=";", quotechar="'", lineterminator="\n"),
    ]
    cases: list[tuple[DialectSpec, DialectSpec, list[list[str]]]] = []
    for index in range(QUOTE_EQUIVALENCE_COUNT):
        base = base_dialects[index % len(base_dialects)]
        all_dialect = DialectSpec(**{**dialect_to_dict(base), "quoting": 1})
        alphabet = _tricky_alphabet(base)
        rows = [
            [
                "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 6)))
                for _ in range(rng.randint(0, 3))
            ]
            for _ in range(rng.randint(0, 4))
        ]
        cases.append((base, all_dialect, rows))

    frames: list[bytes] = []
    for _, (minimal, all_dialect, rows) in enumerate(cases):
        frames.append(request_frame("write", minimal, rows=rows))
        frames.append(request_frame("write", all_dialect, rows=rows))
    ops = ["write"] * len(frames)
    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    write_texts: list[tuple[str, str]] = []
    for index, (minimal, _, rows) in enumerate(cases):
        minimal_outcome = oracle[2 * index]
        all_outcome = oracle[2 * index + 1]
        context = (
            f"quote-equivalence case={index} dialect={dialect_to_dict(minimal)!r} rows={rows!r}"
        )
        assert_equivalent(native[2 * index], minimal_outcome, "write", context=context)
        assert_equivalent(native[2 * index + 1], all_outcome, "write", context=context)
        assert minimal_outcome.ok and all_outcome.ok, (
            f"{context}: quoting domain rejected: {minimal_outcome}; {all_outcome}"
        )
        write_texts.append((minimal_outcome.value, all_outcome.value))

    parse_frames: list[bytes] = []
    for index, (minimal, _, _) in enumerate(cases):
        for text in write_texts[index]:
            parse_frames.append(request_frame("parse", minimal, text=text))
    parse_ops = ["parse"] * len(parse_frames)
    parse_native = native_outcomes(csv_cli_binary, parse_frames, parse_ops)
    parse_oracle = oracle_outcomes(parse_frames, parse_ops)
    for index, (minimal, _, rows) in enumerate(cases):
        context = (
            f"quote-equivalence-parse case={index} "
            f"dialect={dialect_to_dict(minimal)!r} rows={rows!r}"
        )
        for offset in range(2):
            native_outcome = parse_native[2 * index + offset]
            oracle_outcome = parse_oracle[2 * index + offset]
            assert_equivalent(native_outcome, oracle_outcome, "parse", context=context)
            assert native_outcome.ok and native_outcome.value == rows, (
                f"{context}: parsed rows mismatch: {native_outcome} vs {rows!r}"
            )
        assert parse_native[2 * index].value == parse_native[2 * index + 1].value


def test_line_ending_equivalence_metamorphic(csv_cli_binary: Path) -> None:
    rng = random.Random(LINE_ENDINGS_SEED)
    rows_sets: list[list[list[str]]] = []
    for _ in range(LINE_ENDINGS_COUNT):
        rows = [
            [
                "".join(
                    rng.choice(["a", "b", "x", "\u00e9", "\U0001f600"])
                    for _ in range(rng.randint(1, 4))
                )
                for _ in range(rng.randint(1, 3))
            ]
            for _ in range(rng.randint(1, 4))
        ]
        rows_sets.append(rows)

    frames: list[bytes] = []
    ops: list[str] = []
    metadata: list[tuple[int, str]] = []
    for index, rows in enumerate(rows_sets):
        body = "\n".join(",".join(row) for row in rows)
        for terminator, variant in (("\n", "lf"), ("\r", "cr"), ("\r\n", "crlf")):
            text = body.replace("\n", terminator) + terminator
            frames.append(request_frame("parse", DialectSpec(), text=text))
            ops.append("parse")
            metadata.append((index, variant))
        frames.append(request_frame("parse", DialectSpec(), text=body))
        ops.append("parse")
        metadata.append((index, "no-trailing"))

    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    grouped: dict[int, list] = {}
    for (index, variant), native_outcome, oracle_outcome in zip(
        metadata, native, oracle, strict=True
    ):
        context = f"line-endings case={index} variant={variant} rows={rows_sets[index]!r}"
        assert_equivalent(native_outcome, oracle_outcome, "parse", context=context)
        assert native_outcome.ok and native_outcome.value == rows_sets[index], (
            f"{context}: unexpected parse result {native_outcome}"
        )
        grouped.setdefault(index, []).append(native_outcome.value)
    for index, values in grouped.items():
        assert all(value == values[0] for value in values), (
            f"line-endings case={index}: variants differ: {values!r}"
        )


def test_repeated_requests_are_deterministic(csv_cli_binary: Path) -> None:
    base_requests: list[tuple[str, bytes]] = [
        (
            "parse",
            request_frame("parse", DialectSpec(), text='a,b\r\n"c,d",e\r\n'),
        ),
        (
            "parse",
            request_frame(
                "parse",
                DialectSpec(has_escapechar=True, escapechar="\\", strict=True),
                text='a\\,b,"c\\"d"\n',
            ),
        ),
        (
            "write",
            request_frame(
                "write",
                DialectSpec(quoting=1),
                rows=[["a,b", 'c"d', "e\nf"], ["\u00e9", "\U0001f600"]],
            ),
        ),
        (
            "parse",
            request_frame(
                "parse",
                DialectSpec(quoting=3, has_quotechar=False),
                text='a"b,c\r\n',
            ),
        ),
    ]
    frames: list[bytes] = []
    for _, frame in base_requests:
        frames.extend([frame] * DETERMINISM_ROUNDS)
    responses = run_cli(csv_cli_binary, frames)
    assert len(responses) == len(frames)
    offset = 0
    for label, _ in base_requests:
        group = responses[offset : offset + DETERMINISM_ROUNDS]
        offset += DETERMINISM_ROUNDS
        assert all(item == group[0] for item in group), (
            f"repeated {label} requests differed: {group!r}"
        )
