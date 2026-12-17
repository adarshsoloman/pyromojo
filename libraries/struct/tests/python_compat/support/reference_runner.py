"""CPython 3.12.3 reference runner for struct differential tests.

This file is executed by the exact pinned interpreter, never imported as an
oracle by the Mojo implementation. It reads a JSON list of cases on stdin and
writes a JSON environment/result document on stdout.
"""

from __future__ import annotations

import json
import struct
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from format_spec import (  # noqa: E402
    FormatSpecError,
    expected_fields,
    unpacked_value_kinds,
)


def _to_python_value(value: dict[str, Any]) -> Any:
    kind = value["kind"]
    if kind in {"int", "uint"}:
        return int(value["value"])
    if kind == "float":
        return struct.unpack(">d", bytes.fromhex(value["bits"]))[0]
    if kind == "bool":
        return bool(value["value"])
    if kind == "bytes":
        return bytes.fromhex(value["hex"])
    raise ValueError(f"unknown input value kind: {kind!r}")


def _from_python_value(value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"kind": "bool", "value": value}
    if isinstance(value, int):
        return {"kind": "int", "value": value}
    if isinstance(value, float):
        return {"kind": "float", "bits": struct.pack(">d", value).hex()}
    if isinstance(value, (bytes, bytearray)):
        return {"kind": "bytes", "hex": bytes(value).hex()}
    raise TypeError(f"unsupported unpacked value type: {type(value).__name__}")


def _encode_unpacked(format_string: str, values: tuple[Any, ...]) -> list[dict[str, Any]]:
    try:
        kinds = unpacked_value_kinds(format_string)
    except FormatSpecError:
        kinds = []
    if len(kinds) == len(values):
        encoded: list[dict[str, Any]] = []
        for kind, value in zip(kinds, values, strict=True):
            if kind == "bytes":
                encoded.append({"kind": "bytes", "hex": bytes(value).hex()})
            elif kind == "bool":
                encoded.append({"kind": "bool", "value": bool(value)})
            elif kind == "float":
                encoded.append({"kind": "float", "bits": struct.pack(">d", value).hex()})
            elif kind in {"int", "uint"}:
                encoded.append({"kind": kind, "value": int(value)})
            else:
                raise AssertionError(f"unexpected kind {kind!r}")
        return encoded
    return [_from_python_value(value) for value in values]


def _error_result(exc: BaseException) -> dict[str, Any]:
    return {
        "ok": False,
        "error_type": type(exc).__name__,
        "error_message": str(exc),
    }


def _normal_result(call: Callable[[], Any]) -> dict[str, Any]:
    try:
        return {"ok": True, "value": call()}
    except Exception as exc:  # noqa: BLE001 - reference exception classification
        return _error_result(exc)


def _pack_into_result(call: Callable[[], None], destination: bytearray) -> dict[str, Any]:
    try:
        call()
        return {
            "ok": True,
            "value": {"error": None, "buffer": bytes(destination).hex()},
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": True,
            "value": {
                "error": {"type": type(exc).__name__, "message": str(exc)},
                "buffer": bytes(destination).hex(),
            },
        }


def _result(case: dict[str, Any]) -> dict[str, Any]:
    op = case["op"]
    format_string = case["format"]
    values = [_to_python_value(value) for value in case.get("values", [])]
    buffer = bytes.fromhex(case.get("buffer_hex", ""))
    offset = int(case.get("offset", 0))

    if op == "calcsize":
        return _normal_result(lambda: struct.calcsize(format_string))

    if op in {"pack", "format_pack"}:
        if op == "pack":
            return _normal_result(lambda: struct.pack(format_string, *values).hex())

        def call_format_pack() -> str:
            compiled = struct.Struct(format_string)
            return compiled.pack(*values).hex()

        return _normal_result(call_format_pack)

    if op in {"unpack", "format_unpack"}:
        if op == "unpack":
            return _normal_result(
                lambda: _encode_unpacked(format_string, struct.unpack(format_string, buffer))
            )

        def call_format_unpack() -> list[dict[str, Any]]:
            compiled = struct.Struct(format_string)
            return _encode_unpacked(format_string, compiled.unpack(buffer))

        return _normal_result(call_format_unpack)

    if op in {"unpack_from", "format_unpack_from"}:
        if op == "unpack_from":
            return _normal_result(
                lambda: _encode_unpacked(
                    format_string, struct.unpack_from(format_string, buffer, offset)
                )
            )

        def call_format_unpack_from() -> list[dict[str, Any]]:
            compiled = struct.Struct(format_string)
            return _encode_unpacked(format_string, compiled.unpack_from(buffer, offset))

        return _normal_result(call_format_unpack_from)

    if op in {"iter_unpack", "format_iter_unpack"}:
        if op == "iter_unpack":
            return _normal_result(
                lambda: [
                    _encode_unpacked(format_string, record)
                    for record in struct.iter_unpack(format_string, buffer)
                ]
            )

        def call_format_iter_unpack() -> list[list[dict[str, Any]]]:
            compiled = struct.Struct(format_string)
            return [
                _encode_unpacked(format_string, record) for record in compiled.iter_unpack(buffer)
            ]

        return _normal_result(call_format_iter_unpack)

    if op in {"pack_into", "format_pack_into"}:
        destination = bytearray(buffer)
        if op == "pack_into":
            return _pack_into_result(
                lambda: struct.pack_into(format_string, destination, offset, *values),
                destination,
            )

        def call_format_pack_into() -> None:
            compiled = struct.Struct(format_string)
            compiled.pack_into(destination, offset, *values)

        return _pack_into_result(call_format_pack_into, destination)

    if op == "format_info":

        def call_info() -> dict[str, Any]:
            compiled = struct.Struct(format_string)
            try:
                fields = expected_fields(format_string)
            except FormatSpecError:
                fields = []
            return {
                "format": compiled.format,
                "size": compiled.size,
                "fields": fields,
            }

        return _normal_result(call_info)

    raise ValueError(f"unknown operation: {op!r}")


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
            "struct_file": struct.__file__,
        },
        "results": results,
    }
    json.dump(response, sys.stdout, ensure_ascii=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
