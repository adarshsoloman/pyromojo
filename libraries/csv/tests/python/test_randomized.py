"""Seeded deterministic randomized differential campaigns."""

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
from csv_smoke_support import DialectSpec

RAW_PARSE_SEED = 0xC5A1
RAW_PARSE_COUNT = 1200
WRITE_SEED = 0xC5A2
WRITE_COUNT = 800
VALID_ROUNDTRIP_SEED = 0xC5A3
VALID_ROUNDTRIP_COUNT = 300
MALFORMED_SEED = 0xC5A4
MALFORMED_COUNT = 400


def _random_supported_dialect(rng: random.Random) -> DialectSpec:
    delimiters = [
        ",",
        ";",
        "|",
        "\t",
        " ",
        ":",
        "\u00e9",
        "\U0001f600",
        "\\",
        '"',
        "\x00",
    ]
    quotes = ['"', "'", "|", "\U0001f600", "\\", "\x00", ";", ","]
    escapes = ["\\", "|", "!", "\U0001f600", '"', ",", "\x00"]
    terminators = ["\r\n", "\n", "\r", "|", "", "XYZ", "\U0001f600", ","]
    delimiter = rng.choice(delimiters)
    has_quotechar = rng.random() < 0.85
    quotechar = rng.choice(quotes + [delimiter]) if has_quotechar else ""
    has_escapechar = rng.random() < 0.5
    escapechar = rng.choice(escapes + [delimiter, quotechar]) if has_escapechar else ""
    quoting = rng.choice([0, 1, 3])
    if not has_quotechar and rng.random() < 0.85:
        quoting = 3
    return DialectSpec(
        delimiter=delimiter,
        quotechar=quotechar,
        has_quotechar=has_quotechar,
        escapechar=escapechar,
        has_escapechar=has_escapechar,
        doublequote=rng.random() < 0.75,
        skipinitialspace=rng.random() < 0.35,
        lineterminator=rng.choice(terminators),
        quoting=quoting,
        strict=rng.random() < 0.4,
        field_size_limit=rng.choice([0, 1, 2, 3, 5, 10, 131072]),
    )


def _alphabet_for(dialect: DialectSpec) -> list[str]:
    characters = [
        ",",
        ";",
        "|",
        "\t",
        " ",
        ":",
        '"',
        "'",
        "\\",
        "\n",
        "\r",
        "a",
        "b",
        "0",
        "\x00",
        "\u00e9",
        "\U0001f600",
        "\u0301",
    ]
    for value in (
        dialect.delimiter,
        dialect.quotechar,
        dialect.escapechar,
        dialect.lineterminator,
    ):
        if value:
            characters.extend(list(value))
    return list(dict.fromkeys(characters))


def _random_rows(rng: random.Random, dialect: DialectSpec) -> list[list[str]]:
    alphabet = _alphabet_for(dialect)
    rows: list[list[str]] = []
    for _ in range(rng.randint(0, 4)):
        row: list[str] = []
        for _ in range(rng.randint(0, 4)):
            if rng.random() < 0.25:
                row.append("")
            else:
                row.append("".join(rng.choice(alphabet) for _ in range(rng.randint(0, 8))))
        rows.append(row)
    return rows


def test_randomized_parse_differential(csv_cli_binary: Path) -> None:
    rng = random.Random(RAW_PARSE_SEED)
    frames: list[bytes] = []
    metadata: list[tuple[int, DialectSpec, str]] = []
    for index in range(RAW_PARSE_COUNT):
        dialect = _random_supported_dialect(rng)
        alphabet = _alphabet_for(dialect)
        text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 36)))
        frames.append(request_frame("parse", dialect, text=text))
        metadata.append((index, dialect, text))
    ops = ["parse"] * RAW_PARSE_COUNT
    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    for (index, dialect, text), native_outcome, oracle_outcome in zip(
        metadata, native, oracle, strict=True
    ):
        context = (
            f"random-parse seed={RAW_PARSE_SEED:#x} case={index} "
            f"dialect={dialect_to_dict(dialect)!r} text={text!r}"
        )
        assert_equivalent(native_outcome, oracle_outcome, "parse", context=context)


