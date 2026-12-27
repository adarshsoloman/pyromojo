#!/usr/bin/env python3
"""Deterministic CPython `re` behavioral probes for PyroMojo `re` Phase 1.

This script is a reconnaissance/oracle artifact. It is intentionally
independent of the Mojo implementation and uses only the Python standard
library. It records observed CPython 3.12.3 behavior for reuse and extension
during Phase 3 differential testing.

Run with the pinned oracle:

    /usr/bin/python3.12 libraries/re/probes/cpython_behavior_probes.py \
        libraries/re/probes/cpython_behavior_results.json

The script does not modify the repository unless an explicit output path is
given. Results are deterministic for a fixed CPython build.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ORACLE_VERSION = "3.12.3"


def _match_record(m: re.Match[str] | None) -> Any:
    if m is None:
        return None
    groups = m.groups()
    return {
        "span": list(m.span()),
        "group": m.group(0),
        "groups": [None if g is None else g for g in groups],
        "regs": [list(r) for r in m.regs],
        "groupdict": dict(m.groupdict()),
        "lastindex": m.lastindex,
        "lastgroup": m.lastgroup,
        "pos": m.pos,
        "endpos": m.endpos,
    }


def _call(fn):
    try:
        return {"ok": True, "value": fn()}
    except Exception as exc:  # noqa: BLE001 - oracle records exception classes
        record = {
            "type": type(exc).__name__,
            "message": str(exc),
        }
        if isinstance(exc, re.error):
            record.update(
                {
                    "msg": exc.msg,
                    "pattern": exc.pattern,
                    "pos": exc.pos,
                    "lineno": exc.lineno,
                    "colno": exc.colno,
                }
            )
        return {"ok": False, "error": record}


def _compile_case(pattern: Any, flags: int = 0) -> dict[str, Any]:
    return _call(
        lambda: {
            "groups": re.compile(pattern, flags).groups,
            "groupindex": dict(re.compile(pattern, flags).groupindex),
            "flags": re.compile(pattern, flags).flags,
        }
    )


def _match_op(pattern: str, text: str, flags: int = 0) -> dict[str, Any]:
    """Probe search/match/fullmatch on one pattern and string."""

    def _run():
        p = re.compile(pattern, flags)
        return {
            "search": _match_record(p.search(text)),
            "match": _match_record(p.match(text)),
            "fullmatch": _match_record(p.fullmatch(text)),
        }

    return _call(_run)


def _compile_match_case(
    pattern: str,
    text: str,
    flags: int = 0,
    pos: int = 0,
    endpos: int = -1,
) -> dict[str, Any]:
    def _run():
        p = re.compile(pattern, flags)
        end = len(text) if endpos == -1 else endpos
        return {
            "search": _match_record(p.search(text, pos, end)),
            "findall": p.findall(text, pos, end),
            "finditer": [list(m.span()) for m in p.finditer(text, pos, end)],
        }

    return _call(_run)


def run_probes() -> dict[str, Any]:
    flags_table = {
        name: int(getattr(re, name))
        for name in [
            "NOFLAG",
            "TEMPLATE",
            "IGNORECASE",
            "LOCALE",
            "MULTILINE",
            "DOTALL",
            "UNICODE",
            "VERBOSE",
            "DEBUG",
            "ASCII",
            "T",
            "I",
            "L",
            "M",
            "S",
            "U",
            "X",
            "A",
        ]
    }

    api_inventory = {
        "version": re.__version__,
        "all": list(re.__all__),
        "dir_public": sorted(n for n in dir(re) if not n.startswith("_")),
        "pattern_attrs": sorted(n for n in dir(re.compile("")) if not n.startswith("_")),
        "match_attrs": sorted(n for n in dir(re.match("", "")) if not n.startswith("_")),
        "flags": flags_table,
        "sre": {
            "magic": __import__("_sre").MAGIC,
            "maxrepeat": __import__("_sre").MAXREPEAT,
            "maxgroups": __import__("_sre").MAXGROUPS,
            "codesize": __import__("_sre").CODESIZE,
        },
    }

    # --- reader/matching operations -------------------------------------
    operation_cases = {
        "search_match_fullmatch": [
            _match_op(p, s)
            for p, s in [
                ("abc", "abc"),
                ("abc", "xabc"),
                ("b", "abc"),
                ("", ""),
                ("a", ""),
                ("a*", "bbb"),
                ("a*", ""),
                ("a+?", "aaa"),
                ("a+", "aaa"),
                ("(a)(b)?", "a"),
                ("(a)(b)?", "ab"),
                ("(?P<x>a)(?P<y>b)?", "a"),
                ("(a)\\1", "aa"),
                ("(a)\\1", "ab"),
                ("(a)?\\1", "b"),
                ("a(?=b)", "ab"),
                ("a(?!b)", "ac"),
                ("(?<=a)b", "ab"),
                ("(?<!a)b", "cb"),
                ("^b$", "a\nb\nc"),
                ("\\w+", "héllo"),
                ("\\d+", "١٢٣"),
                ("(?a)\\d+", "١٢٣"),
                ("(?i)é", "É"),
                ("(?i)ss", "ß"),
                ("(?i)k", "K"),
                ("[]]", "]"),
                ("[^]]", "a]b"),
                ("[a-]", "a-"),
                ("[--0]", "-./0"),
                ("(?i)[a-z]+", "AbCé"),
                ("(?i)[^a]", "aA"),
                ("(?i)s", "sSſ"),
                ("(?i)k", "kKK"),
                ("(?i)i", "iIİı"),
                ("(?i)(s)\\1", "sS"),
                ("(?i)(s)\\1", "sſ"),
            ]
        ],
        "empty_match_iteration": [
            {
                "pattern": p,
                "string": s,
                "findall": _call(lambda p=p, s=s: re.findall(p, s)),
                "finditer": _call(lambda p=p, s=s: [list(m.span()) for m in re.finditer(p, s)]),
                "split": _call(lambda p=p, s=s: re.split(p, s)),
                "sub": _call(lambda p=p, s=s: re.sub(p, "-", s)),
                "subn": _call(lambda p=p, s=s: re.subn(p, "-", s)),
            }
            for p in ["", "x*", "|a", "(a)?", "a*"]
            for s in ["", "a", "abxd"]
        ],
        "findall_shape": [
            {
                "pattern": p,
                "string": s,
                "findall": _call(lambda p=p, s=s: re.findall(p, s)),
            }
            for p, s in [
                (r"a", "banana"),
                (r"(a)", "banana"),
                (r"(a)(b)?", "a ab"),
                (r"(a*)", "aa"),
                (r"(a)?", "b"),
                (r"(?P<x>a)", "a"),
            ]
        ],
        "split_shape": [
            {
                "pattern": p,
                "string": s,
                "maxsplit": n,
                "result": _call(lambda p=p, s=s, n=n: re.split(p, s, maxsplit=n)),
            }
            for p, s, n in [
                (r",", "a,b,c", 0),
                (r",", "a,b,c", 1),
                (r",", "a,b,c", -1),
                (r"(,)", "a,b,c", 0),
                (r"(a)(b)?", "a", 0),
                (r"", "ab", 0),
                (r"x*", "abxd", 0),
                (r"x*", "abxd", 1),
                (r"", "", 0),
            ]
        ],
        "sub_replacement": [
            {
                "pattern": p,
                "repl": r,
                "string": s,
                "count": n,
                "result": _call(lambda p=p, r=r, s=s, n=n: re.sub(p, r, s, count=n)),
                "subn": _call(lambda p=p, r=r, s=s, n=n: re.subn(p, r, s, count=n)),
            }
            for p, r, s, n in [
                (r"a", "X", "banana", 0),
                (r"a", "X", "banana", 2),
                (r"a", "X", "banana", -1),
                (r"(a)(b)?", r"<\1|\2>", "ab a", 0),
                (r"(?P<x>a)", r"<\g<x>>", "a", 0),
                (r"a", r"\g<0>\g<0>", "a", 0),
                (r"a", r"\n\t\\", "a", 0),
                (r"a", r"\0\07\077\101", "a", 0),
                (r"(a)", r"\2", "a", 0),
                (r"(a)", r"\q", "a", 0),
                (r"(a)", r"\g<x>", "a", 0),
                (r"(a)", r"\g<99>", "a", 0),
                (r"(a)", r"\g<1", "a", 0),
                (r"(a)", r"\x41", "a", 0),
                (r"", r"<\g<0>>", "ab", 0),
            ]
        ],
        "match_helpers": [
            {
                "pattern": p,
                "string": s,
                "group": _call(lambda p=p, s=s: re.search(p, s).group(0)),
                "groups": _call(lambda p=p, s=s: re.search(p, s).groups()),
                "groupdict": _call(lambda p=p, s=s: re.search(p, s).groupdict()),
                "span2": _call(lambda p=p, s=s: re.search(p, s).span(2)),
                "expand": _call(lambda p=p, s=s: re.search(p, s).expand(r"<\g<0>|\1|\2>")),
                "getitem": _call(lambda p=p, s=s: re.search(p, s)[1]),
            }
            for p, s in [
                (r"(a)(b)?", "a"),
                (r"(a)(b)?", "ab"),
                (r"(?P<x>a)(?P<y>b)?", "a"),
            ]
        ],
    }

    # --- pos/endpos semantics -------------------------------------------
    pos_endpos_cases = []
    for pat, text in [(r"", "aba"), (r"a", "aba")]:
        for pos, end in [(0, 3), (1, 3), (4, 10), (0, -1), (5, 10), (-5, 2)]:
            p = re.compile(pat)

            def _run(p=p, text=text, pos=pos, end=end):
                m = p.search(text, pos, end)
                return {
                    "match": _match_record(m),
                    "finditer": [list(mm.span()) for mm in p.finditer(text, pos, end)],
                }

            pos_endpos_cases.append(
                {
                    "pattern": pat,
                    "string": text,
                    "pos": pos,
                    "endpos": end,
                    "result": _call(_run),
                }
            )

    anchor_cases = []
    for pat, text, flags in [
        (r"a\Z", "a\n", 0),
        (r"a$", "a\n", 0),
        (r"a$", "a\nb", 0),
        (r"^b$", "a\nb\nc", re.M),
        (r"^b", "a\nb", 0),
        (r"\b", "", 0),
        (r"\B", "", 0),
        (r"\B", " ", 0),
        (r"\B", "é", 0),
        (r"(?a)\B", "é", 0),
        (r"\b", "a b", 0),
        (r"\b", "é", 0),
        (r"(?a)\b", "é", 0),
        (r"(?s).", "\n", 0),
        (r".", "\n", 0),
        (r".", "\r", 0),
    ]:
        p = re.compile(pat, flags)
        anchor_cases.append(
            {
                "pattern": pat,
                "string": text,
                "flags": flags,
                "finditer": _call(
                    lambda p=p, text=text: [list(m.span()) for m in p.finditer(text)]
                ),
                "search": _call(lambda p=p, text=text: _match_record(p.search(text))),
            }
        )

    # --- syntax inventory ------------------------------------------------
    syntax_cases = [
        ("literal", r"abc"),
        ("escaped_literal", r"a\.b"),
        ("char_class", r"[abc]"),
        ("char_range", r"[a-z]"),
        ("neg_class", r"[^abc]"),
        ("shorthand_digit", r"\d+"),
        ("shorthand_word", r"\w+"),
        ("shorthand_space", r"\s+"),
        ("quant_star", r"a*"),
        ("quant_plus", r"a+"),
        ("quant_opt", r"a?"),
        ("quant_bounds", r"a{2,3}"),
        ("quant_lazy", r"a+?"),
        ("quant_possessive", r"a++"),
        ("anchor_caret", r"^a"),
        ("anchor_dollar", r"a$"),
        ("anchor_A", r"\Aa"),
        ("anchor_Z", r"a\Z"),
        ("word_boundary", r"\bword\b"),
        ("group_capture", r"(a)"),
        ("group_noncapture", r"(?:ab)"),
        ("group_named", r"(?P<x>a)"),
        ("group_backref_num", r"(a)\1"),
        ("group_backref_name", r"(?P<x>a)(?P=x)"),
        ("alternation", r"cat|dog"),
        ("lookahead_pos", r"a(?=b)"),
        ("lookahead_neg", r"a(?!b)"),
        ("lookbehind_pos", r"(?<=a)b"),
        ("lookbehind_neg", r"(?<!a)b"),
        ("inline_flags_global", r"(?i)abc"),
        ("inline_flags_scoped", r"(?i:abc)"),
        ("inline_flags_off", r"(?i:a(?-i:b))"),
        ("verbose", r"(?x) a b # comment\n c"),
        ("comment_group", r"a(?#comment)b"),
        ("atomic_group", r"(?>a*)a"),
        ("conditional", r"(a)?(?(1)b|c)"),
        ("unicode_escape_x", r"\x41"),
        ("unicode_escape_u", r"\u00e9"),
        ("unicode_escape_U", r"\U0001F600"),
        ("unicode_escape_N", r"\N{EM DASH}"),
        ("octal_escape", r"\101"),
        ("class_escape", r"[\x41-\x43]"),
        ("class_shorthand", r"[\d\s]"),
        ("class_negated_shorthand", r"[^\w]"),
    ]
    syntax_results = []
    for name, pat in syntax_cases:
        syntax_results.append(
            {
                "name": name,
                "pattern": pat,
                "compile": _compile_case(pat),
            }
        )

    # --- compile / errors / limits --------------------------------------
    error_cases = [
        ("unbalanced_paren", r"("),
        ("unterminated_set", r"["),
        ("nothing_to_repeat", r"*"),
        ("multiple_repeat", r"a**"),
        ("min_gt_max", r"a{3,2}"),
        ("bad_escape", r"\q"),
        ("bad_escape_end", "\\"),
        ("incomplete_hex", r"\x1"),
        ("bad_group_ref", r"\8"),
        ("bad_group_ref_after", r"(a)\2"),
        ("open_group_ref", r"(\1)"),
        ("bad_range", r"[z-a]"),
        ("bad_range_class", r"[\d-a]"),
        ("lookbehind_variable", r"(?<=a*)b"),
        ("lookbehind_alt_variable", r"(?<=a|ab)c"),
        ("duplicate_group_name", r"(?P<x>a)(?P<x>b)"),
        ("unknown_group_name_ref", r"(?P=n)"),
        ("bad_group_name", r"(?P<1a>a)"),
        ("missing_group_name", r"(?P<>a)"),
        ("unknown_extension", r"(?)"),
        ("bad_inline_flag", r"(?i-i:a)"),
        ("global_flag_not_first", r"a(?i)b"),
        ("missing_comment_paren", r"(?#abc"),
        ("empty_class", r"[]"),
        ("empty_neg_class", r"[^]"),
        ("bad_conditional_ref", r"(a)(?(2)b|c)"),
        ("bad_escape_z", r"\z"),
        ("bad_escape_p", r"\p{L}"),
        ("bytes_pattern", b"a"),
        ("compiled_with_flags", re.compile("a")),
    ]
    error_results = []
    for name, pattern in error_cases:
        if name == "compiled_with_flags":
            res = _call(lambda pattern=pattern: re.compile(pattern, re.I))
            pattern_desc = "<compiled Pattern>"
        else:
            res = _compile_case(pattern)
            pattern_desc = pattern.decode("latin1") if isinstance(pattern, bytes) else pattern
        error_results.append(
            {
                "name": name,
                "pattern": pattern_desc,
                "result": res,
            }
        )

    flag_validation_cases = [
        ("locale_str", "a", re.L),
        ("ascii_unicode", "a", re.A | re.U),
        ("unknown_high_bit", "a", 1 << 20),
        ("template", "a", re.T),
        (
            "compiled_nonzero_flags",
            re.compile("a"),
            re.I,
        ),
    ]
    flag_validation = []
    for name, pattern, flags in flag_validation_cases:
        if isinstance(pattern, re.Pattern):
            res = _call(lambda pattern=pattern, flags=flags: re.compile(pattern, flags))
        else:
            res = _compile_case(pattern, flags)
        flag_validation.append({"name": name, "flags": int(flags), "result": res})

    # --- Unicode / classes ----------------------------------------------
    unicode_cases = []
    for ch in ["²", "٣", "a", "_", "é", "\u0301", "\u200d", "\x1c", "\x85", "\u2028"]:
        unicode_cases.append(
            {
                "char": ch,
                "codepoint": ord(ch),
                "d": bool(re.search(r"\d", ch)),
                "w": bool(re.search(r"\w", ch)),
                "s": bool(re.search(r"\s", ch)),
                "ascii_d": bool(re.search(r"(?a)\d", ch)),
                "ascii_w": bool(re.search(r"(?a)\w", ch)),
                "ascii_s": bool(re.search(r"(?a)\s", ch)),
                "isdecimal": ch.isdecimal(),
                "isalnum": ch.isalnum(),
                "isspace": ch.isspace(),
            }
        )

    case_insensitive_cases = []
    for pat in [
        r"(?i)[a-z]",
        r"(?i)[A-Z]",
        r"(?i)[s]",
        r"(?i)[ſ]",
        r"(?i)[k]",
        r"(?i)[K]",
        r"(?i)ß",
        r"(?i)ẞ",
        r"(?i)i",
        r"(?i)İ",
        r"(?i)ı",
    ]:
        cases = {ch: bool(re.search(pat, ch)) for ch in "sSſkKKßẞiIİıéÉ"}
        case_insensitive_cases.append({"pattern": pat, "matches": cases})

    empty_loop_cases = []
    for pat in [r"(a?)*", r"(a*)*", r"(a?)+", r"(a?)*?", r"(a*)+", r"(a|)*", r"((a)*)*"]:
        for s in ["", "a", "b", "aa"]:
            empty_loop_cases.append(
                {
                    "pattern": pat,
                    "string": s,
                    "result": _call(lambda pat=pat, s=s: _match_record(re.search(pat, s))),
                }
            )

    escape_cases = []
    for s in [
        "a.b c\nd\te(f)[g]{h}\\i^j$k|l*m+n?o&~#",
        "é😀 a-b",
        "\x00",
        "",
    ]:
        escape_cases.append({"input": s, "escaped": re.escape(s)})

    # --- resource/error boundary observations ---------------------------
    limited_cases = {
        "ternary_boundary_observations": {
            "maxrepeat": __import__("_sre").MAXREPEAT,
            "maxgroups": __import__("_sre").MAXGROUPS,
        },
        "nesting_limits": [
            {
                "depth": n,
                "result": _compile_case("(" * n + "a" + ")" * n),
            }
            for n in [10, 50, 100, 200, 500]
        ],
        "repeat_limits": [
            {
                "pattern": pat,
                "result": _compile_case(pat),
            }
            for pat in [
                r"a{4294967294}",
                r"a{4294967295}",
                r"a{0,4294967295}",
                r"a{0,4294967294}",
                r"a{65536}",
            ]
        ],
        "pattern_lengths": [
            {"length": n, "result": _compile_case("a" * n)} for n in [1000, 100000]
        ],
        "group_counts": [{"groups": n, "result": _compile_case("()" * n)} for n in [100, 1000]],
    }

    return {
        "metadata": {
            "oracle": "CPython",
            "oracle_version": sys.version,
            "oracle_version_short": platform_version(),
            "expected_version": ORACLE_VERSION,
            "re_version": re.__version__,
            "format": "pyromojo-re-cpython-probes-v1",
            "note": "Phase 1 CPython re observations; not the Phase 3 golden corpus.",
        },
        "api_inventory": api_inventory,
        "operation_cases": operation_cases,
        "pos_endpos_cases": pos_endpos_cases,
        "anchor_cases": anchor_cases,
        "syntax_results": syntax_results,
        "error_results": error_results,
        "flag_validation": flag_validation,
        "unicode_cases": unicode_cases,
        "case_insensitive_cases": case_insensitive_cases,
        "empty_loop_cases": empty_loop_cases,
        "escape_cases": escape_cases,
        "limited_cases": limited_cases,
    }


def platform_version() -> str:
    return ".".join(str(part) for part in sys.version_info[:3])


def main() -> int:
    default_output = Path(__file__).with_name("cpython_behavior_results.json")
    output_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_output
    results = run_probes()
    output_path.write_text(
        json.dumps(results, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        f"wrote {output_path} "
        f"(oracle Python {results['metadata']['oracle_version_short']}, "
        f"re {results['metadata']['re_version']})"
    )
    if results["metadata"]["oracle_version_short"] != ORACLE_VERSION:
        print(
            f"warning: expected CPython {ORACLE_VERSION}, "
            f"got {results['metadata']['oracle_version_short']}",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
