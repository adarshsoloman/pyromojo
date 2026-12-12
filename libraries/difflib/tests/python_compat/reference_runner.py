"""CPython 3.12.3 reference runner. Executed outside the Mojo test process."""

from __future__ import annotations

import difflib
import json
import sys
from typing import Any


def _matcher(case: dict[str, Any]) -> difflib.SequenceMatcher:
    if case.get("use_junk"):
        junk = case["junk"]

        def isjunk(value):
            return value == junk

    else:
        isjunk = None
    return difflib.SequenceMatcher(
        isjunk,
        case["a"],
        case["b"],
        autojunk=case.get("autojunk", True),
    )


def _blocks(matcher: difflib.SequenceMatcher) -> list[list[int]]:
    return [[block.a, block.b, block.size] for block in matcher.get_matching_blocks()]


def _opcodes(matcher: difflib.SequenceMatcher) -> list[list[Any]]:
    return [list(code) for code in matcher.get_opcodes()]


def _snapshot(matcher: difflib.SequenceMatcher) -> dict[str, Any]:
    return {
        "blocks": _blocks(matcher),
        "opcodes": _opcodes(matcher),
        "ratio": matcher.ratio(),
    }


def _result(case: dict[str, Any]) -> Any:
    op = case["op"]
    matcher = _matcher(case)
    if op == "blocks":
        return _blocks(matcher)
    if op == "opcodes":
        return _opcodes(matcher)
    if op == "grouped":
        return [
            [list(code) for code in group]
            for group in _matcher(case).get_grouped_opcodes(case.get("n", 3))
        ]
    if op == "ratios":
        return [matcher.ratio(), matcher.quick_ratio(), matcher.real_quick_ratio()]
    if op == "find":
        ahi = None if case.get("ahi", -1) == -1 else case["ahi"]
        bhi = None if case.get("bhi", -1) == -1 else case["bhi"]
        block = matcher.find_longest_match(case.get("alo", 0), ahi, case.get("blo", 0), bhi)
        return [block.a, block.b, block.size]
    if op == "close":
        return difflib.get_close_matches(
            case["a"][0],
            case["possibilities"],
            case.get("n", 3),
            case.get("cutoff", 0.6),
        )
    if op == "unified":
        return list(
            difflib.unified_diff(
                case["a"],
                case["b"],
                case.get("fromfile", ""),
                case.get("tofile", ""),
                case.get("fromfiledate", ""),
                case.get("tofiledate", ""),
                case.get("n", 3),
                case.get("lineterm", "\n"),
            )
        )
    if op == "context":
        return list(
            difflib.context_diff(
                case["a"],
                case["b"],
                case.get("fromfile", ""),
                case.get("tofile", ""),
                case.get("fromfiledate", ""),
                case.get("tofiledate", ""),
                case.get("n", 3),
                case.get("lineterm", "\n"),
            )
        )
    if op == "set_seq1":
        matcher.set_seq1(case["a2"])
        return _snapshot(matcher)
    if op == "set_seq2":
        matcher.set_seq2(case["b2"])
        return _snapshot(matcher)
    if op == "set_seqs":
        matcher.set_seqs(case["a2"], case["b2"])
        return _snapshot(matcher)
    raise ValueError(f"unknown operation {op!r}")


def main() -> int:
    if sys.version_info[:3] != (3, 12, 3):
        print(
            f"reference runner requires CPython 3.12.3, got {sys.version}",
            file=sys.stderr,
        )
        return 2
    cases = json.load(sys.stdin)
    results = [_result(case) for case in cases]
    response = {
        "environment": {
            "version": ".".join(map(str, sys.version_info[:3])),
            "executable": sys.executable,
            "difflib_file": difflib.__file__,
        },
        "results": results,
    }
    json.dump(response, sys.stdout, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
