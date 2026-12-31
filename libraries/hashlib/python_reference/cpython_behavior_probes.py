#!/usr/bin/env python3
"""Deterministic CPython 3.12.3 `hashlib` behavioral probes for PyroMojo Phase 1.

This is a reconnaissance/oracle artifact. It is intentionally independent of any
Mojo implementation and uses only the Python standard library. It refuses to run
under any interpreter other than CPython 3.12.3.

Run with the pinned oracle:

    /usr/bin/python3.12 libraries/hashlib/python_reference/\
        cpython_behavior_probes.py \
        libraries/hashlib/python_reference/results/hashlib_behavior_results.json

or use ``--check`` to verify that the stored result file matches a fresh run.

Some recorded facts (notably ``algorithms_available`` and OpenSSL-backed
algorithm names/errors) depend on the host's OpenSSL build. The environment
section records that explicitly. All recorded inputs and expected digests are
derived from this pinned interpreter and should be regenerated only with
CPython 3.12.3.
"""

from __future__ import annotations

import argparse
import array
import hashlib
import inspect
import io
import json
import platform
import ssl
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

ORACLE_VERSION = "3.12.3"
SCHEMA_VERSION = 1
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT = SCRIPT_DIR / "results" / "hashlib_behavior_results.json"

CONSTRUCTORS = (
    "md5",
    "sha1",
    "sha224",
    "sha256",
    "sha384",
    "sha512",
    "sha3_224",
    "sha3_256",
    "sha3_384",
    "sha3_512",
    "shake_128",
    "shake_256",
    "blake2b",
    "blake2s",
)

SINGLE_BYTE_REPRESENTATIVES = (
    "md5",
    "sha256",
    "sha3_256",
    "blake2b",
    "shake_128",
)

VECTOR_MESSAGES: dict[str, bytes] = {
    "empty": b"",
    "abc": b"abc",
    "message_digest": b"message digest",
    "alphabet": b"abcdefghijklmnopqrstuvwxyz",
    "alphanum": b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
    "all_bytes_0255": bytes(range(256)),
    "zeros_64": b"\x00" * 64,
    "ff_64": b"\xff" * 64,
}

LARGE_INPUT = bytes((index * 31 + 7) & 0xFF for index in range(1 << 20))

NEW_NAMES = (
    "md5",
    "MD5",
    "sha1",
    "sha-1",
    "sha256",
    "SHA256",
    "Sha256",
    "sha-256",
    "sha_256",
    "sha 256",
    "sha3_256",
    "sha3-256",
    "SHA3-256",
    "SHA3_512",
    "sha3-512",
    "sha512_224",
    "sha512-224",
    "sha512/224",
    "SHA512_224",
    "SHA512-224",
    "sha512_256",
    "SHA512_256",
    "SHA512-256",
    "shake_128",
    "shake-128",
    "SHAKE128",
    "SHAKE_128",
    "shake128",
    "blake2b",
    "BLAKE2B",
    "blake2s",
    "BLAKE2s",
    "blake2S",
    "md5-sha1",
    "MD5-SHA1",
    "MD5-sha1",
    "ripemd160",
    "RIPEMD160",
    "RIPEMD-160",
    "ripemd_160",
    "sm3",
    "SM3",
    "SHA1",
    "SHA-1",
    "",
    "unknown",
)

PBKDF2_NAMES = (
    "md5",
    "sha1",
    "sha224",
    "sha256",
    "sha384",
    "sha512",
    "sha3_224",
    "sha3_256",
    "sha3_384",
    "sha3_512",
    "blake2b",
    "blake2s",
    "sha512_224",
    "sha512_256",
    "ripemd160",
    "sm3",
    "md5-sha1",
    "shake_128",
    "shake_256",
    "SHA256",
    "sha-256",
    "unknown",
    "",
)


def _require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(
            "cpython_behavior_probes.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version_info[:3]} at {sys.executable}"
        )


def _encode_value(value: Any) -> Any:
    if value is inspect.Parameter.empty:
        return {"kind": "required"}
    if isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
        return {"kind": "bytes", "hex": raw.hex(), "length": len(raw)}
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return {"kind": type(value).__name__, "repr": repr(value)}


def _exception_record(exc: BaseException) -> dict[str, Any]:
    return {
        "type": type(exc).__name__,
        "message": str(exc),
        "mro": [cls.__name__ for cls in type(exc).__mro__],
    }


def _attempt(
    call: Callable[[], Any], transform: Callable[[Any], Any] | None = None
) -> dict[str, Any]:
    try:
        value = call()
    except Exception as exc:  # noqa: BLE001 - probe records exception classes
        return {"ok": False, "error": _exception_record(exc)}
    if transform is not None:
        value = transform(value)
    return {"ok": True, "value": value}


