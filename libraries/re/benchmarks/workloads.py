"""Deterministic regex benchmark workloads and binary dataset codec.

The workload definitions are shared by dataset generation, the native Mojo
benchmark driver, the CPython 3.12.3 benchmark driver, validation, and result
reporting. Input payloads are generated deterministically from named kinds and
sizes; no randomness is required for the committed workload matrix.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

DATASET_MAGIC = b"PMR5DS01"
VALIDATION_MAGIC = b"PMR5VAL1"

# Operation codes shared with the Mojo and CPython drivers.
OP_PREPARE_ONLY = 0
OP_COMPILE = 1
OP_SEARCH = 2
OP_MATCH = 3
OP_FULLMATCH = 4
OP_FINDALL = 5
OP_FINDITER = 6
OP_SPLIT = 7
OP_SUB = 8
OP_SUBN = 9
OP_ESCAPE = 10
OP_COMPILE_SEARCH = 11

OPERATION_NAMES = {
    OP_PREPARE_ONLY: "prepare_only",
    OP_COMPILE: "compile",
    OP_SEARCH: "search",
    OP_MATCH: "match",
    OP_FULLMATCH: "fullmatch",
    OP_FINDALL: "findall",
    OP_FINDITER: "finditer",
    OP_SPLIT: "split",
    OP_SUB: "sub",
    OP_SUBN: "subn",
    OP_ESCAPE: "escape",
    OP_COMPILE_SEARCH: "compile_search",
}

# Flags use the same bit values as CPython re and mojo_re.common.
FLAG_IGNORECASE = 2
FLAG_MULTILINE = 8
FLAG_DOTALL = 16
FLAG_VERBOSE = 64
FLAG_ASCII = 256


@dataclass(frozen=True)
class Workload:
    id: str
    category: str
    operation: str
    op: int
    pattern: str
    input_kind: str | None = None
    input_size: int = 0
    input_seed: int = 0
    flags: int = 0
    arg1: int = 0
    arg2: int = -1
    repl: str = ""
    reps: int = 1
    warmups: int = 2
    samples: int = 7
    notes: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)

    @property
    def input_key(self) -> tuple[str, int, int] | None:
        if self.input_kind is None:
            return None
        return (self.input_kind, self.input_size, self.input_seed)


def _repeat_to_size(unit: str, size: int) -> str:
    if size <= 0:
        return ""
    if not unit:
        return ""
    return (unit * ((size + len(unit) - 1) // len(unit)))[:size]


PROSE_UNIT = (
    "lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod "
    "tempor incididunt ut labore et dolore magna aliqua "
)
WORDS_UNIT = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu "
DIGITS_UNIT = "123 4567 89 0 11 222 "
MIXED_UNIT = "abc123-XYZ_ 456 ab12-QRS_ 789 "
CSV_UNIT = "alpha,beta,gamma,delta,epsilon,zeta,"
CAPTURE_UNIT = "key=value num=12345 id=9876 name=alpha "
PAIRS_UNIT = "foo-foo bar-bar baz-baz qux-qux "
PAIRS_CASE_UNIT = "Foo-foo Bar-bar Baz-baz Qux-qux "
PAIRS_FAIL_UNIT = "foo=bar baz=qux alpha=beta "
UNICODE_UNIT = (
    "\u03b1\u03b2\u03b3 \u0661\u0662\u0663 \u00e9lan \u6771\u4eac \U0001f600 e\u0301clair "
)
ASCII_CASE_UNIT = "The Quick Brown Fox Jumps Over The Lazy Dog "
NONBMP_UNIT = "\U0001f600\U0001f680\U00010437 "
ALT_WORD_UNIT = " ".join(f"w{i:03d}" for i in range(64)) + " "


def _prose_fill(size: int) -> str:
    return _repeat_to_size(PROSE_UNIT, size)


@lru_cache(maxsize=256)
def make_input(kind: str, size: int, seed: int = 0) -> str:
    """Return a deterministic input string for a workload kind and size."""
    _ = seed
    if kind == "prose_start":
        if size < len("needle"):
            return "needle"[:size]
        return ("needle" + _prose_fill(size - len("needle")))[:size]
    if kind == "prose_mid":
        needle = "needle"
        if size < len(needle):
            return needle[:size]
        left_size = (size - len(needle)) // 2
        right_size = size - len(needle) - left_size
        return _prose_fill(left_size) + needle + _prose_fill(right_size)
    if kind == "prose_end":
        if size < len("needle"):
            return "needle"[:size]
        return _prose_fill(size - len("needle")) + "needle"
    if kind == "prose" or kind == "prose_none":
        return _prose_fill(size)
    if kind == "prose_capture_end":
        suffix = " word needle"
        if size < len(suffix):
            return suffix[:size]
        return _prose_fill(size - len(suffix)) + suffix
    if kind == "words":
        return _repeat_to_size(WORDS_UNIT, size)
    if kind == "digits_sep":
        return _repeat_to_size(DIGITS_UNIT, size)
    if kind == "mixed_ascii":
        return _repeat_to_size(MIXED_UNIT, size)
    if kind == "csv":
        return _repeat_to_size(CSV_UNIT, size)
    if kind == "capture_input":
        return _repeat_to_size(CAPTURE_UNIT, size)
    if kind == "pairs":
        return _repeat_to_size(PAIRS_UNIT, size)
    if kind == "pairs_case":
        return _repeat_to_size(PAIRS_CASE_UNIT, size)
    if kind == "pairs_fail":
        return _repeat_to_size(PAIRS_FAIL_UNIT, size)
    if kind == "unicode_mix":
        return _repeat_to_size(UNICODE_UNIT, size)
    if kind == "nonbmp":
        return _repeat_to_size(NONBMP_UNIT, size)
    if kind == "ascii_case":
        return _repeat_to_size(ASCII_CASE_UNIT, size)
    if kind == "alt_words":
        return _repeat_to_size(ALT_WORD_UNIT, size)
    if kind == "a_run":
        return "a" * size
    if kind == "b_run":
        return "b" * size
    if kind == "a_then_b":
        if size <= 0:
            return ""
        return "a" * (size - 1) + "b"
    if kind == "lines":
        lines: list[str] = []
        total = 0
        index = 0
        while total < size:
            line = f"line{index:06d} value={index % 1000}\n"
            lines.append(line)
            total += len(line)
            index += 1
        return "".join(lines)[:size]
    raise ValueError(f"unknown input kind: {kind}")


def _schedule(op: int, size: int) -> tuple[int, int, int]:
    """Return (reps, warmups, samples) for an operation and input size."""
    if op == OP_COMPILE:
        if size <= 512:
            return 1, 5, 51
        if size <= 8192:
            return 1, 3, 25
        return 1, 3, 13
    if op == OP_ESCAPE:
        if size <= 64:
            return 1000, 2, 9
        return 100, 2, 7
    if op == OP_COMPILE_SEARCH:
        if size <= 200000:
            return 1, 2, 15
        return 1, 1, 7
    if op in (OP_SUB, OP_SUBN, OP_FINDALL, OP_FINDITER, OP_SPLIT):
        if size <= 200:
            return 50, 2, 7
        if size <= 2000:
            return 15, 2, 7
        if size <= 20000:
            return 4, 2, 7
        if size <= 200000:
            return 1, 2, 5
        return 1, 1, 5
    if size <= 200:
        return 100, 2, 7
    if size <= 2000:
        return 30, 2, 7
    if size <= 20000:
        return 8, 2, 7
    if size <= 200000:
        return 2, 2, 5
    return 1, 1, 5


def _make(
    identifier: str,
    category: str,
    op: int,
    pattern: str,
    *,
    input_kind: str | None = None,
    input_size: int = 0,
    input_seed: int = 0,
    flags: int = 0,
    arg1: int = 0,
    arg2: int = -1,
    repl: str = "",
    reps: int | None = None,
    warmups: int | None = None,
    samples: int | None = None,
    notes: str = "",
    tags: tuple[str, ...] = (),
) -> Workload:
    default_reps, default_warmups, default_samples = _schedule(
        op, input_size if input_kind is not None else len(pattern)
    )
    return Workload(
        id=identifier,
        category=category,
        operation=OPERATION_NAMES[op],
        op=op,
        pattern=pattern,
        input_kind=input_kind,
        input_size=input_size,
        input_seed=input_seed,
        flags=flags,
        arg1=arg1,
        arg2=arg2,
        repl=repl,
        reps=default_reps if reps is None else reps,
        warmups=default_warmups if warmups is None else warmups,
        samples=default_samples if samples is None else samples,
        notes=notes,
        tags=tags,
    )


def _compilation_workloads() -> list[Workload]:
    out: list[Workload] = []
    small = [
        ("comp_literal_small", "needle"),
        ("comp_class_small", r"[A-Za-z0-9_]+"),
        ("comp_alternation_small", "alpha|beta|gamma|delta"),
        ("comp_capture_small", "(a)(b)(c)(d)"),
        ("comp_named_small", "(?P<one>a)(?P<two>b)(?P<three>c)"),
        ("comp_nested_small", "(((a)(b))(c(d)))"),
        ("comp_quantifier_small", "a{1,100}b+c*"),
        ("comp_lazy_small", "a+?b*?c??"),
        ("comp_backref_small", "(?P<word>[a-z]+)-(?P=word)"),
        ("comp_lookahead_small", "(?=(a+))a+b"),
        ("comp_lookbehind_small", "(?<=abc)def"),
        ("comp_unicode_small", r"\w+@\w+\.\w+"),
        ("comp_verbose_small", "(?x) \\d+ # digits\n - \\w+ # word"),
        (
            "comp_many_alternatives_small",
            "|".join(f"alt{i:02d}" for i in range(16)),
        ),
    ]
    for name, pattern in small:
        out.append(_make(name, "compilation", OP_COMPILE, pattern, notes="small pattern"))

    for size in (16, 256, 4096, 32768, 131072):
        out.append(
            _make(
                f"comp_literal_{size}",
                "compilation",
                OP_COMPILE,
                "a" * size,
                notes=f"literal pattern length {size}",
                tags=("size_sweep",),
            )
        )
    for ranges in (2, 32, 512, 4096):
        pattern = "[a-z" * ranges + "]"
        out.append(
            _make(
                f"comp_class_ranges_{len(pattern)}",
                "compilation",
                OP_COMPILE,
                pattern,
                notes=f"character-class ranges {ranges}",
                tags=("size_sweep",),
            )
        )
    for alternatives in (4, 32, 256, 2048):
        pattern = "|".join(f"w{i:04d}" for i in range(alternatives))
        out.append(
            _make(
                f"comp_alternation_{len(pattern)}",
                "compilation",
                OP_COMPILE,
                pattern,
                notes=f"alternation count {alternatives}",
                tags=("size_sweep",),
            )
        )
    for groups in (2, 16, 128, 512):
        pattern = "(a)" * groups
        out.append(
            _make(
                f"comp_groups_{groups}",
                "compilation",
                OP_COMPILE,
                pattern,
                notes=f"capturing group count {groups}",
                tags=("size_sweep",),
            )
        )
    return out


def _feature_workloads() -> list[Workload]:
    out: list[Workload] = []

    def add(
        identifier: str,
        category: str,
        op: int,
        pattern: str,
        *,
        kind: str | None = None,
        size: int = 0,
        flags: int = 0,
        arg1: int = 0,
        arg2: int = -1,
        repl: str = "",
        reps: int | None = None,
        notes: str = "",
    ) -> None:
        out.append(
            _make(
                identifier,
                category,
                op,
                pattern,
                input_kind=kind,
                input_size=size,
                flags=flags,
                arg1=arg1,
                arg2=arg2,
                repl=repl,
                reps=reps,
                notes=notes,
            )
        )

    # Simple matching.
    add(
        "match_literal_search_start",
        "matching",
        OP_SEARCH,
        "needle",
        kind="prose_start",
        size=10000,
    )
    add("match_literal_search_mid", "matching", OP_SEARCH, "needle", kind="prose_mid", size=10000)
    add("match_literal_search_end", "matching", OP_SEARCH, "needle", kind="prose_end", size=10000)
    add("match_literal_search_none", "matching", OP_SEARCH, "needle", kind="prose_none", size=10000)
    add("match_literal_prefix", "matching", OP_MATCH, "needle", kind="prose_start", size=10000)
    add("match_literal_prefix_fail", "matching", OP_MATCH, "needle", kind="prose_mid", size=10000)
    add("match_fullmatch_arun", "matching", OP_FULLMATCH, "a+", kind="a_run", size=10000)
    add(
        "match_class_search",
        "matching",
        OP_SEARCH,
        r"[A-Z]{3}\d{3}",
        kind="mixed_ascii",
        size=10000,
    )
    add("match_digit_search", "matching", OP_SEARCH, r"\d+", kind="digits_sep", size=10000)
    add("match_word_search", "matching", OP_SEARCH, r"\bgamma\b", kind="words", size=10000)
    add("match_empty_search", "matching", OP_SEARCH, "a*", kind="b_run", size=10000)
    add("match_escape_small", "matching", OP_ESCAPE, "a.b c", reps=1000)
    add(
        "match_escape_large",
        "matching",
        OP_ESCAPE,
        "a.b c*" * 200,
        reps=100,
        notes="escape 1200-character input",
    )

    # Quantifiers.
    add("quant_plus_greedy", "quantifiers", OP_SEARCH, "a+", kind="a_run", size=10000)
    add("quant_star_empty", "quantifiers", OP_SEARCH, "a*", kind="b_run", size=1000)
    add("quant_braces", "quantifiers", OP_SEARCH, "a{1,100}", kind="a_run", size=10000)
    add("quant_greedy_backtrack", "quantifiers", OP_SEARCH, "a+ab", kind="a_then_b", size=10000)
    add("quant_lazy_backtrack", "quantifiers", OP_SEARCH, "a+?b", kind="a_then_b", size=10000)
    add("quant_star_findall_empty", "quantifiers", OP_FINDALL, "a*", kind="b_run", size=1000)
    add("quant_empty_finditer", "quantifiers", OP_FINDITER, "", kind="words", size=1000)
    add("quant_lazy_findall", "quantifiers", OP_FINDALL, "a+?", kind="a_run", size=1000)

    # Alternation.
    add(
        "alt_multi_search",
        "alternation",
        OP_SEARCH,
        "alpha|beta|gamma|delta",
        kind="words",
        size=10000,
    )
    add(
        "alt_shared_prefix",
        "alternation",
        OP_SEARCH,
        "alphabet|alpha|alpine",
        kind="words",
        size=10000,
    )
    add(
        "alt_long_reverse",
        "alternation",
        OP_SEARCH,
        "|".join(f"w{i:03d}" for i in range(63, -1, -1)),
        kind="alt_words",
        size=10000,
        notes="64 alternatives with match on last alternative",
    )
    add("alt_late", "alternation", OP_SEARCH, "needle|other", kind="prose_end", size=10000)
    add("alt_empty_alternative", "alternation", OP_FINDALL, "a|", kind="a_run", size=1000)

    # Captures.
    add("cap_single_search", "captures", OP_SEARCH, "([a-z]+)", kind="words", size=10000)
    add("cap_multi_search", "captures", OP_SEARCH, r"(\w+)=(\d+)", kind="capture_input", size=10000)
    add("cap_nested_search", "captures", OP_SEARCH, "(([a-z]+) ([a-z]+))", kind="words", size=10000)
    add(
        "cap_named_search",
        "captures",
        OP_SEARCH,
        r"(?P<key>\w+)=(?P<val>\d+)",
        kind="capture_input",
        size=10000,
    )
    add("cap_repeated_search", "captures", OP_SEARCH, "([a-z]+ )+", kind="words", size=10000)
    add(
        "cap_findall_multi",
        "captures",
        OP_FINDALL,
        r"(\w+)=(\d+)",
        kind="capture_input",
        size=10000,
    )
    add(
        "cap_finditer_multi",
        "captures",
        OP_FINDITER,
        r"(\w+)=(\d+)",
        kind="capture_input",
        size=1000,
    )

    # Backreferences.
    add(
        "ref_success_search",
        "backreferences",
        OP_SEARCH,
        r"(?P<word>[a-z]+)-(?P=word)",
        kind="pairs",
        size=10000,
    )
    add(
        "ref_fail_search",
        "backreferences",
        OP_SEARCH,
        r"(?P<word>[a-z]+)-(?P=word)",
        kind="pairs_fail",
        size=10000,
    )
    add("ref_repeated_content", "backreferences", OP_SEARCH, r"(a+)\1", kind="a_run", size=10000)
    add(
        "ref_icase_success",
        "backreferences",
        OP_SEARCH,
        r"(?i)(?P<w>[a-z]+)-(?P=w)",
        kind="pairs_case",
        size=10000,
    )

    # Lookaround.
    add("lookahead_positive", "lookaround", OP_SEARCH, "alpha(?= beta)", kind="words", size=10000)
    add("lookahead_negative", "lookaround", OP_SEARCH, "theta(?! alpha)", kind="words", size=10000)
    add("lookbehind_positive", "lookaround", OP_SEARCH, "(?<=alpha )beta", kind="words", size=10000)
    add(
        "lookbehind_negative", "lookaround", OP_SEARCH, "(?<!alpha )gamma", kind="words", size=10000
    )
    add("assert_nested", "lookaround", OP_SEARCH, "(?=(?=alpha))alpha", kind="words", size=10000)
    add("assert_capture", "lookaround", OP_SEARCH, "(?=(alpha))alpha", kind="words", size=10000)

    # Unicode.
    add("uni_word_findall", "unicode", OP_FINDALL, r"\w+", kind="unicode_mix", size=1000)
    add("uni_digit_findall", "unicode", OP_FINDALL, r"\d+", kind="unicode_mix", size=1000)
    add("uni_space_findall", "unicode", OP_FINDALL, r"\s+", kind="unicode_mix", size=1000)
    add("uni_casefold_search", "unicode", OP_SEARCH, r"(?i)ÉLAN", kind="unicode_mix", size=10000)
    add(
        "uni_greek_icase_search",
        "unicode",
        OP_SEARCH,
        r"(?i)[α-ω]+",
        kind="unicode_mix",
        size=10000,
    )
    add("uni_nonbmp_search", "unicode", OP_SEARCH, "🚀", kind="nonbmp", size=10000)
    add(
        "uni_ascii_word_findall",
        "unicode",
        OP_FINDALL,
        r"(?a)\w+",
        kind="unicode_mix",
        size=1000,
    )
    add(
        "uni_ascii_digit_search",
        "unicode",
        OP_SEARCH,
        r"(?a)\d+",
        kind="unicode_mix",
        size=10000,
    )
    add(
        "uni_ascii_case_search",
        "unicode",
        OP_SEARCH,
        r"(?i)QUICK BROWN",
        kind="ascii_case",
        size=10000,
    )
    add(
        "uni_multiline_lines",
        "unicode",
        OP_SEARCH,
        r"^line\d+",
        kind="lines",
        size=10000,
        flags=FLAG_MULTILINE,
    )
    add(
        "uni_dotall_lines",
        "unicode",
        OP_SEARCH,
        r"line000000.*line000100",
        kind="lines",
        size=10000,
        flags=FLAG_DOTALL,
    )
    add("uni_newline_value", "unicode", OP_SEARCH, r"value=\d+", kind="lines", size=10000)

    # Replacement and splitting.
    add(
        "rep_simple_sub",
        "replacement",
        OP_SUB,
        "a",
        kind="prose",
        size=10000,
        repl="b",
    )
    add(
        "rep_capture_sub",
        "replacement",
        OP_SUB,
        r"(\w+)=(\d+)",
        kind="capture_input",
        size=10000,
        repl=r"\2:\1",
    )
    add(
        "rep_named_sub",
        "replacement",
        OP_SUB,
        r"(?P<key>\w+)=(?P<val>\d+)",
        kind="capture_input",
        size=10000,
        repl=r"\g<val>=\g<key>",
    )
    add(
        "rep_large_output_sub",
        "replacement",
        OP_SUB,
        "a",
        kind="a_run",
        size=100000,
        repl="aa",
        notes="output 2x input size",
    )
    add(
        "rep_subn_digits",
        "replacement",
        OP_SUBN,
        r"\d+",
        kind="digits_sep",
        size=10000,
        repl="#",
    )
    add(
        "rep_unicode_sub",
        "replacement",
        OP_SUB,
        "α",
        kind="unicode_mix",
        size=1000,
        repl="A",
    )
    add("split_simple", "splitting", OP_SPLIT, ",", kind="csv", size=10000)
    add("split_capture", "splitting", OP_SPLIT, "(,)", kind="csv", size=10000)
    add("split_maxsplit", "splitting", OP_SPLIT, ",", kind="csv", size=10000, arg1=100)
    add("split_many", "splitting", OP_SPLIT, ",", kind="csv", size=100000)

    # Combined compile + match workflows.
    add(
        "compile_search_small",
        "compilation",
        OP_COMPILE_SEARCH,
        "needle",
        kind="prose_mid",
        size=1000,
    )
    add(
        "compile_search_medium",
        "compilation",
        OP_COMPILE_SEARCH,
        r"(?P<word>[a-z]+)",
        kind="words",
        size=10000,
    )
    add(
        "compile_search_large",
        "compilation",
        OP_COMPILE_SEARCH,
        "needle",
        kind="prose_mid",
        size=100000,
    )
    return out


def _scaling_workloads() -> list[Workload]:
    out: list[Workload] = []
    sizes = (100, 1000, 10000, 100000, 1000000)

    def add(
        identifier: str,
        op: int,
        pattern: str,
        kind: str,
        size: int,
        *,
        repl: str = "",
        arg1: int = 0,
        notes: str = "",
    ) -> None:
        out.append(
            _make(
                identifier,
                "scaling",
                op,
                pattern,
                input_kind=kind,
                input_size=size,
                repl=repl,
                arg1=arg1,
                notes=notes,
                tags=("scale",),
            )
        )

    for size in sizes:
        add(f"scale_search_mid_{size}", OP_SEARCH, "needle", "prose_mid", size)
        add(f"scale_search_nomatch_{size}", OP_SEARCH, "needle", "prose_none", size)
        add(f"scale_match_start_{size}", OP_MATCH, "needle", "prose_start", size)
        add(f"scale_fullmatch_{size}", OP_FULLMATCH, "a+", "a_run", size)
        add(f"scale_findall_digits_{size}", OP_FINDALL, r"\d+", "digits_sep", size)
        add(f"scale_finditer_literal_{size}", OP_FINDITER, "needle", "prose_mid", size)
        add(f"scale_sub_{size}", OP_SUB, "a", "a_run", size, repl="b")
        add(
            f"scale_capture_{size}",
            OP_SEARCH,
            "([a-z]+) needle",
            "prose_capture_end",
            size,
        )
        add(f"scale_split_{size}", OP_SPLIT, ",", "csv", size)

    for size in (100, 1000, 10000, 100000):
        add(f"scale_subn_{size}", OP_SUBN, r"\d+", "digits_sep", size, repl="#")
    return out


def _backtracking_workloads() -> list[Workload]:
    out: list[Workload] = []

    def add(
        identifier: str,
        op: int,
        pattern: str,
        kind: str,
        size: int,
        *,
        reps: int | None = None,
        samples: int | None = None,
        notes: str = "",
    ) -> None:
        out.append(
            _make(
                identifier,
                "backtracking",
                op,
                pattern,
                input_kind=kind,
                input_size=size,
                reps=reps,
                samples=samples,
                notes=notes,
                tags=("backtracking",),
            )
        )

    for size in (100, 1000, 10000, 100000):
        add(f"bt_greedy_success_{size}", OP_SEARCH, "a+ab", "a_then_b", size)
        add(f"bt_lazy_success_{size}", OP_SEARCH, "a+?b", "a_then_b", size)
        add(f"bt_greedy_late_{size}", OP_SEARCH, ".*needle", "prose_end", size)
        add(f"bt_lazy_late_{size}", OP_SEARCH, ".*?needle", "prose_end", size)
        add(f"bt_backref_scale_{size}", OP_SEARCH, r"(a+)\1", "a_run", size)
        add(f"bt_assertion_scale_{size}", OP_SEARCH, "(?=(a+))a+", "a_run", size)
        add(f"bt_late_failure_{size}", OP_FULLMATCH, "a+b", "a_run", size)

    for size in (6, 10, 14, 18):
        add(
            f"bt_ambiguous_alt_{size}",
            OP_SEARCH,
            "(a|aa)+b",
            "a_run",
            size,
            reps=100,
            samples=7,
            notes="small controlled overlap-prefix failure (no b)",
        )
    for size in (4, 6, 8, 10):
        add(
            f"bt_nested_quantifier_{size}",
            OP_SEARCH,
            "(a+)+b",
            "a_run",
            size,
            reps=50,
            samples=7,
            notes="small controlled nested-repetition failure (no b)",
        )
    add(
        "bt_nested_assertion",
        OP_SEARCH,
        "(?=(?=a))a+",
        "a_run",
        10000,
        notes="nested positive lookahead",
    )
    return out


def timing_workloads() -> list[Workload]:
    workloads = (
        _compilation_workloads()
        + _feature_workloads()
        + _scaling_workloads()
        + _backtracking_workloads()
    )
    identifiers = [workload.id for workload in workloads]
    if len(set(identifiers)) != len(identifiers):
        duplicates = sorted({value for value in identifiers if identifiers.count(value) > 1})
        raise ValueError(f"duplicate workload ids: {duplicates}")
    return workloads


def memory_workloads() -> list[Workload]:
    out: list[Workload] = []

    def add(
        identifier: str,
        op: int,
        pattern: str,
        *,
        kind: str | None = None,
        size: int = 0,
        repl: str = "",
        reps: int = 1,
        notes: str = "",
    ) -> None:
        out.append(
            _make(
                identifier,
                "memory",
                op,
                pattern,
                input_kind=kind,
                input_size=size,
                repl=repl,
                reps=reps,
                warmups=0,
                samples=1,
                notes=notes,
                tags=("memory",),
            )
        )

    add("mem_compile_small", OP_COMPILE, "a" * 100, notes="compile 100-codepoint literal")
    add(
        "mem_compile_large",
        OP_COMPILE,
        "a" * 65536,
        notes="compile 65536-codepoint literal",
    )
    add("mem_single_match_10k", OP_SEARCH, "needle", kind="prose_mid", size=10000)
    add("mem_single_match_1m", OP_SEARCH, "needle", kind="prose_mid", size=1000000)
    add(
        "mem_repeated_match_1k",
        OP_SEARCH,
        "needle",
        kind="prose_mid",
        size=1000,
        reps=1000,
        notes="1000 repeated search operations in one process",
    )
    add("mem_findall_1m", OP_FINDALL, r"\d+", kind="digits_sep", size=1000000)
    add("mem_finditer_1m", OP_FINDITER, r"\d+", kind="digits_sep", size=1000000)
    add(
        "mem_capture_heavy_1m",
        OP_SEARCH,
        "((((a+))))",
        kind="a_run",
        size=1000000,
        notes="four nested groups capturing a 1M input",
    )
    add(
        "mem_replacement_1m",
        OP_SUB,
        "a",
        kind="a_run",
        size=1000000,
        repl="aa",
        notes="output 2M bytes",
    )
    add("mem_split_1m", OP_SPLIT, ",", kind="csv", size=1000000)
    add("mem_large_input_1m_nomatch", OP_SEARCH, "needle", kind="prose_none", size=1000000)
    return out


def prepare_only_workload(workload: Workload) -> Workload:
    """Return a load-input-only baseline workload for memory measurement."""
    return Workload(
        id=workload.id + "__prep",
        category=workload.category,
        operation=OPERATION_NAMES[OP_PREPARE_ONLY],
        op=OP_PREPARE_ONLY,
        pattern=workload.pattern,
        input_kind=workload.input_kind,
        input_size=workload.input_size,
        input_seed=workload.input_seed,
        flags=workload.flags,
        arg1=workload.arg1,
        arg2=workload.arg2,
        repl=workload.repl,
        reps=0,
        warmups=0,
        samples=1,
        notes="prepare-only memory baseline",
        tags=("memory", "prepare"),
    )


def selected_workloads(name: str) -> list[Workload]:
    if name == "timing":
        return timing_workloads()
    if name == "memory":
        return memory_workloads()
    raise ValueError(f"unknown workload set: {name}")


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _enc_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return _u32(len(raw)) + raw


def encode_dataset(workloads: list[Workload]) -> bytes:
    payloads: list[str] = []
    payload_index: dict[tuple[str, int, int], int] = {}
    records: list[bytes] = []
    for workload in workloads:
        key = workload.input_key
        if key is None:
            index = -1
        else:
            if key not in payload_index:
                payload_index[key] = len(payloads)
                payloads.append(make_input(*key))
            index = payload_index[key]
        record = (
            _enc_string(workload.id)
            + bytes([workload.op])
            + _i64(workload.flags)
            + _enc_string(workload.pattern)
            + _i64(index)
            + _i64(workload.arg1)
            + _i64(workload.arg2)
            + _enc_string(workload.repl)
            + _i64(workload.reps)
            + _i64(workload.warmups)
            + _i64(workload.samples)
        )
        records.append(record)
    body = bytearray(DATASET_MAGIC)
    body += _u32(len(payloads))
    for payload in payloads:
        body += _enc_string(payload)
    body += _u32(len(records))
    for record in records:
        body += record
    return bytes(body)


def write_dataset(path: Path, workloads: list[Workload]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encode_dataset(workloads))


def workload_metadata(workload: Workload, *, groups: int | None = None) -> dict[str, Any]:
    input_codepoints = None
    input_bytes = None
    if workload.input_kind is not None:
        text = make_input(workload.input_kind, workload.input_size, workload.input_seed)
        input_codepoints = len(text)
        input_bytes = len(text.encode("utf-8"))
    data: dict[str, Any] = {
        "id": workload.id,
        "category": workload.category,
        "operation": workload.operation,
        "pattern": workload.pattern,
        "pattern_codepoints": len(workload.pattern),
        "pattern_bytes": len(workload.pattern.encode("utf-8")),
        "pattern_groups": groups,
        "flags": workload.flags,
        "input_kind": workload.input_kind,
        "input_size": workload.input_size,
        "input_seed": workload.input_seed,
        "input_codepoints": input_codepoints,
        "input_bytes": input_bytes,
        "arg1": workload.arg1,
        "arg2": workload.arg2,
        "repl": workload.repl,
        "reps": workload.reps,
        "warmups": workload.warmups,
        "samples": workload.samples,
        "notes": workload.notes,
        "tags": list(workload.tags),
    }
    return data