def test_randomized_write_differential(csv_cli_binary: Path) -> None:
    rng = random.Random(WRITE_SEED)
    frames: list[bytes] = []
    metadata: list[tuple[int, DialectSpec, list[list[str]]]] = []
    for index in range(WRITE_COUNT):
        dialect = _random_supported_dialect(rng)
        rows = _random_rows(rng, dialect)
        frames.append(request_frame("write", dialect, rows=rows))
        metadata.append((index, dialect, rows))
    ops = ["write"] * WRITE_COUNT
    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    for (index, dialect, rows), native_outcome, oracle_outcome in zip(
        metadata, native, oracle, strict=True
    ):
        context = (
            f"random-write seed={WRITE_SEED:#x} case={index} "
            f"dialect={dialect_to_dict(dialect)!r} rows={rows!r}"
        )
        assert_equivalent(native_outcome, oracle_outcome, "write", context=context)


def _valid_roundtrip_dialect(rng: random.Random) -> DialectSpec:
    delimiter = rng.choice([",", ";", "|", "\t", " ", ":"])
    quotechar = rng.choice(['"', "'", "\u00ab", "#"])
    has_quotechar = rng.random() < 0.9
    quoting = rng.choice([0, 1, 3])
    if not has_quotechar:
        quoting = 3
    has_escapechar = rng.random() < 0.5
    escape_options = [
        value for value in ("\\", "|", "!", "~") if value not in (delimiter, quotechar)
    ]
    escapechar = rng.choice(escape_options) if has_escapechar else ""
    return DialectSpec(
        delimiter=delimiter,
        quotechar=quotechar if has_quotechar else "",
        has_quotechar=has_quotechar,
        escapechar=escapechar,
        has_escapechar=has_escapechar,
        doublequote=rng.random() < 0.75,
        skipinitialspace=rng.random() < 0.35,
        lineterminator=rng.choice(["\r\n", "\n", "\r"]),
        quoting=quoting,
        strict=rng.random() < 0.4,
        field_size_limit=131072,
    )


def _valid_roundtrip_rows(rng: random.Random, dialect: DialectSpec) -> list[list[str]]:
    safe_chars = ["a", "b", "0", "\u00e9", "\U0001f600", "e\u0301"]
    rows: list[list[str]] = []
    for _ in range(rng.randint(0, 4)):
        row: list[str] = []
        for _ in range(rng.randint(0, 4)):
            row.append("".join(rng.choice(safe_chars) for _ in range(rng.randint(0, 5))))
        rows.append(row)
    if dialect.quoting == 3:
        if dialect.delimiter == " " and dialect.skipinitialspace:
            rows = [[field if field else "x" for field in row] for row in rows]
        rows = [row if row != [""] else ["x"] for row in rows]
    return rows


