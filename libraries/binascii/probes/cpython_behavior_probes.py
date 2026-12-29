#!/usr/bin/env python3
"""Deterministic CPython `binascii` behavioral probes for PyroMojo Phase 1.

This is a reconnaissance/oracle artifact. It is intentionally independent of
any Mojo implementation and uses only the Python standard library.

Run with the pinned oracle:

    /usr/bin/python3.12 libraries/binascii/probes/cpython_behavior_probes.py \
        libraries/binascii/probes/cpython_behavior_results.json

The script rejects any interpreter other than CPython 3.12.3. Results are
deterministic for a fixed CPython build and contain no timestamps.
"""

from __future__ import annotations

import array
import binascii
import inspect
import json
import platform
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ORACLE_VERSION = "3.12.3"
SCHEMA_VERSION = 1


class _CustomObject:
    """Non-buffer object used to check argument-type rejection."""

    def __len__(self) -> int:
        return 1


def _require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(
            "cpython_behavior_probes.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version_info[:3]} at {sys.executable}"
        )


def _encode(value: Any) -> Any:
    if isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
        return {"kind": "bytes", "hex": raw.hex(), "length": len(raw)}
    if isinstance(value, tuple):
        return {"kind": "tuple", "items": [_encode(item) for item in value]}
    if isinstance(value, list):
        return [_encode(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _encode(item) for key, item in value.items()}
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return {"kind": type(value).__name__, "repr": repr(value)}


def _error_record(exc: BaseException) -> dict[str, Any]:
    return {
        "ok": False,
        "error": {
            "type": type(exc).__name__,
            "message": str(exc),
            "is_binascii_error": isinstance(exc, binascii.Error),
            "is_incomplete": isinstance(exc, binascii.Incomplete),
            "is_value_error": isinstance(exc, ValueError),
            "is_type_error": isinstance(exc, TypeError),
            "is_buffer_error": isinstance(exc, BufferError),
        },
    }


def _result(fn: Callable[[], Any]) -> dict[str, Any]:
    try:
        value = fn()
    except Exception as exc:  # noqa: BLE001 - oracle records exception classes
        return _error_record(exc)
    return {"ok": True, "value": _encode(value)}


def _hex_result(fn: Callable[[], Any]) -> Any:
    try:
        value = fn()
    except Exception as exc:  # noqa: BLE001 - oracle records exception classes
        return {
            "error": type(exc).__name__,
            "message": str(exc),
            "is_binascii_error": isinstance(exc, binascii.Error),
        }
    return bytes(value).hex()


def _int_result(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001 - oracle records exception classes
        return {
            "error": type(exc).__name__,
            "message": str(exc),
            "is_binascii_error": isinstance(exc, binascii.Error),
        }


def _signature_record(obj: Any) -> dict[str, Any]:
    record: dict[str, Any] = {
        "type": type(obj).__name__,
        "text_signature": getattr(obj, "__text_signature__", None),
        "doc": getattr(obj, "__doc__", None),
    }
    try:
        record["signature"] = str(inspect.signature(obj))
    except Exception as exc:  # noqa: BLE001 - builtins can lack signatures
        record["signature_error"] = f"{type(exc).__name__}: {exc}"
    return record


def _buffer_objects(sample: bytes) -> list[tuple[str, Any]]:
    return [
        ("bytes", sample),
        ("bytearray", bytearray(sample)),
        ("memoryview", memoryview(sample)),
        ("memoryview_readonly", memoryview(bytes(sample))),
        ("memoryview_writable", memoryview(bytearray(sample))),
        ("array_B", array.array("B", sample)),
        ("memoryview_noncontiguous", memoryview(sample + b"xyz")[::2]),
        ("str_ascii", sample.decode("ascii", errors="replace")),
        ("str_nonascii", "é"),
        ("int", 123),
        ("none", None),
        ("custom_len_only", _CustomObject()),
    ]


def _probe_environment() -> dict[str, Any]:
    spec = getattr(binascii, "__spec__", None)
    loader = spec.loader if spec is not None else None
    return {
        "required_version": ORACLE_VERSION,
        "python_version": sys.version,
        "version_info": list(sys.version_info),
        "implementation": sys.implementation.name,
        "executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "system": platform.system(),
        "release": platform.release(),
        "byteorder": sys.byteorder,
        "binascii_file": getattr(binascii, "__file__", None),
        "binascii_origin": spec.origin if spec is not None else None,
        "binascii_loader": type(loader).__name__ if loader is not None else None,
    }


def _probe_api() -> dict[str, Any]:
    public = sorted(name for name in dir(binascii) if not name.startswith("_"))
    functions = [
        "a2b_uu",
        "b2a_uu",
        "a2b_base64",
        "b2a_base64",
        "a2b_qp",
        "b2a_qp",
        "a2b_hex",
        "b2a_hex",
        "hexlify",
        "unhexlify",
        "crc32",
        "crc_hqx",
    ]
    historical = ["a2b_hqx", "b2a_hqx", "rledecode_hqx", "rlecode_hqx"]
    signatures = {name: _signature_record(getattr(binascii, name)) for name in functions}
    return {
        "public_names": public,
        "has_dunder_all": hasattr(binascii, "__all__"),
        "dunder_all": getattr(binascii, "__all__", None),
        "has_dunder_version": hasattr(binascii, "__version__"),
        "functions": functions,
        "historical_functions_present": {name: hasattr(binascii, name) for name in historical},
        "exception_types": {
            "Error": {
                "mro": [cls.__name__ for cls in binascii.Error.__mro__],
                "is_value_error_subclass": issubclass(binascii.Error, ValueError),
            },
            "Incomplete": {
                "mro": [cls.__name__ for cls in binascii.Incomplete.__mro__],
                "is_error_subclass": issubclass(binascii.Incomplete, binascii.Error),
                "is_value_error_subclass": issubclass(binascii.Incomplete, ValueError),
            },
        },
        "aliases": {
            "hexlify_is_b2a_hex": binascii.hexlify is binascii.b2a_hex,
            "unhexlify_is_a2b_hex": binascii.unhexlify is binascii.a2b_hex,
        },
        "signatures": signatures,
    }


def _probe_input_types() -> dict[str, Any]:
    encode_functions = ["b2a_uu", "b2a_base64", "b2a_qp", "b2a_hex", "crc32"]
    decode_samples = {
        "a2b_uu": b"#86)C\n",
        "a2b_base64": b"YWJj",
        "a2b_qp": b"a=62c",
        "a2b_hex": b"616263",
    }
    out: dict[str, Any] = {"encode_like": {}, "decode_like": {}}
    for name in encode_functions:
        fn = getattr(binascii, name)
        entries: dict[str, Any] = {}
        for label, obj in _buffer_objects(b"abc"):
            entries[label] = _result(lambda fn=fn, obj=obj: fn(obj))
        out["encode_like"][name] = entries
    for name, sample in decode_samples.items():
        fn = getattr(binascii, name)
        entries = {}
        for label, obj in _buffer_objects(sample):
            if label == "str_ascii":
                obj = sample.decode("ascii")
            entries[label] = _result(lambda fn=fn, obj=obj: fn(obj))
        out["decode_like"][name] = entries
    out["crc_hqx"] = {}
    for label, obj in _buffer_objects(b"abc"):
        out["crc_hqx"][label] = _result(lambda obj=obj: binascii.crc_hqx(obj, 0))
    out["noncontiguous_buffer_errors"] = {}
    noncontig = memoryview(b"abcdef")[::2]
    for name in ["b2a_uu", "b2a_base64", "b2a_qp", "b2a_hex", "crc32"]:
        fn = getattr(binascii, name)
        out["noncontiguous_buffer_errors"][name] = _result(lambda fn=fn: fn(noncontig))
    for name in decode_samples:
        fn = getattr(binascii, name)
        out["noncontiguous_buffer_errors"][name] = _result(lambda fn=fn: fn(noncontig))
    out["noncontiguous_buffer_errors"]["crc_hqx"] = _result(lambda: binascii.crc_hqx(noncontig, 0))
    return out


def _probe_uu() -> dict[str, Any]:
    all_bytes = bytes(range(256))

    def pattern(n: int) -> bytes:
        return bytes((index * 7 + 3) % 256 for index in range(n))

    encode_lengths: dict[str, Any] = {}
    for n in range(0, 48):
        data = pattern(n)
        encode_lengths[f"n={n}"] = {
            "data_hex": data.hex(),
            "default": _result(lambda data=data: binascii.b2a_uu(data)),
            "backtick": _result(lambda data=data: binascii.b2a_uu(data, backtick=True)),
        }
    encode_single_byte: dict[str, list[Any]] = {"default": [], "backtick": []}
    for byte in range(256):
        encode_single_byte["default"].append(
            _hex_result(lambda byte=byte: binascii.b2a_uu(bytes([byte])))
        )
        encode_single_byte["backtick"].append(
            _hex_result(lambda byte=byte: binascii.b2a_uu(bytes([byte]), backtick=True))
        )
    roundtrip_failures: list[Any] = []
    for n in range(0, 46):
        data = pattern(n)
        for backtick in (False, True):
            encoded = binascii.b2a_uu(data, backtick=backtick)
            decoded = binascii.a2b_uu(encoded)
            if decoded != data:
                roundtrip_failures.append(
                    {"n": n, "backtick": backtick, "decoded_hex": decoded.hex()}
                )
    first_byte_lengths: list[Any] = []
    first_byte_all_zero = True
    for byte in range(256):
        try:
            decoded = binascii.a2b_uu(bytes([byte]))
            first_byte_lengths.append(len(decoded))
            if decoded != bytes(len(decoded)):
                first_byte_all_zero = False
        except Exception as exc:  # noqa: BLE001
            first_byte_lengths.append({"error": type(exc).__name__, "message": str(exc)})
    data_char_values: dict[str, str] = {}
    data_char_rejected: list[int] = []
    data_char_error_messages: set[str] = set()
    for byte in range(256):
        line = b"!" + bytes([byte, byte]) + b"  "
        try:
            decoded = binascii.a2b_uu(line)
            data_char_values[str(byte)] = decoded.hex()
        except Exception as exc:  # noqa: BLE001
            data_char_rejected.append(byte)
            data_char_error_messages.add(f"{type(exc).__name__}: {exc}")
    trailing_allowed: list[int] = []
    trailing_other_outputs: dict[str, str] = {}
    trailing_errors: set[str] = set()
    for byte in range(256):
        try:
            decoded = binascii.a2b_uu(b"#86)C" + bytes([byte]))
            if decoded == b"abc":
                trailing_allowed.append(byte)
            else:
                trailing_other_outputs[str(byte)] = decoded.hex()
        except Exception as exc:  # noqa: BLE001
            trailing_errors.add(f"{type(exc).__name__}: {exc}")
    named_cases = {
        "empty": b"",
        "space": b" ",
        "space_newline": b" \n",
        "backtick": b"`",
        "backtick_newline": b"`\n",
        "abc_line": b"#86)C\n",
        "abc_line_bare": b"#86)C",
        "abc_line_crlf": b"#86)C\r\n",
        "abc_line_cr": b"#86)C\r",
        "abc_trailing_space": b"#86)C ",
        "abc_trailing_spaces": b"#86)C  ",
        "abc_trailing_tab": b"#86)C\t",
        "abc_trailing_nul": b"#86)C\x00",
        "abc_trailing_extra": b"#86)Cextra",
        "abc_extra_after_newline": b"#86)C\nX",
        "abc_two_newlines": b"#86)C\n\n",
        "abc_space_then_newline": b"#86)C \n\n",
        "abc_cr_then_x": b"#86)C\rX",
        "two_lines": b"#86)C\n#86)C\n",
        "truncated_3": b"#86)",
        "truncated_2": b"#86",
        "truncated_1": b"#8",
        "only_length": b"#",
        "newline_in_data": b"#86\nC",
        "cr_in_data": b"#86\rC",
        "backtick_data": b"#````",
        "leading_newline": b"\n#86)C",
        "length_46": b"N" + b"!" * 63,
        "length_63": b"_" + b"!" * 63,
        "backslash_first": b"\xff",
        "high_first": b"\xc8",
    }
    decode_cases = {
        key: _result(lambda value=value: binascii.a2b_uu(value))
        for key, value in named_cases.items()
    }
    decode_cases["str_abc"] = _result(lambda: binascii.a2b_uu("abc"))
    decode_cases["str_valid"] = _result(lambda: binascii.a2b_uu("#86)C\n"))
    decode_cases["str_nonascii"] = _result(lambda: binascii.a2b_uu("é"))
    decode_cases["bytes_nonascii"] = _result(lambda: binascii.a2b_uu(b"\xff"))
    return {
        "encode_lengths": encode_lengths,
        "encode_single_byte_maps": encode_single_byte,
        "encode_46_bytes": _result(lambda: binascii.b2a_uu(b"x" * 46)),
        "encode_all_bytes": _result(lambda: binascii.b2a_uu(all_bytes)),
        "roundtrip_failures": roundtrip_failures,
        "decode_cases": decode_cases,
        "first_byte_lengths": first_byte_lengths,
        "first_byte_all_zero": first_byte_all_zero,
        "empty_input": _result(lambda: binascii.a2b_uu(b"")),
        "data_char_values": data_char_values,
        "data_char_rejected": data_char_rejected,
        "data_char_error_messages": sorted(data_char_error_messages),
        "trailing_allowed_bytes": trailing_allowed,
        "trailing_other_outputs": trailing_other_outputs,
        "trailing_error_messages": sorted(trailing_errors),
        "hyphen_vs_underscore": {
            "underscore": _result(lambda: binascii.a2b_uu(b"#86)C")),
            "str_input": _result(lambda: binascii.a2b_uu(" \n")),
        },
    }


def _probe_base64() -> dict[str, Any]:
    encode_cases: dict[str, Any] = {}
    sizes = list(range(0, 10)) + [30, 33, 255, 256, 1000]
    for size in sizes:
        data = bytes((index * 11 + 5) % 256 for index in range(size))
        encode_cases[f"n={size}"] = {
            "data_hex": data.hex(),
            "newline_default": _result(lambda data=data: binascii.b2a_base64(data)),
            "newline_false": _result(lambda data=data: binascii.b2a_base64(data, newline=False)),
        }
    encode_cases["all_bytes"] = _result(
        lambda: binascii.b2a_base64(bytes(range(256)), newline=False)
    )
    named_decode = {
        "empty": b"",
        "valid_abc": b"YWJj",
        "valid_a": b"YQ==",
        "valid_a_one_pad": b"YQ=",
        "valid_ab": b"YWJ=",
        "valid_ab_two_pad": b"YWJ==",
        "valid_abc_pad": b"YWJj=",
        "valid_abc_two_pad": b"YWJj==",
        "valid_abc_many_pad": b"YWJj=====",
        "missing_pad_total_2": b"YQ",
        "missing_pad_total_1": b"Y",
        "missing_pad_total_3": b"YQ=",
        "missing_pad_1_data": b"A",
        "missing_pad_1_data_pad": b"A=",
        "missing_pad_2_data": b"AA",
        "missing_pad_2_data_pad": b"AA=",
        "missing_pad_3_data": b"AAA",
        "missing_pad_6_data": b"AAAAAA",
        "missing_pad_7_data": b"AAAAAAA",
        "excess_pad_2": b"YQ===",
        "excess_pad_two_groups": b"YQ==YQ==",
        "discontinuous_pad": b"YQ=YQ==",
        "discontinuous_pad2": b"YW=J",
        "discontinuous_pad3": b"AA=A",
        "leading_pad_1": b"=",
        "leading_pad_2": b"==",
        "leading_pad_4": b"====",
        "whitespace_space": b"Y Q = =",
        "whitespace_newline": b"YWJj\n",
        "whitespace_leading_newline": b"\nYQ==",
        "whitespace_trailing_newline_pad": b"YQ==\n",
        "whitespace_multiline": b"YWJj\nYWJj",
        "whitespace_crlf": b"YQ==\r\n",
        "whitespace_only": b" \t\r\n",
        "invalid_bang": b"Y!Q==",
        "invalid_dot": b"...",
        "invalid_nul_before": b"\x00YQ==",
        "invalid_nul_after_pad": b"YQ==\x00",
        "invalid_nonascii": b"\xff\xff\xff\xff",
        "invalid_excess_after_pad": b"YQ==extra",
        "invalid_excess_space": b"YQ==   ",
        "invalid_excess_tab": b"YQ==\t",
        "invalid_excess_after_abc": b"YQ==AAAA",
        "pad_bits_nonzero_a": b"YR==",
        "pad_bits_nonzero_b": b"Yf==",
        "pad_bits_nonzero_ab": b"YWJ=",
        "pad_bits_nonzero_ab2": b"YWK=",
        "invalid_equals_in_mid": b"YQ=!",
        "invalid_equals_in_mid2": b"YQ=!?",
        "invalid_equals_space": b"YQ= =",
        "invalid_equals_space2": b"YQ=! =",
        "only_padding_mixed": b"= = =",
        "token_after_padding": b"YQ==YQ",
        "noncanonical_sequence": b"AA=A",
        "lowercase_valid": b"abcdefgh",
        "urlsafe_chars": b"Y-_Q==",
    }
    decode_cases: dict[str, Any] = {}
    for label, value in named_decode.items():
        decode_cases[label] = {
            "input_hex": value.hex(),
            "permissive": _result(lambda value=value: binascii.a2b_base64(value)),
            "strict": _result(lambda value=value: binascii.a2b_base64(value, strict_mode=True)),
        }
    decode_cases["str_ascii"] = _result(lambda: binascii.a2b_base64("YWJj"))
    decode_cases["str_nonascii"] = _result(lambda: binascii.a2b_base64("é"))
    decode_cases["strict_kwarg_truthy_str"] = _result(
        lambda: binascii.a2b_base64(b"YWJj", strict_mode="yes")
    )
    padding_matrix: dict[str, Any] = {}
    for prefix_len in range(0, 9):
        for pads in range(0, 5):
            value = b"A" * prefix_len + b"=" * pads
            padding_matrix[f"A*{prefix_len}+={pads}"] = {
                "input_hex": value.hex(),
                "permissive": _result(lambda value=value: binascii.a2b_base64(value)),
                "strict": _result(lambda value=value: binascii.a2b_base64(value, strict_mode=True)),
            }
    strict_accepted: list[int] = []
    strict_rejected_messages: set[str] = set()
    for byte in range(256):
        value = bytes([byte]) + b"AAA"
        try:
            binascii.a2b_base64(value, strict_mode=True)
            strict_accepted.append(byte)
        except Exception as exc:  # noqa: BLE001
            strict_rejected_messages.add(f"{type(exc).__name__}: {exc}")
    injected_permissive_ok = True
    injected_outputs: set[str] = set()
    injected_changed_bytes: list[int] = []
    injected_strict_errors: set[str] = set()
    for byte in range(256):
        value = b"YQ" + bytes([byte]) + b"=="
        try:
            decoded = binascii.a2b_base64(value)
            injected_outputs.add(decoded.hex())
            if decoded != b"a":
                injected_changed_bytes.append(byte)
        except Exception as exc:  # noqa: BLE001
            injected_permissive_ok = False
            injected_strict_errors.add(f"permissive:{type(exc).__name__}: {exc}")
        try:
            binascii.a2b_base64(value, strict_mode=True)
            injected_strict_errors.add("strict:accepted")
        except Exception as exc:  # noqa: BLE001
            injected_strict_errors.add(f"strict:{type(exc).__name__}: {exc}")
    short_alpha = b"AB= \n!\x00"
    exhaustive_counts: dict[str, int] = {}
    incomplete_examples: list[str] = []
    total = 0
    for length in range(0, 5):
        for product in _product(short_alpha, length):
            value = bytes(product)
            total += 1
            try:
                binascii.a2b_base64(value)
                key = "ok"
            except Exception as exc:  # noqa: BLE001
                key = type(exc).__name__
                if isinstance(exc, binascii.Incomplete):
                    incomplete_examples.append(value.hex())
            exhaustive_counts[key] = exhaustive_counts.get(key, 0) + 1
    return {
        "encode_cases": encode_cases,
        "decode_cases": decode_cases,
        "padding_matrix": padding_matrix,
        "strict_first_char": {
            "accepted": strict_accepted,
            "rejected_error_messages": sorted(strict_rejected_messages),
        },
        "permissive_injected_byte": {
            "all_256_accepted_without_error": injected_permissive_ok,
            "changed_output_bytes": injected_changed_bytes,
            "unchanged_output_count": 256 - len(injected_changed_bytes),
            "decoded_outputs": sorted(injected_outputs),
            "strict_error_messages": sorted(injected_strict_errors),
        },
        "exhaustive_short": {
            "alphabet_hex": short_alpha.hex(),
            "lengths": [0, 1, 2, 3, 4],
            "total": total,
            "exception_counts": exhaustive_counts,
            "incomplete_examples": incomplete_examples,
        },
        "nonascii_str": _result(lambda: binascii.a2b_base64("é")),
        "strict_errors_order": {
            "leading_padding_first": _result(
                lambda: binascii.a2b_base64(b"=====AAAA", strict_mode=True)
            ),
            "invalid_char_vs_length": _result(
                lambda: binascii.a2b_base64(b"Y!Q", strict_mode=True)
            ),
        },
    }


def _product(alphabet: bytes, length: int):
    if length == 0:
        yield ()
        return
    for item in alphabet:
        for rest in _product(alphabet, length - 1):
            yield (item, *rest)


def _probe_qp() -> dict[str, Any]:
    decode_inputs = {
        "empty": b"",
        "plain": b"abc",
        "escape_lower": b"a=62c",
        "escape_upper": b"a=3Db",
        "escape_lower_hex": b"a=3db",
        "invalid_hex_2": b"a=ZZb",
        "invalid_hex_1": b"a=2",
        "trailing_equals": b"a=",
        "soft_lf": b"a=\n",
        "soft_crlf": b"a=\r\n",
        "soft_lf_mid": b"abc=\ndef",
        "soft_crlf_mid": b"abc=\r\ndef",
        "soft_cr_only": b"abc=\r",
        "soft_cr_then_x": b"abc=\rX",
        "soft_cr_then_x_lf_y": b"abc=\rX\nY",
        "soft_cr_then_xyz_lf_q": b"abc=\rXYZ\nQ",
        "soft_cr_cr_lf": b"abc=\r\r\n",
        "soft_lf_cr": b"a=\n\r",
        "soft_lf_cr_x": b"a=\n\rX",
        "soft_lf_lf_x": b"a=\n\nX",
        "equals_1": b"=",
        "equals_2": b"==",
        "equals_3": b"===",
        "equals_4": b"====",
        "equals_5": b"=====",
        "equals_8": b"========",
        "equals_then_41": b"==41",
        "equals_3_then_41": b"===41",
        "equals_4_then_41": b"====41",
        "equals_invalid_then_41": b"=G=41",
        "equals_invalid_then_4": b"=4=41",
        "equals_invalid_repeat": b"=4=4=41",
        "equals_valid_concat": b"=41=41",
        "equals_valid_invalid_tail": b"=41=4",
        "equals_invalid_single": b"=G",
        "equals_invalid_tail": b"=G=",
        "equals_invalid_41": b"=G41",
        "equals_invalid_repeat2": b"=G=G=41",
        "equals_pair_then_41": b"==41",
        "equals_underscore": b"=_",
        "equals_two_underscores": b"=__",
        "equals_underscore_lf": b"=_\n",
        "underscore": b"_",
        "underscore_escape": b"=5F",
        "underscore_escape_lower": b"=5f",
        "underscore_mixed": b"a_b=3D",
        "trailing_space_lf": b"abc \r\n",
        "trailing_space": b"abc \n",
        "embedded_nul": b"a\x00b",
        "nul_escape": b"a=00b",
        "raw_high": b"\xff",
        "escaped_high": b"=FF",
        "soft_space": b"= \n",
        "soft_space_escape": b"= 41",
        "line_space_preserved": b"line \nnext\t\n",
        "lf_preserved": b"line \r\nnext",
    }
    decode_cases: dict[str, Any] = {}
    for label, value in decode_inputs.items():
        decode_cases[label] = {
            "input_hex": value.hex(),
            "default": _result(lambda value=value: binascii.a2b_qp(value)),
            "header": _result(lambda value=value: binascii.a2b_qp(value, header=True)),
        }
    decode_cases["str_ascii"] = _result(lambda: binascii.a2b_qp("a_b", True))
    decode_cases["str_nonascii"] = _result(lambda: binascii.a2b_qp("é"))
    decode_cases["bytes_header_positional"] = _result(lambda: binascii.a2b_qp(b"a_b", True))
    decode_cases["bytes_header_keyword"] = _result(lambda: binascii.a2b_qp(b"a_b", header=True))
    decode_cases["header_truthy"] = _result(lambda: binascii.a2b_qp(b"a_b", header=2))
    equals_runs = {f"n={n}": _result(lambda n=n: binascii.a2b_qp(b"=" * n)) for n in range(0, 11)}
    option_maps: dict[str, list[str]] = {}
    for quotetabs in (False, True):
        for istext in (False, True):
            for header in (False, True):
                key = f"qt={int(quotetabs)},txt={int(istext)},hdr={int(header)}"
                outputs: list[str] = []
                for byte in range(256):
                    outputs.append(
                        binascii.b2a_qp(
                            bytes([byte]),
                            quotetabs=quotetabs,
                            istext=istext,
                            header=header,
                        ).hex()
                    )
                option_maps[key] = outputs
    encode_inputs = {
        "empty": b"",
        "abc": b"abc",
        "space_mid": b"abc def",
        "space_trailing": b"abc ",
        "space_two_trailing": b"abc  ",
        "tab_trailing": b"abc\t",
        "equal": b"a=b",
        "underscore": b"a_b",
        "space_newline": b"abc \n",
        "space_crlf": b"abc \r\n",
        "space_cr": b"abc \r",
        "lf_only": b"a\nb",
        "crlf_only": b"a\r\nb",
        "cr_only": b"a\rb",
        "crlf_then_cr": b"a\r\n\rb",
        "nul": b"a\x00b",
        "high": b"\x80\xff",
        "tab_mid": b"abc\tdef",
        "space_tab_space": b"a \t b",
        "long_75": b"a" * 75,
        "long_76": b"a" * 76,
        "long_77": b"a" * 77,
        "long_151": b"a" * 151,
        "long_75_space": b"a" * 75 + b" ",
        "long_74_space": b"a" * 74 + b" ",
        "long_74_two_space": b"a" * 74 + b"  ",
        "long_75_newline": b"a" * 75 + b"\n",
        "long_76_newline": b"a" * 76 + b"\n",
        "long_77_newline": b"a" * 77 + b"\n",
        "long_76_crlf": b"a" * 76 + b"\r\n",
        "long_77_crlf": b"a" * 77 + b"\r\n",
        "long_77_cr": b"a" * 77 + b"\r",
        "dot_alone": b".",
        "dot_lf": b".\n",
        "dot_crlf": b".\r\n",
        "dot_cr": b".\r",
        "dot_abc": b".abc",
        "dot_dot": b"..",
        "dot_space": b". ",
        "dot_nul": b".\x00",
        "dot_tab": b".\t",
        "dot_after_lf": b"\n.",
        "dot_after_cr": b"\r.",
        "dot_after_crlf": b"\r\n.",
        "dot_lines": b".\n.\n",
        "dot_mid": b"a\n.\n",
        "from_space": b"From ",
        "from_dot": b"From .",
        "header_dot": b" .",
    }
    encode_cases: dict[str, Any] = {}
    for label, value in encode_inputs.items():
        encode_cases[label] = {
            "input_hex": value.hex(),
            "default": _result(lambda value=value: binascii.b2a_qp(value)),
            "istext_false": _result(lambda value=value: binascii.b2a_qp(value, istext=False)),
            "header": _result(lambda value=value: binascii.b2a_qp(value, header=True)),
            "quotetabs": _result(lambda value=value: binascii.b2a_qp(value, quotetabs=True)),
        }
    encode_cases["all_bytes_default"] = _result(
        lambda: binascii.b2a_qp(bytes(range(256)), istext=False)
    )
    encode_cases["all_bytes_text"] = _result(
        lambda: binascii.b2a_qp(bytes(range(256)), istext=True)
    )
    dot_trigger: list[int] = []
    dot_map: dict[str, str] = {}
    for byte in range(256):
        value = b"." + bytes([byte])
        encoded = binascii.b2a_qp(value)
        dot_map[str(byte)] = encoded.hex()
        if encoded.startswith(b"=2E"):
            dot_trigger.append(byte)
    softbreak_styles: dict[str, Any] = {}
    style_cases = {
        "plain_77": b"a" * 77,
        "lf_77": b"a" * 77 + b"\n",
        "crlf_77": b"a" * 77 + b"\r\n",
        "cr_77": b"a" * 77 + b"\r",
        "x_crlf_77": b"a" * 77 + b"x\r\n",
        "lf_then_crlf": b"a" * 77 + b"\n" + b"a" * 77 + b"\r\n",
        "crlf_then_lf": b"a" * 77 + b"\r\n" + b"a" * 77 + b"\n",
        "lf_then_crlf_eof": b"a" * 77 + b"\n\r\n",
        "crlf_then_lf_eof": b"a" * 77 + b"\r\n\n",
    }
    for label, value in style_cases.items():
        softbreak_styles[label] = _result(lambda value=value: binascii.b2a_qp(value))
    truthiness: dict[str, Any] = {}
    for param in ("quotetabs", "istext", "header"):
        entries: dict[str, Any] = {}
        for value in (0, 1, 2, "", "x", None):
            entries[repr(value)] = _result(
                lambda param=param, value=value: binascii.b2a_qp(b"a b", **{param: value})
            )
        truthiness[param] = entries
    return {
        "decode_cases": decode_cases,
        "decode_equals_runs": equals_runs,
        "encode_option_maps": option_maps,
        "encode_cases": encode_cases,
        "encode_wrap_matrix": {
            label: encode_cases[label] for label in encode_inputs if label.startswith("long_")
        },
        "dot_trigger_bytes": dot_trigger,
        "dot_next_byte_map": dot_map,
        "softbreak_style_cases": softbreak_styles,
        "option_truthiness": truthiness,
        "str_error": _result(lambda: binascii.b2a_qp("abc")),
        "keyword_data": _result(lambda: binascii.b2a_qp(data=b"abc")),
    }


def _probe_hex() -> dict[str, Any]:
    encode_cases = {
        "empty": _result(lambda: binascii.b2a_hex(b"")),
        "abc": _result(lambda: binascii.b2a_hex(b"abc")),
        "all_bytes": _result(lambda: binascii.b2a_hex(bytes(range(256)))),
        "nul": _result(lambda: binascii.b2a_hex(b"\x00\xff")),
        "hexlify_empty": _result(lambda: binascii.hexlify(b"")),
        "hexlify_abc": _result(lambda: binascii.hexlify(b"abc")),
    }
    sep_values: list[tuple[str, Any]] = [
        ("bytes_colon", b":"),
        ("bytes_underscore", b"_"),
        ("bytes_high", b"\xff"),
        ("bytes_nul", b"\x00"),
        ("str_colon", ":"),
        ("str_nul", "\x00"),
        ("str_e_acute", "é"),
        ("str_y_diaeresis", "ÿ"),
        ("str_u0100", "Ā"),
        ("str_euro", "€"),
        ("str_emoji", "😀"),
        ("bytes_empty", b""),
        ("bytes_two", b"::"),
        ("str_empty", ""),
        ("str_two", "ab"),
        ("bytearray_colon", bytearray(b":")),
        ("memoryview_colon", memoryview(b":")),
        ("none", None),
        ("int_58", 58),
    ]
    bps_values: list[Any] = [1, 2, 3, 0, -1, -2, -3, 4, -4, 100, -100, 2**100, -(2**100)]
    sep_matrix: dict[str, Any] = {}
    for label, sep in sep_values:
        entries: dict[str, Any] = {}
        for bps in bps_values:
            entries[str(bps)] = _result(
                lambda sep=sep, bps=bps: binascii.b2a_hex(b"abcdef", sep, bps)
            )
        sep_matrix[label] = entries
    sep_position_cases: dict[str, Any] = {}
    for size in (0, 1, 2, 3, 6):
        data = b"abcdef"[:size]
        for bps in (-3, -2, -1, 0, 1, 2, 3):
            sep_position_cases[f"len={size},bps={bps}"] = _result(
                lambda data=data, bps=bps: binascii.b2a_hex(data, b":", bps)
            )
    decode_named = {
        "empty": b"",
        "lower": b"00ffab",
        "upper": b"00FFAB",
        "mixed": b"aBcD",
        "odd_1": b"f",
        "odd_3": b"000",
        "invalid_g": b"0g",
        "invalid_leading_g": b"g0",
        "invalid_space_prefix": b" 00",
        "invalid_space_suffix": b"00 ",
        "invalid_prefix": b"0x00",
        "invalid_nul": b"\x00\x00",
        "invalid_high": b"\xff\xff",
        "invalid_equals": b"==",
        "invalid_mixed_odd": b"0g0",
        "invalid_odd_space": b" 000",
        "odd_before_invalid": b"g",
    }
    decode_cases = {
        label: _result(lambda value=value: binascii.a2b_hex(value))
        for label, value in decode_named.items()
    }
    decode_cases["unhexlify_lower"] = _result(lambda: binascii.unhexlify(b"00ff"))
    decode_cases["str_ascii"] = _result(lambda: binascii.a2b_hex("00ff"))
    decode_cases["str_odd"] = _result(lambda: binascii.a2b_hex("abc"))
    decode_cases["str_nonascii"] = _result(lambda: binascii.a2b_hex("éé"))
    decode_accepted: list[int] = []
    decode_rejected_error_messages: set[str] = set()
    for byte in range(256):
        value = bytes([byte]) + b"0"
        try:
            binascii.a2b_hex(value)
            decode_accepted.append(byte)
        except Exception as exc:  # noqa: BLE001
            decode_rejected_error_messages.add(f"{type(exc).__name__}: {exc}")
    return {
        "encode_cases": encode_cases,
        "sep_matrix": sep_matrix,
        "bytes_per_sep_range": {
            str(value): _result(lambda value=value: binascii.b2a_hex(b"abcdef", b":", value))
            for value in [
                2**31 - 1,
                2**31,
                -(2**31),
                -(2**31) - 1,
                2**63 - 1,
                -(2**63),
            ]
        },
        "sep_position_cases": sep_position_cases,
        "decode_cases": decode_cases,
        "decode_first_byte_accepted": decode_accepted,
        "decode_first_byte_rejected_messages": sorted(decode_rejected_error_messages),
        "aliases": {
            "b2a_hex_call": _result(lambda: binascii.b2a_hex(b"ab", b":", 2)),
            "hexlify_call": _result(lambda: binascii.hexlify(b"ab", b":", 2)),
            "a2b_hex_call": _result(lambda: binascii.a2b_hex(b"6162")),
            "unhexlify_call": _result(lambda: binascii.unhexlify(b"6162")),
        },
        "keyword_calls": {
            "data_keyword": _result(lambda: binascii.b2a_hex(data=b"ab")),
            "sep_keyword": _result(lambda: binascii.b2a_hex(b"ab", sep=b":", bytes_per_sep=1)),
            "bytes_per_sep_keyword": _result(lambda: binascii.b2a_hex(b"ab", bytes_per_sep=1)),
            "a2b_hex_data_keyword": _result(lambda: binascii.a2b_hex(hexstr=b"00")),
        },
    }


def _probe_crc() -> dict[str, Any]:
    payload = bytes((index * 29 + 7) % 256 for index in range(257))

    def crc32_cases() -> dict[str, Any]:
        vectors = {
            "empty_0": _result(lambda: binascii.crc32(b"")),
            "empty_1": _result(lambda: binascii.crc32(b"", 1)),
            "empty_ffffffff": _result(lambda: binascii.crc32(b"", 0xFFFFFFFF)),
            "empty_neg1": _result(lambda: binascii.crc32(b"", -1)),
            "empty_2p32": _result(lambda: binascii.crc32(b"", 2**32)),
            "empty_2p40_plus5": _result(lambda: binascii.crc32(b"", 2**40 + 5)),
            "123456789": _result(lambda: binascii.crc32(b"123456789")),
            "123456789_crc1": _result(lambda: binascii.crc32(b"123456789", 1)),
            "123456789_ffffffff": _result(lambda: binascii.crc32(b"123456789", 0xFFFFFFFF)),
            "abc": _result(lambda: binascii.crc32(b"abc")),
            "all_256": _result(lambda: binascii.crc32(bytes(range(256)))),
            "payload_257": _result(lambda: binascii.crc32(payload)),
            "str_error": _result(lambda: binascii.crc32("abc")),
            "int_error": _result(lambda: binascii.crc32(123)),
            "none_error": _result(lambda: binascii.crc32(None)),
            "float_crc_error": _result(lambda: binascii.crc32(b"abc", 1.0)),
            "bool_crc_true": _result(lambda: binascii.crc32(b"abc", True)),
            "bool_crc_false": _result(lambda: binascii.crc32(b"abc", False)),
            "crc_keyword_error": _result(lambda: binascii.crc32(b"abc", crc=1)),
            "data_keyword_error": _result(lambda: binascii.crc32(data=b"abc")),
            "missing_args_error": _result(lambda: binascii.crc32()),
            "extra_args_error": _result(lambda: binascii.crc32(b"abc", 1, 2)),
            "huge_negative_crc": _result(lambda: binascii.crc32(b"abc", -(2**70))),
            "huge_positive_crc": _result(lambda: binascii.crc32(b"abc", 2**70)),
        }
        splits = [0, 1, 2, 63, 128, 256, len(payload)]
        incremental: list[dict[str, Any]] = []
        full = binascii.crc32(payload)
        for split in splits:
            part_a = payload[:split]
            part_b = payload[split:]
            first = binascii.crc32(part_a)
            second = binascii.crc32(part_b, first)
            incremental.append(
                {
                    "split": split,
                    "first": first,
                    "second": second,
                    "equals_full": second == full,
                }
            )
        return {
            "vectors": vectors,
            "incremental": incremental,
            "incremental_all_equal": all(item["equals_full"] for item in incremental),
            "output_unsigned": 0 <= full <= 0xFFFFFFFF,
        }

    def crc_hqx_cases() -> dict[str, Any]:
        vectors = {
            "empty_0": _result(lambda: binascii.crc_hqx(b"", 0)),
            "empty_1": _result(lambda: binascii.crc_hqx(b"", 1)),
            "empty_ffff": _result(lambda: binascii.crc_hqx(b"", 0xFFFF)),
            "empty_neg1": _result(lambda: binascii.crc_hqx(b"", -1)),
            "empty_10000": _result(lambda: binascii.crc_hqx(b"", 0x10000)),
            "empty_2p40_plus5": _result(lambda: binascii.crc_hqx(b"", 2**40 + 5)),
            "123456789_0": _result(lambda: binascii.crc_hqx(b"123456789", 0)),
            "123456789_ffff": _result(lambda: binascii.crc_hqx(b"123456789", 0xFFFF)),
            "abc_0": _result(lambda: binascii.crc_hqx(b"abc", 0)),
            "all_256_0": _result(lambda: binascii.crc_hqx(bytes(range(256)), 0)),
            "payload_257_0": _result(lambda: binascii.crc_hqx(payload, 0)),
            "missing_crc_error": _result(lambda: binascii.crc_hqx(b"abc")),
            "str_error": _result(lambda: binascii.crc_hqx("abc", 0)),
            "float_crc_error": _result(lambda: binascii.crc_hqx(b"abc", 1.0)),
            "bool_crc_true": _result(lambda: binascii.crc_hqx(b"abc", True)),
            "data_keyword_error": _result(lambda: binascii.crc_hqx(data=b"abc", crc=0)),
            "extra_args_error": _result(lambda: binascii.crc_hqx(b"abc", 0, 0)),
            "huge_negative_crc": _result(lambda: binascii.crc_hqx(b"abc", -(2**70))),
            "huge_positive_crc": _result(lambda: binascii.crc_hqx(b"abc", 2**70)),
        }
        splits = [0, 1, 2, 63, 128, 256, len(payload)]
        incremental: list[dict[str, Any]] = []
        full = binascii.crc_hqx(payload, 0)
        for split in splits:
            part_a = payload[:split]
            part_b = payload[split:]
            first = binascii.crc_hqx(part_a, 0)
            second = binascii.crc_hqx(part_b, first)
            incremental.append(
                {
                    "split": split,
                    "first": first,
                    "second": second,
                    "equals_full": second == full,
                }
            )
        return {
            "vectors": vectors,
            "incremental": incremental,
            "incremental_all_equal": all(item["equals_full"] for item in incremental),
            "output_unsigned_16": 0 <= full <= 0xFFFF,
        }

    return {
        "crc32": crc32_cases(),
        "crc_hqx": crc_hqx_cases(),
        "crc32_matches_zlib": _crc32_zlib_equal(),
    }


def _crc32_zlib_equal() -> bool:
    import zlib

    samples = [b"", b"abc", b"123456789", bytes(range(256))]
    return all(binascii.crc32(sample) == zlib.crc32(sample) for sample in samples)


def _probe_calling_conventions() -> dict[str, Any]:
    cases = {
        "b2a_uu_backtick_positional": lambda: binascii.b2a_uu(b"a", True),
        "b2a_uu_backtick_keyword": lambda: binascii.b2a_uu(b"a", backtick=True),
        "b2a_base64_newline_positional": lambda: binascii.b2a_base64(b"a", False),
        "b2a_base64_newline_keyword": lambda: binascii.b2a_base64(b"a", newline=False),
        "a2b_base64_strict_positional": lambda: binascii.a2b_base64(b"YQ==", True),
        "a2b_base64_strict_keyword": lambda: binascii.a2b_base64(b"YQ==", strict_mode=True),
        "a2b_qp_header_positional": lambda: binascii.a2b_qp(b"a_b", True),
        "a2b_qp_header_keyword": lambda: binascii.a2b_qp(b"a_b", header=True),
        "b2a_qp_all_positional": lambda: binascii.b2a_qp(b"a b", False, True, True),
        "b2a_qp_all_keywords": lambda: binascii.b2a_qp(
            b"a b", quotetabs=False, istext=True, header=True
        ),
        "b2a_hex_sep_positional": lambda: binascii.b2a_hex(b"abc", b":", 2),
        "b2a_hex_sep_keyword": lambda: binascii.b2a_hex(b"abc", sep=b":", bytes_per_sep=2),
        "crc32_crc_positional": lambda: binascii.crc32(b"abc", 1),
        "crc32_crc_keyword": lambda: binascii.crc32(b"abc", crc=1),
        "crc_hqx_crc_positional": lambda: binascii.crc_hqx(b"abc", 1),
        "crc_hqx_crc_keyword": lambda: binascii.crc_hqx(b"abc", crc=1),
        "a2b_hex_keyword": lambda: binascii.a2b_hex(hexstr=b"00"),
        "a2b_uu_keyword": lambda: binascii.a2b_uu(data=b" "),
        "a2b_base64_keyword_data": lambda: binascii.a2b_base64(data=b"YQ=="),
        "a2b_qp_keyword_data": lambda: binascii.a2b_qp(data=b"abc"),
    }
    return {name: _result(fn) for name, fn in cases.items()}


def _probe_known_quirk_summary() -> dict[str, Any]:
    return {
        "a2b_uu_empty_returns_32_nuls": binascii.a2b_uu(b"") == b"\x00" * 32,
        "a2b_uu_first_byte_length_formula": all(
            len(binascii.a2b_uu(bytes([byte]))) == ((byte - 0x20) & 0x3F) for byte in range(256)
        ),
        "a2b_base64_permissive_accepts_all_injected_bytes": all(
            _result(lambda byte=byte: binascii.a2b_base64(b"YQ" + bytes([byte]) + b"=="))["ok"]
            for byte in range(256)
        ),
        "a2b_base64_permissive_changed_output_bytes": [
            byte
            for byte in range(256)
            if binascii.a2b_base64(b"YQ" + bytes([byte]) + b"==") != b"a"
        ],
        "a2b_qp_equals_pair_collapses": binascii.a2b_qp(b"==") == b"=",
        "a2b_qp_cr_softbreak_skips_to_lf": (binascii.a2b_qp(b"abc=\rX\nY") == b"abcY"),
        "b2a_qp_single_dot_encoded": binascii.b2a_qp(b".") == b"=2E",
        "b2a_qp_dot_trigger_bytes": [
            byte for byte in range(256) if binascii.b2a_qp(b"." + bytes([byte])).startswith(b"=2E")
        ],
        "b2a_qp_first_newline_controls_softbreak": {
            "lf_then_crlf_uses_lf": b"=\n"
            in (binascii.b2a_qp(b"a" * 77 + b"\n" + b"a" * 77 + b"\r\n"))
            and b"=\r\n" not in binascii.b2a_qp(b"a" * 77 + b"\n" + b"a" * 77 + b"\r\n"),
            "crlf_then_lf_uses_crlf": b"=\r\n"
            in binascii.b2a_qp(b"a" * 77 + b"\r\n" + b"a" * 77 + b"\n"),
        },
        "b2a_hex_latin1_str_sep_accepted": (binascii.b2a_hex(b"ab", "é", 1) == b"61\xe962"),
        "b2a_hex_beyond_latin1_str_sep_rejected": _result(lambda: binascii.b2a_hex(b"ab", "Ā", 1)),
        "crc32_masks_initial_to_32_bits": (
            binascii.crc32(b"", -1) == 0xFFFFFFFF and binascii.crc32(b"", 2**40 + 5) == 5
        ),
        "crc_hqx_masks_initial_to_16_bits": (
            binascii.crc_hqx(b"", -1) == 0xFFFF and binascii.crc_hqx(b"", 2**40 + 5) == 5
        ),
        "incomplete_never_observed": ("see base64.exhaustive_short and crc/uu error probes"),
    }


def build_document() -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "probe": "libraries/binascii/probes/cpython_behavior_probes.py",
        "oracle": _probe_environment(),
        "api": _probe_api(),
        "input_types": _probe_input_types(),
        "uu": _probe_uu(),
        "base64": _probe_base64(),
        "qp": _probe_qp(),
        "hex": _probe_hex(),
        "crc": _probe_crc(),
        "calling_conventions": _probe_calling_conventions(),
        "known_quirk_summary": _probe_known_quirk_summary(),
    }


def canonical_text(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def main() -> int:
    _require_oracle()
    if len(sys.argv) > 2:
        raise SystemExit("usage: cpython_behavior_probes.py [output.json]")
    document = build_document()
    text = canonical_text(document)
    if len(sys.argv) == 2:
        path = Path(sys.argv[1])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        print(f"wrote {path}: {len(text.encode('utf-8'))} bytes")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
