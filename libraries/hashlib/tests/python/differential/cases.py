"""Deterministic Phase 3 differential test-case generation for hashlib."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field

import protocol

# Fixed documented seeds for randomized cases.
BASIC_RANDOM_SEED = 0x5EED2026
INCREMENTAL_RANDOM_SEED = 0x1AC2026
BLAKE2_RANDOM_SEED = 0xB2A2026

# (canonical name, is_xof, block_size)
ALGORITHMS: tuple[tuple[str, bool, int], ...] = (
    ("md5", False, 64),
    ("sha1", False, 64),
    ("sha224", False, 64),
    ("sha256", False, 64),
    ("sha384", False, 128),
    ("sha512", False, 128),
    ("sha512_224", False, 128),
    ("sha512_256", False, 128),
    ("sha3_224", False, 144),
    ("sha3_256", False, 136),
    ("sha3_384", False, 104),
    ("sha3_512", False, 72),
    ("shake_128", True, 168),
    ("shake_256", True, 136),
    ("blake2b", False, 128),
    ("blake2s", False, 64),
)

FIXED_ALGORITHMS = tuple(name for name, is_xof, _ in ALGORITHMS if not is_xof)
SHAKE_ALGORITHMS = tuple(name for name, is_xof, _ in ALGORITHMS if is_xof)
ALGORITHM_BLOCKS = {name: block for name, _, block in ALGORITHMS}
SHAKE_DEFAULT_LENGTH = 32


@dataclass
class Case:
    id: str
    group: str
    algorithm: str
    description: str
    request: bytes
    comparison: str = "equal"
    expected: dict[str, object] = field(default_factory=dict)
    metadata: dict[str, object] = field(default_factory=dict)


def _pattern_bytes(length: int) -> bytes:
    return bytes((index * 31 + 7) & 0xFF for index in range(length))


LARGE_PATTERN = _pattern_bytes(1 << 20)
COMMON_MESSAGES: dict[str, bytes] = {
    "empty": b"",
    "abc": b"abc",
    "a": b"a",
    "message_digest": b"message digest",
    "alphabet": b"abcdefghijklmnopqrstuvwxyz",
    "alphanum": b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
    "all_bytes": bytes(range(256)),
    "nulls_64": b"\x00" * 64,
    "ff_64": b"\xff" * 64,
    "repeated_1000": b"R" * 1000,
}

ALIAS_ACCEPTED: dict[str, tuple[str, ...]] = {
    "md5": ("md5", "MD5", "Md5"),
    "sha1": ("sha1", "SHA1", "Sha1", "sha-1", "SHA-1", "Sha-1"),
    "sha224": ("sha224", "SHA224", "Sha224", "sha-224", "SHA-224", "Sha-224"),
    "sha256": ("sha256", "SHA256", "Sha256", "sha-256", "SHA-256", "Sha-256"),
    "sha384": ("sha384", "SHA384", "Sha384", "sha-384", "SHA-384", "Sha-384"),
    "sha512": ("sha512", "SHA512", "Sha512", "sha-512", "SHA-512", "Sha-512"),
    "sha512_224": (
        "sha512_224",
        "SHA512_224",
        "sha512-224",
        "SHA512-224",
        "Sha512-224",
    ),
    "sha512_256": (
        "sha512_256",
        "SHA512_256",
        "sha512-256",
        "SHA512-256",
        "Sha512-256",
    ),
    "sha3_224": ("sha3_224", "sha3-224", "SHA3-224", "Sha3-224"),
    "sha3_256": ("sha3_256", "sha3-256", "SHA3-256", "Sha3-256"),
    "sha3_384": ("sha3_384", "sha3-384", "SHA3-384", "Sha3-384"),
    "sha3_512": ("sha3_512", "sha3-512", "SHA3-512", "Sha3-512"),
    "shake_128": (
        "shake_128",
        "shake-128",
        "SHAKE-128",
        "SHAKE128",
        "shake128",
        "Shake128",
        "Shake-128",
    ),
    "shake_256": (
        "shake_256",
        "shake-256",
        "SHAKE-256",
        "SHAKE256",
        "shake256",
        "Shake256",
        "Shake-256",
    ),
    "blake2b": ("blake2b",),
    "blake2s": ("blake2s",),
}

REJECTED_NAMES: tuple[str, ...] = (
    "",
    "unknown",
    "sha_256",
    "sha 256",
    "sha512/224",
    "SHA3_224",
    "SHA3_512",
    "SHAKE_128",
    "Shake_128",
    "BLAKE2B",
    "BLAKE2s",
    "blake2S",
    "BLAKE2S",
    "ripemd_160",
    "MD-5",
    "md-5",
)

DEFERRED_HOST_NAMES: tuple[str, ...] = (
    "md5-sha1",
    "MD5-SHA1",
    "MD5-sha1",
    "ripemd160",
    "RIPEMD160",
    "RIPEMD-160",
    "sm3",
    "SM3",
)


def _input_info(data: bytes, *, extra: dict[str, object] | None = None) -> dict[str, object]:
    info: dict[str, object] = {
        "input_len": len(data),
        "input_sha256": hashlib.sha256(data).hexdigest(),
    }
    if len(data) <= 256:
        info["input_hex"] = data.hex()
    if extra:
        info.update(extra)
    return info


def _blake2_default(kind: int) -> dict[str, object]:
    return {
        "digest_size": 64 if kind == protocol.SPEC_BLAKE2B else 32,
        "key": b"",
        "salt": b"",
        "person": b"",
        "fanout": 1,
        "depth": 1,
        "leaf_size": 0,
        "node_offset": 0,
        "node_depth": 0,
        "inner_size": 0,
        "last_node": False,
    }


def _blake2_options(kind: int, **overrides: object) -> dict[str, object]:
    options = _blake2_default(kind)
    options.update(overrides)
    return options


def _blake2_params_metadata(kind: int, options: dict[str, object]) -> dict[str, object]:
    result: dict[str, object] = {
        "kind": "blake2b" if kind == protocol.SPEC_BLAKE2B else "blake2s",
    }
    for key, value in options.items():
        if isinstance(value, bytes):
            result[key] = value.hex()
            result[f"{key}_len"] = len(value)
        else:
            result[key] = value
    return result


def _spec(name: str) -> bytes:
    return protocol.encode_spec(kind=protocol.SPEC_NAME, name=name)


def _b2_spec(kind: int, options: dict[str, object]) -> bytes:
    return protocol.encode_spec(kind=kind, options=options)


def _generic_request(
    name: str,
    chunks: list[bytes],
    *,
    mode: int = 0,
    length: int = 0,
) -> bytes:
    return protocol.encode_generic_hash_request(
        protocol.OP_GENERIC_ONESHOT,
        _spec(name),
        chunks,
        mode=mode,
        length=length,
    )


def _generic_incremental_request(
    name: str,
    chunks: list[bytes],
    *,
    mode: int = 0,
    length: int = 0,
) -> bytes:
    return protocol.encode_generic_hash_request(
        protocol.OP_GENERIC_INCREMENTAL,
        _spec(name),
        chunks,
        mode=mode,
        length=length,
    )


def _b2_request(
    kind: int,
    options: dict[str, object],
    chunks: list[bytes],
    *,
    incremental: bool = False,
) -> bytes:
    op = protocol.OP_GENERIC_INCREMENTAL if incremental else protocol.OP_GENERIC_ONESHOT
    return protocol.encode_generic_hash_request(op, _b2_spec(kind, options), chunks)


def _copy_request(
    name: str | None,
    kind: int | None,
    options: dict[str, object] | None,
    prefix: list[bytes],
    left: list[bytes],
    right: list[bytes],
    *,
    mode: int = 0,
    length: int = 0,
    reverse: bool = False,
) -> bytes:
    spec = _spec(name or "")
    if kind is not None:
        spec = _b2_spec(kind, options or _blake2_default(kind))
    return protocol.encode_copy_branch_request(
        spec,
        prefix,
        left,
        right,
        mode=mode,
        length=length,
        reverse=reverse,
    )


def _case_equal(
    case_id: str,
    group: str,
    algorithm: str,
    description: str,
    request: bytes,
    metadata: dict[str, object],
) -> Case:
    return Case(
        id=case_id,
        group=group,
        algorithm=algorithm,
        description=description,
        request=request,
        comparison="equal",
        metadata=metadata,
    )


def _case_error(
    case_id: str,
    group: str,
    algorithm: str,
    description: str,
    request: bytes,
    *,
    cpython_types: tuple[str, ...],
    mojo_prefix: str,
    metadata: dict[str, object],
) -> Case:
    return Case(
        id=case_id,
        group=group,
        algorithm=algorithm,
        description=description,
        request=request,
        comparison="error",
        expected={"cpython_types": cpython_types, "mojo_prefix": mojo_prefix},
        metadata=metadata,
    )


def _case_deviation(
    case_id: str,
    group: str,
    algorithm: str,
    description: str,
    request: bytes,
    *,
    cpython_ok: bool,
    mojo_prefix: str,
    reason: str,
    metadata: dict[str, object],
) -> Case:
    return Case(
        id=case_id,
        group=group,
        algorithm=algorithm,
        description=description,
        request=request,
        comparison="deviation",
        expected={
            "cpython_ok": cpython_ok,
            "mojo_prefix": mojo_prefix,
            "reason": reason,
        },
        metadata=metadata,
    )


def _basic_digest_cases() -> list[Case]:
    cases: list[Case] = []
    for alg_index, (name, is_xof, block_size) in enumerate(ALGORITHMS):
        mode = 1 if is_xof else 0
        length = SHAKE_DEFAULT_LENGTH if is_xof else 0
        for label, data in COMMON_MESSAGES.items():
            cases.append(
                _case_equal(
                    f"basic/{name}/{label}",
                    "basic_digest",
                    name,
                    f"one-shot digest for {label}",
                    _generic_request(name, [data], mode=mode, length=length),
                    _input_info(data),
                )
            )
        for delta, label in (
            (block_size - 1, "block_minus_1"),
            (block_size, "block"),
            (block_size + 1, "block_plus_1"),
        ):
            data = _pattern_bytes(delta)
            cases.append(
                _case_equal(
                    f"basic/{name}/{label}",
                    "basic_digest",
                    name,
                    f"one-shot digest at {label}",
                    _generic_request(name, [data], mode=mode, length=length),
                    _input_info(data, extra={"block_size": block_size}),
                )
            )
        for value in range(256):
            data = bytes([value])
            cases.append(
                _case_equal(
                    f"basic/{name}/single_byte_{value:03d}",
                    "basic_digest_single_byte",
                    name,
                    "single-byte input",
                    _generic_request(name, [data], mode=mode, length=length),
                    _input_info(data, extra={"byte_value": value}),
                )
            )
        random_lengths = (1, 7, 31, 63, 64, 65, 129, 513, 2048, 8191)
        for index, data_len in enumerate(random_lengths):
            seed = BASIC_RANDOM_SEED + alg_index * 100 + index
            data = random.Random(seed).randbytes(data_len)
            cases.append(
                _case_equal(
                    f"basic/{name}/random_{data_len}_{index}",
                    "basic_digest_random",
                    name,
                    "deterministic random binary input",
                    _generic_request(name, [data], mode=mode, length=length),
                    _input_info(
                        data,
                        extra={
                            "seed": seed,
                            "length": data_len,
                            "generator": "random.Random(seed).randbytes(length)",
                        },
                    ),
                )
            )
        cases.append(
            _case_equal(
                f"basic/{name}/large_1mib_pattern",
                "basic_digest_large",
                name,
                "1 MiB deterministic byte pattern",
                _generic_request(name, [LARGE_PATTERN], mode=mode, length=length),
                _input_info(
                    LARGE_PATTERN,
                    extra={
                        "generator": "byte ((index * 31 + 7) & 0xff), 1 MiB",
                    },
                ),
            )
        )
    return cases


def _metadata_cases() -> list[Case]:
    cases: list[Case] = []
    for name, _, _ in ALGORITHMS:
        cases.append(
            _case_equal(
                f"metadata/{name}",
                "metadata",
                name,
                "new(name) metadata: name, digest_size, block_size",
                protocol.encode_metadata_request(_spec(name)),
                {"params": {"name": name}},
            )
        )
    return cases


def _incremental_chunks(block_size: int) -> list[tuple[str, list[bytes]]]:
    data_300 = _pattern_bytes(300)
    data_1000 = _pattern_bytes(1000)
    boundary_data = _pattern_bytes(2 * block_size + 7)
    plans: list[tuple[str, list[bytes]]] = [
        ("one_update", [data_1000]),
        ("one_byte", [data_300[i : i + 1] for i in range(len(data_300))]),
        ("two_byte", [data_300[i : i + 2] for i in range(0, len(data_300), 2)]),
        (
            "empty_between",
            [b"", data_300[:1], b"", data_300[1:block_size], b"", data_300[block_size:], b""],
        ),
        (
            "block_boundary",
            [boundary_data[:block_size], boundary_data[block_size:]],
        ),
        (
            "block_minus_one",
            [
                boundary_data[: block_size - 1],
                boundary_data[block_size - 1 : block_size + 1],
                boundary_data[block_size + 1 :],
            ],
        ),
        (
            "two_blocks",
            [boundary_data[: 2 * block_size], boundary_data[2 * block_size :]],
        ),
        (
            "irregular",
            [
                data_1000[:0],
                data_1000[:1],
                data_1000[1:3],
                data_1000[3:10],
                data_1000[10:37],
                data_1000[37:100],
                data_1000[100:],
                b"",
            ],
        ),
        (
            "small_updates",
            [data_1000[i : i + 7] for i in range(0, len(data_1000), 7)],
        ),
    ]
    return plans


def _incremental_cases() -> list[Case]:
    cases: list[Case] = []
    for alg_index, (name, is_xof, block_size) in enumerate(ALGORITHMS):
        mode = 1 if is_xof else 0
        length = SHAKE_DEFAULT_LENGTH if is_xof else 0
        for label, chunks in _incremental_chunks(block_size):
            cases.append(
                _case_equal(
                    f"incremental/{name}/{label}",
                    "incremental",
                    name,
                    f"incremental hashing plan {label}",
                    _generic_incremental_request(name, chunks, mode=mode, length=length),
                    {
                        "chunk_count": len(chunks),
                        "chunk_sizes": [len(chunk) for chunk in chunks],
                        "total_len": sum(len(chunk) for chunk in chunks),
                    },
                )
            )

        for index, data_len in enumerate((300, 777, 1024, 2049, 4097)):
            seed = INCREMENTAL_RANDOM_SEED + alg_index * 100 + index
            rng = random.Random(seed)
            data = rng.randbytes(data_len)
            chunks: list[bytes] = []
            offset = 0
            while offset < len(data):
                chunk_size = rng.randint(1, max(2, block_size + 5))
                if rng.random() < 0.1:
                    chunks.append(b"")
                chunks.append(data[offset : offset + chunk_size])
                offset += chunk_size
            if rng.random() < 0.5:
                chunks.append(b"")
            cases.append(
                _case_equal(
                    f"incremental/{name}/random_chunks_{index}",
                    "incremental_random",
                    name,
                    "deterministic random incremental chunk boundaries",
                    _generic_incremental_request(name, chunks, mode=mode, length=length),
                    {
                        "seed": seed,
                        "length": data_len,
                        "generator": "random.Random(seed).randbytes(length)",
                        "chunk_count": len(chunks),
                        "chunk_sizes": [len(chunk) for chunk in chunks],
                    },
                )
            )
    return cases


def _copy_cases() -> list[Case]:
    cases: list[Case] = []
    for name, is_xof, _ in ALGORITHMS:
        mode = 1 if is_xof else 0
        length = SHAKE_DEFAULT_LENGTH if is_xof else 0
        left = _pattern_bytes(37)
        right = _pattern_bytes(53)[::-1]
        prefix = _pattern_bytes(19)
        cases.append(
            _case_equal(
                f"copy/{name}/before_update",
                "copy_semantics",
                name,
                "copy before updates, independent branches",
                _copy_request(name, None, None, [], [left], [right], mode=mode, length=length),
                {"prefix_len": 0, "left_len": len(left), "right_len": len(right)},
            )
        )
        cases.append(
            _case_equal(
                f"copy/{name}/after_partial",
                "copy_semantics",
                name,
                "copy after partial update, independent branches",
                _copy_request(
                    name, None, None, [prefix], [left], [right], mode=mode, length=length
                ),
                {"prefix_len": len(prefix), "left_len": len(left), "right_len": len(right)},
            )
        )
        cases.append(
            _case_equal(
                f"copy/{name}/digest_reverse_order",
                "copy_semantics",
                name,
                "digest copy before original and compare both branches",
                _copy_request(
                    name,
                    None,
                    None,
                    [prefix],
                    [left],
                    [right],
                    mode=mode,
                    length=length,
                    reverse=True,
                ),
                {
                    "prefix_len": len(prefix),
                    "left_len": len(left),
                    "right_len": len(right),
                    "reverse": True,
                },
            )
        )
    return cases


def _shake_cases() -> list[Case]:
    cases: list[Case] = []
    for name, rate in (("shake_128", 168), ("shake_256", 136)):
        lengths = (
            0,
            1,
            2,
            4,
            32,
            64,
            rate - 1,
            rate,
            rate + 1,
            2 * rate - 1,
            2 * rate,
            2 * rate + 1,
            1024,
            65536,
            1 << 20,
        )
        abc = b"abc"
        for length in lengths:
            cases.append(
                _case_equal(
                    f"shake/{name}/abc_len_{length}",
                    "shake",
                    name,
                    "SHAKE output length on abc",
                    _generic_request(name, [abc], mode=1, length=length),
                    _input_info(abc, extra={"length": length}),
                )
            )
        for length in (0, 1, rate, 2 * rate + 1):
            cases.append(
                _case_equal(
                    f"shake/{name}/empty_len_{length}",
                    "shake",
                    name,
                    "SHAKE output length on empty input",
                    _generic_request(name, [b""], mode=1, length=length),
                    _input_info(b"", extra={"length": length}),
                )
            )
        random_data = random.Random(BASIC_RANDOM_SEED + len(name)).randbytes(1000)
        for length in (32, rate + 1, 65536):
            cases.append(
                _case_equal(
                    f"shake/{name}/random_len_{length}",
                    "shake",
                    name,
                    "SHAKE output length on deterministic random input",
                    _generic_request(name, [random_data], mode=1, length=length),
                    _input_info(random_data, extra={"length": length}),
                )
            )
        for length in (-1, -2):
            cases.append(
                _case_error(
                    f"shake/{name}/negative_len_{length}",
                    "shake_error",
                    name,
                    "negative SHAKE output length",
                    _generic_request(name, [abc], mode=1, length=length),
                    cpython_types=("SystemError", "MemoryError", "ValueError"),
                    mojo_prefix="length:",
                    metadata={"length": length},
                )
            )
        cases.append(
            _case_error(
                f"shake/{name}/missing_length",
                "shake_error",
                name,
                "SHAKE digest without explicit length",
                _generic_request(name, [abc], mode=0, length=0),
                cpython_types=("TypeError",),
                mojo_prefix="length:",
                metadata={"length": "missing"},
            )
        )
    return cases


def _blake2_valid_configs(kind: int) -> list[tuple[str, dict[str, object]]]:
    max_digest = 64 if kind == protocol.SPEC_BLAKE2B else 32
    max_key = 64 if kind == protocol.SPEC_BLAKE2B else 32
    salt_size = 16 if kind == protocol.SPEC_BLAKE2B else 8
    person_size = 16 if kind == protocol.SPEC_BLAKE2B else 8
    max_offset = (1 << 64) - 1 if kind == protocol.SPEC_BLAKE2B else (1 << 48) - 1
    configs: list[tuple[str, dict[str, object]]] = [
        ("default", _blake2_default(kind)),
        ("digest_min", _blake2_options(kind, digest_size=1)),
        ("digest_mid", _blake2_options(kind, digest_size=max_digest // 2)),
        ("digest_max", _blake2_options(kind, digest_size=max_digest)),
        ("key_empty", _blake2_options(kind, key=b"")),
        ("key_one", _blake2_options(kind, key=b"k")),
        (
            "key_max",
            _blake2_options(kind, key=bytes((index * 7 + 3) & 0xFF for index in range(max_key))),
        ),
        ("salt_empty", _blake2_options(kind, salt=b"")),
        ("salt_one", _blake2_options(kind, salt=b"s")),
        (
            "salt_max",
            _blake2_options(kind, salt=bytes((index * 5 + 1) & 0xFF for index in range(salt_size))),
        ),
        ("person_empty", _blake2_options(kind, person=b"")),
        ("person_one", _blake2_options(kind, person=b"p")),
        (
            "person_max",
            _blake2_options(
                kind, person=bytes((index * 3 + 2) & 0xFF for index in range(person_size))
            ),
        ),
        ("fanout_min", _blake2_options(kind, fanout=0)),
        ("fanout_one", _blake2_options(kind, fanout=1)),
        ("fanout_max", _blake2_options(kind, fanout=255)),
        ("depth_min", _blake2_options(kind, depth=1)),
        ("depth_two", _blake2_options(kind, depth=2)),
        ("depth_max", _blake2_options(kind, depth=255)),
        ("leaf_min", _blake2_options(kind, leaf_size=0)),
        ("leaf_one", _blake2_options(kind, leaf_size=1)),
        ("leaf_max", _blake2_options(kind, leaf_size=(1 << 32) - 1)),
        ("node_offset_min", _blake2_options(kind, node_offset=0)),
        ("node_offset_one", _blake2_options(kind, node_offset=1)),
        ("node_offset_max", _blake2_options(kind, node_offset=max_offset)),
        ("node_depth_min", _blake2_options(kind, node_depth=0)),
        ("node_depth_one", _blake2_options(kind, node_depth=1)),
        ("node_depth_max", _blake2_options(kind, node_depth=255)),
        ("inner_min", _blake2_options(kind, inner_size=0)),
        ("inner_one", _blake2_options(kind, inner_size=1)),
        ("inner_max", _blake2_options(kind, inner_size=max_digest)),
        ("last_node_false", _blake2_options(kind, last_node=False)),
        ("last_node_true", _blake2_options(kind, last_node=True)),
        (
            "combined",
            _blake2_options(
                kind,
                digest_size=32,
                key=b"key",
                salt=b"salt",
                person=b"person",
                fanout=2,
                depth=3,
                leaf_size=100,
                node_offset=5,
                node_depth=1,
                inner_size=16,
                last_node=True,
            ),
        ),
        (
            "tree",
            _blake2_options(
                kind,
                fanout=2,
                depth=3,
                leaf_size=100,
                node_offset=5,
                node_depth=1,
                inner_size=16,
                last_node=True,
            ),
        ),
        (
            "max_all",
            _blake2_options(
                kind,
                digest_size=max_digest,
                key=bytes((index * 11 + 5) & 0xFF for index in range(max_key)),
                salt=bytes((index * 13 + 7) & 0xFF for index in range(salt_size)),
                person=bytes((index * 17 + 9) & 0xFF for index in range(person_size)),
                fanout=255,
                depth=255,
                leaf_size=(1 << 32) - 1,
                node_offset=max_offset,
                node_depth=255,
                inner_size=max_digest,
                last_node=True,
            ),
        ),
    ]
    return configs


def _blake2_cases() -> list[Case]:
    cases: list[Case] = []
    for kind, kind_name in (
        (protocol.SPEC_BLAKE2B, "blake2b"),
        (protocol.SPEC_BLAKE2S, "blake2s"),
    ):
        block_size = 128 if kind == protocol.SPEC_BLAKE2B else 64
        for config_name, options in _blake2_valid_configs(kind):
            params = _blake2_params_metadata(kind, options)
            for message_name, message in (("empty", b""), ("abc", b"abc")):
                cases.append(
                    _case_equal(
                        f"blake2/{kind_name}/{config_name}/{message_name}",
                        "blake2_parameters",
                        kind_name,
                        f"BLAKE2 option configuration {config_name}",
                        _b2_request(kind, options, [message]),
                        _input_info(message, extra={"params": params}),
                    )
                )

        key = b"key"
        keyed = _blake2_options(kind, digest_size=32, key=key)
        data = _pattern_bytes(300)
        for label, message in (
            ("keyed_empty", b""),
            ("keyed_abc", b"abc"),
            ("keyed_block_minus_1", b"x" * (block_size - 1)),
            ("keyed_block", b"y" * block_size),
            ("keyed_block_plus_1", b"z" * (block_size + 1)),
            ("keyed_multi_block", data),
        ):
            cases.append(
                _case_equal(
                    f"blake2/{kind_name}/keyed_boundary/{label}",
                    "blake2_keyed",
                    kind_name,
                    "keyed BLAKE2 block-boundary input",
                    _b2_request(kind, keyed, [message]),
                    _input_info(
                        message,
                        extra={"params": _blake2_params_metadata(kind, keyed)},
                    ),
                )
            )

        chunks = [
            b"abc",
            b"x" * (block_size - 3),
            b"y" * block_size,
            b"",
            b"z" * 19,
        ]
        cases.append(
            _case_equal(
                f"blake2/{kind_name}/keyed_incremental",
                "blake2_keyed",
                kind_name,
                "keyed BLAKE2 incremental update across block boundaries",
                _b2_request(kind, keyed, chunks, incremental=True),
                {
                    "chunk_count": len(chunks),
                    "chunk_sizes": [len(chunk) for chunk in chunks],
                    "params": _blake2_params_metadata(kind, keyed),
                },
            )
        )

        copy_prefix = _pattern_bytes(31)
        copy_left = _pattern_bytes(43)
        copy_right = _pattern_bytes(57)[::-1]
        for label, reverse in (("normal", False), ("digest_reverse", True)):
            cases.append(
                _case_equal(
                    f"blake2/{kind_name}/keyed_copy/{label}",
                    "blake2_keyed",
                    kind_name,
                    "keyed BLAKE2 copy independence",
                    _copy_request(
                        None,
                        kind,
                        keyed,
                        [copy_prefix],
                        [copy_left],
                        [copy_right],
                        reverse=reverse,
                    ),
                    {
                        "prefix_len": len(copy_prefix),
                        "left_len": len(copy_left),
                        "right_len": len(copy_right),
                        "reverse": reverse,
                        "params": _blake2_params_metadata(kind, keyed),
                    },
                )
            )

        for index in range(30):
            seed = BLAKE2_RANDOM_SEED + kind * 1000 + index
            rng = random.Random(seed)
            max_digest = 64 if kind == protocol.SPEC_BLAKE2B else 32
            max_key = 64 if kind == protocol.SPEC_BLAKE2B else 32
            salt_size = 16 if kind == protocol.SPEC_BLAKE2B else 8
            person_size = 16 if kind == protocol.SPEC_BLAKE2B else 8
            max_offset = (1 << 64) - 1 if kind == protocol.SPEC_BLAKE2B else (1 << 48) - 1
            options = _blake2_options(
                kind,
                digest_size=rng.randint(1, max_digest),
                key=rng.randbytes(rng.randint(0, max_key)),
                salt=rng.randbytes(rng.randint(0, salt_size)),
                person=rng.randbytes(rng.randint(0, person_size)),
                fanout=rng.randint(0, 255),
                depth=rng.randint(1, 255),
                leaf_size=rng.randrange(0, 1 << 32),
                node_offset=rng.randrange(0, max_offset + 1),
                node_depth=rng.randint(0, 255),
                inner_size=rng.randint(0, max_digest),
                last_node=bool(rng.getrandbits(1)),
            )
            message = rng.randbytes(
                rng.choice((0, 1, 2, 31, 63, 64, 65, 127, 128, 129, 255, 256, 1000, 4096))
            )
            cases.append(
                _case_equal(
                    f"blake2/{kind_name}/random_{index}",
                    "blake2_random",
                    kind_name,
                    "deterministic random valid BLAKE2 parameter combination",
                    _b2_request(kind, options, [message]),
                    _input_info(
                        message,
                        extra={
                            "seed": seed,
                            "generator": "random.Random(seed) parameter/message generation",
                            "params": _blake2_params_metadata(kind, options),
                        },
                    ),
                )
            )
    return cases


def _blake2_invalid_cases() -> list[Case]:
    cases: list[Case] = []
    for kind, kind_name in (
        (protocol.SPEC_BLAKE2B, "blake2b"),
        (protocol.SPEC_BLAKE2S, "blake2s"),
    ):
        max_digest = 64 if kind == protocol.SPEC_BLAKE2B else 32
        max_key = 64 if kind == protocol.SPEC_BLAKE2B else 32
        salt_size = 16 if kind == protocol.SPEC_BLAKE2B else 8
        person_size = 16 if kind == protocol.SPEC_BLAKE2B else 8
        invalid_specs: list[tuple[str, dict[str, object], tuple[str, ...], str]] = [
            ("digest_zero", _blake2_options(kind, digest_size=0), ("ValueError",), "value:"),
            (
                "digest_negative",
                _blake2_options(kind, digest_size=-1),
                ("ValueError",),
                "value:",
            ),
            (
                "digest_over_max",
                _blake2_options(kind, digest_size=max_digest + 1),
                ("ValueError",),
                "value:",
            ),
            (
                "digest_c_int_overflow",
                _blake2_options(kind, digest_size=1 << 32),
                ("OverflowError",),
                "overflow:",
            ),
            (
                "key_over_max",
                _blake2_options(kind, key=b"k" * (max_key + 1)),
                ("ValueError",),
                "value:",
            ),
            (
                "salt_over_max",
                _blake2_options(kind, salt=b"s" * (salt_size + 1)),
                ("ValueError",),
                "value:",
            ),
            (
                "person_over_max",
                _blake2_options(kind, person=b"p" * (person_size + 1)),
                ("ValueError",),
                "value:",
            ),
            (
                "fanout_negative",
                _blake2_options(kind, fanout=-1),
                ("ValueError",),
                "value:",
            ),
            (
                "fanout_over_max",
                _blake2_options(kind, fanout=256),
                ("ValueError",),
                "value:",
            ),
            ("depth_zero", _blake2_options(kind, depth=0), ("ValueError",), "value:"),
            ("depth_over_max", _blake2_options(kind, depth=256), ("ValueError",), "value:"),
            (
                "leaf_negative",
                _blake2_options(kind, leaf_size=-1),
                ("ValueError",),
                "value:",
            ),
            (
                "leaf_over_max",
                _blake2_options(kind, leaf_size=1 << 32),
                ("OverflowError",),
                "overflow:",
            ),
            (
                "node_depth_negative",
                _blake2_options(kind, node_depth=-1),
                ("ValueError",),
                "value:",
            ),
            (
                "node_depth_over_max",
                _blake2_options(kind, node_depth=256),
                ("ValueError",),
                "value:",
            ),
            (
                "inner_negative",
                _blake2_options(kind, inner_size=-1),
                ("ValueError",),
                "value:",
            ),
            (
                "inner_over_max",
                _blake2_options(kind, inner_size=max_digest + 1),
                ("ValueError",),
                "value:",
            ),
        ]
        if kind == protocol.SPEC_BLAKE2S:
            invalid_specs.append(
                (
                    "node_offset_over_max",
                    _blake2_options(kind, node_offset=1 << 48),
                    ("OverflowError",),
                    "overflow:",
                )
            )
        for label, options, cpython_types, mojo_prefix in invalid_specs:
            cases.append(
                _case_error(
                    f"blake2/{kind_name}/invalid/{label}",
                    "blake2_validation",
                    kind_name,
                    f"invalid BLAKE2 parameter: {label}",
                    _b2_request(kind, options, [b"abc"]),
                    cpython_types=cpython_types,
                    mojo_prefix=mojo_prefix,
                    metadata={"params": _blake2_params_metadata(kind, options)},
                )
            )
    return cases


def _alias_cases() -> list[Case]:
    cases: list[Case] = []
    abc = b"abc"
    for canonical, aliases in ALIAS_ACCEPTED.items():
        is_xof = canonical in SHAKE_ALGORITHMS
        mode = 1 if is_xof else 0
        length = SHAKE_DEFAULT_LENGTH if is_xof else 0
        for alias in aliases:
            cases.append(
                _case_equal(
                    f"alias/accepted/{alias}",
                    "constructors_and_aliases",
                    canonical,
                    "new(name, data) accepted alias",
                    protocol.encode_legacy_hash_request(
                        protocol.OP_HASH_ONESHOT,
                        alias,
                        [abc],
                        mode=mode,
                        length=length,
                    ),
                    _input_info(abc, extra={"alias": alias, "canonical": canonical}),
                )
            )
    for name in REJECTED_NAMES:
        cases.append(
            _case_error(
                f"alias/rejected/{name or 'empty'}",
                "constructors_and_aliases",
                "unknown",
                "new(name, data) rejected alias",
                protocol.encode_legacy_hash_request(protocol.OP_HASH_ONESHOT, name, [abc]),
                cpython_types=("ValueError", "TypeError"),
                mojo_prefix="algorithm:",
                metadata={"alias": name},
            )
        )
    for name in DEFERRED_HOST_NAMES:
        cases.append(
            _case_deviation(
                f"alias/deferred/{name}",
                "constructors_and_aliases",
                name,
                "CPython host-only algorithm deferred from PyroMojo v0.1.0 scope",
                protocol.encode_legacy_hash_request(protocol.OP_HASH_ONESHOT, name, [abc]),
                cpython_ok=True,
                mojo_prefix="algorithm:",
                reason="host/OpenSSL-only algorithm outside approved v0.1.0 native scope",
                metadata={"alias": name},
            )
        )
    cases.append(
        _case_equal(
            "constructors/algorithms_guaranteed",
            "constructors_and_aliases",
            "metadata",
            "algorithms_guaranteed set parity",
            protocol.encode_algorithms_request(0),
            {"request": "algorithms_guaranteed"},
        )
    )
    cases.append(
        Case(
            id="constructors/algorithms_available",
            group="constructors_and_aliases",
            algorithm="metadata",
            description="algorithms_available scope deviation",
            request=protocol.encode_algorithms_request(1),
            comparison="algorithms_available",
            expected={
                "cpython_extra": ("md5-sha1", "ripemd160", "sm3"),
                "reason": (
                    "Mojo v0.1.0 implements 16 native algorithms; CPython host "
                    "exposes 3 additional OpenSSL-dependent names"
                ),
            },
            metadata={"request": "algorithms_available"},
        )
    )
    return cases


def _error_cases() -> list[Case]:
    cases: list[Case] = []
    for name in FIXED_ALGORITHMS:
        cases.append(
            _case_error(
                f"errors/{name}/fixed_digest_length",
                "error_behaviour",
                name,
                "fixed-output digest called with explicit length",
                _generic_request(name, [b"abc"], mode=1, length=16),
                cpython_types=("TypeError",),
                mojo_prefix="value:",
                metadata={"length": 16},
            )
        )
    return cases


def build_cases() -> list[Case]:
    """Build the complete deterministic differential case corpus."""
    cases: list[Case] = []
    cases.extend(_basic_digest_cases())
    cases.extend(_metadata_cases())
    cases.extend(_incremental_cases())
    cases.extend(_copy_cases())
    cases.extend(_shake_cases())
    cases.extend(_blake2_cases())
    cases.extend(_blake2_invalid_cases())
    cases.extend(_alias_cases())
    cases.extend(_error_cases())
    seen: set[str] = set()
    for case in cases:
        if case.id in seen:
            raise AssertionError(f"duplicate case id: {case.id}")
        seen.add(case.id)
    return cases
