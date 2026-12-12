"""Generate or verify reviewed golden differential vectors against CPython 3.12.3."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
COMPAT = HERE.parents[1] / "python_compat"
sys.path.insert(0, str(COMPAT))

from difflib_support import Case  # noqa: E402
from reference_runner import _result  # noqa: E402

VECTORS = HERE.parent / "golden_cases.json"
VERSION = 1
SEED = 20261214


def _case(label: str, category: str, **kwargs) -> Case:
    return Case(label=label, category=category, seed=SEED, **kwargs)


def build_cases() -> list[Case]:
    cases = [
        _case("empty sequences", "core", op="blocks", kind="int", a=[], b=[]),
        _case("identical ints", "core", op="blocks", kind="int", a=[1, 2, 3], b=[1, 2, 3]),
        _case("identical opcodes", "core", op="opcodes", kind="int", a=[1, 2, 3], b=[1, 2, 3]),
        _case("wholly different", "core", op="opcodes", kind="int", a=[1, 2], b=[3, 4]),
        _case(
            "prefix replace suffix",
            "core",
            op="blocks",
            kind="int",
            a=[1, 2, 3, 4],
            b=[1, 2, 9, 4],
        ),
        _case(
            "repeated value tie",
            "core",
            op="opcodes",
            kind="int",
            a=[1, 2, 1, 2, 1],
            b=[1, 1, 2, 1],
        ),
        _case(
            "grouped zero context",
            "grouped",
            op="grouped",
            kind="int",
            a=[1, 2, 3, 4],
            b=[1, 9, 3, 4],
            n=0,
        ),
        _case(
            "grouped one context",
            "grouped",
            op="grouped",
            kind="int",
            a=[1, 2, 3, 4],
            b=[1, 9, 3, 4],
            n=1,
        ),
        _case(
            "bounded longest match",
            "find",
            op="find",
            kind="int",
            a=[1, 2, 3],
            b=[0, 2, 3],
            alo=0,
            ahi=3,
            blo=0,
            bhi=3,
        ),
        _case(
            "autojunk length 199",
            "autojunk",
            op="blocks",
            kind="int",
            a=[0, 1, 0, 2],
            b=[0] * 4 + list(range(1, 196)),
        ),
        _case(
            "autojunk length 200 at limit",
            "autojunk",
            op="blocks",
            kind="int",
            a=[0, 1, 0, 2],
            b=[0] * 3 + list(range(1, 198)),
        ),
        _case(
            "autojunk length 200 over limit",
            "autojunk",
            op="blocks",
            kind="int",
            a=[0, 1, 0, 2],
            b=[0] * 4 + list(range(1, 197)),
        ),
        _case(
            "autojunk disabled",
            "autojunk",
            op="blocks",
            kind="int",
            a=[0, 1, 0, 2],
            b=[0] * 4 + list(range(1, 197)),
            autojunk=False,
        ),
        _case(
            "popular extension",
            "autojunk",
            op="find",
            kind="int",
            a=[0, 99],
            b=[0] * 4 + [99] + list(range(1000, 1195)),
        ),
        _case(
            "junk extension",
            "callback",
            op="blocks",
            kind="string",
            a=[" ", "a", "b", "c", "d"],
            b=["a", "b", "c", "d", " ", "a", "b", "c", "d"],
            use_junk=True,
            junk=" ",
        ),
        _case(
            "all junk",
            "callback",
            op="opcodes",
            kind="string",
            a=[" ", " ", "x"],
            b=[" ", " ", " "],
            use_junk=True,
            junk=" ",
        ),
        _case(
            "rare junk",
            "callback",
            op="blocks",
            kind="string",
            a=["x", "j", "y"],
            b=["z", "j", "x"],
            use_junk=True,
            junk="j",
        ),
        _case(
            "tide diet ratio",
            "ratios",
            op="ratios",
            kind="string",
            a=list("tide"),
            b=list("diet"),
        ),
        _case(
            "diet tide ratio",
            "ratios",
            op="ratios",
            kind="string",
            a=list("diet"),
            b=list("tide"),
        ),
        _case(
            "duplicate ratios",
            "ratios",
            op="ratios",
            kind="int",
            a=[1, 1, 1],
            b=[1, 1],
        ),
        _case(
            "set_seq1",
            "setters",
            op="set_seq1",
            kind="int",
            a=[1, 2],
            b=[1, 9],
            a2=[1, 9],
        ),
        _case(
            "set_seq2",
            "setters",
            op="set_seq2",
            kind="int",
            a=[1, 2],
            b=[1, 9],
            b2=[1, 2],
        ),
        _case(
            "set_seqs",
            "setters",
            op="set_seqs",
            kind="int",
            a=[1, 2],
            b=[1, 9],
            a2=[5, 6],
            b2=[5, 7],
        ),
        _case(
            "unicode blocks",
            "unicode",
            op="blocks",
            kind="string",
            a=["a🙂", "é", "e\u0301"],
            b=["a🙂", "é", "x"],
        ),
        _case(
            "unicode opcodes",
            "unicode",
            op="opcodes",
            kind="string",
            a=["a🙂", "é", "e\u0301"],
            b=["a🙂", "é", "x"],
        ),
        _case(
            "close matches appel",
            "close",
            op="close",
            kind="string",
            a=["appel"],
            possibilities=["ape", "apple", "peach", "puppy"],
        ),
        _case(
            "close matches accept n2",
            "close",
            op="close",
            kind="string",
            a=["accept"],
            possibilities=["except", "expect", "acceptance", "accent"],
            n=2,
        ),
        _case(
            "close matches tie",
            "close",
            op="close",
            kind="string",
            a=["ab"],
            possibilities=["ac", "ad"],
            cutoff=0.0,
        ),
        _case(
            "close matches duplicates empty",
            "close",
            op="close",
            kind="string",
            a=[""],
            possibilities=["", "x", ""],
            cutoff=0.0,
        ),
        _case(
            "close matches unicode",
            "close",
            op="close",
            kind="string",
            a=["café"],
            possibilities=["cafe", "café", "caff"],
        ),
        _case(
            "unified empty to content",
            "unified",
            op="unified",
            kind="string",
            a=[],
            b=["x\n"],
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "unified content to empty",
            "unified",
            op="unified",
            kind="string",
            a=["x\n"],
            b=[],
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "unified n0",
            "unified",
            op="unified",
            kind="string",
            a=["a\n", "b\n", "c\n"],
            b=["a\n", "B\n", "c\n"],
            n=0,
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "unified n1",
            "unified",
            op="unified",
            kind="string",
            a=["a\n", "b\n", "c\n"],
            b=["a\n", "B\n", "c\n"],
            n=1,
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "unified no final newline",
            "unified",
            op="unified",
            kind="string",
            a=["x"],
            b=["y"],
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "unified empty lineterm",
            "unified",
            op="unified",
            kind="string",
            a=["x\n"],
            b=["y\n"],
            fromfile="o",
            tofile="t",
            lineterm="",
        ),
        _case(
            "unified crlf",
            "unified",
            op="unified",
            kind="string",
            a=["a\r\n", "b\r\n"],
            b=["a\r\n", "c\r\n"],
            fromfile="old",
            tofile="new",
        ),
        _case(
            "unified empty content lines",
            "unified",
            op="unified",
            kind="string",
            a=["a\n", "\n", "b\n"],
            b=["a\n", "\n", "c\n"],
        ),
        _case(
            "unified multiple hunks",
            "unified",
            op="unified",
            kind="string",
            a=[f"{i}\n" for i in range(1, 13)],
            b=[f"{i}\n" for i in range(1, 13)],
            n=1,
            fromfile="old",
            tofile="new",
        ),
        _case(
            "context empty to content",
            "context",
            op="context",
            kind="string",
            a=[],
            b=["x\n"],
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "context n1",
            "context",
            op="context",
            kind="string",
            a=["a\n", "b\n", "c\n"],
            b=["a\n", "B\n", "c\n"],
            n=1,
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "context no final newline",
            "context",
            op="context",
            kind="string",
            a=["x"],
            b=["y"],
            fromfile="old",
            tofile="new",
            fromfiledate="D1",
            tofiledate="D2",
        ),
        _case(
            "context multiple hunks",
            "context",
            op="context",
            kind="string",
            a=[f"{i}\n" for i in range(1, 13)],
            b=[f"{i}\n" for i in range(1, 13)],
            n=1,
            fromfile="old",
            tofile="new",
        ),
    ]
    # Apply the actual edits for the multiple-hunk cases after construction.
    for case in cases:
        if case.label == "unified multiple hunks":
            case.b[1] = "two\n"
            case.b[9] = "ten\n"
        if case.label == "context multiple hunks":
            case.b[1] = "two\n"
            case.b[9] = "ten\n"
    return cases


def payload() -> dict:
    cases = build_cases()
    return {
        "generator_version": VERSION,
        "seed": SEED,
        "reference": {
            "python": ".".join(map(str, sys.version_info[:3])),
            "module": "difflib",
        },
        "cases": [{"case": case.__dict__, "expected": _result(case.__dict__)} for case in cases],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(f"golden vectors require CPython 3.12.3, got {sys.version}")
    text = json.dumps(payload(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.check:
        current = VECTORS.read_text(encoding="utf-8")
        if current != text:
            raise SystemExit(f"golden vector drift detected: {VECTORS}")
        print(f"{VECTORS}: up to date")
        return 0
    VECTORS.write_text(text, encoding="utf-8")
    print(f"wrote {VECTORS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
