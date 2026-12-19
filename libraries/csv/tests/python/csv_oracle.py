"""CPython CSV oracle core for PyroMojo Phases 3 differential testing.

This module must run under the exact CPython 3.12.3 oracle interpreter at
/usr/bin/python3.12. It defines the reference behavior for framed oracle
requests and is imported by both the oracle runner and golden-vector generator.
"""

from __future__ import annotations

import csv
import io
import sys
from typing import Any

ORACLE_VERSION = (3, 12, 3)
ORACLE_VERSION_TEXT = "3.12.3"

DIALECT_FIELDS = (
    "delimiter",
    "quotechar",
    "has_quotechar",
    "escapechar",
    "has_escapechar",
    "doublequote",
    "skipinitialspace",
    "lineterminator",
    "quoting",
    "strict",
    "field_size_limit",
)


def require_oracle() -> None:
    if sys.version_info[:3] != ORACLE_VERSION:
        actual = ".".join(map(str, sys.version_info[:3]))
        raise SystemExit(
            f"CSV differential tests require CPython {ORACLE_VERSION_TEXT} at "
            f"/usr/bin/python3.12; got {actual} from {sys.executable}"
        )


def error_record(exc: BaseException) -> dict[str, str]:
    return {
        "status": "error",
        "error_type": f"{type(exc).__module__}.{type(exc).__name__}",
        "error_name": type(exc).__name__,
        "message": str(exc),
    }


def _dialect_kwargs(dialect: dict[str, Any]) -> dict[str, Any]:
    return {
        "delimiter": dialect["delimiter"],
        "quotechar": dialect["quotechar"] if dialect["has_quotechar"] else None,
        "escapechar": dialect["escapechar"] if dialect["has_escapechar"] else None,
        "doublequote": dialect["doublequote"],
        "skipinitialspace": dialect["skipinitialspace"],
        "lineterminator": dialect["lineterminator"],
        "quoting": dialect["quoting"],
        "strict": dialect["strict"],
    }


def _dialect_result(dialect: Any) -> dict[str, Any]:
    quotechar = dialect.quotechar
    escapechar = dialect.escapechar
    return {
        "delimiter": dialect.delimiter,
        "quotechar": quotechar if quotechar is not None else "",
        "has_quotechar": quotechar is not None,
        "escapechar": escapechar if escapechar is not None else "",
        "has_escapechar": escapechar is not None,
        "doublequote": bool(dialect.doublequote),
        "skipinitialspace": bool(dialect.skipinitialspace),
        "lineterminator": dialect.lineterminator,
        "quoting": int(dialect.quoting),
        "strict": bool(getattr(dialect, "strict", False)),
    }


def _parse(request: dict[str, Any]) -> dict[str, Any]:
    dialect = request["dialect"]
    kwargs = _dialect_kwargs(dialect)
    previous_limit = csv.field_size_limit()
    try:
        csv.field_size_limit(int(dialect["field_size_limit"]))
        stream = io.StringIO(request["text"], newline="")
        rows = [list(row) for row in csv.reader(stream, **kwargs)]
        return {"status": "ok", "rows": rows}
    except Exception as exc:
        return error_record(exc)
    finally:
        csv.field_size_limit(previous_limit)


def _write(request: dict[str, Any]) -> dict[str, Any]:
    dialect = request["dialect"]
    kwargs = _dialect_kwargs(dialect)
    try:
        stream = io.StringIO(newline="")
        writer = csv.writer(stream, **kwargs)
        for row in request["rows"]:
            writer.writerow(row)
        return {"status": "ok", "text": stream.getvalue()}
    except Exception as exc:
        return error_record(exc)


def execute(request: dict[str, Any]) -> dict[str, Any]:
    """Execute one oracle request and return a JSON-serializable result."""
    require_oracle()
    op = request["op"]
    if op == "parse":
        return _parse(request)
    if op == "write":
        return _write(request)
    if op == "get_dialect":
        try:
            dialect = csv.get_dialect(request["name"])
            return {"status": "ok", "dialect": _dialect_result(dialect)}
        except Exception as exc:
            return error_record(exc)
    if op == "list_dialects":
        try:
            return {"status": "ok", "names": list(csv.list_dialects())}
        except Exception as exc:
            return error_record(exc)
    return {
        "status": "error",
        "error_type": "builtins.ValueError",
        "error_name": "ValueError",
        "message": f"unknown oracle operation: {op!r}",
    }
