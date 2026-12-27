"""Unicode matrix differential checks for mojo_re Phase 3.

Samples generated Unicode table range boundaries (start/end and adjacent
codepoints) for class predicates and checks all generated simple-lowercase and
CPython `_EXTRA_CASES` pairs for ignore-case literal matching. All expected
results are evaluated live under /usr/bin/python3.12.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from differential.re_diff_support import compare_cases

ROOT = Path(__file__).resolve().parents[5]
TABLE_PATH = ROOT / "libraries/re/mojo/mojo_re/unicode_tables.mojo"
REGEX_SPECIALS = set("\\.^$*+?{}[]|()")


def parse_int_table(name: str) -> list[int]:
    text = TABLE_PATH.read_text(encoding="utf-8")
    marker = f"comptime {name}:"
    start = text.index(marker)
    open_paren = text.index("(", start)
    close_paren = text.index(")", open_paren)
    body = text[open_paren + 1 : close_paren].replace(",", " ")
    return [int(token) for token in body.split()]


def table_pairs(name: str) -> list[tuple[int, int]]:
    flat = parse_int_table(name)
    return [(flat[index], flat[index + 1]) for index in range(0, len(flat), 2)]


def boundary_codepoints() -> list[int]:
    points: set[int] = set()
    for name in ("WORD_RANGES", "DIGIT_RANGES", "SPACE_RANGES"):
        for lo, hi in table_pairs(name):
            for cp in (lo - 1, lo, hi, hi + 1):
                if 0 <= cp <= 0x10FFFF and not (0xD800 <= cp <= 0xDFFF):
                    points.add(cp)
    for cp in (
        0x00,
        0x09,
        0x0A,
        0x0D,
        0x1C,
        0x20,
        0x30,
        0x41,
        0x5F,
        0x61,
        0x7F,
        0x85,
        0xB2,
        0x00E9,
        0x0301,
        0x03B1,
        0x0661,
        0x2028,
        0x1F600,
        0x10FFFF,
    ):
        points.add(cp)
    return sorted(points)


def build_unicode_matrix_cases() -> tuple[list[dict[str, Any]], dict[str, int]]:
    cases: list[dict[str, Any]] = []
    counter = 0

    def add(pattern: str, string: str, *, flags: int = 0) -> None:
        nonlocal counter
        counter += 1
        cases.append(
            {
                "id": f"unimatrix_{counter:06d}",
                "category": "differential_unicode",
                "operation": "fullmatch",
                "api": "pattern",
                "pattern": pattern,
                "flags": flags,
                "string": string,
                "pos": 0,
                "endpos": -1,
                "maxsplit": 0,
                "count": 0,
                "repl": "",
                "group_index": 1,
                "notes": "",
            }
        )

    points = boundary_codepoints()
    for cp in points:
        char = chr(cp)
        for pattern in ("\\w", "\\d", "\\s", "(?a)\\w", "(?a)\\d", "(?a)\\s"):
            add(pattern, char)

    skipped_literal_specials = 0
    pair_table_names = ("LOWER_PAIRS", "EXTRA_FWD_PAIRS")
    for table_name in pair_table_names:
        for left, right in table_pairs(table_name):
            left_char = chr(left)
            right_char = chr(right)
            if left_char in REGEX_SPECIALS or right_char in REGEX_SPECIALS:
                skipped_literal_specials += 1
                continue
            add(f"(?i){left_char}", right_char)
            add(f"(?i){right_char}", left_char)

    stats = {
        "boundary_codepoints": len(points),
        "lower_pairs": len(table_pairs("LOWER_PAIRS")),
        "extra_pairs": len(table_pairs("EXTRA_FWD_PAIRS")),
        "skipped_literal_specials": skipped_literal_specials,
    }
    return cases, stats


def run_unicode_matrix_suite(cli: Path) -> dict[str, Any]:
    cases, meta = build_unicode_matrix_cases()
    total, mismatches = compare_cases(cli, cases)
    return {
        "suite": "unicode_matrix",
        "cases": total,
        "passed": total - len(mismatches),
        "failed": len(mismatches),
        **meta,
        "mismatches": mismatches[:50],
        "mismatch_count": len(mismatches),
    }


def test_unicode_matrix(re_cli: Path) -> None:
    stats = run_unicode_matrix_suite(re_cli)
    assert stats["cases"] > 0
    assert stats["failed"] == 0, (
        f"{stats['failed']} unicode matrix mismatches; first: {stats['mismatches'][:5]}"
    )