def test_randomized_valid_roundtrip_differential(csv_cli_binary: Path) -> None:
    rng = random.Random(VALID_ROUNDTRIP_SEED)
    dialects: list[DialectSpec] = []
    row_sets: list[list[list[str]]] = []
    for _ in range(VALID_ROUNDTRIP_COUNT):
        dialect = _valid_roundtrip_dialect(rng)
        rows = _valid_roundtrip_rows(rng, dialect)
        dialects.append(dialect)
        row_sets.append(rows)

    write_frames = [
        request_frame("write", dialect, rows=rows)
        for dialect, rows in zip(dialects, row_sets, strict=True)
    ]
    write_ops = ["write"] * VALID_ROUNDTRIP_COUNT
    native_write = native_outcomes(csv_cli_binary, write_frames, write_ops)
    oracle_write = oracle_outcomes(write_frames, write_ops)
    texts: list[str] = []
    for index, (dialect, rows, native_outcome, oracle_outcome) in enumerate(
        zip(dialects, row_sets, native_write, oracle_write, strict=True)
    ):
        context = (
            f"valid-roundtrip-write seed={VALID_ROUNDTRIP_SEED:#x} case={index} "
            f"dialect={dialect_to_dict(dialect)!r} rows={rows!r}"
        )
        assert_equivalent(native_outcome, oracle_outcome, "write", context=context)
        assert native_outcome.ok and oracle_outcome.ok, (
            f"{context}: guaranteed-valid write rejected: native={native_outcome}; "
            f"oracle={oracle_outcome}"
        )
        texts.append(oracle_outcome.value)

    parse_frames = [
        request_frame("parse", dialect, text=text)
        for dialect, text in zip(dialects, texts, strict=True)
    ]
    parse_ops = ["parse"] * VALID_ROUNDTRIP_COUNT
    native_parse = native_outcomes(csv_cli_binary, parse_frames, parse_ops)
    oracle_parse = oracle_outcomes(parse_frames, parse_ops)
    for index, (dialect, rows, text, native_outcome, oracle_outcome) in enumerate(
        zip(dialects, row_sets, texts, native_parse, oracle_parse, strict=True)
    ):
        context = (
            f"valid-roundtrip-parse seed={VALID_ROUNDTRIP_SEED:#x} case={index} "
            f"dialect={dialect_to_dict(dialect)!r} text={text!r}"
        )
        assert_equivalent(native_outcome, oracle_outcome, "parse", context=context)
        assert native_outcome.ok and oracle_outcome.ok, (
            f"{context}: guaranteed-valid parse rejected: native={native_outcome}; "
            f"oracle={oracle_outcome}"
        )
        assert oracle_outcome.value == rows, (
            f"{context}: oracle round-trip property failed: {oracle_outcome.value!r} != {rows!r}"
        )
        assert native_outcome.value == rows, (
            f"{context}: native round-trip property failed: {native_outcome.value!r} != {rows!r}"
        )


def test_randomized_malformed_differential(csv_cli_binary: Path) -> None:
    rng = random.Random(MALFORMED_SEED)
    frames: list[bytes] = []
    metadata: list[tuple[int, DialectSpec, str, str]] = []
    for index in range(MALFORMED_COUNT):
        delimiter = rng.choice([",", ";", "|"])
        quotechar = rng.choice(['"', "'"])
        dialect = DialectSpec(
            delimiter=delimiter,
            quotechar=quotechar,
            strict=True,
            field_size_limit=rng.choice([1, 2, 3, 4, 8, 16]),
        )
        kind = index % 3
        lead = rng.choice(["", f"a{delimiter}", "\n", f"a{delimiter}b{delimiter}", delimiter])
        middle = "".join(
            rng.choice(["x", "y", "z", "1", "\u00e9", "\U0001f600"])
            for _ in range(rng.randint(0, 3))
        )
        if kind == 0:
            text = f"{lead}{quotechar}{middle}"
            kind_name = "unterminated-quote"
        elif kind == 1:
            bad = rng.choice(["x", "y", "!", "?", "\u00e9"])
            text = f"{lead}{quotechar}{middle}{quotechar}{bad}\n"
            kind_name = "bad-after-quote"
        else:
            limit = dialect.field_size_limit
            field = "a" * (limit + 1)
            text = f"{field}\n"
            kind_name = "field-limit-exceeded"
        frames.append(request_frame("parse", dialect, text=text))
        metadata.append((index, dialect, text, kind_name))
    ops = ["parse"] * MALFORMED_COUNT
    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    for (index, dialect, text, kind_name), native_outcome, oracle_outcome in zip(
        metadata, native, oracle, strict=True
    ):
        context = (
            f"malformed seed={MALFORMED_SEED:#x} case={index} kind={kind_name} "
            f"dialect={dialect_to_dict(dialect)!r} text={text!r}"
        )
        assert not oracle_outcome.ok, f"{context}: generated malformed input accepted by oracle"
        assert not native_outcome.ok, f"{context}: generated malformed input accepted by native"
        assert_equivalent(native_outcome, oracle_outcome, "parse", context=context)