def _signature_record(obj: Any) -> dict[str, Any]:
    try:
        signature = inspect.signature(obj)
    except Exception as exc:  # noqa: BLE001 - probe records signature failures
        return {"signature": None, "error": _exception_record(exc)}
    parameters = []
    for parameter in signature.parameters.values():
        parameters.append(
            {
                "name": parameter.name,
                "kind": parameter.kind.name,
                "default": _encode_value(parameter.default),
            }
        )
    return {"signature": str(signature), "parameters": parameters}


def _digest_hex(obj: Any, *, shake_length: int = 32) -> str:
    name = getattr(obj, "name", "")
    if isinstance(name, str) and name.startswith("shake"):
        return obj.hexdigest(shake_length)
    return obj.hexdigest()


def _digest_bytes(obj: Any, *, shake_length: int = 32) -> bytes:
    name = getattr(obj, "name", "")
    if isinstance(name, str) and name.startswith("shake"):
        return obj.digest(shake_length)
    return obj.digest()


def _hash_summary(obj: Any) -> dict[str, Any]:
    return {
        "type": type(obj).__name__,
        "name": getattr(obj, "name", None),
        "digest_size": obj.digest_size,
        "block_size": obj.block_size,
        "hexdigest": _digest_hex(obj),
    }


def _hash_metadata(obj: Any) -> dict[str, Any]:
    metadata = _hash_summary(obj)
    metadata["attributes"] = sorted(name for name in dir(obj) if not name.startswith("_"))
    for method in ("update", "digest", "hexdigest", "copy"):
        metadata[f"has_{method}"] = hasattr(obj, method)
    for attribute in ("MAX_DIGEST_SIZE", "MAX_KEY_SIZE", "SALT_SIZE", "PERSON_SIZE"):
        if hasattr(obj, attribute):
            metadata[attribute] = getattr(obj, attribute)
    return metadata


def _fips_mode() -> int | None:
    try:
        import _hashlib
    except ImportError:
        return None
    return int(_hashlib.get_fips_mode())


def _environment() -> dict[str, Any]:
    available = set(hashlib.algorithms_available)
    guaranteed = set(hashlib.algorithms_guaranteed)
    return {
        "python_implementation": sys.implementation.name,
        "python_version": ".".join(str(part) for part in sys.version_info[:3]),
        "python_full_version": sys.version,
        "openssl_version": ssl.OPENSSL_VERSION,
        "openssl_version_info": list(ssl.OPENSSL_VERSION_INFO),
        "fips_mode": _fips_mode(),
        "platform_system": platform.system(),
        "platform_machine": platform.machine(),
        "hashlib_file": getattr(hashlib, "__file__", None),
        "algorithms_available": sorted(available),
        "algorithms_guaranteed": sorted(guaranteed),
        "available_minus_guaranteed": sorted(available - guaranteed),
        "host_dependent_note": (
            "algorithms_available and OpenSSL-backed aliases/errors are host- and "
            "OpenSSL-build-dependent; recorded from this exact CPython 3.12.3 "
            "environment and not claimed as cross-build constants"
        ),
    }


def _module_inventory() -> dict[str, Any]:
    public_names = sorted(name for name in dir(hashlib) if not name.startswith("_"))
    callables: dict[str, Any] = {}
    for name in public_names:
        obj = getattr(hashlib, name)
        if callable(obj):
            callables[name] = {
                "module": getattr(obj, "__module__", None),
                "name": getattr(obj, "__name__", None),
                "doc_first_line": (inspect.getdoc(obj) or "").splitlines()[0]
                if inspect.getdoc(obj)
                else "",
                **_signature_record(obj),
            }
    return {
        "public_names": public_names,
        "all": list(getattr(hashlib, "__all__", ())),
        "has_version_attribute": hasattr(hashlib, "__version__"),
        "algorithms_guaranteed": sorted(hashlib.algorithms_guaranteed),
        "algorithms_available": sorted(hashlib.algorithms_available),
        "algorithms_guaranteed_type": type(hashlib.algorithms_guaranteed).__name__,
        "algorithms_available_type": type(hashlib.algorithms_available).__name__,
        "callables": callables,
    }


def _algorithm_metadata() -> dict[str, Any]:
    names = sorted(set(hashlib.algorithms_available) | set(hashlib.algorithms_guaranteed))
    records: dict[str, Any] = {}
    for name in names:
        records[name] = _attempt(lambda n=name: hashlib.new(n), _hash_metadata)
    return records


