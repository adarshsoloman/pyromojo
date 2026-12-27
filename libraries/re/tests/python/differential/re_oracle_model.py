"""CPython 3.12.3 oracle model with documented Mojo v0.1.0 adapters.

This module MUST be executed with /usr/bin/python3.12 (CPython 3.12.3).
It computes the canonical observable results used by the golden corpus and
live differential comparisons. Only explicitly documented API adaptations are
applied (see libraries/re/docs/API_SCOPE.md and COMPATIBILITY_MATRIX.md):

- Pattern methods use endpos=-1 as the Mojo sentinel for end of string and
  clamp pos/endpos to [0, len(string)] as documented in the v0.1.0 contract.
- Match.lastindex None is represented as -1.
- findall uses the uniform list-of-lists shape ([whole] for zero groups,
  [groups...] otherwise, unmatched groups as "").
- finditer is an eager list of match records.
- top-level match_prefix corresponds to CPython re.match.
- Errors are classified into Mojo deterministic categories, not messages.

No other normalization is applied: spans, groups, captures, text, counts,
splits, substitutions, and metadata are compared exactly.
"""

from __future__ import annotations

import contextlib
import io
import re
import sys
from typing import Any

EXPECTED_ORACLE_PYTHON = (3, 12, 3)


def ensure_oracle_interpreter() -> None:
    """Refuse to evaluate oracle behavior under any non-pinned interpreter."""
    if sys.version_info[:3] != EXPECTED_ORACLE_PYTHON:
        version = ".".join(map(str, sys.version_info[:3]))
        raise SystemExit("mojo_re CPython oracle tooling requires CPython 3.12.3, got " + version)


MATCH_OPERATIONS = {"search", "match", "match_prefix", "fullmatch"}
ITER_OPERATIONS = {"findall", "finditer"}
TEXT_OPERATIONS = {"split", "sub", "subn", "escape", "expand", "group_named", "group_index"}
PATTERN_OPERATIONS = {"compile"}


def clamp_region(length: int, pos: int, endpos: int) -> tuple[int, int]:
    """Apply the documented Mojo v0.1.0 pos/endpos clamping contract."""
    if pos < 0:
        p = 0
    elif pos > length:
        p = length
    else:
        p = pos
    if endpos == -1:
        e = length
    elif endpos < 0:
        e = 0
    elif endpos > length:
        e = length
    else:
        e = endpos
    return p, e


def match_record(m: re.Match[str] | None) -> dict[str, Any] | None:
    if m is None:
        return None
    return {
        "span": list(m.span()),
        "group": m.group(0),
        "groups": [None if g is None else g for g in m.groups()],
        "groupdict": {k: (None if v is None else v) for k, v in m.groupdict().items()},
        "lastindex": -1 if m.lastindex is None else m.lastindex,
        "lastgroup": m.lastgroup,
        "pos": m.pos,
        "endpos": m.endpos,
        "regs": [list(r) for r in m.regs],
    }


def adapt_findall(raw: list[Any], groups: int) -> list[list[str]]:
    rows: list[list[str]] = []
    for item in raw:
        if groups in (0, 1):
            rows.append([item])
        else:
            rows.append(["" if v is None else v for v in item])
    return rows


def _region(case: dict[str, Any]) -> tuple[int, int]:
    string = case.get("string", "")
    pos, endpos = clamp_region(len(string), int(case.get("pos", 0)), int(case.get("endpos", -1)))
    return pos, endpos


