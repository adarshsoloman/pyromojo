"""Minimal Phase 2 smoke tests for the native mojo_re package.

These tests invoke the private development CLI built from the native Mojo
package. They check a handful of representative operations with hardcoded
expectations observed from CPython 3.12.3. They are not the Phase 3
differential campaign and do not establish full CPython compatibility.
"""

from __future__ import annotations

from pathlib import Path

from re_smoke_support import (
    FLAG_ASCII,
    FLAG_IGNORECASE,
    OP_COMPILE,
    OP_ESCAPE,
    OP_EXPAND,
    OP_FINDALL,
    OP_FINDITER,
    OP_FULLMATCH,
    OP_GROUP_INDEX,
    OP_GROUP_NAMED,
    OP_MATCH,
    OP_SEARCH,
    OP_SPLIT,
    OP_SUB,
    OP_SUBN,
    STATUS_ERROR,
    STATUS_OK,
    encode_request,
    run_cli,
)


def _assert_ok(responses: list[tuple[int, str]], expected: list[str]) -> None:
    assert len(responses) == len(expected)
    for index, ((status, payload), want) in enumerate(zip(responses, expected, strict=True)):
        assert status == STATUS_OK, f"case {index} failed: {payload}"
        assert payload == want, f"case {index} mismatch"