def _constructor_metadata() -> dict[str, Any]:
    records: dict[str, Any] = {}
    for name in CONSTRUCTORS:
        ctor = getattr(hashlib, name, None)
        if ctor is None:
            records[name] = {"present": False}
            continue
        records[name] = {
            "present": True,
            "module": getattr(ctor, "__module__", None),
            "name": getattr(ctor, "__name__", None),
            "doc_first_line": (inspect.getdoc(ctor) or "").splitlines()[0]
            if inspect.getdoc(ctor)
            else "",
            **_signature_record(ctor),
            "empty_instance": _attempt(lambda c=ctor: c(), _hash_metadata),
        }
    return records


def _vector_records() -> dict[str, Any]:
    names = sorted(hashlib.algorithms_available)
    records: dict[str, Any] = {}
    for name in names:
        messages: dict[str, Any] = {}
        for label, data in VECTOR_MESSAGES.items():
            messages[label] = _attempt(lambda n=name, d=data: hashlib.new(n, d), _hash_summary)
        single = _attempt(
            lambda n=name: _single_byte_record(n),
            lambda value: value,
        )
        large = _attempt(
            lambda n=name: _digest_hex(hashlib.new(n, LARGE_INPUT)),
            lambda value: {"input_length": len(LARGE_INPUT), "hexdigest": value},
        )
        records[name] = {
            "messages": messages,
            "single_byte_space": single,
            "large_1mib_pattern": large,
        }
    return records


def _single_byte_record(name: str) -> dict[str, Any]:
    hexdigests: dict[str, str] = {}
    for byte in range(256):
        obj = hashlib.new(name, bytes([byte]))
        hexdigests[str(byte)] = _digest_hex(obj)
    aggregate_source = "".join(hexdigests[str(byte)] for byte in range(256)).encode("ascii")
    record: dict[str, Any] = {
        "covered_values": 256,
        "single_byte_aggregate_sha256": hashlib.sha256(aggregate_source).hexdigest(),
    }
    if name in SINGLE_BYTE_REPRESENTATIVES:
        record["single_byte_hexdigest"] = hexdigests
    else:
        record["single_byte_hexdigest"] = None
    return record


def _incremental_records() -> dict[str, Any]:
    data = bytes(range(256)) * 4
    records: dict[str, Any] = {}
    for name in sorted(hashlib.algorithms_available):
        block = hashlib.new(name).block_size
        one_shot = _digest_hex(hashlib.new(name, data))
        split_plans: dict[str, list[bytes]] = {
            "empty_updates": [b"", data, b"", b""],
            "single_split": [data[:1], data[1:]],
            "block_boundary": [data[:block], data[block:]],
            "block_minus_one": [data[: block - 1], data[block - 1 : block + 1], data[block + 1 :]],
            "two_blocks": [data[: 2 * block], data[2 * block :]],
            "single_byte_chunks": [bytes([byte]) for byte in data],
        }
        split_results: dict[str, Any] = {}
        for label, chunks in split_plans.items():

            def run_chunks(parts=chunks, n=name, expected=one_shot) -> dict[str, Any]:
                obj = hashlib.new(n)
                for part in parts:
                    obj.update(part)
                return {
                    "digest_matches_one_shot": _digest_hex(obj) == expected,
                    "hexdigest": _digest_hex(obj),
                }

            split_results[label] = _attempt(run_chunks)

        def state_record(n=name) -> dict[str, Any]:
            obj = hashlib.new(n, data)
            first_digest = _digest_bytes(obj)
            second_digest = _digest_bytes(obj)
            first_hex = _digest_hex(obj)
            second_hex = _digest_hex(obj)
            obj.update(b"suffix")
            after = _digest_hex(obj)
            expected_after = _digest_hex(hashlib.new(n, data + b"suffix"))
            return {
                "digest_repeated_equal": first_digest == second_digest,
                "hexdigest_repeated_equal": first_hex == second_hex,
                "hexdigest_matches_digest": first_hex == first_digest.hex(),
                "update_after_digest_matches_fresh": after == expected_after,
                "after_update_hexdigest": after,
            }

        records[name] = {
            "block_size": block,
            "one_shot_hexdigest": one_shot,
            "splits": split_results,
            "state": _attempt(state_record),
        }
    return records


