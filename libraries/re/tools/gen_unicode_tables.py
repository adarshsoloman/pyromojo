#!/usr/bin/env python3
"""Generate compact Unicode lookup tables for mojo_re.

Development-time generator. Run with the pinned CPython 3.12.3 oracle:

    /usr/bin/python3.12 libraries/re/tools/gen_unicode_tables.py \
        libraries/re/mojo/mojo_re/unicode_tables.mojo

The generated tables are derived from the Unicode 15.0.0 database exposed by
CPython 3.12.3 / the Python standard library (PSF-2.0 for CPython; Unicode
Character Database data is distributed under the Unicode License). This
script is not a runtime dependency of mojo_re.
"""

from __future__ import annotations

import _sre
import sys
import unicodedata
from pathlib import Path
from re import _casefix


def ranges(pred) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    start: int | None = None
    for cp in range(0x110000):
        ok = False if 0xD800 <= cp <= 0xDFFF else bool(pred(cp))
        if ok and start is None:
            start = cp
        elif not ok and start is not None:
            out.append((start, cp - 1))
            start = None
    if start is not None:
        out.append((start, 0x10FFFF))
    return out


def flatten_ranges(rs: list[tuple[int, int]]) -> list[int]:
    out: list[int] = []
    for lo, hi in rs:
        out.extend((lo, hi))
    return out


def lower_pairs() -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    pairs: list[tuple[int, int]] = []
    for cp in range(0x110000):
        if 0xD800 <= cp <= 0xDFFF:
            continue
        lo = _sre.unicode_tolower(cp)
        if lo != cp:
            pairs.append((cp, lo))
    pre = sorted((lo, cp) for cp, lo in pairs)
    return pairs, pre


def extra_pairs() -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    fwd: list[tuple[int, int]] = []
    inv: list[tuple[int, int]] = []
    for key, values in _casefix._EXTRA_CASES.items():
        for value in values:
            fwd.append((key, value))
            inv.append((value, key))
    return sorted(fwd), sorted(inv)


def emit_table(name: str, values: list[int]) -> str:
    lines = [f"comptime {name}: StaticTuple[Int, {len(values)}] = StaticTuple[Int, {len(values)}]("]
    for i in range(0, len(values), 16):
        chunk = values[i : i + 16]
        lines.append("    " + ", ".join(str(v) for v in chunk) + ",")
    lines.append(")")
    return "\n".join(lines)


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        version = ".".join(map(str, sys.version_info[:3]))
        raise SystemExit("mojo_re Unicode table generator requires CPython 3.12.3, got " + version)
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("unicode_tables.mojo")
    word = flatten_ranges(ranges(lambda c: chr(c).isalnum() or c == 0x5F))
    digit = flatten_ranges(ranges(lambda c: chr(c).isdecimal()))
    space = flatten_ranges(ranges(lambda c: chr(c).isspace()))
    linebreak = flatten_ranges(
        ranges(lambda c: chr(c) in "\n\x0b\x0c\r\x1c\x1d\x1e\x85\u2028\u2029")
    )
    lower, preimage = lower_pairs()
    extra_fwd, extra_inv = extra_pairs()
    xid_start = flatten_ranges(ranges(lambda c: chr(c).isidentifier()))
    xid_continue = flatten_ranges(ranges(lambda c: ("a" + chr(c)).isidentifier()))

    parts = [
        '"""Generated Unicode tables for mojo_re. Do not edit by hand."""',
        "",
        "from std.utils import StaticTuple",
        "",
        f'comptime UNICODE_VERSION: String = "{unicodedata.unidata_version}"',
        (
            "comptime CPYTHON_ORACLE_VERSION: String = "
            f'"{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}"'
        ),
        (
            "comptime TABLE_SOURCE: String = "
            '"CPython 3.12.3 unicodedata / _sre simple-tolower / re._casefix"'
        ),
        "",
        "# Flattened inclusive [lo, hi] ranges (pairs) sorted ascending.",
        emit_table("WORD_RANGES", word),
        emit_table("DIGIT_RANGES", digit),
        emit_table("SPACE_RANGES", space),
        emit_table("LINEBREAK_RANGES", linebreak),
        "",
        "# Sorted (codepoint, simple_lower) pairs where simple_lower(cp) != cp.",
        emit_table("LOWER_PAIRS", [v for pair in lower for v in pair]),
        "# Sorted (simple_lower, source) pairs; preimage table for case-insensitive classes.",
        emit_table("PREIMAGE_PAIRS", [v for pair in preimage for v in pair]),
        "# CPython _casefix extra-case pairs.",
        emit_table("EXTRA_FWD_PAIRS", [v for pair in extra_fwd for v in pair]),
        emit_table("EXTRA_INV_PAIRS", [v for pair in extra_inv for v in pair]),
        "",
        "# Python str.isidentifier() single-character ranges.",
        emit_table("XID_START_RANGES", xid_start),
        emit_table("XID_CONTINUE_RANGES", xid_continue),
        "",
    ]
    out_path.write_text("\n".join(parts), encoding="utf-8")
    print(
        f"wrote {out_path} (Unicode {unicodedata.unidata_version}): "
        f"word={len(word) // 2}, digit={len(digit) // 2}, space={len(space) // 2}, "
        f"lower={len(lower)}, extras={len(extra_fwd)}, xid_start={len(xid_start) // 2}, "
        f"xid_continue={len(xid_continue) // 2}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
