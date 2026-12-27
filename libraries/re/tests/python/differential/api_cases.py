"""Live CPython differential API validation cases for mojo_re Phase 3.

These cases are evaluated against both the Mojo CLI and a live CPython 3.12.3
subprocess. They deliberately exercise every public operation and API surface
(Pattern methods and top-level wrappers) beyond the golden corpus.
"""

from __future__ import annotations

from typing import Any

FLAG_IGNORECASE = 2
FLAG_MULTILINE = 8
FLAG_DOTALL = 16
FLAG_VERBOSE = 64
FLAG_ASCII = 256

EXPECTED_OPERATIONS = {
    "compile",
    "search",
    "match",
    "match_prefix",
    "fullmatch",
    "findall",
    "finditer",
    "split",
    "sub",
    "subn",
    "escape",
    "expand",
    "group_named",
    "group_index",
}


def build_api_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    counter = 0

    def add(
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
        group_index: int = 1,
        expected_error_override: str | None = None,
        expected_error_contains: str | None = None,
    ) -> None:
        nonlocal counter
        counter += 1
        case: dict[str, Any] = {
            "id": f"api_{counter:04d}",
            "category": "differential_api",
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
            "group_index": group_index,
            "notes": "",
        }
        if expected_error_override is not None:
            case["expected_error_override"] = expected_error_override
            case["notes"] = "documented v0.1.0 category/domain adaptation"
        if expected_error_contains is not None:
            case["expected_error_contains"] = expected_error_contains
        cases.append(case)

    # compile metadata (Pattern and top-level)
    compile_specs = [
        ("", 0),
        ("abc", 0),
        ("(a)(b)", 0),
        ("(?:a)(?P<x>b)", 0),
        ("(?P<z>a)(?P<a>c)", 0),
        ("(?P<α>a)", 0),
        ("(?i)abc", 0),
        ("(?m)^a$", 0),
        ("(?s).", 0),
        ("(?x) a b # c\n d", 0),
        ("(?i:ab)c", 0),
        ("(?a)\\w+", 0),
        ("a.b*", 0),
        ("a.b*", FLAG_IGNORECASE),
        ("a.b*", FLAG_MULTILINE | FLAG_DOTALL),
        ("a.b*", FLAG_VERBOSE),
        ("a.b*", FLAG_ASCII | FLAG_IGNORECASE),
        ("[a-z0-9_]+", 0),
        ("(?<=ab)c", 0),
        ("(?=(a))a", 0),
        ("(a)\\1", 0),
        ("(?P<x>a)(?P=x)", 0),
        ("a{2,4}?", 0),
        ("\\d\\D\\s\\S\\w\\W", 0),
        ("(?a)(?i)abc", 0),
    ]
    for index, (pattern, flags) in enumerate(compile_specs):
        add("compile", pattern=pattern, flags=flags)
        if index % 3 == 0:
            add("compile", api="top_level", pattern=pattern, flags=flags)
    for pattern in ["(", "a**", "[z-a]", "\\q", "(?<=a*)b", "(?P<x>a)(?P<x>b)"]:
        add("compile", pattern=pattern)
    for flags in [4, 288, -1]:
        add("compile", pattern="a", flags=flags)
    add(
        "compile",
        pattern="(?a-u:a)",
        expected_error_override="value: inline flags 'a' and 'u' cannot be turned off",
        expected_error_contains="cannot be turned off",
    )

    # search/match_prefix/fullmatch Pattern + top-level
    match_specs = [
        ("abc", "xabc", 0, 0, -1),
        ("abc", "ab", 0, 0, -1),
        ("abc", "abcx", 0, 0, -1),
        ("a+", "baaa", 0, 0, -1),
        ("a+", "baaa", 0, 1, -1),
        ("a+", "baaa", 0, 1, 3),
        ("^a", "abc", 0, 1, -1),
        ("$", "abc", 0, 0, 2),
        ("\\b", "abc", 0, 1, 2),
        ("", "abc", 0, 2, 2),
        ("", "abc", 0, 2, 1),
        ("(?P<x>a+)(b)?", "aab", 0, 0, -1),
        ("(?<=a)b", "ab", 0, 0, -1),
        ("é+", "aé😀é", 0, 0, -1),
        ("[a-z]+", "123abc456", 0, 0, -1),
        ("a|ab", "ab", 0, 0, -1),
        ("a+?", "aaa", 0, 0, -1),
        ("(?i)abc", "xABC", FLAG_IGNORECASE, 0, -1),
        ("^b$", "a\nb\nc", FLAG_MULTILINE, 0, -1),
        (".", "\n", FLAG_DOTALL, 0, -1),
    ]
    for pattern, string, flags, pos, endpos in match_specs:
        add("search", pattern=pattern, flags=flags, string=string, pos=pos, endpos=endpos)
        add("match", pattern=pattern, flags=flags, string=string, pos=pos, endpos=endpos)
        add("fullmatch", pattern=pattern, flags=flags, string=string, pos=pos, endpos=endpos)
        add(
            "search",
            api="top_level",
            pattern=pattern,
            flags=flags,
            string=string,
        )
        add(
            "match_prefix",
            api="top_level",
            pattern=pattern,
            flags=flags,
            string=string,
        )
        add(
            "fullmatch",
            api="top_level",
            pattern=pattern,
            flags=flags,
            string=string,
        )
    add("search", pattern="(", string="a")
    add("match", pattern="\\q", string="a")
    add("search", api="top_level", pattern="[", string="a")
    add("fullmatch", api="top_level", pattern="a**", string="a")
    add(
        "search",
        pattern="a",
        flags=128,
        string="a",
        expected_error_override="value: unsupported DEBUG flag",
        expected_error_contains="DEBUG",
    )

    # findall / finditer
    iteration_specs = [
        ("a+", "aa b aaa", 0, -1),
        ("(a)(b)?", "a ab", 0, -1),
        ("(a)?", "abc", 0, -1),
        ("(a)(b)(c)?", "ab abc", 0, -1),
        ("", "ab", 0, -1),
        ("|a", "a", 0, -1),
        ("x*", "abxd", 0, -1),
        ("(?:a|)", "ab", 0, -1),
        ("a", "aba", 1, 2),
        ("", "abc", 2, 1),
        ("\\b", "ab cd", 0, -1),
        ("a*", "ba", 1, 2),
        ("(\\w+)", "α β", 0, -1),
        ("^a", "ab", 0, -1),
        ("$", "ab", 0, -1),
        ("(?i)a", "AaA", FLAG_IGNORECASE, -1),
        ("a+", "", 0, -1),
        ("(a)|(b)", "ab", 0, -1),
        ("(?P<x>a)?", "ab", 0, -1),
        ("a+?", "aaa", 0, -1),
    ]
    for pattern, string, pos, endpos in iteration_specs:
        flags = 0
        add(
            "findall",
            pattern=pattern,
            flags=flags,
            string=string,
            pos=pos,
            endpos=endpos,
        )
        add(
            "finditer",
            pattern=pattern,
            flags=flags,
            string=string,
            pos=pos,
            endpos=endpos,
        )
        add("findall", api="top_level", pattern=pattern, flags=flags, string=string)
        add("finditer", api="top_level", pattern=pattern, flags=flags, string=string)
    # flags case fixed separately (avoid positional mismatch above)
    add("findall", pattern="(?i)a", string="AaA")
    add("finditer", pattern="(?i)a", string="AaA")
    add("finditer", pattern="(a)(b)?", string="a ab")
    add("findall", api="top_level", pattern="\\d+", string="a12b٣٤")

    # split
    split_specs = [
        (",", "a,b,c", 0),
        (",", "a,b,c", 1),
        (",", "a,b,c", 2),
        (",", "a,b,c", -1),
        ("(a)(b)?", "a", 0),
        ("(a)(b)?", "a ab", 0),
        ("(a)|(b)", "ab", 0),
        ("x*", "ab", 0),
        ("", "ab", 0),
        ("", "", 0),
        ("\\s+", "a  b\tc", 0),
        ("[,;]", "a,b;c", 1),
        ("^", "abc", 0),
        ("$", "abc", 0),
        ("a", "bbb", 0),
        ("(?i)a", "AaA", 1),
    ]
    for pattern, string, maxsplit in split_specs:
        add("split", pattern=pattern, string=string, maxsplit=maxsplit)
        add(
            "split",
            api="top_level",
            pattern=pattern,
            string=string,
            maxsplit=maxsplit,
        )
    add("split", pattern="(", string="a")
    add("split", api="top_level", pattern="[", string="a")

    # sub / subn
    sub_specs = [
        ("a", "X", "banana", 0),
        ("a", "X", "banana", 2),
        ("a", "X", "banana", -1),
        ("a", "X", "abc", 0),
        ("x*", "-", "ab", 0),
        ("", "-", "ab", 0),
        ("(a)(b)?", r"<\1|\2>", "ab a", 0),
        ("(?P<x>a+)(b)?", r"[\g<x>|\g<0>]", "aab", 0),
        ("a", r"\&", "a", 0),
        ("a", r"\n\t", "a", 0),
        ("a", "😀", "a", 0),
        ("(?P<α>a)", r"\g<α>😀", "a", 0),
        ("a*", "-", "baab", 0),
        ("(?i)a", "X", "AaA", 1),
        ("z", "X", "abc", 0),
        ("(a)|(b)", r"<\1|\2>", "ab", 0),
    ]
    for pattern, repl, string, count in sub_specs:
        add("sub", pattern=pattern, repl=repl, string=string, count=count)
        add("subn", pattern=pattern, repl=repl, string=string, count=count)
        add(
            "sub",
            api="top_level",
            pattern=pattern,
            repl=repl,
            string=string,
            count=count,
        )
        add(
            "subn",
            api="top_level",
            pattern=pattern,
            repl=repl,
            string=string,
            count=count,
        )
    for pattern, repl, string in [
        ("a", r"\q", "a"),
        ("(a)", r"\2", "a"),
        ("a", r"\g<nope>", "a"),
        ("a", "\\", "a"),
        ("(a)", r"\g<1", "a"),
    ]:
        add("sub", pattern=pattern, repl=repl, string=string)
        add("subn", api="top_level", pattern=pattern, repl=repl, string=string)

    # escape
    for text in [
        "a.b c\nd\te(f)[g]{h}\\i^j$k|l*m+n?o&~#",
        "é😀 a-b",
        "",
        "abc",
        "()[]{}?*+-|^$\\.&~# \t\n\r\v\f",
    ]:
        add("escape", api="top_level", pattern=text)
    add("escape", pattern="a.b")

    # expand / group access
    for pattern, repl, string, pos, endpos in [
        ("(?P<x>a+)(b)?", r"[\g<x>|\g<0>]", "aab", 0, -1),
        ("(a)(b)", r"<\1|\2>", "ab", 0, -1),
        ("(?P<x>a)?b", r"<\g<x>>", "b", 0, -1),
        ("(a)|(b)", r"<\1|\2>", "b", 0, -1),
        ("x*", "-", "ab", 0, -1),
        ("a", "X", "b", 0, -1),
        ("a", "X", "a", 2, 1),
        ("é+", r"<\g<0>>", "aé", 0, -1),
    ]:
        add(
            "expand",
            pattern=pattern,
            repl=repl,
            string=string,
            pos=pos,
            endpos=endpos,
        )
    for pattern, repl, string in [
        ("a", r"\q", "a"),
        ("(a)", r"\2", "a"),
        ("a", r"\g<nope>", "a"),
    ]:
        add("expand", pattern=pattern, repl=repl, string=string)
    for pattern, string, name in [
        ("(?P<x>a+)(b)?", "aab", "x"),
        ("(?P<x>a+)(b)?", "aa", "x"),
        ("(?P<x>a)?b", "b", "x"),
        ("(?P<x>a)(?P<y>b)", "ab", "y"),
        ("(a)", "a", "missing"),
    ]:
        add("group_named", pattern=pattern, string=string, repl=name)
    add("group_named", pattern="(?P<x>a)", string="b", repl="x")
    for pattern, string, index in [
        ("(a)(b)?", "a", 0),
        ("(a)(b)?", "a", 1),
        ("(a)(b)?", "a", 2),
        ("(a)(b)?", "ab", 2),
        ("(a)", "a", 99),
        ("(a)", "a", -1),
        ("(a)", "b", 0),
        ("(?P<x>a)", "a", 1),
    ]:
        add("group_index", pattern=pattern, string=string, group_index=index)

    return cases