def _copy_records() -> dict[str, Any]:
    records: dict[str, Any] = {}
    for name in sorted(hashlib.algorithms_available):

        def run_copy(n=name) -> dict[str, Any]:
            original = hashlib.new(n, b"abc")
            copy_one = original.copy()
            metadata = {
                "type": type(copy_one).__name__,
                "name": copy_one.name,
                "digest_size": copy_one.digest_size,
                "block_size": copy_one.block_size,
            }
            original.update(b"X")
            copy_one.update(b"Y")
            copy_two = copy_one.copy()
            copy_two.update(b"Z")
            return {
                "copy_metadata": metadata,
                "original_after_update": _digest_hex(original),
                "copy_one_after_update": _digest_hex(copy_one),
                "copy_two_after_update": _digest_hex(copy_two),
                "fresh_original_matches": _digest_hex(original)
                == _digest_hex(hashlib.new(n, b"abcX")),
                "fresh_copy_one_matches": _digest_hex(copy_one)
                == _digest_hex(hashlib.new(n, b"abcY")),
                "fresh_copy_two_matches": _digest_hex(copy_two)
                == _digest_hex(hashlib.new(n, b"abcYZ")),
            }

        records[name] = _attempt(run_copy)
    return records


def _input_type_records() -> dict[str, Any]:
    def buffer_slice() -> memoryview:
        return memoryview(b"abcdef")[1:4]

    def noncontiguous_slice() -> memoryview:
        return memoryview(b"abcdef")[::2]

    def writable_view() -> memoryview:
        return memoryview(bytearray(b"abc"))

    def readonly_view() -> memoryview:
        return memoryview(b"abc")

    def array_value() -> array.array:
        return array.array("B", b"abc")

    def multidim_view() -> memoryview:
        return memoryview(b"abcd").cast("B", shape=(2, 2))

    factories: dict[str, Callable[[], Any]] = {
        "bytes": lambda: b"abc",
        "bytearray": lambda: bytearray(b"abc"),
        "memoryview_bytes": readonly_view,
        "memoryview_writable": writable_view,
        "memoryview_contiguous_slice": buffer_slice,
        "memoryview_noncontiguous_slice": noncontiguous_slice,
        "array_B": array_value,
        "memoryview_multidim_contiguous": multidim_view,
        "str": lambda: "abc",
        "int": lambda: 123,
        "none": lambda: None,
        "list": lambda: [1, 2, 3],
    }
    records: dict[str, Any] = {}
    for label, factory in factories.items():
        constructor = _attempt(lambda f=factory: hashlib.sha256(f()), _hash_summary)

        def update_call(f=factory) -> dict[str, Any]:
            obj = hashlib.sha256()
            obj.update(f())
            return _hash_summary(obj)

        records[label] = {
            "constructor": constructor,
            "update": _attempt(update_call),
        }

    def bytearray_mutation() -> dict[str, Any]:
        data = bytearray(b"abc")
        obj = hashlib.sha256(data)
        data[:] = b"xyz"
        return {
            "digest_after_mutation_matches_abc": obj.hexdigest()
            == hashlib.sha256(b"abc").hexdigest(),
            "hexdigest": obj.hexdigest(),
        }

    def writable_view_mutation() -> dict[str, Any]:
        data = bytearray(b"abc")
        view = memoryview(data)
        obj = hashlib.sha256(view)
        data[:] = b"xyz"
        return {
            "digest_after_mutation_matches_abc": obj.hexdigest()
            == hashlib.sha256(b"abc").hexdigest(),
            "hexdigest": obj.hexdigest(),
        }

    records["bytearray_mutation_after_constructor"] = _attempt(bytearray_mutation)
    records["writable_view_mutation_after_constructor"] = _attempt(writable_view_mutation)
    return records


