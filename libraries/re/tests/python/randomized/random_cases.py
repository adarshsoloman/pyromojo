"""Deterministic randomized case generator for mojo_re Phase 3.

Uses fixed seeds and bounded grammar complexity. It generates valid patterns
within the approved v0.1.0 syntax (no deferred constructs) and bounded input
strings, then emits operation cases for the CPython differential runner.
"""

from __future__ import annotations

import random
from typing import Any

SEEDS = (20261227, 20261228, 20261229)

FLAG_IGNORECASE = 2
FLAG_MULTILINE = 8
FLAG_DOTALL = 16
FLAG_VERBOSE = 64
FLAG_ASCII = 256

LITERALS = [
    "a",
    "b",
    "c",
    "x",
    "y",
    "0",
    "1",
    "_",
    "-",
    "\\.",  # literal dot via escape
    "\\t",
    "\\n",
    "α",
    "é",
    "İ",
    "ı",
    "ſ",
    "K",
    "ß",
    "ẞ",
]
CLASSES = [
    "[abc]",
    "[a-c]",
    "[^a-c]",
    "[abx]",
    "[0-9]",
    "[A-Za-z]",
    "[a-z0-9_]",
    "[α-ω]",
    "[😀-😂]",
    "\\d",
    "\\D",
    "\\w",
    "\\W",
    "\\s",
    "\\S",
    "[\\d_]",
    "[^\\d]",
    "[-a]",
    "[a-]",
]
QUANTIFIERS = [
    "*",
    "+",
    "?",
    "{0,2}",
    "{1,2}",
    "{2}",
    "{2,}",
    "{,2}",
    "*?",
    "+?",
    "??",
    "{1,2}?",
]
FLAG_CHOICES = [
    0,
    0,
    0,
    FLAG_IGNORECASE,
    FLAG_MULTILINE,
    FLAG_DOTALL,
    FLAG_VERBOSE,
    FLAG_ASCII,
    FLAG_IGNORECASE | FLAG_MULTILINE,
    FLAG_IGNORECASE | FLAG_DOTALL,
    FLAG_MULTILINE | FLAG_DOTALL,
    FLAG_IGNORECASE | FLAG_MULTILINE | FLAG_DOTALL,
    FLAG_ASCII | FLAG_IGNORECASE,
    FLAG_ASCII | FLAG_MULTILINE,
]
REPLACEMENTS = [
    "X",
    "",
    "-",
    "😀",
    r"\g<0>",
    r"\\",
    r"\&",
    r"\n",
    r"\0",
    "<0>",
    r"[\g<0>]",
]
FIXED_INPUTS = [
    "",
    "a",
    "ab",
    "abc",
    "aaab",
    "abab",
    "a b",
    "a\nb",
    "123",
    "a1b2",
    "A",
    "AaA",
    "é",
    "αβ",
    "aé😀",
    "٢٣",
    "e\u0301",
    " \t\n",
    "word word",
    "a-b_c",
    "\x00a",
    "İıſKk",
    "ßẞ",
    "σςΣ",
    "foo\r\nbar",
    "[]{}()",
]
INPUT_ALPHABET = [
    "a",
    "b",
    "c",
    "x",
    "y",
    "0",
    "1",
    "2",
    "_",
    "-",
    " ",
    "\t",
    "\n",
    ".",
    "é",
    "α",
    "β",
    "٢",
    "İ",
    "ı",
    "ſ",
    "ß",
    "ẞ",
    "σ",
    "ς",
    "Σ",
    "😀",
    "\u0301",
    "\u2028",
]


