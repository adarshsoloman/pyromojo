"""Deterministic benchmark workloads and the binary dataset format.

This module is the single source of truth for benchmark inputs. The orchestrator
builds the workloads, serializes them once, and both timing drivers (Mojo and
CPython 3.12.3) read the same file. No random generation happens inside a timed
region, and the two implementations never generate inputs independently.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

# One-codepoint alphabet shared by character-callback and close-match workloads.
ALPHABET = ["a", "b", "c", " ", "é", "🙂"]
SPACE_TOKEN = ALPHABET.index(" ")

CATEGORY_CODES = {
    "construct": 1,
    "find": 2,
    "blocks": 3,
    "opcodes": 4,
    "grouped": 5,
    "ratio": 6,
    "quick_ratio": 7,
    "real_quick_ratio": 8,
    "close": 9,
    "unified": 10,
    "context": 11,
}
CODE_CATEGORIES = {code: name for name, code in CATEGORY_CODES.items()}

KIND_CODES = {"int": 0, "char": 1, "text": 2}
CODE_KINDS = {code: name for name, code in KIND_CODES.items()}

SCENARIO_CODES = {"cold": 0, "reuse": 1, "cached": 2}
CODE_SCENARIOS = {code: name for name, code in SCENARIO_CODES.items()}

FLAG_USE_JUNK = 1
FLAG_AUTOJUNK = 2
FLAG_CRLF = 4
FLAG_LAST_NO_NEWLINE = 8

DATASET_MAGIC = b"PMDFB001"


@dataclass
class Workload:
    id: str
    category: str
    value_kind: str
    scenario: str
    pattern: str = ""
    size_label: str = ""
    flags: int = FLAG_AUTOJUNK
    n: int = 3
    reps: int = 1
    cutoff: float = 0.6
    junk: int = SPACE_TOKEN
    a: list[int] = field(default_factory=list)
    b: list[int] = field(default_factory=list)
    a2: list[int] = field(default_factory=list)
    word: list[int] = field(default_factory=list)
    possibilities: list[list[int]] = field(default_factory=list)
    fromfile: str = ""
    tofile: str = ""
    fromfiledate: str = ""
    tofiledate: str = ""
    lineterm: str = "\n"

    @property
    def sizes(self) -> tuple[int, int]:
        return len(self.a), len(self.b)


class Rng:
    """Small deterministic Lehmer generator (independent of stdlib internals)."""

    _MOD = 2147483647
    _MUL = 48271

    def __init__(self, seed: int):
        self.state = seed % self._MOD or 1

    def next(self) -> int:
        self.state = (self.state * self._MUL) % self._MOD
        return self.state

    def randint(self, lo: int, hi: int) -> int:
        return lo + self.next() % (hi - lo + 1)

    def shuffle(self, values: list[int]) -> None:
        for index in range(len(values) - 1, 0, -1):
            swap = self.next() % (index + 1)
            values[index], values[swap] = values[swap], values[index]


# ---------------------------------------------------------------------------
# Sequence patterns
# ---------------------------------------------------------------------------


def _range(n: int) -> list[int]:
    return list(range(n))


def gen_identical(n: int, seed: int, distinct: bool) -> tuple[list[int], list[int]]:
    if distinct:
        a = _range(n)
    else:
        rng = Rng(seed)
        a = [rng.randint(0, 3) for _ in range(n)]
    return a, list(a)


def gen_near(n: int, seed: int, alphabet: int = 17) -> tuple[list[int], list[int]]:
    rng = Rng(seed)
    a = [rng.randint(0, alphabet - 1) for _ in range(n)]
    b = list(a)
    for _ in range(max(1, n // 50)):
        index = rng.randint(0, n - 1)
        b[index] = (b[index] + 1 + rng.randint(0, alphabet - 2)) % alphabet
    return a, b


def gen_different(n: int, seed: int) -> tuple[list[int], list[int]]:
    rng = Rng(seed)
    a = [rng.randint(0, 6) for _ in range(n)]
    b = [1000 + rng.randint(0, 6) for _ in range(n)]
    return a, b


def gen_repetitive(n: int, seed: int) -> tuple[list[int], list[int]]:
    rng = Rng(seed)
    a = [rng.randint(0, 3) for _ in range(n)]
    b = list(a)
    for _ in range(max(1, n // 100)):
        index = rng.randint(0, n - 1)
        b[index] = 9
    return a, b


def gen_char(n: int, seed: int) -> tuple[list[int], list[int]]:
    """Alphabet-index tokens for String callback workloads (includes spaces)."""
    rng = Rng(seed)
    a = [rng.randint(0, len(ALPHABET) - 1) for _ in range(n)]
    b = list(a)
    for _ in range(max(1, n // 100)):
        index = rng.randint(0, n - 1)
        b[index] = rng.randint(0, len(ALPHABET) - 1)
    return a, b


def gen_high_entropy(n: int, seed: int, near: bool) -> tuple[list[int], list[int]]:
    a = _range(n)
    b = list(a)
    if near:
        rng = Rng(seed)
        for _ in range(max(1, n // 50)):
            first = rng.randint(0, n - 1)
            second = rng.randint(0, n - 1)
            b[first], b[second] = b[second], b[first]
    return a, b


def gen_reordered(n: int, seed: int, chunk: int = 16) -> tuple[list[int], list[int]]:
    a = _range(n)
    chunks = [a[i : i + chunk] for i in range(0, n, chunk)]
    Rng(seed).shuffle(chunks)
    b = [value for part in chunks for value in part]
    return a, b


def gen_prefix(n: int, seed: int, common: int = 0) -> tuple[list[int], list[int]]:
    common = common or n // 2
    a = _range(common) + [1_000_000 + i for i in range(n - common)]
    b = _range(common) + [2_000_000 + i for i in range(n - common)]
    return a, b


def gen_suffix(n: int, seed: int, common: int = 0) -> tuple[list[int], list[int]]:
    common = common or n // 2
    a = [1_000_000 + i for i in range(n - common)] + _range(common)
    b = [2_000_000 + i for i in range(n - common)] + _range(common)
    return a, b


def gen_unbalanced(na: int, nb: int, seed: int) -> tuple[list[int], list[int]]:
    rng = Rng(seed)
    a = [rng.randint(0, 63) for _ in range(na)]
    b = [rng.randint(0, 63) for _ in range(nb)]
    return a, b


def gen_popular(n: int, seed: int) -> tuple[list[int], list[int]]:
    rng = Rng(seed)
    a = [i % 50 for i in range(max(1, n // 10))]
    b = [0] * (n // 5) + list(range(1, n - n // 5 + 1))
    rng.shuffle(b)
    return a, b


def gen_many_edits(n: int, seed: int) -> tuple[list[int], list[int]]:
    a = _range(n)
    b = list(a)
    step = max(2, n // 50)
    for index in range(step, n, step):
        b[index] = 10_000_000 + index
    return a, b


def gen_block_insert(n: int, seed: int) -> tuple[list[int], list[int]]:
    a = _range(n)
    middle = n // 2
    inserted = [20_000_000 + i for i in range(max(1, n // 4))]
    b = a[:middle] + inserted + a[middle:]
    return a, b


# ---------------------------------------------------------------------------
# Formatting helpers shared with the correctness validator and CPython driver
# ---------------------------------------------------------------------------


def format_char(tokens: list[int]) -> list[str]:
    return [ALPHABET[token] for token in tokens]


def format_text(tokens: list[int], crlf: bool, last_no_newline: bool) -> list[str]:
    terminator = "\r\n" if crlf else "\n"
    lines = []
    for index, token in enumerate(tokens):
        text = str(token)
        if not (last_no_newline and index == len(tokens) - 1):
            text += terminator
        lines.append(text)
    return lines


def tokens_to_string(tokens: list[int]) -> str:
    return "".join(ALPHABET[token] for token in tokens)


# ---------------------------------------------------------------------------
# Repetition sizing
# ---------------------------------------------------------------------------


def reps_for(category: str, size: int) -> int:
    if category in {"unified", "context"}:
        if size <= 128:
            return 50
        if size <= 2000:
            return 2
        return 1
    if category == "close":
        return 1  # overridden from candidate count in the builder
    if category == "construct":
        if size <= 128:
            return 200
        if size <= 2000:
            return 20
        if size <= 6000:
            return 5
        return 1
    if category in {"ratio", "quick_ratio", "real_quick_ratio"}:
        if size <= 128:
            return {"ratio": 200, "quick_ratio": 500, "real_quick_ratio": 1000}[category]
        if size <= 2000:
            return {"ratio": 20, "quick_ratio": 40, "real_quick_ratio": 100}[category]
        if size <= 6000:
            return {"ratio": 5, "quick_ratio": 10, "real_quick_ratio": 30}[category]
        return 1
    # find / blocks / opcodes / grouped
    if size <= 128:
        return 100
    if size <= 2000:
        return 10
    if size <= 6000:
        return 3
    return 1


def reps_for_close(candidate_count: int) -> int:
    if candidate_count <= 16:
        return 50
    if candidate_count <= 150:
        return 3
    return 1


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------


def _autojunk_flag(autojunk: bool) -> int:
    return FLAG_AUTOJUNK if autojunk else 0


def _add_matcher(
    workloads: list[Workload],
    identifier: str,
    category: str,
    pattern: str,
    size_label: str,
    a: list[int],
    b: list[int],
    *,
    scenario: str = "cold",
    a2: list[int] | None = None,
    value_kind: str = "int",
    autojunk: bool = True,
    use_junk: bool = False,
    n: int = 3,
    reps: int | None = None,
) -> None:
    flags = _autojunk_flag(autojunk)
    if use_junk:
        flags |= FLAG_USE_JUNK
    workloads.append(
        Workload(
            id=identifier,
            category=category,
            value_kind=value_kind,
            scenario=scenario,
            pattern=pattern,
            size_label=size_label,
            flags=flags,
            n=n,
            reps=reps if reps is not None else reps_for(category, max(len(a), len(b))),
            a=a,
            b=b,
            a2=list(a2 or []),
            junk=SPACE_TOKEN,
        )
    )


def _add_text(
    workloads: list[Workload],
    identifier: str,
    category: str,
    pattern: str,
    size_label: str,
    a: list[int],
    b: list[int],
    *,
    n: int = 3,
    crlf: bool = False,
    last_no_newline: bool = False,
    reps: int | None = None,
) -> None:
    flags = _autojunk_flag(True)
    if crlf:
        flags |= FLAG_CRLF
    if last_no_newline:
        flags |= FLAG_LAST_NO_NEWLINE
    workloads.append(
        Workload(
            id=identifier,
            category=category,
            value_kind="text",
            scenario="cold",
            pattern=pattern,
            size_label=size_label,
            flags=flags,
            n=n,
            reps=reps if reps is not None else reps_for(category, max(len(a), len(b))),
            a=a,
            b=b,
            fromfile="old.txt",
            tofile="new.txt",
            fromfiledate="2026-12-12",
            tofiledate="2026-12-13",
            lineterm="\n",
        )
    )


def _add_close(
    workloads: list[Workload],
    identifier: str,
    pattern: str,
    size_label: str,
    word: list[int],
    possibilities: list[list[int]],
    *,
    n: int = 3,
    cutoff: float = 0.6,
) -> None:
    workloads.append(
        Workload(
            id=identifier,
            category="close",
            value_kind="char",
            scenario="cold",
            pattern=pattern,
            size_label=size_label,
            flags=_autojunk_flag(True),
            n=n,
            reps=reps_for_close(len(possibilities)),
            cutoff=cutoff,
            word=word,
            possibilities=possibilities,
        )
    )


def _close_candidates(rng: Rng, word: list[int], count: int) -> list[list[int]]:
    candidates: list[list[int]] = []
    for index in range(count):
        if index % 3 == 0:
            candidate = list(word)
            for _ in range(rng.randint(1, 2)):
                position = rng.randint(0, len(candidate) - 1)
                candidate[position] = rng.randint(0, len(ALPHABET) - 1)
            candidates.append(candidate)
        else:
            length = rng.randint(3, 12)
            candidates.append([rng.randint(0, len(ALPHABET) - 1) for _ in range(length)])
    return candidates


def build_workloads() -> list[Workload]:
    workloads: list[Workload] = []

    # --- Construction / B-side preprocessing -------------------------------
    a, b = gen_identical(64, 1001, distinct=False)
    _add_matcher(workloads, "construct-identical-small", "construct", "identical", "small", a, b)
    a, b = gen_identical(1000, 1002, distinct=False)
    _add_matcher(workloads, "construct-identical-medium", "construct", "identical", "medium", a, b)
    a, b = gen_identical(10000, 1003, distinct=False)
    _add_matcher(workloads, "construct-repetitive-large", "construct", "repetitive", "large", a, b)
    a, b = gen_identical(10000, 1004, distinct=True)
    _add_matcher(
        workloads, "construct-high-entropy-large", "construct", "high_entropy", "large", a, b
    )
    a, b = gen_high_entropy(4000, 1005, near=True)
    _add_matcher(
        workloads, "construct-high-entropy-medium", "construct", "high_entropy", "medium", a, b
    )
    a, b = gen_popular(5000, 1006)
    _add_matcher(workloads, "construct-popular-large", "construct", "popular", "large", a, b)
    a, b = gen_unbalanced(200, 4000, 1007)
    _add_matcher(
        workloads, "construct-unbalanced-medium", "construct", "unbalanced", "medium", a, b
    )
    a, b = gen_char(1000, 1008)
    _add_matcher(
        workloads,
        "construct-junk-medium",
        "construct",
        "junk",
        "medium",
        a,
        b,
        value_kind="char",
        use_junk=True,
    )

    # --- find_longest_match ------------------------------------------------
    a, b = gen_identical(64, 1101, distinct=False)
    _add_matcher(workloads, "find-identical-small-cold", "find", "identical", "small", a, b)
    a, b = gen_identical(10000, 1102, distinct=False)
    _add_matcher(workloads, "find-repetitive-large-cold", "find", "repetitive", "large", a, b)
    a, b = gen_near(1000, 1103)
    _add_matcher(workloads, "find-near-medium-cold", "find", "near_identical", "medium", a, b)
    _add_matcher(
        workloads,
        "find-near-medium-reuse",
        "find",
        "near_identical",
        "medium",
        a,
        b,
        scenario="reuse",
        a2=gen_near(1000, 1104)[1],
    )
    a, b = gen_different(1000, 1105)
    _add_matcher(workloads, "find-different-medium-cold", "find", "different", "medium", a, b)
    a, b = gen_high_entropy(4000, 1106, near=True)
    _add_matcher(workloads, "find-high-entropy-medium-cold", "find", "high_entropy", "medium", a, b)
    a, b = gen_high_entropy(10000, 1107, near=True)
    _add_matcher(workloads, "find-high-entropy-large-cold", "find", "high_entropy", "large", a, b)
    a, b = gen_high_entropy(20000, 1108, near=True)
    _add_matcher(workloads, "find-high-entropy-xlarge-cold", "find", "high_entropy", "large", a, b)
    a, b = gen_prefix(1000, 1109)
    _add_matcher(workloads, "find-prefix-medium-cold", "find", "prefix", "medium", a, b)
    a, b = gen_suffix(1000, 1110)
    _add_matcher(workloads, "find-suffix-medium-cold", "find", "suffix", "medium", a, b)
    a, b = gen_unbalanced(200, 4000, 1111)
    _add_matcher(workloads, "find-unbalanced-medium-cold", "find", "unbalanced", "medium", a, b)
    a, b = gen_block_insert(1000, 1112)
    _add_matcher(workloads, "find-block-insert-medium-cold", "find", "block_insert", "medium", a, b)
    a, b = gen_char(1000, 1113)
    _add_matcher(
        workloads,
        "find-junk-medium-cold",
        "find",
        "junk",
        "medium",
        a,
        b,
        value_kind="char",
        use_junk=True,
    )

    # --- get_matching_blocks ----------------------------------------------
    a, b = gen_identical(64, 1201, distinct=False)
    _add_matcher(workloads, "blocks-identical-small-cold", "blocks", "identical", "small", a, b)
    a, b = gen_near(1000, 1202)
    _add_matcher(workloads, "blocks-near-medium-cold", "blocks", "near_identical", "medium", a, b)
    _add_matcher(
        workloads,
        "blocks-near-medium-reuse",
        "blocks",
        "near_identical",
        "medium",
        a,
        b,
        scenario="reuse",
        a2=gen_near(1000, 1203)[1],
    )
    _add_matcher(
        workloads,
        "blocks-near-medium-cached",
        "blocks",
        "near_identical",
        "medium",
        a,
        b,
        scenario="cached",
    )
    a, b = gen_many_edits(1000, 1204)
    _add_matcher(workloads, "blocks-many-edits-medium-cold", "blocks", "many_edits", "medium", a, b)
    _add_matcher(
        workloads,
        "blocks-many-edits-medium-cached",
        "blocks",
        "many_edits",
        "medium",
        a,
        b,
        scenario="cached",
    )
    a, b = gen_high_entropy(10000, 1205, near=True)
    _add_matcher(
        workloads, "blocks-high-entropy-large-cold", "blocks", "high_entropy", "large", a, b
    )
    a, b = gen_identical(10000, 1206, distinct=False)
    _add_matcher(workloads, "blocks-repetitive-large-cold", "blocks", "repetitive", "large", a, b)

    # --- get_opcodes -------------------------------------------------------
    a, b = gen_near(1000, 1301)
    _add_matcher(workloads, "opcodes-near-medium-cold", "opcodes", "near_identical", "medium", a, b)
    _add_matcher(
        workloads,
        "opcodes-near-medium-reuse",
        "opcodes",
        "near_identical",
        "medium",
        a,
        b,
        scenario="reuse",
        a2=gen_near(1000, 1302)[1],
    )
    _add_matcher(
        workloads,
        "opcodes-near-medium-cached",
        "opcodes",
        "near_identical",
        "medium",
        a,
        b,
        scenario="cached",
    )
    a, b = gen_many_edits(1000, 1303)
    _add_matcher(
        workloads, "opcodes-many-edits-medium-cold", "opcodes", "many_edits", "medium", a, b
    )
    _add_matcher(
        workloads,
        "opcodes-many-edits-medium-cached",
        "opcodes",
        "many_edits",
        "medium",
        a,
        b,
        scenario="cached",
    )
    a, b = gen_block_insert(1000, 1304)
    _add_matcher(
        workloads, "opcodes-block-insert-medium-cold", "opcodes", "block_insert", "medium", a, b
    )
    a, b = gen_many_edits(10000, 1305)
    _add_matcher(workloads, "opcodes-many-edits-large-cold", "opcodes", "many_edits", "large", a, b)

    # --- get_grouped_opcodes ----------------------------------------------
    a, b = gen_near(1000, 1401)
    _add_matcher(workloads, "grouped-near-medium-cold", "grouped", "near_identical", "medium", a, b)
    _add_matcher(
        workloads,
        "grouped-near-medium-reuse",
        "grouped",
        "near_identical",
        "medium",
        a,
        b,
        scenario="reuse",
        a2=gen_near(1000, 1402)[1],
    )
    _add_matcher(
        workloads,
        "grouped-near-medium-cached",
        "grouped",
        "near_identical",
        "medium",
        a,
        b,
        scenario="cached",
    )
    a, b = gen_many_edits(10000, 1403)
    _add_matcher(workloads, "grouped-many-edits-large-cold", "grouped", "many_edits", "large", a, b)

    # --- ratios ------------------------------------------------------------
    a, b = gen_identical(1000, 1501, distinct=False)
    _add_matcher(workloads, "ratio-identical-medium-cold", "ratio", "identical", "medium", a, b)
    a, b = gen_near(1000, 1502)
    _add_matcher(workloads, "ratio-near-medium-cold", "ratio", "near_identical", "medium", a, b)
    _add_matcher(
        workloads,
        "ratio-near-medium-reuse",
        "ratio",
        "near_identical",
        "medium",
        a,
        b,
        scenario="reuse",
        a2=gen_near(1000, 1503)[1],
    )
    a, b = gen_different(1000, 1504)
    _add_matcher(workloads, "ratio-different-medium-cold", "ratio", "different", "medium", a, b)
    a, b = gen_identical(1000, 1505, distinct=False)
    _add_matcher(
        workloads, "quick-identical-medium-cold", "quick_ratio", "identical", "medium", a, b
    )
    a, b = gen_near(1000, 1506)
    _add_matcher(
        workloads, "quick-near-medium-cold", "quick_ratio", "near_identical", "medium", a, b
    )
    _add_matcher(
        workloads,
        "quick-near-medium-reuse",
        "quick_ratio",
        "near_identical",
        "medium",
        a,
        b,
        scenario="reuse",
        a2=gen_near(1000, 1507)[1],
    )
    a, b = gen_high_entropy(4000, 1508, near=True)
    _add_matcher(
        workloads, "quick-high-entropy-medium-cold", "quick_ratio", "high_entropy", "medium", a, b
    )
    a, b = gen_near(1000, 1509)
    _add_matcher(
        workloads,
        "realquick-near-medium-cold",
        "real_quick_ratio",
        "near_identical",
        "medium",
        a,
        b,
    )
    _add_matcher(
        workloads,
        "realquick-near-medium-reuse",
        "real_quick_ratio",
        "near_identical",
        "medium",
        a,
        b,
        scenario="reuse",
        a2=gen_near(1000, 1510)[1],
    )
    a, b = gen_high_entropy(10000, 1511, near=True)
    _add_matcher(
        workloads,
        "realquick-high-entropy-large-cold",
        "real_quick_ratio",
        "high_entropy",
        "large",
        a,
        b,
    )

    # --- get_close_matches -------------------------------------------------
    rng = Rng(1601)
    word = [rng.randint(0, len(ALPHABET) - 1) for _ in range(5)]
    _add_close(
        workloads, "close-small-10", "close", "small", word, _close_candidates(rng, word, 10)
    )
    rng = Rng(1602)
    word = [rng.randint(0, len(ALPHABET) - 1) for _ in range(7)]
    _add_close(
        workloads, "close-medium-100", "close", "medium", word, _close_candidates(rng, word, 100)
    )
    rng = Rng(1603)
    word = [rng.randint(0, len(ALPHABET) - 1) for _ in range(9)]
    _add_close(
        workloads, "close-large-500", "close", "large", word, _close_candidates(rng, word, 500)
    )
    rng = Rng(1604)
    word = [0, 1, 2, 3, 4]
    candidates = _close_candidates(rng, word, 20) + [[0, 1, 2, 3, 4]] * 3
    _add_close(workloads, "close-duplicates", "close", "small", word, candidates)
    rng = Rng(1605)
    word = [4, 0, 5, 4, 1]
    _add_close(workloads, "close-unicode", "close", "small", word, _close_candidates(rng, word, 24))

    # --- unified / context diffs ------------------------------------------
    a = _range(1000)
    _add_text(workloads, "unified-identical-medium", "unified", "identical", "medium", a, list(a))
    a, b = gen_near(1000, 1701)
    _add_text(
        workloads, "unified-small-changes-medium", "unified", "near_identical", "medium", a, b
    )
    _add_text(
        workloads, "context-small-changes-medium", "context", "near_identical", "medium", a, b
    )
    a = _range(1000)
    b = a[:500] + [300_000 + i for i in range(200)] + a[500:]
    _add_text(workloads, "unified-insertions-medium", "unified", "insertions", "medium", a, b)
    _add_text(workloads, "context-insertions-medium", "context", "insertions", "medium", a, b)
    b = a[:300] + a[600:]
    _add_text(workloads, "unified-deletions-medium", "unified", "deletions", "medium", a, b)
    a, b = gen_reordered(1000, 1702)
    _add_text(workloads, "unified-reordered-medium", "unified", "reordered", "medium", a, b)
    _add_text(workloads, "context-reordered-medium", "context", "reordered", "medium", a, b)
    a = _range(10000)
    b = a[:4000] + [400_000 + i for i in range(2000)] + a[4000:]
    _add_text(workloads, "unified-block-change-large", "unified", "block_change", "large", a, b)
    _add_text(workloads, "context-block-change-large", "context", "block_change", "large", a, b)
    a = _range(1000)
    b = a + [500_000 + i for i in range(500)]
    _add_text(
        workloads,
        "unified-different-lengths-medium",
        "unified",
        "different_lengths",
        "medium",
        a,
        b,
    )
    a = [i % 8 for i in range(10000)]
    b = list(a)
    for index in range(0, len(b), 97):
        b[index] = 777
    _add_text(workloads, "unified-repetitive-large", "unified", "repetitive", "large", a, b)
    a = _range(500)
    b = list(a)
    for index in range(0, len(b), 50):
        b[index] = 600_000 + index
    _add_text(
        workloads,
        "unified-crlf-medium",
        "unified",
        "crlf",
        "medium",
        a,
        b,
        crlf=True,
        last_no_newline=True,
    )

    # --- scaling series (high entropy) ------------------------------------
    for size in (2000, 4000, 8000, 16000):
        a, b = gen_high_entropy(size, 9000 + size, near=True)
        _add_matcher(
            workloads,
            f"scale-construct-high-entropy-{size}",
            "construct",
            "high_entropy",
            "large",
            a,
            b,
            reps=1,
        )
        _add_matcher(
            workloads,
            f"scale-find-high-entropy-{size}",
            "find",
            "high_entropy",
            "large",
            a,
            b,
            reps=1,
        )
        _add_matcher(
            workloads,
            f"scale-blocks-high-entropy-{size}",
            "blocks",
            "high_entropy",
            "large",
            a,
            b,
            reps=1,
        )

    return workloads


# ---------------------------------------------------------------------------
# Binary dataset format (big-endian)
# ---------------------------------------------------------------------------


def _u32(value: int) -> bytes:
    return struct.pack(">I", value)


def _i64(value: int) -> bytes:
    return struct.pack(">q", value)


def _f64(value: float) -> bytes:
    return struct.pack(">d", value)


def _blob(value: str) -> bytes:
    encoded = value.encode("utf-8")
    return _u32(len(encoded)) + encoded


def _i64_seq(values: list[int]) -> bytes:
    return _u32(len(values)) + b"".join(_i64(value) for value in values)


def encode_workload(workload: Workload) -> bytes:
    body = bytearray()
    body += _blob(workload.id)
    body += bytes(
        [
            CATEGORY_CODES[workload.category],
            KIND_CODES[workload.value_kind],
            SCENARIO_CODES[workload.scenario],
            workload.flags,
        ]
    )
    body += _i64(workload.n)
    body += _i64(workload.reps)
    body += _f64(workload.cutoff)
    body += _i64(workload.junk)
    body += _i64_seq(workload.a)
    body += _i64_seq(workload.b)
    body += _i64_seq(workload.a2)
    body += _i64_seq(workload.word)
    body += _u32(len(workload.possibilities))
    for candidate in workload.possibilities:
        body += _i64_seq(candidate)
    body += _blob(workload.fromfile)
    body += _blob(workload.tofile)
    body += _blob(workload.fromfiledate)
    body += _blob(workload.tofiledate)
    body += _blob(workload.lineterm)
    return _u32(len(body)) + bytes(body)


def write_dataset(workloads: list[Workload], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = DATASET_MAGIC + b"".join(encode_workload(workload) for workload in workloads)
    path.write_bytes(data)


def _read_u32(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from(">I", data, offset)[0], offset + 4


def _read_i64(data: bytes, offset: int) -> tuple[int, int]:
    return struct.unpack_from(">q", data, offset)[0], offset + 8


def _read_f64(data: bytes, offset: int) -> tuple[float, int]:
    return struct.unpack_from(">d", data, offset)[0], offset + 8


def _read_blob(data: bytes, offset: int) -> tuple[str, int]:
    size, offset = _read_u32(data, offset)
    end = offset + size
    return data[offset:end].decode("utf-8"), end


def _read_i64_seq(data: bytes, offset: int) -> tuple[list[int], int]:
    count, offset = _read_u32(data, offset)
    values = []
    for _ in range(count):
        value, offset = _read_i64(data, offset)
        values.append(value)
    return values, offset


def decode_workload(body: bytes) -> Workload:
    offset = 0
    identifier, offset = _read_blob(body, offset)
    category = CODE_CATEGORIES[body[offset]]
    value_kind = CODE_KINDS[body[offset + 1]]
    scenario = CODE_SCENARIOS[body[offset + 2]]
    flags = body[offset + 3]
    offset += 4
    n, offset = _read_i64(body, offset)
    reps, offset = _read_i64(body, offset)
    cutoff, offset = _read_f64(body, offset)
    junk, offset = _read_i64(body, offset)
    a, offset = _read_i64_seq(body, offset)
    b, offset = _read_i64_seq(body, offset)
    a2, offset = _read_i64_seq(body, offset)
    word, offset = _read_i64_seq(body, offset)
    possibility_count, offset = _read_u32(body, offset)
    possibilities = []
    for _ in range(possibility_count):
        candidate, offset = _read_i64_seq(body, offset)
        possibilities.append(candidate)
    fromfile, offset = _read_blob(body, offset)
    tofile, offset = _read_blob(body, offset)
    fromfiledate, offset = _read_blob(body, offset)
    tofiledate, offset = _read_blob(body, offset)
    lineterm, offset = _read_blob(body, offset)
    if offset != len(body):
        raise ValueError(f"trailing bytes in workload {identifier!r}")
    return Workload(
        id=identifier,
        category=category,
        value_kind=value_kind,
        scenario=scenario,
        flags=flags,
        n=n,
        reps=reps,
        cutoff=cutoff,
        junk=junk,
        a=a,
        b=b,
        a2=a2,
        word=word,
        possibilities=possibilities,
        fromfile=fromfile,
        tofile=tofile,
        fromfiledate=fromfiledate,
        tofiledate=tofiledate,
        lineterm=lineterm,
    )


def read_dataset(path: Path) -> list[Workload]:
    data = path.read_bytes()
    if not data.startswith(DATASET_MAGIC):
        raise ValueError(f"{path}: bad dataset magic")
    offset = len(DATASET_MAGIC)
    workloads = []
    while offset < len(data):
        size, offset = _read_u32(data, offset)
        body = data[offset : offset + size]
        offset += size
        workloads.append(decode_workload(body))
    return workloads