def _shake_records() -> dict[str, Any]:
    records: dict[str, Any] = {}
    lengths = [0, 1, 2, 4, 32, 64, 136, 168, 200]
    for name in ("shake_128", "shake_256"):
        obj = hashlib.new(name, b"abc")
        length_records: dict[str, Any] = {}
        for length in lengths:
            length_records[str(length)] = _attempt(
                lambda h=obj, size=length: {
                    "digest_hex": h.digest(size).hex(),
                    "hexdigest": h.hexdigest(size),
                    "digest_length": len(h.digest(size)),
                    "hexdigest_length": len(h.hexdigest(size)),
                }
            )

        errors: dict[str, Any] = {}
        error_calls: dict[str, Callable[[], Any]] = {
            "digest_missing_length": lambda h=obj: h.digest(),
            "hexdigest_missing_length": lambda h=obj: h.hexdigest(),
            "digest_negative": lambda h=obj: h.digest(-1),
            "hexdigest_negative": lambda h=obj: h.hexdigest(-1),
            "digest_float": lambda h=obj: h.digest(1.0),
            "digest_str": lambda h=obj: h.digest("4"),
        }
        for label, call in error_calls.items():
            errors[label] = _attempt(call, lambda value: {"length": len(value)})

        def state_and_copy(n=name) -> dict[str, Any]:
            h = hashlib.new(n, b"abc")
            first = h.hexdigest(32)
            second = h.hexdigest(32)
            h.digest(17)
            h.update(b"x")
            after = h.hexdigest(32)
            copied = h.copy()
            copied.update(b"y")
            return {
                "repeat_32_equal": first == second,
                "state_after_digest_plus_update": after,
                "fresh_after_digest_plus_update": hashlib.new(n, b"abcx").hexdigest(32),
                "state_unchanged_by_digest": after == hashlib.new(n, b"abcx").hexdigest(32),
                "copy_independent": copied.hexdigest(32) == hashlib.new(n, b"abcxy").hexdigest(32),
                "original_after_copy": h.hexdigest(32),
            }

        records[name] = {
            "metadata": _attempt(lambda n=name: hashlib.new(n), _hash_metadata),
            "lengths": length_records,
            "errors": errors,
            "state_and_copy": _attempt(state_and_copy),
        }
    return records


def _blake2_records() -> dict[str, Any]:
    specs: dict[str, dict[str, Any]] = {
        "blake2b": {
            "ctor": hashlib.blake2b,
            "max_digest": 64,
            "max_key": 64,
            "salt_size": 16,
            "person_size": 16,
            "max_node_offset": (1 << 64) - 1,
        },
        "blake2s": {
            "ctor": hashlib.blake2s,
            "max_digest": 32,
            "max_key": 32,
            "salt_size": 8,
            "person_size": 8,
            "max_node_offset": (1 << 48) - 1,
        },
    }
    records: dict[str, Any] = {}
    for name, spec in specs.items():
        ctor = spec["ctor"]
        max_digest = spec["max_digest"]
        max_key = spec["max_key"]
        salt_size = spec["salt_size"]
        person_size = spec["person_size"]
        max_node_offset = spec["max_node_offset"]
        parameter_tests: dict[str, list[Any]] = {
            "digest_size": [0, 1, max_digest, max_digest + 1, -1, 1 << 32, True, 1.0, "32"],
            "key": [b"", b"k", b"k" * max_key, b"k" * (max_key + 1), "k"],
            "salt": [b"", b"s", b"s" * salt_size, b"s" * (salt_size + 1), "s"],
            "person": [b"", b"p", b"p" * person_size, b"p" * (person_size + 1), "p"],
            "fanout": [0, 1, 2, 255, 256, -1, True],
            "depth": [0, 1, 2, 255, 256, -1, True],
            "leaf_size": [0, 1, (1 << 32) - 1, 1 << 32, -1, True],
            "node_offset": [0, 1, max_node_offset, max_node_offset + 1, -1, True],
            "node_depth": [0, 1, 255, 256, -1, True],
            "inner_size": [0, 1, max_digest, max_digest + 1, 255, 256, -1, True],
            "last_node": [False, True, 0, 1, 2, "x"],
        }
        param_records: dict[str, list[Any]] = {}
        for param, values in parameter_tests.items():
            items = []
            for value in values:

                def call(c=ctor, p=param, v=value) -> dict[str, Any]:
                    obj = c(**{p: v})
                    return {"digest_size": obj.digest_size}

                result = _attempt(call)
                result["value"] = _encode_value(value)
                items.append(result)
            param_records[param] = items

        configs: dict[str, dict[str, Any]] = {
            "default": {},
            "digest_size_32": {"digest_size": 32},
            "key": {"key": b"secret"},
            "salt": {"salt": b"salt"},
            "person": {"person": b"person"},
            "combined": {
                "digest_size": 32,
                "key": b"k",
                "salt": b"s",
                "person": b"p",
            },
            "tree": {
                "fanout": 2,
                "depth": 3,
                "leaf_size": 100,
                "node_offset": 5,
                "node_depth": 1,
                "inner_size": 16,
                "last_node": True,
            },
        }
        config_records: dict[str, Any] = {}
        for label, kwargs in configs.items():
            message_records: dict[str, Any] = {}
            for message_label, message in (("empty", b""), ("abc", b"abc")):
                message_records[message_label] = _attempt(
                    lambda c=ctor, m=message, kw=kwargs: c(m, **kw),
                    _hash_metadata,
                )
            config_records[label] = message_records

        def incremental_with_key(c=ctor) -> dict[str, Any]:
            obj = c(b"", key=b"key", digest_size=32)
            obj.update(b"abc")
            copy_one = obj.copy()
            copy_one.update(b"x")
            return {
                "digest_hex": obj.hexdigest(),
                "fresh_matches": obj.hexdigest()
                == c(b"abc", key=b"key", digest_size=32).hexdigest(),
                "copy_hex": copy_one.hexdigest(),
                "copy_matches": copy_one.hexdigest()
                == c(b"abcx", key=b"key", digest_size=32).hexdigest(),
                "digest_size": obj.digest_size,
            }

        allowed_attributes: dict[str, Any] = {}
        default_obj = ctor()
        for attribute in (
            "MAX_DIGEST_SIZE",
            "MAX_KEY_SIZE",
            "SALT_SIZE",
            "PERSON_SIZE",
        ):
            allowed_attributes[attribute] = getattr(default_obj, attribute, None)
        records[name] = {
            "attributes": allowed_attributes,
            "parameters": param_records,
            "configurations": config_records,
            "incremental_with_key": _attempt(incremental_with_key),
            "signature": _signature_record(ctor),
        }
    return records