def test_search_match_fullmatch_smoke(re_cli: Path) -> None:
    cases = [
        (
            encode_request(
                OP_SEARCH,
                r"(?P<x>a+?)(b|c)",
                flags=FLAG_IGNORECASE,
                string="AAAbb",
            ),
            'Match{span=(0,4), group="AAAb", groups=["AAA", "b"], '
            'groupdict={"x": "AAA"}, lastindex=2, lastgroup=None, pos=0, '
            "endpos=5, regs=[(0,4), (0,3), (3,4)]}",
        ),
        (
            encode_request(OP_SEARCH, "abc", string="xabc"),
            'Match{span=(1,4), group="abc", groups=[], groupdict={}, '
            "lastindex=-1, lastgroup=None, pos=0, endpos=4, regs=[(1,4)]}",
        ),
        (
            encode_request(OP_MATCH, "abc", string="abcx"),
            'Match{span=(0,3), group="abc", groups=[], groupdict={}, '
            "lastindex=-1, lastgroup=None, pos=0, endpos=4, regs=[(0,3)]}",
        ),
        (encode_request(OP_FULLMATCH, "a+", string="aaab"), "None"),
        (
            encode_request(OP_FULLMATCH, "a+", string="aaa"),
            'Match{span=(0,3), group="aaa", groups=[], groupdict={}, '
            "lastindex=-1, lastgroup=None, pos=0, endpos=3, regs=[(0,3)]}",
        ),
        (
            encode_request(OP_SEARCH, r"(?<=a(?=b))b", string="ab"),
            'Match{span=(1,2), group="b", groups=[], groupdict={}, '
            "lastindex=-1, lastgroup=None, pos=0, endpos=2, regs=[(1,2)]}",
        ),
        (
            encode_request(OP_SEARCH, r"(?m)^b", string="a\nb"),
            'Match{span=(2,3), group="b", groups=[], groupdict={}, '
            "lastindex=-1, lastgroup=None, pos=0, endpos=3, regs=[(2,3)]}",
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    _assert_ok(responses, [expected for _, expected in cases])


def test_groups_named_accessors_and_expand_smoke(re_cli: Path) -> None:
    cases = [
        (
            encode_request(OP_SEARCH, r"(?P<x>a+)(b)?", string="aa"),
            'Match{span=(0,2), group="aa", groups=["aa", None], '
            'groupdict={"x": "aa"}, lastindex=1, lastgroup="x", pos=0, '
            "endpos=2, regs=[(0,2), (0,2), (-1,-1)]}",
        ),
        (
            encode_request(OP_COMPILE, "abc"),
            "Pattern{groups=0, flags=32}",
        ),
        (
            encode_request(
                OP_EXPAND,
                r"(?P<x>a+)(b)?",
                string="aab",
                repl=r"[\g<x>|\g<0>]",
            ),
            '"[aa|aab]"',
        ),
        (
            encode_request(
                OP_GROUP_NAMED,
                r"(?P<x>a+)(b)?",
                string="aab",
                repl="x",
            ),
            '"aa"',
        ),
        (
            encode_request(OP_GROUP_INDEX, "(a)", string="a", arg1=1),
            '"a"',
        ),
        (
            encode_request(OP_SEARCH, r"é+", string="aé😀é"),
            'Match{span=(1,2), group="é", groups=[], groupdict={}, '
            "lastindex=-1, lastgroup=None, pos=0, endpos=4, regs=[(1,2)]}",
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    _assert_ok(responses, [expected for _, expected in cases])


def test_findall_split_finditer_smoke(re_cli: Path) -> None:
    finditer_expected = (
        '[Match{span=(0,0), group="", groups=[], groupdict={}, lastindex=-1, '
        "lastgroup=None, pos=0, endpos=1, regs=[(0,0)]}, "
        'Match{span=(0,1), group="a", groups=[], groupdict={}, lastindex=-1, '
        "lastgroup=None, pos=0, endpos=1, regs=[(0,1)]}, "
        'Match{span=(1,1), group="", groups=[], groupdict={}, lastindex=-1, '
        "lastgroup=None, pos=0, endpos=1, regs=[(1,1)]}]"
    )
    cases = [
        (
            encode_request(OP_FINDALL, r"(a)(b)?", string="a ab"),
            '[["a", ""], ["a", "b"]]',
        ),
        (
            encode_request(OP_SPLIT, r"(a)(b)?", string="a"),
            '["", "a", None, ""]',
        ),
        (
            encode_request(OP_FINDITER, "|a", string="a"),
            finditer_expected,
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    _assert_ok(responses, [expected for _, expected in cases])


def test_sub_escape_and_unicode_smoke(re_cli: Path) -> None:
    cases = [
        (
            encode_request(
                OP_SUB,
                r"(a)(b)?",
                string="ab a",
                repl=r"<\1|\2>",
            ),
            '"<a|b> <a|>"',
        ),
        (
            encode_request(OP_SUBN, "a", string="banana", arg1=2, repl="X"),
            '("bXnXna", 2)',
        ),
        (
            encode_request(OP_ESCAPE, "a.b c"),
            '"a\\\\.b\\\\ c"',
        ),
        (
            encode_request(
                OP_SUB,
                r"(?P<α>a)",
                string="a",
                repl=r"\g<α>😀",
            ),
            '"a😀"',
        ),
        (
            encode_request(OP_SUB, "a", string="a", repl=r"\&"),
            '"\\\\&"',
        ),
        (
            encode_request(
                OP_FULLMATCH,
                r"(?i)[a-z]+",
                string="İıſKk",
            ),
            'Match{span=(0,5), group="İıſKk", groups=[], groupdict={}, '
            "lastindex=-1, lastgroup=None, pos=0, endpos=5, regs=[(0,5)]}",
        ),
        (
            encode_request(
                OP_FULLMATCH,
                r"(?a)\w+",
                flags=FLAG_ASCII,
                string="é",
            ),
            "None",
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    _assert_ok(responses, [expected for _, expected in cases])


def test_error_categories_smoke(re_cli: Path) -> None:
    deep = "(" * 257 + "a" + ")" * 257
    cases: list[tuple[bytes, str]] = [
        (encode_request(OP_COMPILE, "a**"), "parse: multiple repeat"),
        (encode_request(OP_COMPILE, r"\q"), "parse: bad escape \\q"),
        (encode_request(OP_COMPILE, r"\N{EM DASH}"), "value: unsupported \\N escape"),
        (
            encode_request(OP_COMPILE, "a++"),
            "value: unsupported possessive quantifier",
        ),
        (
            encode_request(OP_COMPILE, "(?<=a*)b"),
            "parse: look-behind requires fixed-width pattern",
        ),
        (encode_request(OP_COMPILE, "a", flags=4), "value: LOCALE flag"),
        (encode_request(OP_COMPILE, "a", flags=512), "value: unsupported flag bits"),
        (
            encode_request(OP_SEARCH, "a", flags=-1, string="a"),
            "value: flags must be non-negative",
        ),
        (
            encode_request(OP_COMPILE, deep),
            "limit: pattern nesting depth exceeds 256",
        ),
        (
            encode_request(OP_SUB, "(a)", string="a", repl=r"\2"),
            "replacement: invalid group reference 2",
        ),
        (
            encode_request(OP_SUB, "a", string="a", repl=r"\g<nope>"),
            "replacement: unknown group name nope",
        ),
        (
            encode_request(OP_GROUP_INDEX, "(a)", string="a", arg1=99),
            "value: no such group",
        ),
        (
            encode_request(OP_GROUP_NAMED, "(a)", string="a", repl="nope"),
            "value: no such group",
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    assert len(responses) == len(cases)
    for index, ((status, payload), (_, prefix)) in enumerate(zip(responses, cases, strict=True)):
        assert status == STATUS_ERROR, f"case {index} unexpectedly succeeded: {payload}"
        assert payload.startswith(prefix), (
            f"case {index}: expected prefix {prefix!r}, got {payload!r}"
        )
