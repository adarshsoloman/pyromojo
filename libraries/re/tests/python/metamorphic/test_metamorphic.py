"""Independent metamorphic properties for mojo_re Phase 3.

Properties are checked against the native Mojo CLI. They do not call the
CPython oracle for their expectations; where regex semantics are subtle the
property domain is restricted explicitly below.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from differential.re_diff_support import run_mojo_cases

REQ_COUNTER = 0


def _case(
    operation: str,
    *,
    api: str = "pattern",
    pattern: str = "",
    flags: int = 0,
    string: str = "",
    pos: int = 0,
    endpos: int = -1,
    maxsplit: int = 0,
    count: int = 0,
    repl: str = "",
) -> dict[str, Any]:
    global REQ_COUNTER
    REQ_COUNTER += 1
    return {
        "id": f"meta_{REQ_COUNTER:05d}",
        "operation": operation,
        "api": api,
        "pattern": pattern,
        "flags": flags,
        "string": string,
        "pos": pos,
        "endpos": endpos,
        "maxsplit": maxsplit,
        "count": count,
        "repl": repl,
        "group_index": 1,
    }


def _values(responses: list[tuple[int, str]]) -> list[Any]:
    values = []
    for status, payload in responses:
        if status != 0:
            raise AssertionError(f"unexpected Mojo error: {payload}")
        values.append(json.loads(payload))
    return values


def _run(cli: Path, cases: list[dict[str, Any]]) -> list[Any]:
    return _values(run_mojo_cases(cli, cases))


def run_metamorphic_suite(cli: Path) -> dict[str, Any]:
    checks = 0
    operations = 0
    failures: list[dict[str, Any]] = []

    def fail(property_name: str, detail: dict[str, Any]) -> None:
        failures.append({"property": property_name, **detail})

    # 1. Literal escape identity: escape(s) fullmatches s.
    escape_strings = [
        "",
        "abc",
        "a.b c",
        "a\nb\tc",
        "()[]{}?*+-|^$\\.&~#",
        "é😀 α",
        "a\x00b",
        "İıſKk ßẞ",
        "  leading",
        "trailing  ",
        "a\\b",
        "quote\"and'single",
        "line1\nline2",
        "::--,,;;",
        "\\",
        "[]",
        "Ångström",
    ]
    escaped_values = _run(
        cli,
        [_case("escape", api="top_level", pattern=text) for text in escape_strings],
    )
    operations += len(escape_strings)
    full_cases = []
    for text, escaped in zip(escape_strings, escaped_values, strict=True):
        full_cases.append(_case("fullmatch", pattern=escaped, string=text))
    full_results = _run(cli, full_cases)
    operations += len(full_cases)
    for text, escaped, result in zip(escape_strings, escaped_values, full_results, strict=True):
        checks += 1
        if result is None:
            fail(
                "literal_escape_identity",
                {"string": text, "escaped": escaped, "result": result},
            )
            continue
        expected_length = len(text)
        if result["span"] != [0, expected_length] or result["group"] != text:
            fail(
                "literal_escape_identity",
                {
                    "string": text,
                    "escaped": escaped,
                    "expected_span": [0, expected_length],
                    "result": result,
                },
            )
        if len(result["group"]) != result["span"][1] - result["span"][0]:
            fail(
                "match_span_text_length",
                {"string": text, "pattern": escaped, "result": result},
            )

    # 2. finditer / findall consistency according to documented shape.
    consistency_patterns = [
        "",
        "a+",
        "(a)",
        "(a)(b)?",
        "(a)(b)(c)?",
        "(?:a|b)",
        "(a)|(b)",
        "(?P<x>a)?",
        "\\d+",
        "\\w+",
        "\\b",
        "x*",
        "|a",
        "a*?",
        "^a",
        "$",
        "(?i)a",
        "é+",
        "(?=(a))a",
        "(?<=a)b",
    ]
    consistency_inputs = [
        "",
        "a",
        "ab",
        "aaab",
        "ab ab",
        "123abc",
        "aé😀α",
        "word word",
        "a\nb",
        "xaaax",
    ]
    pair_cases: list[dict[str, Any]] = []
    pair_meta: list[tuple[str, str]] = []
    for pattern in consistency_patterns:
        for text in consistency_inputs:
            pair_meta.append((pattern, text))
            pair_cases.append(_case("finditer", pattern=pattern, string=text))
            pair_cases.append(_case("findall", pattern=pattern, string=text))
    pair_values = _run(cli, pair_cases)
    operations += len(pair_cases)
    for index, (pattern, text) in enumerate(pair_meta):
        matches = pair_values[index * 2]
        rows = pair_values[index * 2 + 1]
        checks += 1
        if len(matches) == 0:
            expected_rows: list[list[str]] = []
        else:
            group_count = len(matches[0]["groups"])
            if group_count == 0:
                expected_rows = [[m["group"]] for m in matches]
            else:
                expected_rows = [[("" if g is None else g) for g in m["groups"]] for m in matches]
        if rows != expected_rows:
            fail(
                "finditer_findall_consistency",
                {
                    "pattern": pattern,
                    "string": text,
                    "expected_rows": expected_rows,
                    "actual_rows": rows,
                },
            )

    # 3. Match/fullmatch/search span and region invariants.
    span_cases_specs = [
        ("", "abc", 0, -1),
        ("", "abc", 2, 2),
        ("", "abc", 2, 1),
        ("", "abc", 5, 10),
        ("a+", "baaa", 1, -1),
        ("a+", "baaa", 1, 3),
        ("a+", "baaa", 2, 2),
        ("a*", "baaa", 1, 4),
        ("^a", "abc", 0, -1),
        ("^a", "abc", 1, -1),
        ("a$", "a\n", 0, -1),
        ("\\bword\\b", "a word b", 0, -1),
        ("\\b", "abc", 1, 2),
        ("(a)(b)?", "a", 0, -1),
        ("(?P<x>a+)", "baa", 1, -1),
        ("(?<=a)b", "ab", 0, -1),
        ("é+", "aéé😀", 0, -1),
        ("(?m)^b$", "a\nb\nc", 0, -1),
    ]
    span_cases: list[dict[str, Any]] = []
    span_meta: list[tuple[str, str, int, int]] = []
    for pattern, text, pos, endpos in span_cases_specs:
        length = len(text)
        p = max(0, min(pos, length))
        e = length if endpos == -1 else max(0, min(endpos, length))
        span_meta.append((pattern, text, p, e))
        for op in ("search", "match", "fullmatch"):
            span_cases.append(_case(op, pattern=pattern, string=text, pos=pos, endpos=endpos))
    span_values = _run(cli, span_cases)
    operations += len(span_cases)
    for index, (pattern, text, p, e) in enumerate(span_meta):
        search, match, full = (
            span_values[index * 3],
            span_values[index * 3 + 1],
            span_values[index * 3 + 2],
        )
        checks += 1
        if e < p:
            if search is not None or match is not None or full is not None:
                fail(
                    "empty_region_no_match",
                    {
                        "pattern": pattern,
                        "string": text,
                        "pos": p,
                        "endpos": e,
                        "results": [search, match, full],
                    },
                )
            continue
        if match is not None:
            if match["span"][0] != p:
                fail(
                    "match_starts_at_pos",
                    {"pattern": pattern, "pos": p, "match": match},
                )
            if not (p <= match["span"][1] <= e):
                fail(
                    "match_end_within_region",
                    {"pattern": pattern, "pos": p, "endpos": e, "match": match},
                )
        if full is not None and full["span"] != [p, e]:
            fail(
                "fullmatch_consumes_region",
                {
                    "pattern": pattern,
                    "pos": p,
                    "endpos": e,
                    "fullmatch": full,
                },
            )
        for op_name, record in (
            ("search", search),
            ("match", match),
            ("fullmatch", full),
        ):
            if record is None:
                continue
            start, end = record["span"]
            checks += 1
            if not (p <= start <= end <= e):
                fail(
                    "successful_span_within_region",
                    {
                        "operation": op_name,
                        "pattern": pattern,
                        "pos": p,
                        "endpos": e,
                        "record": record,
                    },
                )
            checks += 1
            if record["group"] != text[start:end]:
                fail(
                    "group_text_matches_span",
                    {
                        "operation": op_name,
                        "pattern": pattern,
                        "string": text,
                        "record": record,
                    },
                )

    # 4. Substitution properties.
    no_match_cases = [
        ("z", "abc"),
        ("x+", "aaa"),
        ("\\d", "abc"),
        ("z", ""),
        ("(?i)z", "ABC"),
    ]
    sub_req: list[dict[str, Any]] = []
    for pattern, text in no_match_cases:
        sub_req.append(_case("sub", pattern=pattern, repl="Y", string=text))
        sub_req.append(_case("subn", pattern=pattern, repl="Y", string=text))
    sub_vals = _run(cli, sub_req)
    operations += len(sub_req)
    for index, (pattern, text) in enumerate(no_match_cases):
        out = sub_vals[index * 2]
        outn = sub_vals[index * 2 + 1]
        checks += 2
        if out != text or outn != [text, 0]:
            fail(
                "no_match_substitution_preserves_input",
                {"pattern": pattern, "string": text, "sub": out, "subn": outn},
            )

    identity_patterns = ["a+", "[a-z]+", "a*", "", "\\d+", "(ab|a)+", "[^ ]+"]
    identity_inputs = ["", "aaa", "abc def", "123 456", "abab", "x"]
    identity_req: list[dict[str, Any]] = []
    identity_meta: list[tuple[str, str]] = []
    for pattern in identity_patterns:
        for text in identity_inputs:
            identity_meta.append((pattern, text))
            identity_req.append(_case("sub", pattern=pattern, repl=r"\g<0>", string=text))
            identity_req.append(_case("subn", pattern=pattern, repl=r"\g<0>", string=text))
            identity_req.append(_case("finditer", pattern=pattern, string=text))
    identity_vals = _run(cli, identity_req)
    operations += len(identity_req)
    for index, (pattern, text) in enumerate(identity_meta):
        out = identity_vals[index * 3]
        outn = identity_vals[index * 3 + 1]
        matches = identity_vals[index * 3 + 2]
        checks += 2
        if out != text or outn[0] != text:
            fail(
                "identity_substitution_preserves_text",
                {"pattern": pattern, "string": text, "sub": out, "subn": outn},
            )
        if outn[1] != len(matches):
            fail(
                "substitution_count_matches_finditer",
                {
                    "pattern": pattern,
                    "string": text,
                    "count": outn[1],
                    "finditer_matches": len(matches),
                },
            )

    count_req = [
        _case("subn", pattern="a", repl="X", string="banana", count=c) for c in (0, 1, 2, 3, 5, -1)
    ]
    count_vals = _run(cli, count_req)
    operations += len(count_req)
    expected_subs = {
        0: ("bXnXnX", 3),
        1: ("bXnan a".replace(" ", ""), 1),
        2: ("bXnXna", 2),
        3: ("bXnXnX", 3),
        5: ("bXnXnX", 3),
        -1: ("banana", 0),
    }
    for count_value, result in zip((0, 1, 2, 3, 5, -1), count_vals, strict=True):
        checks += 1
        if result != list(expected_subs[count_value]):
            fail(
                "substitution_count_semantics",
                {
                    "count": count_value,
                    "expected": list(expected_subs[count_value]),
                    "actual": result,
                },
            )

    empty_req = [
        _case("sub", pattern="x*", repl="-", string="ab"),
        _case("subn", pattern="x*", repl="-", string="ab"),
    ]
    empty_vals = _run(cli, empty_req)
    operations += len(empty_req)
    checks += 1
    if empty_vals[0] != "-a-b-" or empty_vals[1] != ["-a-b-", 3]:
        fail(
            "empty_match_substitution_progression",
            {"sub": empty_vals[0], "subn": empty_vals[1]},
        )

    # 5. Split properties.
    delimiters = [",", "::", "-", ";"]
    split_strings = [
        "",
        "a",
        "a,b,c",
        ",a,,b,",
        "x::y::z",
        "a-b-c",
        "no delimiters",
        ";;;",
    ]
    split_req: list[dict[str, Any]] = []
    split_meta: list[tuple[str, str, int]] = []
    for delim in delimiters:
        for text in split_strings:
            for maxsplit in (0, 1, 2, -1):
                split_meta.append((delim, text, maxsplit))
                split_req.append(_case("split", pattern=delim, string=text, maxsplit=maxsplit))
    split_vals = _run(cli, split_req)
    operations += len(split_req)
    for (delim, text, maxsplit), parts in zip(split_meta, split_vals, strict=True):
        checks += 1
        if delim.join(parts) != text:
            fail(
                "literal_split_reconstruction",
                {
                    "delimiter": delim,
                    "string": text,
                    "maxsplit": maxsplit,
                    "parts": parts,
                },
            )
    split_repeat_request = []
    for pattern, text, maxsplit in [
        (",", "a,b,c", 0),
        ("(a)(b)?", "a ab", 0),
        ("x*", "ab", 0),
        ("", "ab", 0),
        ("(a)|(b)", "ab", 0),
    ]:
        split_repeat_request.append(_case("split", pattern=pattern, string=text, maxsplit=maxsplit))
        split_repeat_request.append(_case("split", pattern=pattern, string=text, maxsplit=maxsplit))
    repeat_vals = _run(cli, split_repeat_request)
    operations += len(split_repeat_request)
    for index in range(0, len(repeat_vals), 2):
        checks += 1
        if repeat_vals[index] != repeat_vals[index + 1]:
            fail(
                "split_determinism",
                {"first": repeat_vals[index], "second": repeat_vals[index + 1]},
            )

    # 6. Pattern recompilation/reuse determinism.
    reuse_patterns = [
        "a+",
        "(?P<x>a+)(b)?",
        "(?i)[a-z]+",
        "(?m)^b",
        "(?<=a)b",
        "\\d+",
        "(a)(b)?",
        "",
    ]
    reuse_inputs = ["", "a", "aaab", "a\nb", "ab", "123", "é"]
    reuse_req: list[dict[str, Any]] = []
    reuse_meta: list[tuple[str, str]] = []
    for pattern in reuse_patterns:
        for text in reuse_inputs:
            reuse_meta.append((pattern, text))
            reuse_req.append(_case("search", pattern=pattern, string=text))
            reuse_req.append(_case("search", pattern=pattern, string=text))
            reuse_req.append(_case("finditer", pattern=pattern, string=text))
            reuse_req.append(_case("finditer", pattern=pattern, string=text))
    reuse_vals = _run(cli, reuse_req)
    operations += len(reuse_req)
    for index, (pattern, text) in enumerate(reuse_meta):
        base = index * 4
        checks += 2
        if reuse_vals[base] != reuse_vals[base + 1]:
            fail(
                "search_repeat_determinism",
                {
                    "pattern": pattern,
                    "string": text,
                    "first": reuse_vals[base],
                    "second": reuse_vals[base + 1],
                },
            )
        if reuse_vals[base + 2] != reuse_vals[base + 3]:
            fail(
                "finditer_repeat_determinism",
                {
                    "pattern": pattern,
                    "string": text,
                    "first": reuse_vals[base + 2],
                    "second": reuse_vals[base + 3],
                },
            )
    compile_req = []
    for pattern in reuse_patterns:
        compile_req.append(_case("compile", pattern=pattern, flags=2))
        compile_req.append(_case("compile", pattern=pattern, flags=2))
    compile_vals = _run(cli, compile_req)
    operations += len(compile_req)
    for index in range(0, len(compile_vals), 2):
        checks += 1
        if compile_vals[index] != compile_vals[index + 1]:
            fail(
                "compile_metadata_determinism",
                {"first": compile_vals[index], "second": compile_vals[index + 1]},
            )

    # 7. Unicode properties.
    unicode_repeat_req: list[dict[str, Any]] = []
    unicode_patterns = ["\\w+", "\\d+", "\\s+", "(?i)[a-z]+", "[^a-z]+"]
    unicode_texts = ["aé٢ \u2028", "İıſKk", "😀é", ""]
    for pattern in unicode_patterns:
        for text in unicode_texts:
            unicode_repeat_req.append(_case("finditer", pattern=pattern, string=text))
            unicode_repeat_req.append(_case("finditer", pattern=pattern, string=text))
    uni_vals = _run(cli, unicode_repeat_req)
    operations += len(unicode_repeat_req)
    for index in range(0, len(uni_vals), 2):
        checks += 1
        if uni_vals[index] != uni_vals[index + 1]:
            fail("unicode_determinism", {"first": uni_vals[index], "second": uni_vals[index + 1]})

    non_ascii = ["é", "α", "٢", "\u2028", "ſ", "İ", "😀", "ß"]
    ascii_req: list[dict[str, Any]] = []
    ascii_meta: list[tuple[str, str, str]] = []
    for char in non_ascii:
        for category in ["\\w", "\\d", "\\s"]:
            ascii_meta.append((char, category, "unicode"))
            ascii_req.append(_case("fullmatch", pattern=category, string=char))
            ascii_req.append(_case("fullmatch", pattern="(?a)" + category, string=char))
    ascii_vals = _run(cli, ascii_req)
    operations += len(ascii_req)
    for index, (char, category, _) in enumerate(ascii_meta):
        unicode_match = ascii_vals[index * 2]
        ascii_match = ascii_vals[index * 2 + 1]
        checks += 1
        if unicode_match is not None and ascii_match is not None:
            fail(
                "ascii_mode_does_not_inherit_unicode_class",
                {
                    "char": char,
                    "category": category,
                    "unicode": unicode_match,
                    "ascii": ascii_match,
                },
            )
    ascii_positive_req = [
        _case("fullmatch", pattern="(?a)\\w+", string="abc_123"),
        _case("fullmatch", pattern="(?a)\\d+", string="0123456789"),
        _case("fullmatch", pattern="(?a)\\s+", string=" \t\n\r\x0b\x0c"),
        _case("fullmatch", pattern="(?a)\\w", string="é"),
        _case("fullmatch", pattern="(?a)\\d", string="٢"),
        _case("fullmatch", pattern="(?a)\\s", string="\u2028"),
    ]
    ascii_pos_vals = _run(cli, ascii_positive_req)
    operations += len(ascii_positive_req)
    expected_non_null = [True, True, True, False, False, False]
    for index, expected in enumerate(expected_non_null):
        checks += 1
        if (ascii_pos_vals[index] is not None) != expected:
            fail(
                "ascii_mode_ascii_behavior",
                {"index": index, "expected_match": expected, "actual": ascii_pos_vals[index]},
            )

    casefold_pairs = [
        ("a", "A"),
        ("k", "K"),
        ("s", "ſ"),
        ("i", "İ"),
        ("i", "ı"),
        ("ß", "ẞ"),
        ("σ", "Σ"),
        ("α", "Α"),
    ]
    fold_req: list[dict[str, Any]] = []
    fold_meta: list[tuple[str, str, int]] = []
    for left, right in casefold_pairs:
        fold_meta.append((left, right, 0))
        fold_req.append(_case("fullmatch", pattern=f"(?i){left}", string=right))
        fold_req.append(_case("fullmatch", pattern=f"(?i){right}", string=left))
    fold_vals = _run(cli, fold_req)
    operations += len(fold_req)
    for index, (left, right, _) in enumerate(fold_meta):
        checks += 2
        if fold_vals[index * 2] is None:
            fail("casefold_symmetry", {"pattern": left, "string": right})
        if fold_vals[index * 2 + 1] is None:
            fail("casefold_symmetry", {"pattern": right, "string": left})

    boundary_word_chars = ["a", "é", "α", "٢", "_"]
    boundary_nonword_chars = ["-", " ", "😀", "\n"]
    boundary_req: list[dict[str, Any]] = []
    boundary_meta: list[tuple[str, bool]] = []
    for char in boundary_word_chars + boundary_nonword_chars:
        is_word = char in boundary_word_chars
        boundary_meta.append((char, is_word))
        boundary_req.append(_case("finditer", pattern="\\b", string=char))
    boundary_vals = _run(cli, boundary_req)
    operations += len(boundary_req)
    for (char, is_word), matches in zip(boundary_meta, boundary_vals, strict=True):
        checks += 1
        spans = [m["span"] for m in matches]
        expected_spans = [[0, 0], [1, 1]] if is_word else []
        if spans != expected_spans:
            fail(
                "unicode_word_boundary",
                {
                    "char": char,
                    "is_word": is_word,
                    "expected_spans": expected_spans,
                    "actual_spans": spans,
                },
            )
    ascii_boundary_req = [
        _case("finditer", pattern="(?a)\\b", string="é"),
        _case("finditer", pattern="(?a)\\b", string="a"),
    ]
    ascii_boundary_vals = _run(cli, ascii_boundary_req)
    operations += len(ascii_boundary_req)
    checks += 2
    if [m["span"] for m in ascii_boundary_vals[0]] != []:
        fail("ascii_boundary_nonword", {"actual": ascii_boundary_vals[0]})
    if [m["span"] for m in ascii_boundary_vals[1]] != [[0, 0], [1, 1]]:
        fail("ascii_boundary_word", {"actual": ascii_boundary_vals[1]})

    return {
        "suite": "metamorphic",
        "properties": 7,
        "operations": operations,
        "checks": checks,
        "passed": checks - len(failures),
        "failed": len(failures),
        "failures": failures[:50],
        "failure_count": len(failures),
    }


def test_metamorphic_properties(re_cli: Path) -> None:
    stats = run_metamorphic_suite(re_cli)
    assert stats["checks"] > 0
    assert stats["failed"] == 0, (
        f"{stats['failed']} metamorphic failures; first: {stats['failures'][:5]}"
    )