def _new_records() -> dict[str, Any]:
    records: dict[str, Any] = {"names": {}, "calls": {}}
    for name in NEW_NAMES:
        records["names"][name] = _attempt(
            lambda n=name: hashlib.new(n),
            lambda obj: {
                **_hash_summary(obj),
                "type": type(obj).__name__,
            },
        )
    calls: dict[str, Callable[[], Any]] = {
        "positional_data": lambda: hashlib.new("sha256", b"abc"),
        "keyword_data": lambda: hashlib.new("sha256", data=b"abc"),
        "invalid_keyword": lambda: hashlib.new("sha256", food=1),
        "blake2b_digest_size": lambda: hashlib.new("blake2b", digest_size=32),
        "blake2b_key": lambda: hashlib.new("blake2b", b"abc", key=b"k"),
        "blake2b_salt": lambda: hashlib.new("blake2b", b"abc", salt=b"s"),
        "blake2b_person": lambda: hashlib.new("blake2b", b"abc", person=b"p"),
        "blake2b_fanout": lambda: hashlib.new("blake2b", b"abc", fanout=2),
        "blake2s_digest_size": lambda: hashlib.new("blake2s", b"abc", digest_size=32),
        "shake_data": lambda: hashlib.new("shake_128", b"abc"),
        "data_str": lambda: hashlib.new("sha256", data="abc"),
        "name_bytes": lambda: hashlib.new(b"sha256"),
        "name_none": lambda: hashlib.new(None),
        "usedforsecurity_false": lambda: hashlib.new("sha256", b"abc", usedforsecurity=False),
        "blake2b_usedforsecurity_false": lambda: hashlib.new(
            "blake2b", b"abc", usedforsecurity=False
        ),
    }
    for label, call in calls.items():
        records["calls"][label] = _attempt(call, _hash_summary)
    return records


def _usedforsecurity_records() -> dict[str, Any]:
    names = ("md5", "sha1", "sha256", "sha3_256", "shake_128", "blake2b", "blake2s")
    records: dict[str, Any] = {}
    for name in names:
        ctor = getattr(hashlib, name)
        values: dict[str, Any] = {}
        for value in (True, False, 0, 1, "no", None):
            values[repr(value)] = _attempt(
                lambda c=ctor, v=value: c(b"abc", usedforsecurity=v),
                _hash_summary,
            )
        values["positional_second"] = _attempt(
            lambda c=ctor: c(b"abc", True),
            _hash_summary,
        )
        records[name] = values
    return records


