"""CPython 3.12.3 reference runner for base64 differential tests.

Executed by the exact pinned interpreter, never imported by the Mojo
implementation. It reads a JSON list of cases on stdin and writes a JSON
environment/result document on stdout.
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from serialization import classify_reference_error  # noqa: E402


def _bytes_or_none(value: str | None) -> bytes | None:
    return None if value is None else bytes.fromhex(value)


def _call(case: dict[str, Any]) -> bytes:
    op = case["op"]
    data = bytes.fromhex(case["data_hex"])
    altchars = _bytes_or_none(case.get("altchars_hex"))
    map01 = _bytes_or_none(case.get("map01_hex"))
    ignorechars = _bytes_or_none(case.get("ignorechars_hex"))
    validate = bool(case.get("validate", False))
    casefold = bool(case.get("casefold", False))
    pad = bool(case.get("pad", False))
    foldspaces = bool(case.get("foldspaces", False))
    adobe = bool(case.get("adobe", False))
    wrapcol = int(case.get("wrapcol", 0))

    if op == "b16encode":
        return base64.b16encode(data)
    if op == "b16decode":
        return base64.b16decode(data, casefold=casefold)
    if op == "b32encode":
        return base64.b32encode(data)
    if op == "b32decode":
        return base64.b32decode(data, casefold=casefold, map01=map01)
    if op == "b32hexencode":
        return base64.b32hexencode(data)
    if op == "b32hexdecode":
        return base64.b32hexdecode(data, casefold=casefold)
    if op == "b64encode":
        return base64.b64encode(data, altchars=altchars)
    if op == "b64decode":
        return base64.b64decode(data, altchars=altchars, validate=validate)
    if op == "standard_b64encode":
        return base64.standard_b64encode(data)
    if op == "standard_b64decode":
        return base64.standard_b64decode(data)
    if op == "urlsafe_b64encode":
        return base64.urlsafe_b64encode(data)
    if op == "urlsafe_b64decode":
        return base64.urlsafe_b64decode(data)
    if op == "encodebytes":
        return base64.encodebytes(data)
    if op == "decodebytes":
        return base64.decodebytes(data)
    if op == "b85encode":
        return base64.b85encode(data, pad=pad)
    if op == "b85decode":
        return base64.b85decode(data)
    if op == "a85encode":
        return base64.a85encode(
            data,
            foldspaces=foldspaces,
            wrapcol=wrapcol,
            pad=pad,
            adobe=adobe,
        )
    if op == "a85decode":
        if ignorechars is None:
            return base64.a85decode(data, foldspaces=foldspaces, adobe=adobe)
        return base64.a85decode(
            data,
            foldspaces=foldspaces,
            adobe=adobe,
            ignorechars=ignorechars,
        )
    raise ValueError(f"unknown op: {op!r}")


def _result(case: dict[str, Any]) -> dict[str, Any]:
    try:
        value = _call(case)
        return {"ok": True, "value_hex": value.hex()}
    except Exception as exc:  # noqa: BLE001 - reference exception classification
        message = str(exc)
        return {
            "ok": False,
            "error_type": type(exc).__name__,
            "error_message": message,
            "expected_category": classify_reference_error(case["op"], type(exc).__name__, message),
        }


def main() -> int:
    cases = json.loads(sys.stdin.read())
    results = [_result(case) for case in cases]
    document = {
        "environment": {
            "version": ".".join(map(str, sys.version_info[:3])),
            "executable": sys.executable,
            "base64_file": base64.__file__,
        },
        "results": results,
    }
    json.dump(document, sys.stdout, ensure_ascii=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
