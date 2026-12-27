"""Deterministic curated case definitions for the mojo_re golden corpus.

Expected results are NOT authored here. `generate_golden.py` executes every
case against CPython 3.12.3 through `differential.re_oracle_model`, except
for explicitly deferred/unsupported cases whose required deterministic Mojo
rejection category is part of the Phase 1 v0.1.0 scope contract.
"""

from __future__ import annotations

from typing import Any

GOLDEN_FILES = (
    "patterns.jsonl",
    "matching.jsonl",
    "captures.jsonl",
    "unicode.jsonl",
    "replacement.jsonl",
    "splitting.jsonl",
    "flags.jsonl",
    "errors.jsonl",
    "unsupported.jsonl",
)

FLAG_IGNORECASE = 2
FLAG_MULTILINE = 8
FLAG_DOTALL = 16
FLAG_UNICODE = 32
FLAG_VERBOSE = 64
FLAG_ASCII = 256


def build_cases() -> dict[str, list[dict[str, Any]]]:
    files: dict[str, list[dict[str, Any]]] = {name: [] for name in GOLDEN_FILES}
    counters: dict[str, int] = {}

    def add(
        filename: str,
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
        notes: str = "",
    ) -> None:
        prefix = filename.removesuffix(".jsonl")
        counters[prefix] = counters.get(prefix, 0) + 1
        case: dict[str, Any] = {
            "id": f"{prefix}_{counters[prefix]:04d}",
            "category": prefix,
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
            "notes": notes,
        }
        if expected_error_override is not None:
            case["expected_error_override"] = expected_error_override
        if expected_error_contains is not None:
            case["expected_error_contains"] = expected_error_contains
        files[filename].append(case)

    # ------------------------------------------------------------------
    # patterns.jsonl — compile metadata and valid pattern forms
    # ------------------------------------------------------------------
    compile_patterns = [
        "",
        "abc",
        "a.b",
        "a|b|cd",
        "a*",
        "a+?",
        "a{2}",
        "a{2,4}",
        "a{2,}",
        "a{,3}",
        "a{,}",
        "a{}",
        "a{",
        "(a)(b)",
        "(?:a)(?P<name>b)",
        "(?P<x>a)(?P<y>b)(c)",
        "(?P<α>a)",
        "(?<=ab)c",
        "(?<!ab)c",
        "(?=(a))a",
        "(?i)abc",
        "(?m)^a$",
        "(?s).",
        "(?x) a b # comment\n c",
        "(?i:ab)c",
        "(?a)\\w+",
        "\\d\\D\\s\\S\\w\\W",
        "[a-z0-9_]+",
        "[^a-c]",
        "[\\b]",
        "\\A\\Z\\b\\B",
        "(a)\\1",
        "(?P<x>a)(?P=x)",
        "(?#comment)a",
        "(?#)",
    ]
    for pattern in compile_patterns:
        add("patterns.jsonl", "compile", pattern=pattern)
    for flags in [
        FLAG_IGNORECASE,
        FLAG_MULTILINE,
        FLAG_DOTALL,
        FLAG_VERBOSE,
        FLAG_ASCII,
        FLAG_UNICODE,
        FLAG_IGNORECASE | FLAG_MULTILINE,
        FLAG_IGNORECASE | FLAG_DOTALL | FLAG_MULTILINE,
        FLAG_ASCII | FLAG_IGNORECASE,
        FLAG_VERBOSE | FLAG_IGNORECASE,
    ]:
        add("patterns.jsonl", "compile", pattern="a.b*", flags=flags)
    for pattern in ["abc", "(?P<x>a+)(b)?"]:
        add("patterns.jsonl", "compile", api="top_level", pattern=pattern)

    # ------------------------------------------------------------------
    # matching.jsonl — basic matching, quantifiers, anchors, iteration
    # ------------------------------------------------------------------
    search_patterns = [
        ("abc", "xabc"),
        ("abc", "ab"),
        ("a", ""),
        ("", ""),
        ("", "abc"),
        ("a\\.b", "a.b"),
        ("a\\.b", "axb"),
        ("a\\nb", "a\nb"),
        ("\\t\\r\\f\\v", "\t\r\x0c\x0b"),
        ("a\\x41", "aA"),
        ("\\u00e9", "é"),
        ("\\U0001F600", "😀"),
        ("\\101", "A"),
        ("\\0", "\x00"),
        (".", "a"),
        (".", "\n"),
        ("..", "a\nb"),
        ("[abc]+", "cabx"),
        ("[^abc]+", "cabx"),
        ("[a-z]+", "ABCabc123"),
        ("[0-9]+", "x123y"),
        ("[]]+", "]x"),
        ("[^]]+", "x]y"),
        ("[-a]+", "-a!"),
        ("[a-]+", "a-a"),
        ("cat|dog", "hotdog"),
        ("a|ab", "ab"),
        ("ab|a", "ab"),
        ("(?:ab|a)+", "abab"),
        ("(a|ab)+", "abab"),
        ("a*", "aaa"),
        ("a*", "b"),
        ("a+", "baaa"),
        ("a+", "bbb"),
        ("a?", "aaa"),
        ("a??", "aaa"),
        ("a{2}", "aaaa"),
        ("a{2,}", "aaaa"),
        ("a{1,2}", "aaa"),
        ("a{0,2}", "aaa"),
        ("a{,2}", "aaa"),
        ("a{,}", "aa"),
        ("a{2,3}?", "aaaa"),
        ("a+?", "aaa"),
        ("a+?b", "aaab"),
        ("a+ab", "aaab"),
        ("a*?b", "aaab"),
        ("(?:a?)*", "aa"),
        ("(?:a?)*?", "aa"),
        ("a{}", "a{}"),
        ("a{", "a{"),
        ("a{2", "a{2"),
        ("^a", "abc"),
        ("^a", "ba"),
        ("a$", "ba"),
        ("a$", "a\n"),
        ("a$", "ab\n"),
        ("^$", ""),
        ("^$", "\n"),
        ("\\Aabc", "abc"),
        ("\\Aabc", "xabc"),
        ("abc\\Z", "abc"),
        ("abc\\Z", "abc\n"),
        ("\\bword\\b", "a word b"),
        ("\\bword\\b", "sword"),
        ("\\Babc", "xabc"),
        ("\\Babc", "abc"),
        ("\\b", ""),
        ("\\B", ""),
        ("a.c", "abc"),
        ("a.c", "a\nc"),
        ("[[:alpha:]]", "a"),
        ("(?:)", "abc"),
        ("(?:|a)+", "aa"),
        ("(?:|a)+?", "aa"),
        ("x*", "abxd"),
        ("|a", "a"),
    ]
    for pattern, string in search_patterns:
        add("matching.jsonl", "search", pattern=pattern, string=string)
    for pattern, string in [
        ("abc", "abcx"),
        ("abc", "xabc"),
        ("a+", "aaab"),
        ("", "abc"),
        ("^a", "abc"),
        ("^a", "ba"),
        ("a$", "a\n"),
        ("\\bword", "word!"),
    ]:
        add("matching.jsonl", "match_prefix", api="top_level", pattern=pattern, string=string)
        add("matching.jsonl", "fullmatch", pattern=pattern, string=string)
    for pattern, string in [
        ("abc", "abc"),
        ("abc", "abcd"),
        ("a+", "aaa"),
        ("a+", "aaab"),
        ("", ""),
        ("(?:)", ""),
        ("(a)(b)?", "a"),
        ("(a)(b)?", "ab"),
        ("a*", ""),
        ("a*", "aaa"),
    ]:
        add("matching.jsonl", "fullmatch", api="top_level", pattern=pattern, string=string)
    for pattern, flags, string in [
        ("abc", FLAG_IGNORECASE, "xABCy"),
        ("a.c", FLAG_DOTALL, "a\nc"),
        ("^b$", FLAG_MULTILINE, "a\nb\nc"),
        ("a$", FLAG_MULTILINE, "a\nb"),
        ("\\bword\\b", FLAG_ASCII, "word α"),
        ("a b", FLAG_VERBOSE, "ab"),
    ]:
        add("matching.jsonl", "search", pattern=pattern, flags=flags, string=string)

    # position/end-position boundaries
    region_cases = [
        ("", "abc", 2, 2),
        ("", "abc", 2, 1),
        ("", "abc", 5, 10),
        ("", "abc", -1, 10),
        ("", "abc", 0, -1),
        ("a", "abc", 0, 1),
        ("a", "abc", 1, 2),
        ("a", "abc", 2, 3),
        ("a", "abc", 3, 3),
        ("a", "abc", -5, 2),
        ("a", "abc", 1, -1),
        ("^a", "abc", 1, 3),
        ("$", "abc", 0, 2),
        ("a$", "a\nb", 0, 1),
        ("\\A", "abc", 1, 3),
        ("\\Z", "abc", 0, 2),
        ("\\b", "abc", 1, 2),
        ("\\b", " abc", 1, 4),
        ("\\B", "abc", 1, 2),
        ("", "abc", 0, 0),
        ("a+", "aaaa", 0, 2),
        ("a+", "aaaa", 2, 4),
    ]
    for pattern, string, pos, endpos in region_cases:
        add("matching.jsonl", "search", pattern=pattern, string=string, pos=pos, endpos=endpos)
        add("matching.jsonl", "match", pattern=pattern, string=string, pos=pos, endpos=endpos)

    # findall/finditer shapes and progression
    iteration_cases = [
        ("", "ab", 0, -1),
        ("|a", "a", 0, -1),
        ("x*", "abxd", 0, -1),
        ("a*", "aaa", 0, -1),
        ("(a)(b)?", "a ab", 0, -1),
        ("(a)?", "abc", 0, -1),
        ("(a)(b)(c)?", "ab abc", 0, -1),
        ("(?:a|)", "ab", 0, -1),
        ("a", "aba", 0, 2),
        ("", "abc", 1, -1),
        ("a*", "ba", 1, 2),
        ("", "abc", 2, 1),
        ("", "", 0, -1),
        ("\\b", "ab cd", 0, -1),
        ("\\B", "abc", 0, -1),
        ("(\\w+)", "α β", 0, -1),
        ("(a)|(b)", "ab", 0, -1),
        ("(?P<x>a)?", "ab", 0, -1),
    ]
    for pattern, string, pos, endpos in iteration_cases:
        add("matching.jsonl", "findall", pattern=pattern, string=string, pos=pos, endpos=endpos)
        add("matching.jsonl", "finditer", pattern=pattern, string=string, pos=pos, endpos=endpos)
    for pattern, string in [
        ("a+", "aa b aaa"),
        ("(a)(b)?", "a ab"),
        ("(a)?", "abc"),
        ("|a", "a"),
        ("", "ab"),
    ]:
        add("matching.jsonl", "findall", api="top_level", pattern=pattern, string=string)
        add("matching.jsonl", "finditer", api="top_level", pattern=pattern, string=string)
        add("matching.jsonl", "search", api="top_level", pattern=pattern, string=string)
    add("matching.jsonl", "fullmatch", pattern="a+", flags=FLAG_IGNORECASE, string="AAA")
    add("matching.jsonl", "match", pattern="(?P<x>a+)", string="aaab")
    escape_specials = "a.b c\nd\te(f)[g]{h}\\i^j$k|l*m+n?o&~#"
    add("matching.jsonl", "escape", api="top_level", pattern=escape_specials)
    add("matching.jsonl", "escape", api="top_level", pattern="é😀 a-b")
    add("matching.jsonl", "escape", api="top_level", pattern="")
    add("matching.jsonl", "escape", api="top_level", pattern="abc")

    # ------------------------------------------------------------------
    # captures.jsonl — groups, backrefs, assertions, match accessors
    # ------------------------------------------------------------------
    capture_cases = [
        ("(a)(b)", "ab"),
        ("(a)(b)?", "a"),
        ("(a)(b)?", "ab"),
        ("(a)|(b)", "b"),
        ("(?:a)(b)", "ab"),
        ("(?P<x>a)(?P<y>b)", "ab"),
        ("(?P<x>a)(?P<y>b)?", "a"),
        ("(?P<x>a)?b", "b"),
        ("((a)(b))", "ab"),
        ("(a(b(c)))", "abc"),
        ("(a)+", "aa"),
        ("(a)*", "aa"),
        ("((a)?b)+", "abb"),
        ("(a(b)?)+", "aba"),
        ("((a)|(b))+", "ab"),
        ("(a?)+", "a"),
        ("(a*)*", "aaa"),
        ("(a?){3}", ""),
        ("(a|ab)+", "abab"),
        ("(ab|a)+", "abab"),
        ("(a+)(a+)", "aaa"),
        ("(?P<α>a)(?P=α)", "aa"),
        ("(?P<word>[a-z]+)-(?P=word)", "ab-ab"),
        ("(a)\\1", "aa"),
        ("(a)\\1", "ab"),
        ("(a)(b)\\2\\1", "abba"),
        ("(?i)(k)\\1", "kK"),
        ("(?i)(s)\\1", "sſ"),
        ("(?i)(σ)\\1", "σΣ"),
        ("(?i)(σ)\\1", "σς"),
        ("(?i)(ß)\\1", "ßẞ"),
        ("(?i)(i)\\1", "iİ"),
        ("(a)?\\1", "a"),
        ("(a)?\\1", ""),
        ("(?=(a+))a", "aaa"),
        ("(?!(a))b", "b"),
        ("(?!x)b", "b"),
        ("(?<=(a)(b))c", "abc"),
        ("(?<=ab)c", "abc"),
        ("(?<=ab)c", "xbc"),
        ("(?<!ab)c", "abc"),
        ("(?<!ab)c", "xbc"),
        ("(?=(a(?=(b))))ab", "ab"),
        ("(?<=(?=a)a)b", "ab"),
        ("(?<=a(?=b))b", "ab"),
        ("(?<!x(?=a))b", "ab"),
        ("a(?=b)", "ab"),
        ("a(?!b)", "ab"),
        ("(?<=^a)b", "ab"),
        ("(?<=\\b)a", " a"),
        ("(?<=(a))\\1", "aa"),
        ("(?=(a|ab))a\\1", "aab"),
    ]
    for pattern, string in capture_cases:
        add("captures.jsonl", "search", pattern=pattern, string=string)
    for pattern, string in [
        ("((a)?b)+", "abb"),
        ("(a(b)?)+", "aba"),
        ("(a*)*", "aaa"),
        ("(a?)+", "a"),
        ("(a)(b)?", "a"),
        ("(?P<x>a+)(b)?", "aa"),
        ("(?<=(a)(b))c", "abc"),
        ("(?=(a(?=(b))))ab", "ab"),
    ]:
        add("captures.jsonl", "finditer", pattern=pattern, string=string)
    access_cases = [
        ("(a)(b)?", "a", "group_named", "1", 1),
        ("(?P<x>a+)(b)?", "aab", "group_named", "x", 1),
        ("(?P<x>a+)(b)?", "aa", "group_named", "x", 1),
        ("(?P<x>a)(?P<y>b)", "ab", "group_named", "y", 1),
        ("(a)(b)?", "a", "group_index", "", 0),
        ("(a)(b)?", "a", "group_index", "", 1),
        ("(a)(b)?", "a", "group_index", "", 2),
        ("(a)(b)?", "ab", "group_index", "", 2),
    ]
    for pattern, string, op, repl, index in access_cases:
        add(
            "captures.jsonl",
            op,
            pattern=pattern,
            string=string,
            repl=repl,
            group_index=index,
        )

    # ------------------------------------------------------------------
    # unicode.jsonl
    # ------------------------------------------------------------------
    unicode_strings = [
        "abc",
        "abc_123",
        "é",
        "αβ",
        "٢٣",
        "１２３",
        "²",
        "e\u0301",
        "\u0301",
        "😀",
        " \t\n\r\x0b\x0c\x1c\x85\u2028\u2029",
        "",
        "A",
        "İıſKkK",
        "ßẞ",
        "σςΣ",
    ]
    for pattern in [
        "\\d+",
        "\\D+",
        "\\w+",
        "\\W+",
        "\\s+",
        "\\S+",
        "(?a)\\d+",
        "(?a)\\w+",
        "(?a)\\s+",
        "[a-z]+",
        "[A-Z]+",
        "[^a-z]+",
        "(?i)[a-z]+",
        "(?i)[A-Z]+",
        "(?i)[^a-z]+",
        "(?i)[s]",
        "(?i)[ſ]",
        "(?i)[k]",
        "(?i)[K]",
        "(?i)ß",
        "(?i)ẞ",
        "(?i)i",
        "(?i)İ",
        "(?i)ı",
        "(?i)σ",
        "(?i)ς",
        "😀",
        "[😀-😂]+",
        "[α-ω]+",
        "(?i)[α-ω]+",
        "(?i)[Α-Ω]+",
        "\\b\\w+\\b",
        "(?a)\\b\\w+\\b",
        "\\bé\\b",
        "\\Z",
        "$",
    ]:
        for string in unicode_strings:
            add("unicode.jsonl", "search", pattern=pattern, string=string)
    for pattern, string in [
        ("(?m)^b$", "a\nb\nc"),
        ("(?m)^b$", "a\u2028b\u2029c"),
        ("$", "a\n"),
        ("$", "a\r\n"),
        ("\\Z", "a\n"),
        ("^", "a\n"),
        ("(?m)^", "a\nb"),
        ("(?m)$", "a\nb"),
    ]:
        add("unicode.jsonl", "search", pattern=pattern, string=string)
    for pattern, string in [
        ("\\d", "٢"),
        ("\\w", "α"),
        ("\\s", "\u2028"),
        ("(?i)ß", "ẞ"),
        ("(?i)ſ", "s"),
        ("(?i)[a-z]", "İ"),
        ("(?i)[A-Z]", "ı"),
        ("\\w", "é"),
        ("(?a)\\w", "é"),
        ("[😀-😂]", "😂"),
    ]:
        add("unicode.jsonl", "fullmatch", pattern=pattern, string=string)
    for pattern in ["\\w+", "\\d+", "\\s+", "(?i)[a-z]+", "[^\\w]", "\\b"]:
        add("unicode.jsonl", "findall", pattern=pattern, string="aé ٢😀_İıſ")
        add("unicode.jsonl", "finditer", pattern=pattern, string="aé ٢😀_İıſ")
    for pattern, string in [
        ("\\d", "abc"),
        ("\\D", "123"),
        ("[^\\d]", "5"),
        ("[\\d\\D]", "x"),
        ("[\\s\\S]", "x"),
    ]:
        add("unicode.jsonl", "search", pattern=pattern, string=string)

    # ------------------------------------------------------------------
    # flags.jsonl
    # ------------------------------------------------------------------
    flag_combos = [
        (FLAG_IGNORECASE, "abc", "ABC"),
        (FLAG_MULTILINE, "^b", "a\nb"),
        (FLAG_MULTILINE, "a$", "a\nb"),
        (FLAG_DOTALL, ".", "\n"),
        (FLAG_DOTALL, "a.b", "a\nb"),
        (FLAG_VERBOSE, "a b", "ab"),
        (FLAG_VERBOSE, "a  # c\n b", "ab"),
        (FLAG_ASCII, "\\w+", "abc_"),
        (FLAG_ASCII, "\\w+", "é"),
        (FLAG_ASCII | FLAG_IGNORECASE, "abc", "ABC"),
        (FLAG_IGNORECASE | FLAG_DOTALL | FLAG_MULTILINE, "^a.b$", "X\nA\nB"),
        (FLAG_IGNORECASE | FLAG_MULTILINE, "^A$", "x\na\ny"),
    ]
    for flags, pattern, string in flag_combos:
        add("flags.jsonl", "search", pattern=pattern, flags=flags, string=string)
        add("flags.jsonl", "search", api="top_level", pattern=pattern, flags=flags, string=string)
    inline_cases = [
        ("(?i)abc", "ABC"),
        ("(?m)^b", "a\nb"),
        ("(?s).", "\n"),
        ("(?x) a b # c\n d", "abd"),
        ("(?a)\\w+", "abc_"),
        ("(?a)\\w+", "é"),
        ("(?i:ab)c", "ABc"),
        ("(?i:ab)c", "ABC"),
        ("(?-i:a)b", "Ab"),
        ("(?-i:a)b", "ab"),
        ("a(?i:b)c", "aBc"),
        ("a(?i:b)c", "ABC"),
        ("(?i-m:^a$)", "A"),
        ("(?x)[ a]", " "),
        ("(?x)a\\ b", "a b"),
        ("(?x)a\\#b", "a#b"),
        ("(?x)(?#comment)a", "a"),
        ("(?x:a b)(?-x: c)", "ab c"),
        ("(?s:.)", "\n"),
        ("(?m:^b$)", "a\nb"),
        ("(?a:\\w+)", "abc"),
        ("(?a:\\w+)", "é"),
        ("(?i)(?P<x>a)(?P=x)", "aA"),
        ("a(?#comment)b", "ab"),
    ]
    for pattern, string in inline_cases:
        add("flags.jsonl", "search", pattern=pattern, string=string)
        add("flags.jsonl", "search", api="top_level", pattern=pattern, string=string)
    for flags in [FLAG_IGNORECASE, FLAG_MULTILINE, FLAG_DOTALL, FLAG_VERBOSE, FLAG_ASCII]:
        add("flags.jsonl", "compile", pattern="(?i:a)b", flags=flags)
    add("flags.jsonl", "finditer", pattern="(?i)a", flags=FLAG_IGNORECASE, string="aA")
    add("flags.jsonl", "fullmatch", pattern="(?i)a", flags=FLAG_IGNORECASE, string="A")

    # ------------------------------------------------------------------
    # splitting.jsonl
    # ------------------------------------------------------------------
    split_cases = [
        (",", "a,b,c", 0),
        (",", "a,b,c", 1),
        (",", "a,b,c", 2),
        (",", "a,b,c", -1),
        (",", "", 0),
        ("", "ab", 0),
        ("", "ab", 1),
        ("x*", "ab", 0),
        ("x*", "abxd", 0),
        ("(a)", "baab", 0),
        ("(a)", "baab", 1),
        ("(a)(b)?", "a", 0),
        ("(a)(b)?", "a ab", 0),
        ("(a)|(b)", "ab", 0),
        ("(?:,)", "a,b", 0),
        ("[,;]", "a,b;c", 0),
        ("\\s+", "a  b\tc", 0),
        ("\\d+", "a12b34c", 0),
        (",", ",a,,b,", 0),
        ("^", "abc", 0),
        ("$", "abc", 0),
        ("x*", "", 0),
        ("(?i)a", "A-a", 0),
        ("", "", 0),
        ("", "😀é", 0),
    ]
    for pattern, string, maxsplit in split_cases:
        add("splitting.jsonl", "split", pattern=pattern, string=string, maxsplit=maxsplit)
        add(
            "splitting.jsonl",
            "split",
            api="top_level",
            pattern=pattern,
            string=string,
            maxsplit=maxsplit,
        )

    # ------------------------------------------------------------------
    # replacement.jsonl
    # ------------------------------------------------------------------
    sub_cases = [
        ("a", "X", "banana", 0),
        ("a", "X", "banana", 1),
        ("a", "X", "banana", 2),
        ("a", "X", "banana", -1),
        ("a", "X", "abc", 0),
        ("x*", "-", "ab", 0),
        ("", "-", "ab", 0),
        ("", "-", "", 0),
        ("(a)(b)?", r"<\1|\2>", "ab a", 0),
        ("(?P<x>a+)(b)?", r"[\g<x>|\g<0>]", "aab", 0),
        ("(?P<x>a)", r"\g<x>\g<1>", "a", 0),
        ("(a)", r"\g<01>", "a", 0),
        ("(a)", r"\1\1", "a", 0),
        ("a", r"\a\b\f\n\r\t\v\\", "a", 0),
        ("a", r"\07", "a", 0),
        ("a", r"\08", "a", 0),
        ("a", r"\&", "a", 0),
        ("a", r"\é", "a", 0),
        ("a", r"\\", "a", 0),
        ("a", "😀", "a", 0),
        ("(?P<α>a)", r"\g<α>😀", "a", 0),
        ("(a)|(b)", r"<\1|\2>", "ab", 0),
        ("(?P<x>a)?b", r"<\g<x>>", "b ab", 0),
        ("(?i)a", "X", "AaA", 0),
        ("a*", "-", "baab", 0),
    ]
    for pattern, repl, string, count in sub_cases:
        add("replacement.jsonl", "sub", pattern=pattern, repl=repl, string=string, count=count)
        add(
            "replacement.jsonl",
            "subn",
            pattern=pattern,
            repl=repl,
            string=string,
            count=count,
        )
    for pattern, repl, string, count in sub_cases[:12]:
        add(
            "replacement.jsonl",
            "sub",
            api="top_level",
            pattern=pattern,
            repl=repl,
            string=string,
            count=count,
        )
        add(
            "replacement.jsonl",
            "subn",
            api="top_level",
            pattern=pattern,
            repl=repl,
            string=string,
            count=count,
        )
    expand_cases = [
        ("(?P<x>a+)(b)?", r"[\g<x>|\g<0>]", "aab"),
        ("(a)(b)", r"<\1|\2>", "ab"),
        ("(?P<x>a)?b", r"<\g<x>>", "b"),
        ("(a)|(b)", r"<\1|\2>", "b"),
        ("x*", "-", "ab"),
        ("é+", r"<\g<0>>", "aé"),
    ]
    for pattern, repl, string in expand_cases:
        add("replacement.jsonl", "expand", pattern=pattern, repl=repl, string=string)
    # replacement errors
    replacement_errors = [
        ("a", r"\q", "a"),
        ("a", "\\", "a"),
        ("a", r"\g<", "a"),
        ("a", r"\g<>", "a"),
        ("a", r"\g<nope>", "a"),
        ("(a)", r"\2", "a"),
        ("(a)", r"\12", "a"),
        ("a", r"\400", "a"),
        ("a", r"\g<1>", "a"),
        ("(?P<x>a)", r"\g<y>", "a"),
        ("a", r"\g<-1>", "a"),
        ("a", r"\g<a b>", "a"),
    ]
    for pattern, repl, string in replacement_errors:
        add("replacement.jsonl", "sub", pattern=pattern, repl=repl, string=string)
        add("replacement.jsonl", "subn", pattern=pattern, repl=repl, string=string)
    for pattern, repl, string in [
        ("(?P<x>a)", r"\g<y>", "a"),
        ("(a)", r"\2", "a"),
        ("a", r"\q", "a"),
        ("a", r"\g<", "a"),
    ]:
        add("replacement.jsonl", "expand", pattern=pattern, repl=repl, string=string)
    add("replacement.jsonl", "expand", pattern="a", repl="X", string="b")

    # ------------------------------------------------------------------
    # errors.jsonl — CPython-rejected malformed patterns/templates/args
    # ------------------------------------------------------------------
    error_patterns = [
        "\\",
        "\\q",
        "\\p",
        "\\x",
        "\\x1",
        "\\xZZ",
        "\\u12",
        "\\u12G4",
        "\\U00110000",
        "\\8",
        "\\1",
        "(a)\\2",
        "(a\\1)",
        "(?P<x>a\\1)",
        "(?P=y)",
        "(?P<x>a)(?P<x>b)",
        "(?P<1>a)",
        "(?P<>a)",
        "(?P<a b>x)",
        "(?P<😀>a)",
        "(?P<x",
        "(",
        ")",
        "(a))",
        "(?",
        "(?=a",
        "(?!",
        "(?<=a",
        "(?<=a*)b",
        "(?<=a|ab)c",
        "(?<=(a)\\1)b",
        "(?<=ab|c)",
        "(?<=a+)b",
        "(?<=ab?)c",
        "(?<x)a",
        "[",
        "[^",
        "[]",
        "[a",
        "[^a",
        "[z-a]",
        "[a-\\d]",
        "[\\d-a]",
        "[a-\\w]",
        "[\\400]",
        "[\\777]",
        "[\\8]",
        "[\\B]",
        "[\\A]",
        "a**",
        "*a",
        "+a",
        "?a",
        "{1}a",
        "{1,2}a",
        "a{2,1}",
        "a{4294967295}",
        "a{999999999999}",
        "^*",
        "\\b*",
        "\\A+",
        "\\Z?",
        "(?i)*",
        "(?i",
        "(?z)a",
        "a(?i)b",
        "a|(?i)b",
        "(?i-i:a)",
        "(?i-i)",
        "(?-)a",
        "(?a)(?u)a",
        "(?u:a)(?a)b",
        "(?#abc",
        "(?P>a)",
        "(?P<x>a",
        "(?<",
        "(?<!",
    ]
    for pattern in error_patterns:
        add("errors.jsonl", "compile", pattern=pattern)
    for flags in [4, 288, -1]:
        add("errors.jsonl", "compile", pattern="a", flags=flags)
    add(
        "errors.jsonl",
        "compile",
        pattern="\\uD800",
        expected_error_override="parse: invalid Unicode code point",
        expected_error_contains="invalid Unicode code point",
        notes=(
            "CPython accepts lone surrogates in str patterns; Mojo String is "
            "valid UTF-8 and rejects invalid scalars"
        ),
    )
    add(
        "errors.jsonl",
        "compile",
        pattern="(?a-u:a)",
        expected_error_override="value: inline flags 'a' and 'u' cannot be turned off",
        expected_error_contains="cannot be turned off",
        notes="documented Mojo value: category for inline a/u removal; CPython raises re.error",
    )
    group_access_errors = [
        ("(a)", "a", "group_index", 99, -1),
        ("(a)", "a", "group_index", -1, -1),
        ("(a)", "a", "group_index", 2, -1),
        ("(a)", "a", "group_named", "missing", -1),
        ("(?P<x>a)", "a", "group_named", "y", -1),
    ]
    for pattern, string, op, arg, _ in group_access_errors:
        if op == "group_index":
            add("errors.jsonl", op, pattern=pattern, string=string, group_index=arg)
        else:
            add("errors.jsonl", op, pattern=pattern, string=string, repl=arg)
    # pattern-side errors through search/sub
    for pattern in ["(", "[", "a**", "\\q", "(?<=a*)b"]:
        add("errors.jsonl", "search", pattern=pattern, string="a")
        add("errors.jsonl", "sub", pattern=pattern, repl="X", string="a")
    # replacement errors through sub
    for pattern, repl, string in replacement_errors:
        add("errors.jsonl", "sub", pattern=pattern, repl=repl, string=string)

    # ------------------------------------------------------------------
    # unsupported.jsonl — deferred v0.1.0 features must reject deterministically
    # ------------------------------------------------------------------
    possessive_cat = "value: unsupported possessive quantifier"
    possessive_reason = "unsupported possessive quantifier"
    unsupported_patterns = [
        (r"\N{LATIN SMALL LETTER A}", "value: unsupported \\N escape", "unsupported \\N escape"),
        (r"\N{EM DASH}", "value: unsupported \\N escape", "unsupported \\N escape"),
        ("(?>a)", "value: unsupported atomic group", "unsupported atomic group"),
        ("(?>ab|cd)", "value: unsupported atomic group", "unsupported atomic group"),
        ("a++", possessive_cat, possessive_reason),
        ("a*+", possessive_cat, possessive_reason),
        ("a?+", possessive_cat, possessive_reason),
        ("a{2,3}+", possessive_cat, possessive_reason),
        ("(?:ab)++", possessive_cat, possessive_reason),
        ("a+++", possessive_cat, possessive_reason),
        ("(?(1)a|b)", "value: unsupported conditional group", "unsupported conditional group"),
        ("(?(x)a|b)", "value: unsupported conditional group", "unsupported conditional group"),
        ("(?L)a", "value: LOCALE inline flag", "LOCALE inline flag"),
        ("(?t)a", "value: unsupported TEMPLATE inline flag", "TEMPLATE inline flag"),
    ]
    for pattern, category, contains in unsupported_patterns:
        add(
            "unsupported.jsonl",
            "compile",
            pattern=pattern,
            expected_error_override=category,
            expected_error_contains=contains,
            notes="deferred v0.1.0 feature; must reject deterministically",
        )
    for flags, category, contains in [
        (1, "value: unsupported TEMPLATE flag", "TEMPLATE"),
        (4, "value: LOCALE flag", "LOCALE"),
        (128, "value: unsupported DEBUG flag", "DEBUG"),
        (512, "value: unsupported flag bits", "unsupported flag bits"),
        (1024, "value: unsupported flag bits", "unsupported flag bits"),
    ]:
        add(
            "unsupported.jsonl",
            "compile",
            pattern="a",
            flags=flags,
            expected_error_override=category,
            expected_error_contains=contains,
            notes="deferred/unsupported flag; deterministic Mojo rejection",
        )
    for flags, contains in [(1, "TEMPLATE"), (128, "DEBUG"), (512, "unsupported flag bits")]:
        add(
            "unsupported.jsonl",
            "search",
            pattern="a",
            flags=flags,
            string="a",
            expected_error_override="value:",
            expected_error_contains=contains,
            notes="unsupported flag via top-level operation; deterministic value error",
        )
    add(
        "unsupported.jsonl",
        "compile",
        pattern="a",
        flags=FLAG_ASCII | FLAG_UNICODE,
        expected_error_override="value: ASCII and UNICODE flags are incompatible",
        expected_error_contains="ASCII and UNICODE",
        notes="CPython also rejects; deterministic Mojo category",
    )

    return files