def _pbkdf2_records() -> dict[str, Any]:
    def encode_derived(value: bytes) -> dict[str, Any]:
        return {"length": len(value), "hex": value.hex()}

    names: dict[str, Any] = {}
    for name in PBKDF2_NAMES:
        names[name] = _attempt(
            lambda n=name: hashlib.pbkdf2_hmac(n, b"password", b"salt", 1, 16),
            encode_derived,
        )

    cases: dict[str, Callable[[], bytes]] = {
        "sha256_iter1_default_dklen": lambda: hashlib.pbkdf2_hmac(
            "sha256", b"password", b"salt", 1
        ),
        "sha256_iter2_dklen16": lambda: hashlib.pbkdf2_hmac("sha256", b"password", b"salt", 2, 16),
        "sha1_iter1_dklen20": lambda: hashlib.pbkdf2_hmac("sha1", b"password", b"salt", 1, 20),
        "sha512_iter1_dklen16": lambda: hashlib.pbkdf2_hmac("sha512", b"password", b"salt", 1, 16),
        "sha3_256_iter1_dklen16": lambda: hashlib.pbkdf2_hmac(
            "sha3_256", b"password", b"salt", 1, 16
        ),
        "md5_iter1_dklen16": lambda: hashlib.pbkdf2_hmac("md5", b"password", b"salt", 1, 16),
        "blake2b_iter1_dklen16": lambda: hashlib.pbkdf2_hmac(
            "blake2b", b"password", b"salt", 1, 16
        ),
        "empty_password_and_salt": lambda: hashlib.pbkdf2_hmac("sha256", b"", b"", 1, 16),
        "dklen_zero": lambda: hashlib.pbkdf2_hmac("sha256", b"", b"", 1, 0),
        "iterations_zero": lambda: hashlib.pbkdf2_hmac("sha256", b"p", b"s", 0, 16),
        "iterations_negative": lambda: hashlib.pbkdf2_hmac("sha256", b"p", b"s", -1, 16),
        "dklen_negative": lambda: hashlib.pbkdf2_hmac("sha256", b"p", b"s", 1, -1),
        "dklen_too_large": lambda: hashlib.pbkdf2_hmac("sha256", b"p", b"s", 1, 1 << 31),
        "password_str": lambda: hashlib.pbkdf2_hmac("sha256", "p", b"s", 1, 16),
        "salt_str": lambda: hashlib.pbkdf2_hmac("sha256", b"p", "s", 1, 16),
        "password_bytearray": lambda: hashlib.pbkdf2_hmac(
            "sha256", bytearray(b"p"), bytearray(b"s"), 1, 16
        ),
    }
    return {
        "signature": _signature_record(hashlib.pbkdf2_hmac),
        "names": names,
        "cases": {label: _attempt(call, encode_derived) for label, call in cases.items()},
    }


def _scrypt_records() -> dict[str, Any]:
    def encode_derived(value: bytes) -> dict[str, Any]:
        return {"length": len(value), "hex": value.hex()}

    cases: dict[str, Callable[[], bytes]] = {
        "n16_r1_p1_dklen16": lambda: hashlib.scrypt(
            b"password", salt=b"NaCl", n=16, r=1, p=1, dklen=16
        ),
        "n1024_r8_p1_dklen16": lambda: hashlib.scrypt(
            b"password", salt=b"NaCl", n=1024, r=8, p=1, dklen=16
        ),
        "n2_r1_p1_default_dklen": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1),
        "empty_password_and_salt": lambda: hashlib.scrypt(b"", salt=b"", n=2, r=1, p=1, dklen=16),
        "n4_r1_p2_dklen8": lambda: hashlib.scrypt(b"p", salt=b"s", n=4, r=1, p=2, dklen=8),
        "n1_invalid": lambda: hashlib.scrypt(b"p", salt=b"s", n=1, r=1, p=1),
        "n0_invalid": lambda: hashlib.scrypt(b"p", salt=b"s", n=0, r=1, p=1),
        "r0_invalid": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=0, p=1),
        "p0_invalid": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=0),
        "r_negative": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=-1, p=1),
        "p_negative": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=-1),
        "dklen_zero": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1, dklen=0),
        "dklen_negative": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1, dklen=-1),
        "dklen_too_large": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1, dklen=1 << 31),
        "dklen_none": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1, dklen=None),
        "maxmem_too_small": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1, maxmem=1),
        "password_str": lambda: hashlib.scrypt("p", salt=b"s", n=2, r=1, p=1),
        "salt_str": lambda: hashlib.scrypt(b"p", salt="s", n=2, r=1, p=1),
        "salt_none": lambda: hashlib.scrypt(b"p", salt=None, n=2, r=1, p=1),
    }
    return {
        "signature": _signature_record(hashlib.scrypt),
        "cases": {label: _attempt(call, encode_derived) for label, call in cases.items()},
    }


def _file_digest_records() -> dict[str, Any]:
    def encode_digest(value: Any) -> dict[str, Any]:
        return _hash_summary(value)

    cases: dict[str, Callable[[], Any]] = {
        "sha256_name": lambda: hashlib.file_digest(io.BytesIO(b"abc"), "sha256"),
        "sha256_constructor": lambda: hashlib.file_digest(io.BytesIO(b"abc"), hashlib.sha256),
        "callable": lambda: hashlib.file_digest(io.BytesIO(b"abc"), lambda: hashlib.sha256()),
        "unknown_name": lambda: hashlib.file_digest(io.BytesIO(b"abc"), "unknown"),
        "bytes_name": lambda: hashlib.file_digest(io.BytesIO(b"abc"), b"sha256"),
    }
    return {
        "signature": _signature_record(hashlib.file_digest),
        "cases": {label: _attempt(call, encode_digest) for label, call in cases.items()},
    }