class PatternGenerator:
    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.name_counter = 0

    def _next_name(self) -> str:
        self.name_counter += 1
        return f"g{self.name_counter}"

    def atom(self, depth: int, allow_group: bool = True) -> str:
        rng = self.rng
        roll = rng.random()
        if roll < 0.25:
            value = rng.choice(LITERALS)
        elif roll < 0.50:
            value = rng.choice(CLASSES)
        elif roll < 0.60:
            value = "."
        elif allow_group and depth > 0 and roll < 0.90:
            kind = rng.random()
            body = self.expression(depth - 1, allow_anchor=False)
            if kind < 0.55:
                value = "(" + body + ")"
            elif kind < 0.85:
                value = "(?:" + body + ")"
            else:
                value = f"(?P<{self._next_name()}>" + body + ")"
            if rng.random() < 0.45:
                value += rng.choice(QUANTIFIERS)
            return value
        else:
            value = rng.choice(LITERALS)
        if rng.random() < 0.50:
            value += rng.choice(QUANTIFIERS)
        return value

    def sequence(self, depth: int, allow_anchor: bool) -> str:
        rng = self.rng
        count = rng.randint(1, 4)
        parts = [self.atom(depth, allow_group=depth > 0) for _ in range(count)]
        text = "".join(parts)
        if allow_anchor:
            roll = rng.random()
            if roll < 0.10:
                text = rng.choice(["^", "\\A", "\\b"]) + text
            elif roll < 0.20:
                text = text + rng.choice(["$", "\\Z", "\\b"])
        return text

    def expression(self, depth: int, allow_anchor: bool = True) -> str:
        rng = self.rng
        if depth > 0 and rng.random() < 0.30:
            branch_count = rng.randint(2, 3)
            branches = [
                self.sequence(depth - 1, allow_anchor and i == 0) for i in range(branch_count)
            ]
            return "|".join(branches)
        return self.sequence(depth, allow_anchor)

    def general(self) -> str:
        rng = self.rng
        if rng.random() < 0.20:
            flags = rng.choice(["i", "m", "s", "x", "a", "im", "is", "ms", "ai"])
            body = self.expression(2, allow_anchor=False)
            return f"(?{flags}){body}" if rng.random() < 0.5 else f"(?{flags}:{body})"
        if rng.random() < 0.15:
            body = self.sequence(1, allow_anchor=False)
            scope = rng.choice(["i", "m", "s", "a", "i-m", "m-s", "s-i"])
            return f"(?{scope}:{body})"
        return self.expression(3, allow_anchor=True)

    def group_backref(self) -> str:
        rng = self.rng
        literal = rng.choice(["a", "b", "c", "x", "é", "α"])
        body = rng.choice(
            [
                literal,
                literal + rng.choice(["", "b", "c"]),
                f"{literal}|{rng.choice(['a', 'b', 'ab'])}",
                f"[{literal}a]",
                "[a-c]",
                "\\w",
            ]
        )
        prefix = rng.choice(["", "x", rng.choice(LITERALS)])
        suffix = rng.choice(["", "y", "!", "_"])
        if rng.random() < 0.5:
            name = self._next_name()
            group = f"(?P<{name}>{body})"
            backref = f"(?P={name})"
        else:
            group = f"({body})"
            backref = "\\1"
        tail = rng.choice(["", backref, backref + rng.choice(["", "z"])])
        return prefix + group + suffix + tail

    def lookaround(self) -> str:
        rng = self.rng
        body = rng.choice(["a", "b", "ab", "ba", "[ab]", "[a-c]", "\\d", "\\w", "[^x]"])
        if rng.random() < 0.20 and body in {"a", "b", "ab", "[ab]"}:
            body = "(" + body + ")"
        assertion = rng.choice([f"(?={body})", f"(?!{body})", f"(?<={body})", f"(?<!{body})"])
        rest = rng.choice(["a", "b", "ab", "[ab]+", "\\w?", "x", "1"])
        if rng.random() < 0.30:
            return rest + assertion
        return assertion + rest

    def pattern(self) -> str:
        rng = self.rng
        roll = rng.random()
        if roll < 0.65:
            return self.general()
        if roll < 0.80:
            return self.group_backref()
        if roll < 0.92:
            return self.lookaround()
        return self.general()


def generate_random_inputs(rng: random.Random, count: int = 12) -> list[str]:
    inputs = []
    for _ in range(count):
        length = rng.randint(0, 10)
        inputs.append("".join(rng.choice(INPUT_ALPHABET) for _ in range(length)))
    return inputs


def build_random_cases_for_seed(seed: int, pattern_count: int = 72) -> dict[str, Any]:
    rng = random.Random(seed)
    generator = PatternGenerator(rng)
    patterns = [generator.pattern() for _ in range(pattern_count)]
    random_inputs = generate_random_inputs(rng, 12)
    inputs = FIXED_INPUTS + random_inputs
    cases: list[dict[str, Any]] = []
    counter = 0

    def add(
        operation: str,
        *,
        api: str = "pattern",
        pattern: str,
        flags: int,
        string: str,
        pos: int = 0,
        endpos: int = -1,
        maxsplit: int = 0,
        count: int = 0,
        repl: str = "",
    ) -> None:
        nonlocal counter
        counter += 1
        cases.append(
            {
                "id": f"rand_{seed}_{counter:05d}",
                "category": "randomized",
                "seed": seed,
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
                "notes": "",
            }
        )

    for pattern in patterns:
        add("compile", pattern=pattern, flags=rng.choice(FLAG_CHOICES), string="")

    operation_pool = [
        "search",
        "match",
        "fullmatch",
        "findall",
        "finditer",
        "split",
        "sub",
        "subn",
    ]
    pair_index = 0
    for pattern in patterns:
        chosen_inputs = rng.sample(inputs, 6)
        for string in chosen_inputs:
            pair_index += 1
            ops = rng.sample(operation_pool, 3)
            for op in ops:
                flags = rng.choice(FLAG_CHOICES)
                api = "pattern"
                operation = op
                if op == "match":
                    if pair_index % 2 == 0:
                        api = "top_level"
                        operation = "match_prefix"
                elif rng.random() < 0.22:
                    api = "top_level"
                if api == "top_level":
                    pos = 0
                    endpos = -1
                else:
                    length = len(string)
                    pos = rng.choice([0, 0, 1, 2, length // 2, length])
                    endpos = rng.choice([-1, -1, -1, 0, length // 2, length, length + 2])
                maxsplit = rng.choice([-1, 0, 0, 1, 2, 3])
                count = rng.choice([-1, 0, 0, 1, 2, 3])
                repl = rng.choice(REPLACEMENTS) if op in {"sub", "subn"} else ""
                add(
                    operation,
                    api=api,
                    pattern=pattern,
                    flags=flags,
                    string=string,
                    pos=pos,
                    endpos=endpos,
                    maxsplit=maxsplit,
                    count=count,
                    repl=repl,
                )
    # A few escape checks on generated strings.
    for string in rng.sample(inputs, 10):
        add("escape", api="top_level", pattern=string, flags=0, string=string)
    return {
        "seed": seed,
        "patterns": len(patterns),
        "input_strings": len(inputs),
        "pattern_list": patterns,
        "cases": cases,
    }


def build_random_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for seed in SEEDS:
        cases.extend(build_random_cases_for_seed(seed)["cases"])
    return cases
