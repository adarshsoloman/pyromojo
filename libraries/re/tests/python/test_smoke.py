"""Minimal Phase 2/3 smoke tests for the native mojo_re package.

These tests invoke the private development CLI built from the native Mojo
package and check a handful of representative operations against hardcoded
expectations observed from CPython 3.12.3. They are not the full Phase 3
differential suite (see differential/, golden/, randomized/, metamorphic/,
adversarial/).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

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


def _match(
    span: list[int],
    group: str,
    *,
    groups: list[str | None],
    groupdict: dict[str, str | None],
    lastindex: int,
    lastgroup: str | None,
    pos: int,
    endpos: int,
    regs: list[list[int]],
) -> dict[str, Any]:
    return {
        "span": span,
        "group": group,
        "groups": groups,
        "groupdict": groupdict,
        "lastindex": lastindex,
        "lastgroup": lastgroup,
        "pos": pos,
        "endpos": endpos,
        "regs": regs,
    }


def _assert_ok(responses: list[tuple[int, str]], expected: list[Any]) -> None:
    assert len(responses) == len(expected)
    for index, ((status, payload), want) in enumerate(zip(responses, expected, strict=True)):
        assert status == STATUS_OK, f"case {index} failed: {payload}"
        assert json.loads(payload) == want, f"case {index} mismatch: {payload!r} != {want!r}"


def test_search_match_fullmatch_smoke(re_cli: Path) -> None:
    cases: list[tuple[bytes, Any]] = [
        (
            encode_request(
                OP_SEARCH,
                r"(?P<x>a+?)(b|c)",
                flags=FLAG_IGNORECASE,
                string="AAAbb",
            ),
            _match(
                [0, 4],
                "AAAb",
                groups=["AAA", "b"],
                groupdict={"x": "AAA"},
                lastindex=2,
                lastgroup=None,
                pos=0,
                endpos=5,
                regs=[[0, 4], [0, 3], [3, 4]],
            ),
        ),
        (
            encode_request(OP_SEARCH, "abc", string="xabc"),
            _match(
                [1, 4],
                "abc",
                groups=[],
                groupdict={},
                lastindex=-1,
                lastgroup=None,
                pos=0,
                endpos=4,
                regs=[[1, 4]],
            ),
        ),
        (
            encode_request(OP_MATCH, "abc", string="abcx"),
            _match(
                [0, 3],
                "abc",
                groups=[],
                groupdict={},
                lastindex=-1,
                lastgroup=None,
                pos=0,
                endpos=4,
                regs=[[0, 3]],
            ),
        ),
        (encode_request(OP_FULLMATCH, "a+", string="aaab"), None),
        (
            encode_request(OP_FULLMATCH, "a+", string="aaa"),
            _match(
                [0, 3],
                "aaa",
                groups=[],
                groupdict={},
                lastindex=-1,
                lastgroup=None,
                pos=0,
                endpos=3,
                regs=[[0, 3]],
            ),
        ),
        (
            encode_request(OP_SEARCH, r"(?<=a(?=b))b", string="ab"),
            _match(
                [1, 2],
                "b",
                groups=[],
                groupdict={},
                lastindex=-1,
                lastgroup=None,
                pos=0,
                endpos=2,
                regs=[[1, 2]],
            ),
        ),
        (
            encode_request(OP_SEARCH, r"(?m)^b", string="a\nb"),
            _match(
                [2, 3],
                "b",
                groups=[],
                groupdict={},
                lastindex=-1,
                lastgroup=None,
                pos=0,
                endpos=3,
                regs=[[2, 3]],
            ),
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    _assert_ok(responses, [expected for _, expected in cases])


def test_groups_named_accessors_and_expand_smoke(re_cli: Path) -> None:
    cases: list[tuple[bytes, Any]] = [
        (
            encode_request(OP_SEARCH, r"(?P<x>a+)(b)?", string="aa"),
            _match(
                [0, 2],
                "aa",
                groups=["aa", None],
                groupdict={"x": "aa"},
                lastindex=1,
                lastgroup="x",
                pos=0,
                endpos=2,
                regs=[[0, 2], [0, 2], [-1, -1]],
            ),
        ),
        (
            encode_request(OP_COMPILE, "abc"),
            {"pattern": "abc", "flags": 32, "groups": 0, "groupindex": {}},
        ),
        (
            encode_request(
                OP_EXPAND,
                r"(?P<x>a+)(b)?",
                string="aab",
                repl=r"[\g<x>|\g<0>]",
            ),
            "[aa|aab]",
        ),
        (
            encode_request(
                OP_GROUP_NAMED,
                r"(?P<x>a+)(b)?",
                string="aab",
                repl="x",
            ),
            "aa",
        ),
        (encode_request(OP_GROUP_INDEX, "(a)", string="a", arg1=1), "a"),
        (
            encode_request(OP_SEARCH, r"é+", string="aé😀é"),
            _match(
                [1, 2],
                "é",
                groups=[],
                groupdict={},
                lastindex=-1,
                lastgroup=None,
                pos=0,
                endpos=4,
                regs=[[1, 2]],
            ),
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    _assert_ok(responses, [expected for _, expected in cases])


def test_findall_split_finditer_smoke(re_cli: Path) -> None:
    finditer_expected = [
        _match(
            [0, 0],
            "",
            groups=[],
            groupdict={},
            lastindex=-1,
            lastgroup=None,
            pos=0,
            endpos=1,
            regs=[[0, 0]],
        ),
        _match(
            [0, 1],
            "a",
            groups=[],
            groupdict={},
            lastindex=-1,
            lastgroup=None,
            pos=0,
            endpos=1,
            regs=[[0, 1]],
        ),
        _match(
            [1, 1],
            "",
            groups=[],
            groupdict={},
            lastindex=-1,
            lastgroup=None,
            pos=0,
            endpos=1,
            regs=[[1, 1]],
        ),
    ]
    cases: list[tuple[bytes, Any]] = [
        (
            encode_request(OP_FINDALL, r"(a)(b)?", string="a ab"),
            [["a", ""], ["a", "b"]],
        ),
        (
            encode_request(OP_SPLIT, r"(a)(b)?", string="a"),
            ["", "a", None, ""],
        ),
        (
            encode_request(OP_FINDITER, "|a", string="a"),
            finditer_expected,
        ),
    ]
    responses = run_cli(re_cli, [frame for frame, _ in cases])
    _assert_ok(responses, [expected for _, expected in cases])


def test_sub_escape_and_unicode_smoke(re_cli: Path) -> None:
    cases: list[tuple[bytes, Any]] = [
        (
            encode_request(
                OP_SUB,
                r"(a)(b)?",
                string="ab a",
                repl=r"<\1|\2>",
            ),
            "<a|b> <a|>",
        ),
        (
            encode_request(OP_SUBN, "a", string="banana", arg1=2, repl="X"),
            ["bXnXna", 2],
        ),
        (
            encode_request(OP_ESCAPE, "a.b c"),
            "a\\.b\\ c",
        ),
        (
            encode_request(
                OP_SUB,
                r"(?P<α>a)",
                string="a",
                repl=r"\g<α>😀",
            ),
            "a😀",
        ),
        (
            encode_request(OP_SUB, "a", string="a", repl=r"\&"),
            "\\&",
        ),
        (
            encode_request(
                OP_FULLMATCH,
                r"(?i)[a-z]+",
                string="İıſKk",
            ),
            _match(
                [0, 5],
                "İıſKk",
                groups=[],
                groupdict={},
                lastindex=-1,
                lastgroup=None,
                pos=0,
                endpos=5,
                regs=[[0, 5]],
            ),
        ),
        (
            encode_request(
                OP_FULLMATCH,
                r"(?a)\w+",
                flags=FLAG_ASCII,
                string="é",
            ),
            None,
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