def evaluate_case(case: dict[str, Any]) -> Any:
    """Execute one case against CPython 3.12.3 and return canonical value."""
    operation = case["operation"]
    api = case.get("api", "pattern")
    pattern = case.get("pattern", "")
    flags = int(case.get("flags", 0))
    string = case.get("string", "")
    repl = case.get("repl", "")
    maxsplit = int(case.get("maxsplit", 0))
    count = int(case.get("count", 0))

    if operation == "compile":
        p = re.compile(pattern, flags)
        return {
            "pattern": pattern,
            "flags": p.flags,
            "groups": p.groups,
            "groupindex": dict(p.groupindex),
        }
    if operation == "escape":
        return re.escape(pattern)

    if operation == "match_prefix":
        if api != "top_level":
            raise ValueError("match_prefix requires top_level api")
        return match_record(re.match(pattern, string, flags))

    if operation in MATCH_OPERATIONS:
        if api == "top_level":
            if operation == "search":
                return match_record(re.search(pattern, string, flags))
            if operation == "fullmatch":
                return match_record(re.fullmatch(pattern, string, flags))
        p = re.compile(pattern, flags)
        pos, endpos = _region(case)
        if endpos < pos:
            return None
        if operation == "search":
            return match_record(p.search(string, pos, endpos))
        if operation == "match":
            return match_record(p.match(string, pos, endpos))
        if operation == "fullmatch":
            return match_record(p.fullmatch(string, pos, endpos))
        raise ValueError(f"unknown match operation {operation}")

    if operation == "findall":
        if api == "top_level":
            p = re.compile(pattern, flags)
            return adapt_findall(list(re.findall(pattern, string, flags)), p.groups)
        p = re.compile(pattern, flags)
        pos, endpos = _region(case)
        if endpos < pos:
            return []
        return adapt_findall(list(p.findall(string, pos, endpos)), p.groups)

    if operation == "finditer":
        if api == "top_level":
            p = re.compile(pattern, flags)
            return [match_record(m) for m in re.finditer(pattern, string, flags)]
        p = re.compile(pattern, flags)
        pos, endpos = _region(case)
        if endpos < pos:
            return []
        return [match_record(m) for m in p.finditer(string, pos, endpos)]

    if operation == "split":
        if api == "top_level":
            raw = re.split(pattern, string, maxsplit=maxsplit, flags=flags)
        else:
            p = re.compile(pattern, flags)
            raw = p.split(string, maxsplit)
        return list(raw)

    if operation == "sub":
        if api == "top_level":
            return re.sub(pattern, repl, string, count=count, flags=flags)
        p = re.compile(pattern, flags)
        return p.sub(repl, string, count)

    if operation == "subn":
        if api == "top_level":
            out, n = re.subn(pattern, repl, string, count=count, flags=flags)
        else:
            p = re.compile(pattern, flags)
            out, n = p.subn(repl, string, count)
        return [out, n]

    if operation == "expand":
        p = re.compile(pattern, flags)
        pos, endpos = _region(case)
        if endpos < pos:
            return None
        m = p.search(string, pos, endpos)
        if m is None:
            return None
        return m.expand(repl)

    if operation == "group_named":
        p = re.compile(pattern, flags)
        pos, endpos = _region(case)
        if endpos < pos:
            return None
        m = p.search(string, pos, endpos)
        if m is None:
            return None
        return m.group(repl)

    if operation == "group_index":
        p = re.compile(pattern, flags)
        m = p.search(string)
        if m is None:
            return None
        return m.group(int(case.get("group_index", 1)))

    raise ValueError(f"unknown operation: {operation}")


def classify_error(exc: BaseException, case: dict[str, Any]) -> str:
    """Map a CPython exception to the documented Mojo error category prefix."""
    operation = case.get("operation", "")
    pattern = case.get("pattern", "")
    flags = int(case.get("flags", 0))

    if isinstance(exc, ValueError):
        return "value:"
    if isinstance(exc, (OverflowError, RecursionError)):
        return "limit:"
    if isinstance(exc, TypeError):
        return "value:"
    if isinstance(exc, IndexError):
        if operation in {"sub", "subn", "expand"}:
            return "replacement:"
        return "value:"
    if isinstance(exc, re.error) or type(exc).__name__ == "error":
        if operation in {"sub", "subn", "expand"}:
            try:
                re.compile(pattern, flags)
            except ValueError:
                return "value:"
            except Exception:
                return "parse:"
            return "replacement:"
        return "parse:"
    return "oracle:" + type(exc).__name__


def evaluate_case_result(case: dict[str, Any]) -> dict[str, Any]:
    """Return a JSON-serializable oracle result record for one case."""
    try:
        # DEBUG-flag compilation can print CPython bytecode; keep oracle output
        # machine-readable and deterministic.
        with (
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            value = evaluate_case(case)
    except BaseException as exc:  # noqa: BLE001 - oracle captures all failures
        return {
            "id": case.get("id"),
            "ok": False,
            "value": None,
            "error_type": type(exc).__name__,
            "message": str(exc),
            "category": classify_error(exc, case),
        }
    return {
        "id": case.get("id"),
        "ok": True,
        "value": value,
        "error_type": None,
        "message": None,
        "category": None,
    }
