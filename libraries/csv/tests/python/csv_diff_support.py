"""Shared differential-test helpers: oracle subprocess, outcomes, comparisons."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from csv_smoke_support import (
    ORACLE_PYTHON,
    STATUS_OK,
    DialectSpec,
    PayloadReader,
    decode_error,
    encode_get_dialect_request,
    encode_list_dialects_request,
    encode_parse_request,
    encode_write_request,
    parse_responses,
)

ORACLE_RUNNER = Path(__file__).resolve().with_name("csv_oracle_runner.py")
ORACLE_TIMEOUT_SECONDS = 600

DIALECT_KEYS = (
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


def dialect_to_dict(dialect: DialectSpec) -> dict[str, Any]:
    return {key: getattr(dialect, key) for key in DIALECT_KEYS}


def dialect_from_dict(data: dict[str, Any]) -> DialectSpec:
    values = {key: data[key] for key in DIALECT_KEYS if key in data}
    return DialectSpec(**values)


def request_frame(
    op: str,
    dialect: DialectSpec | None = None,
    *,
    text: str | None = None,
    rows: Iterable[Iterable[str]] | None = None,
    name: str | None = None,
) -> bytes:
    spec = dialect if dialect is not None else DialectSpec()
    if op == "parse":
        if text is None:
            raise ValueError("parse request requires text")
        return encode_parse_request(text, spec)
    if op == "write":
        if rows is None:
            raise ValueError("write request requires rows")
        return encode_write_request(rows, spec)
    if op == "get_dialect":
        if name is None:
            raise ValueError("get_dialect request requires name")
        return encode_get_dialect_request(name)
    if op == "list_dialects":
        return encode_list_dialects_request()
    raise ValueError(f"unknown op {op!r}")


@dataclass(frozen=True)
class Outcome:
    ok: bool
    value: Any = None
    error: str = ""
    error_type: str = ""


def _decode_success(op: str, payload: bytes) -> Any:
    reader = PayloadReader(payload)
    if op == "parse":
        return reader.read_rows()
    if op == "write":
        return reader.read_text()
    if op == "get_dialect":
        dialect = reader.read_dialect()
        data = dialect_to_dict(dialect)
        data.pop("field_size_limit", None)
        return data
    if op == "list_dialects":
        return reader.read_names()
    raise ValueError(f"unknown op {op!r}")


def native_outcomes(binary: Path, frames: list[bytes], ops: list[str]) -> list[Outcome]:
    if len(frames) != len(ops):
        raise ValueError("native request frames and ops length mismatch")
    result = subprocess.run(
        [str(binary)],
        input=b"".join(frames),
        capture_output=True,
        timeout=ORACLE_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"native CSV CLI exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')[-2000:]}"
        )
    if result.stderr:
        raise AssertionError(
            f"native CSV CLI wrote stderr: {result.stderr.decode('utf-8', 'replace')[-2000:]}"
        )
    responses = parse_responses(result.stdout)
    if len(responses) != len(frames):
        raise AssertionError(f"native returned {len(responses)} frames for {len(frames)} requests")
    outcomes: list[Outcome] = []
    for (status, payload), op in zip(responses, ops, strict=True):
        if status == STATUS_OK:
            outcomes.append(Outcome(ok=True, value=_decode_success(op, payload)))
        else:
            outcomes.append(
                Outcome(
                    ok=False,
                    error=decode_error(payload),
                    error_type="mojo.Error",
                )
            )
    return outcomes


def oracle_outcomes(frames: list[bytes], ops: list[str]) -> list[Outcome]:
    if len(frames) != len(ops):
        raise ValueError("oracle request frames and ops length mismatch")
    if not ORACLE_RUNNER.is_file():
        raise AssertionError(f"oracle runner missing: {ORACLE_RUNNER}")
    if not ORACLE_PYTHON.is_file():
        raise AssertionError(f"CPython 3.12 oracle missing: {ORACLE_PYTHON}")
    result = subprocess.run(
        [str(ORACLE_PYTHON), str(ORACLE_RUNNER)],
        input=b"".join(frames),
        capture_output=True,
        timeout=ORACLE_TIMEOUT_SECONDS,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"oracle runner exited {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')[-2000:]}"
        )
    if result.stderr:
        raise AssertionError(
            f"oracle runner wrote stderr: {result.stderr.decode('utf-8', 'replace')[-2000:]}"
        )
    responses = parse_responses(result.stdout)
    if len(responses) != len(frames):
        raise AssertionError(f"oracle returned {len(responses)} frames for {len(frames)} requests")
    outcomes: list[Outcome] = []
    for (status, payload), op in zip(responses, ops, strict=True):
        if status == STATUS_OK:
            outcomes.append(Outcome(ok=True, value=_decode_success(op, payload)))
        else:
            record = json.loads(payload.decode("utf-8"))
            outcomes.append(
                Outcome(
                    ok=False,
                    error=str(record.get("message", "")),
                    error_type=str(record.get("error_type", "")),
                )
            )
    return outcomes


def expected_error_category(op: str, oracle: Outcome) -> str:
    """Map an observed CPython oracle error to the documented native category."""
    if op == "get_dialect":
        return "dialect:"
    if op == "write":
        if oracle.error_type == "_csv.Error":
            return "value:"
        return "dialect:"
    if op == "parse":
        if oracle.error.startswith("field larger than field limit"):
            return "limit:"
        if oracle.error_type == "_csv.Error":
            return "parse:"
        return "dialect:"
    raise ValueError(f"unknown op {op!r}")


def assert_equivalent(
    native: Outcome,
    oracle: Outcome,
    op: str,
    *,
    context: str = "",
) -> None:
    """Assert accept/reject agreement, exact outputs, or documented error prefix."""
    if native.ok != oracle.ok:
        raise AssertionError(
            f"{context}: acceptance mismatch for op={op}: "
            f"native ok={native.ok} value/error={native.value if native.ok else native.error!r}; "
            f"oracle ok={oracle.ok} value/error={oracle.value if oracle.ok else oracle.error!r} "
            f"(oracle type {oracle.error_type})"
        )
    if native.ok:
        if native.value != oracle.value:
            raise AssertionError(
                f"{context}: output mismatch for op={op}: "
                f"native={native.value!r}; oracle={oracle.value!r}"
            )
        return
    expected = expected_error_category(op, oracle)
    if not native.error.startswith(expected):
        raise AssertionError(
            f"{context}: error category mismatch for op={op}: "
            f"expected native prefix {expected!r}, got {native.error!r}; "
            f"oracle {oracle.error_type}: {oracle.error!r}"
        )


def assert_scope_rejected(native: Outcome, *, context: str = "") -> None:
    if native.ok:
        raise AssertionError(f"{context}: native accepted unsupported scope: {native.value!r}")
    if not native.error.startswith("value:"):
        raise AssertionError(
            f"{context}: native unsupported-scope error must start 'value:', got {native.error!r}"
        )