def _error_catalog() -> dict[str, Any]:
    entries: dict[str, Callable[[], Any]] = {
        "new_unknown_algorithm": lambda: hashlib.new("unknown"),
        "sha256_str_input": lambda: hashlib.sha256("abc"),
        "sha256_noncontiguous_memoryview": lambda: hashlib.sha256(memoryview(b"abcdef")[::2]),
        "shake_digest_missing_length": lambda: hashlib.shake_128(b"abc").digest(),
        "shake_digest_negative": lambda: hashlib.shake_128(b"abc").digest(-1),
        "blake2b_digest_size_zero": lambda: hashlib.blake2b(digest_size=0),
        "blake2b_key_too_long": lambda: hashlib.blake2b(key=b"k" * 65),
        "blake2b_leaf_size_too_large": lambda: hashlib.blake2b(leaf_size=1 << 32),
        "blake2s_node_offset_too_large": lambda: hashlib.blake2s(node_offset=1 << 48),
        "pbkdf2_unknown_digest": lambda: hashlib.pbkdf2_hmac("unknown", b"p", b"s", 1, 16),
        "pbkdf2_iterations_zero": lambda: hashlib.pbkdf2_hmac("sha256", b"p", b"s", 0, 16),
        "pbkdf2_dklen_zero": lambda: hashlib.pbkdf2_hmac("sha256", b"p", b"s", 1, 0),
        "scrypt_n_not_power_of_two": lambda: hashlib.scrypt(b"p", salt=b"s", n=1, r=1, p=1),
        "scrypt_dklen_zero": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1, dklen=0),
        "scrypt_maxmem_too_small": lambda: hashlib.scrypt(b"p", salt=b"s", n=2, r=1, p=1, maxmem=1),
        "file_digest_unknown": lambda: hashlib.file_digest(io.BytesIO(b"abc"), "unknown"),
    }
    catalog: dict[str, Any] = {}
    for label, call in entries.items():
        result = _attempt(call)
        if not result["ok"]:
            catalog[label] = result["error"]
    return catalog


def _notes() -> dict[str, Any]:
    return {
        "oracle_requirement": "CPython 3.12.3 at /usr/bin/python3.12",
        "determinism": (
            "All inputs and recorded outputs are deterministic for this exact "
            "CPython 3.12.3 + host OpenSSL build. Sections marked host-dependent "
            "depend on OpenSSL availability/version."
        ),
        "host_dependent_sections": [
            "environment.algorithms_available",
            "environment.available_minus_guaranteed",
            "algorithm_metadata",
            "new_records",
            "pbkdf2_records.names",
            "error_catalog",
        ],
        "security_note": (
            "MD5, SHA-1, and MD5-SHA1 are collision-broken/legacy and must not be "
            "advertised as suitable for new security-sensitive designs; matching "
            "CPython output is a compatibility statement, not a security endorsement."
        ),
    }


def build_results() -> dict[str, Any]:
    _require_oracle()
    return {
        "schema_version": SCHEMA_VERSION,
        "oracle": {
            "implementation": "cpython",
            "version": ORACLE_VERSION,
            "executable": sys.executable,
        },
        "notes": _notes(),
        "environment": _environment(),
        "module_inventory": _module_inventory(),
        "algorithm_metadata": _algorithm_metadata(),
        "constructor_metadata": _constructor_metadata(),
        "vectors": _vector_records(),
        "incremental": _incremental_records(),
        "copy": _copy_records(),
        "input_types": _input_type_records(),
        "shake": _shake_records(),
        "blake2": _blake2_records(),
        "new": _new_records(),
        "usedforsecurity": _usedforsecurity_records(),
        "pbkdf2_hmac": _pbkdf2_records(),
        "scrypt": _scrypt_records(),
        "file_digest": _file_digest_records(),
        "error_catalog": _error_catalog(),
    }


def canonical_json(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"result JSON path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="regenerate and compare against the stored result instead of writing",
    )
    args = parser.parse_args(argv)
    _require_oracle()
    text = canonical_json(build_results())
    if args.check:
        if not args.output.is_file():
            print(f"missing result file: {args.output}", file=sys.stderr)
            return 1
        stored = args.output.read_text(encoding="utf-8")
        if stored != text:
            print(f"hashlib behavior probe drift detected in {args.output}", file=sys.stderr)
            return 1
        print(f"hashlib behavior probes match stored result: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
