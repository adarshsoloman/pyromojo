#!/usr/bin/env python3
"""Run the Phase 3 CPython 3.12.3 differential validation suite for binascii.

Suites:
  * golden corpus (stored CPython 3.12.3 expectations)
  * golden drift check (regenerate and compare byte-for-byte)
  * curated live differential (oracle vs Mojo)
  * exhaustive single-byte and two-byte differential coverage
  * deterministic three-byte partition coverage
  * randomized differential testing with four fixed seeds
  * metamorphic properties (round trips, checksum incremental semantics)
  * adversarial / resource-boundary / private-CLI framing checks

Run with the repository driver interpreter from the repository root:

    .venv/bin/python libraries/binascii/tests/python/run_phase3.py

The report is written to libraries/binascii/tests/python/reports/phase3_results.json.
"""

from __future__ import annotations

import json
import random
import shutil
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from generate_golden import CATEGORIES, render_category  # noqa: E402
from phase3_support import (  # noqa: E402
    GOLDEN_DIR,
    OP_A2B_BASE64,
    OP_A2B_HEX,
    OP_A2B_QP,
    OP_A2B_UU,
    OP_B2A_BASE64,
    OP_B2A_HEX,
    OP_B2A_QP,
    OP_B2A_UU,
    OP_CRC32,
    OP_CRC_HQX,
    PHASE3_SCHEMA_VERSION,
    PHASE3_SUITE_VERSION,
    REPORTS_DIR,
    ROOT,
    STATUS_ERROR,
    STATUS_OK,
    canonical_json,
    check_mojo_response,
    compare_batches,
    compare_pair,
    encode_request,
    parse_responses,
    request_for_case,
    run_cli,
    run_oracle,
    sha256_hex,
    validate_toolchain,
)
from smoke_support import (  # noqa: E402
    FLAG_BACKTICK,
    FLAG_HEADER,
    FLAG_ISTEXT,
    FLAG_NEWLINE,
    FLAG_QUOTETABS,
    FLAG_SEP_PRESENT,
    FLAG_STRICT,
    build_cli,
    mojo_environment,
)

ALL_BYTES = bytes(range(256))
MISMATCH_LIMIT = 100


def qp_flags(quotetabs: bool, istext: bool, header: bool) -> int:
    return (
        (FLAG_QUOTETABS if quotetabs else 0)
        | (FLAG_ISTEXT if istext else 0)
        | (FLAG_HEADER if header else 0)
    )


def make_case(
    case_id: str,
    op: str,
    data: bytes,
    *,
    flags: int = 0,
    option1: int = 0,
    option2: int = 0,
) -> dict:
    return {
        "id": case_id,
        "op": op,
        "flags": flags,
        "option1": option1,
        "option2": option2,
        "data_hex": data.hex(),
    }


def op_configs() -> list[tuple[str, str, int, int, int]]:
    """Operation/option combinations shared by exhaustive partitions."""
    configs: list[tuple[str, str, int, int, int]] = []

    def add(label: str, op: str, flags: int = 0, option1: int = 0, option2: int = 0) -> None:
        configs.append((label, op, flags, option1, option2))

    add("b2a_hex", "b2a_hex", option1=1)
    add("hexlify", "hexlify", option1=1)
    add("a2b_hex", "a2b_hex")
    add("unhexlify", "unhexlify")
    add("b2a_base64_nl0", "b2a_base64", flags=0)
    add("b2a_base64_nl1", "b2a_base64", flags=FLAG_NEWLINE)
    add("a2b_base64_perm", "a2b_base64", flags=0)
    add("a2b_base64_strict", "a2b_base64", flags=FLAG_STRICT)
    add("b2a_uu_bt0", "b2a_uu", flags=0)
    add("b2a_uu_bt1", "b2a_uu", flags=FLAG_BACKTICK)
    add("a2b_uu", "a2b_uu")
    for quotetabs in (False, True):
        for istext in (False, True):
            for header in (False, True):
                add(
                    f"b2a_qp_qt{int(quotetabs)}_it{int(istext)}_hd{int(header)}",
                    "b2a_qp",
                    flags=qp_flags(quotetabs, istext, header),
                )
    add("a2b_qp_hd0", "a2b_qp", flags=0)
    add("a2b_qp_hd1", "a2b_qp", flags=FLAG_HEADER)
    add("crc32", "crc32", option1=0)
    add("crc_hqx", "crc_hqx", option1=0)
    return configs


def _load_golden(category: str) -> dict:
    path = GOLDEN_DIR / f"{category}.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("schema_version") != PHASE3_SCHEMA_VERSION:
        raise AssertionError(f"unexpected golden schema in {path}")
    if document.get("oracle") != {"implementation": "cpython", "version": "3.12.3"}:
        raise AssertionError(f"unexpected golden oracle metadata in {path}")
    if document.get("case_count") != len(document.get("cases", [])):
        raise AssertionError(f"golden case_count mismatch in {path}")
    return document


def run_golden(cli: Path) -> tuple[dict, list[dict]]:
    per_category: dict[str, dict] = {}
    mismatches: list[dict] = []
    total = 0
    passed = 0
    for category in CATEGORIES:
        document = _load_golden(category)
        cases = document["cases"]
        responses = run_cli(cli, [request_for_case(case) for case in cases])
        if len(responses) != len(cases):
            raise AssertionError(f"golden response count mismatch in {category}")
        cat_passed = 0
        for case, response in zip(cases, responses, strict=True):
            mismatch = check_mojo_response(case, response)
            if mismatch is None:
                cat_passed += 1
            else:
                mismatches.append(
                    {"suite": "golden", "category": category, "case": case, "mismatch": mismatch}
                )
        total += len(cases)
        passed += cat_passed
        per_category[category] = {
            "cases": len(cases),
            "passed": cat_passed,
            "failed": len(cases) - cat_passed,
        }
    summary = {
        "cases": total,
        "passed": passed,
        "failed": total - passed,
        "by_category": per_category,
    }
    return summary, mismatches


def run_golden_drift() -> tuple[dict, list[dict]]:
    per_category: dict[str, dict] = {}
    mismatches: list[dict] = []
    for category in CATEGORIES:
        path = GOLDEN_DIR / f"{category}.json"
        if not path.is_file():
            mismatches.append(
                {"suite": "golden_drift", "category": category, "mismatch": {"kind": "missing"}}
            )
            per_category[category] = {"match": False}
            continue
        document, regenerated = render_category(category)
        stored = path.read_text(encoding="utf-8")
        match = stored == regenerated
        per_category[category] = {"match": match, "cases": document["case_count"]}
        if not match:
            mismatches.append(
                {
                    "suite": "golden_drift",
                    "category": category,
                    "mismatch": {"kind": "byte_drift"},
                }
            )
    summary = {
        "files": len(CATEGORIES),
        "matching_files": sum(1 for item in per_category.values() if item["match"]),
        "by_category": per_category,
    }
    return summary, mismatches


def run_curated_differential(cli: Path) -> tuple[dict, list[dict]]:
    raw_cases: list[dict] = []
    for category in CATEGORIES:
        document = _load_golden(category)
        for stored in document["cases"]:
            raw_cases.append(
                {
                    "id": f"differential/{stored['id']}",
                    "op": stored["op"],
                    "flags": stored["flags"],
                    "option1": stored["option1"],
                    "option2": stored["option2"],
                    "data_hex": stored["data_hex"],
                }
            )
    mismatches: list[dict] = []
    for offset in range(0, len(raw_cases), 5000):
        chunk = raw_cases[offset : offset + 5000]
        _, chunk_mismatches = compare_batches(cli, chunk)
        for item in chunk_mismatches:
            mismatches.append({"suite": "differential", **item})
    summary = {
        "cases": len(raw_cases),
        "passed": len(raw_cases) - len(mismatches),
        "failed": len(mismatches),
    }
    return summary, mismatches


def _exhaustive(
    cli: Path,
    suite: str,
    prefix: str,
    data_list: list[bytes],
    configs: list[tuple[str, str, int, int, int]],
) -> tuple[dict, list[dict]]:
    mismatches: list[dict] = []
    per_config: list[dict] = []
    total = 0
    for label, op, flags, option1, option2 in configs:
        cases = [
            make_case(
                f"{prefix}/{label}/{index}",
                op,
                data,
                flags=flags,
                option1=option1,
                option2=option2,
            )
            for index, data in enumerate(data_list)
        ]
        count, chunk_mismatches = compare_batches(cli, cases)
        total += count
        for item in chunk_mismatches:
            mismatches.append({"suite": suite, "config": label, **item})
        per_config.append(
            {"label": label, "op": op, "cases": count, "mismatches": len(chunk_mismatches)}
        )
    summary = {
        "cases": total,
        "passed": total - len(mismatches),
        "failed": len(mismatches),
        "configurations": per_config,
    }
    return summary, mismatches


def run_exhaustive_single_byte(cli: Path) -> tuple[dict, list[dict]]:
    data_list = [bytes([value]) for value in range(256)]
    summary, mismatches = _exhaustive(
        cli, "exhaustive_single_byte", "single", data_list, op_configs()
    )
    summary["byte_values_exhausted"] = 256
    return summary, mismatches


def run_exhaustive_two_byte(cli: Path) -> tuple[dict, list[dict]]:
    data_list = [bytes([high, low]) for high in range(256) for low in range(256)]
    summary, mismatches = _exhaustive(cli, "exhaustive_two_byte", "pair", data_list, op_configs())
    summary["ordered_byte_pairs_exhausted"] = 65536
    return summary, mismatches


def three_byte_partition() -> list[bytes]:
    triples: set[bytes] = set()
    for value in range(256):
        triples.add(bytes([value, 0, 0]))
        triples.add(bytes([0, value, 0]))
        triples.add(bytes([0, 0, value]))
        triples.add(bytes([value, value, value]))
    alphabet = (0x00, 0x09, 0x0A, 0x0D, 0x20, 0x2E, 0x3D, 0x41, 0x5F, 0x7F, 0x80, 0xFF)
    for first in alphabet:
        for second in alphabet:
            for third in alphabet:
                triples.add(bytes([first, second, third]))
    return sorted(triples)


def run_three_byte_partition(cli: Path) -> tuple[dict, list[dict]]:
    data_list = three_byte_partition()
    summary, mismatches = _exhaustive(
        cli, "three_byte_partition", "triple", data_list, op_configs()
    )
    summary["partition_lengths"] = len(data_list)
    summary["full_three_byte_space_executed"] = False
    summary["partition_description"] = (
        "single-axis slices (x,0,0)/(0,x,0)/(0,0,x), diagonal (x,x,x) for x=0..255, "
        "and all triples over the restricted 12-byte alphabet"
    )
    return summary, mismatches


RANDOM_SEEDS = (20261229, 20261230, 20261231, 20270101)
RANDOM_SMALL_LENGTHS = (
    0,
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    15,
    16,
    17,
    31,
    32,
    33,
    44,
    45,
    46,
    47,
    63,
    64,
    65,
    73,
    74,
    75,
    76,
    77,
    78,
    79,
    80,
    100,
    127,
    128,
    200,
    255,
    256,
    257,
)
STRUCTURED_BYTES = (
    b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 \t\r\n=._:+-/\x00"
)
CODEC_BYTES = b"0123456789abcdefABCDEF+/=_-.\r\n \t\x00\xff"
UU_BYTES = bytes(list(range(32, 97)) + [0, 10, 13, 96, 127, 255])
HEX_SEP_BPS_CHOICES = (
    0,
    1,
    2,
    3,
    4,
    5,
    7,
    8,
    -1,
    -2,
    -3,
    -4,
    -7,
    -8,
    2**31 - 1,
    -(2**31),
    2**31,
    -(2**31) - 1,
)


def random_payload(rng: random.Random) -> bytes:
    roll = rng.random()
    if roll < 0.80:
        length = rng.choice(RANDOM_SMALL_LENGTHS)
    elif roll < 0.95:
        length = rng.randrange(300, 1500)
    else:
        length = rng.randrange(1500, 4097)
    distribution = rng.randrange(8)
    if distribution == 0:
        return rng.randbytes(length)
    if distribution == 1:
        return bytes([rng.randrange(256)]) * length
    if distribution == 2:
        return bytes(0 if rng.randrange(5) else rng.randrange(1, 256) for _ in range(length))
    if distribution == 3:
        return bytes(rng.randrange(0x80, 0x100) for _ in range(length))
    if distribution == 4:
        pattern = bytes([rng.randrange(256), rng.randrange(256)])
        return (pattern * ((length + 1) // 2))[:length]
    if distribution == 5:
        return bytes(rng.choice(STRUCTURED_BYTES) for _ in range(length))
    if distribution == 6:
        return bytes(rng.choice(CODEC_BYTES) for _ in range(length))
    return bytes(rng.choice(UU_BYTES) for _ in range(length))


def _apply_random_options(
    rng: random.Random,
    op: str,
    flags: int,
    option1: int,
    option2: int,
) -> tuple[int, int, int]:
    if op in ("b2a_hex", "hexlify") and rng.randrange(2) == 0:
        flags = FLAG_SEP_PRESENT
        option2 = rng.randrange(256)
        option1 = rng.choice(HEX_SEP_BPS_CHOICES)
    elif op == "b2a_base64":
        flags = FLAG_NEWLINE if rng.randrange(2) else 0
    elif op == "a2b_base64":
        flags = FLAG_STRICT if rng.randrange(2) else 0
    elif op == "b2a_uu":
        flags = FLAG_BACKTICK if rng.randrange(2) else 0
    elif op == "a2b_qp":
        flags = FLAG_HEADER if rng.randrange(2) else 0
    elif op == "b2a_qp":
        flags = qp_flags(bool(rng.randrange(2)), bool(rng.randrange(2)), bool(rng.randrange(2)))
    elif op == "crc32":
        option1 = rng.choice(
            (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFE, 0xFFFFFFFF, rng.randrange(2**32))
        )
    elif op == "crc_hqx":
        option1 = rng.choice((0, 1, 0x7FFF, 0x8000, 0xFFFE, 0xFFFF, rng.randrange(2**16)))
    return flags, option1, option2


def randomized_cases_for_seed(seed: int) -> list[dict]:
    rng = random.Random(seed)
    configs = op_configs()
    cases: list[dict] = []
    index = 0

    def append_case(op: str, flags: int, option1: int, option2: int, data: bytes) -> None:
        nonlocal index
        cases.append(
            make_case(
                f"random/{seed}/{index:05d}",
                op,
                data,
                flags=flags,
                option1=option1,
                option2=option2,
            )
        )
        index += 1

    for _label, op, flags, option1, option2 in configs:
        for _ in range(4):
            data = random_payload(rng)
            new_flags, new_option1, new_option2 = _apply_random_options(
                rng, op, flags, option1, option2
            )
            append_case(op, new_flags, new_option1, new_option2, data)
    while len(cases) < 1200:
        _, op, flags, option1, option2 = rng.choice(configs)
        data = random_payload(rng)
        new_flags, new_option1, new_option2 = _apply_random_options(
            rng, op, flags, option1, option2
        )
        append_case(op, new_flags, new_option1, new_option2, data)
    return cases


def _mismatch_on_single_case(cli: Path, case: dict) -> dict | None:
    request = request_for_case(case)
    oracle_response = run_oracle([request])[0]
    mojo_response = run_cli(cli, [request])[0]
    return compare_pair(oracle_response, mojo_response)


def minimize_case(cli: Path, case: dict) -> dict:
    """Greedy byte-removal minimizer preserving any oracle-vs-Mojo mismatch."""
    data = bytes.fromhex(case["data_hex"])
    attempts = 0
    max_attempts = 128
    changed = True
    while changed and attempts < max_attempts and data:
        changed = False
        chunk = max(1, len(data) // 2)
        while chunk >= 1 and attempts < max_attempts:
            position = 0
            while position < len(data) and attempts < max_attempts:
                candidate = data[:position] + data[position + chunk :]
                candidate_case = {**case, "data_hex": candidate.hex()}
                attempts += 1
                if _mismatch_on_single_case(cli, candidate_case) is not None:
                    data = candidate
                    changed = True
                else:
                    position += chunk
            chunk //= 2
    return {**case, "data_hex": data.hex()}


def run_randomized(cli: Path) -> tuple[dict, list[dict]]:
    mismatches: list[dict] = []
    manifest: list[dict] = []
    per_seed: dict[str, dict] = {}
    total = 0
    for seed in RANDOM_SEEDS:
        cases = randomized_cases_for_seed(seed)
        for local_index, case in enumerate(cases):
            manifest.append(
                {
                    "seed": seed,
                    "index": local_index,
                    "id": case["id"],
                    "op": case["op"],
                    "input_length": len(bytes.fromhex(case["data_hex"])),
                    "input_sha256": sha256_hex(bytes.fromhex(case["data_hex"])),
                    "flags": case["flags"],
                    "option1": case["option1"],
                    "option2": case["option2"],
                }
            )
        seed_mismatches: list[dict] = []
        for offset in range(0, len(cases), 500):
            chunk = cases[offset : offset + 500]
            _, chunk_mismatches = compare_batches(cli, chunk)
            for item in chunk_mismatches:
                original = item["case"]
                minimized = minimize_case(cli, original)
                seed_mismatches.append(
                    {
                        "suite": "randomized",
                        "seed": seed,
                        "case": original,
                        "minimized_case": minimized,
                        "mismatch": item["mismatch"],
                    }
                )
        total += len(cases)
        per_seed[str(seed)] = {
            "cases": len(cases),
            "passed": len(cases) - len(seed_mismatches),
            "failed": len(seed_mismatches),
        }
        mismatches.extend(seed_mismatches)
    summary = {
        "seeds": list(RANDOM_SEEDS),
        "cases": total,
        "passed": total - len(mismatches),
        "failed": len(mismatches),
        "by_seed": per_seed,
        "manifest_file": "reports/randomized_manifest.json",
    }
    manifest_document = {
        "schema_version": PHASE3_SCHEMA_VERSION,
        "seed_count": len(RANDOM_SEEDS),
        "case_count": len(manifest),
        "cases": manifest,
    }
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "randomized_manifest.json").write_text(
        canonical_json(manifest_document), encoding="utf-8"
    )
    return summary, mismatches


def _run_mojo_batch(cli: Path, requests: list[bytes]) -> list[tuple[int, bytes]]:
    responses = run_cli(cli, requests)
    if len(responses) != len(requests):
        raise AssertionError("metamorphic response count mismatch")
    return responses


def _require_ok(responses: list[tuple[int, bytes]], label: str) -> list[bytes]:
    payloads: list[bytes] = []
    for index, (status, payload) in enumerate(responses):
        if status != STATUS_OK:
            raise AssertionError(f"{label}[{index}] failed: {payload.decode('utf-8', 'replace')}")
        payloads.append(payload)
    return payloads


def _u32(payload: bytes) -> int:
    if len(payload) != 4:
        raise AssertionError(f"expected 4-byte checksum, got {len(payload)} bytes")
    return int.from_bytes(payload, "big")


def run_metamorphic(cli: Path) -> tuple[dict, list[dict]]:
    failures: list[dict] = []
    families: dict[str, dict] = {}

    datasets = [
        b"",
        b"\x00",
        b"\xff",
        b"abc",
        b"hello world",
        b"hello\r\nworld",
        b"\x00" * 16,
        b"\xff" * 16,
        ALL_BYTES,
        bytes(range(16)) * 3,
        bytes((index * 13) % 256 for index in range(1024)),
        random.Random(99).randbytes(300),
    ]

    # Hex round trips and length properties.
    hex_assertions = 0
    encode_requests = [encode_request(OP_B2A_HEX, data, option1=1) for data in datasets]
    encoded = _require_ok(_run_mojo_batch(cli, encode_requests), "hex_encode")
    for data, payload in zip(datasets, encoded, strict=True):
        if len(payload) != 2 * len(data):
            failures.append(
                {
                    "family": "hex",
                    "kind": "length_property",
                    "input_length": len(data),
                    "output_length": len(payload),
                }
            )
        hex_assertions += 1
    decode_requests = [encode_request(OP_A2B_HEX, payload) for payload in encoded]
    decoded = _require_ok(_run_mojo_batch(cli, decode_requests), "hex_decode")
    for data, payload in zip(datasets, decoded, strict=True):
        hex_assertions += 1
        if payload != data:
            failures.append({"family": "hex", "kind": "roundtrip", "input_hex": data.hex()[:200]})
    sep_requests = [
        encode_request(
            OP_B2A_HEX,
            data,
            flags=FLAG_SEP_PRESENT,
            option1=2,
            option2=ord(":"),
        )
        for data in datasets
    ]
    separated = _require_ok(_run_mojo_batch(cli, sep_requests), "hex_sep_encode")
    stripped = [payload.replace(b":", b"") for payload in separated]
    decode_sep_requests = [encode_request(OP_A2B_HEX, payload) for payload in stripped]
    decoded_sep = _require_ok(_run_mojo_batch(cli, decode_sep_requests), "hex_sep_decode")
    for data, payload in zip(datasets, decoded_sep, strict=True):
        hex_assertions += 1
        if payload != data:
            failures.append(
                {"family": "hex", "kind": "sep_roundtrip", "input_hex": data.hex()[:200]}
            )
    families["hex"] = {"assertions": hex_assertions}

    # Base64 round trips and length properties.
    b64_assertions = 0
    nl0 = _require_ok(
        _run_mojo_batch(cli, [encode_request(OP_B2A_BASE64, data, flags=0) for data in datasets]),
        "b64_encode_nl0",
    )
    nl1 = _require_ok(
        _run_mojo_batch(
            cli,
            [encode_request(OP_B2A_BASE64, data, flags=FLAG_NEWLINE) for data in datasets],
        ),
        "b64_encode_nl1",
    )
    for data, payload in zip(datasets, nl0, strict=True):
        expected_length = ((len(data) + 2) // 3) * 4
        b64_assertions += 1
        if len(payload) != expected_length:
            failures.append(
                {
                    "family": "base64",
                    "kind": "length_property",
                    "input_length": len(data),
                    "output_length": len(payload),
                }
            )
    for data, payload in zip(datasets, nl1, strict=True):
        expected_length = ((len(data) + 2) // 3) * 4 + 1
        b64_assertions += 1
        if len(payload) != expected_length:
            failures.append(
                {
                    "family": "base64",
                    "kind": "newline_length_property",
                    "input_length": len(data),
                    "output_length": len(payload),
                }
            )
    for label, source, flags in (
        ("perm_nl0", nl0, 0),
        ("strict_nl0", nl0, FLAG_STRICT),
        ("perm_nl1", nl1, 0),
    ):
        requests = [encode_request(OP_A2B_BASE64, payload, flags=flags) for payload in source]
        decoded = _require_ok(_run_mojo_batch(cli, requests), f"b64_decode_{label}")
        for data, payload in zip(datasets, decoded, strict=True):
            b64_assertions += 1
            if payload != data:
                failures.append(
                    {
                        "family": "base64",
                        "kind": f"roundtrip_{label}",
                        "input_hex": data.hex()[:200],
                    }
                )
    families["base64"] = {"assertions": b64_assertions}

    # UU round trips for all supported lengths 0..45.
    uu_assertions = 0
    uu_datasets = [bytes((index * 7 + 3) % 256 for index in range(length)) for length in range(46)]
    for backtick in (False, True):
        flags = FLAG_BACKTICK if backtick else 0
        encoded = _require_ok(
            _run_mojo_batch(
                cli,
                [encode_request(OP_B2A_UU, data, flags=flags) for data in uu_datasets],
            ),
            f"uu_encode_bt{int(backtick)}",
        )
        for data, payload in zip(uu_datasets, encoded, strict=True):
            expected_length = ((len(data) + 2) // 3) * 4 + 2
            uu_assertions += 1
            if len(payload) != expected_length:
                failures.append(
                    {
                        "family": "uu",
                        "kind": "length_property",
                        "input_length": len(data),
                        "output_length": len(payload),
                    }
                )
        decoded = _require_ok(
            _run_mojo_batch(
                cli,
                [encode_request(OP_A2B_UU, payload) for payload in encoded],
            ),
            f"uu_decode_bt{int(backtick)}",
        )
        for data, payload in zip(uu_datasets, decoded, strict=True):
            uu_assertions += 1
            if payload != data:
                failures.append(
                    {"family": "uu", "kind": "roundtrip", "input_hex": data.hex()[:200]}
                )
    families["uu"] = {"assertions": uu_assertions}

    # QP round trips under binary mode unconditional, text mode conditional on
    # CPython's documented lossless condition (mixed newline styles can normalize).
    qp_assertions = 0
    qp_datasets = datasets + [b"a\nb\r\nc", b"first\nsecond\r\n", b"a\rb\nc", b".\x00\n"]
    qp_combos = [
        (quotetabs, istext, header)
        for quotetabs in (False, True)
        for istext in (False, True)
        for header in (False, True)
    ]
    qp_encode_requests: list[bytes] = []
    qp_index: list[tuple[bytes, tuple[bool, bool, bool]]] = []
    for data in qp_datasets:
        for combo in qp_combos:
            quotetabs, istext, header = combo
            qp_encode_requests.append(
                encode_request(
                    OP_B2A_QP,
                    data,
                    flags=qp_flags(quotetabs, istext, header),
                )
            )
            qp_index.append((data, combo))
    qp_encoded = _require_ok(_run_mojo_batch(cli, qp_encode_requests), "qp_encode")
    qp_decode_requests = [
        encode_request(
            OP_A2B_QP,
            payload,
            flags=FLAG_HEADER if combo[2] else 0,
        )
        for payload, (_, combo) in zip(qp_encoded, qp_index, strict=True)
    ]
    qp_decoded = _require_ok(_run_mojo_batch(cli, qp_decode_requests), "qp_decode")
    oracle_encode_responses = run_oracle(qp_encode_requests)
    oracle_encoded = _require_ok(oracle_encode_responses, "oracle_qp_encode")
    oracle_decode_requests = [
        encode_request(
            OP_A2B_QP,
            payload,
            flags=FLAG_HEADER if combo[2] else 0,
        )
        for payload, (_, combo) in zip(oracle_encoded, qp_index, strict=True)
    ]
    oracle_decoded = _require_ok(run_oracle(oracle_decode_requests), "oracle_qp_decode")
    lossless_cases = 0
    conditional_cases = 0
    for data, combo, mojo_out, cpython_out in zip(
        [item[0] for item in qp_index],
        [item[1] for item in qp_index],
        qp_decoded,
        oracle_decoded,
        strict=True,
    ):
        _, istext, _ = combo
        qp_assertions += 1
        if istext:
            if cpython_out == data:
                lossless_cases += 1
                if mojo_out != data:
                    failures.append(
                        {
                            "family": "quoted_printable",
                            "kind": "text_roundtrip",
                            "options": combo,
                            "input_hex": data.hex()[:200],
                        }
                    )
            else:
                conditional_cases += 1
                if mojo_out != cpython_out:
                    failures.append(
                        {
                            "family": "quoted_printable",
                            "kind": "text_roundtrip_matches_cpython",
                            "options": combo,
                            "input_hex": data.hex()[:200],
                        }
                    )
        elif mojo_out != data:
            failures.append(
                {
                    "family": "quoted_printable",
                    "kind": "binary_roundtrip",
                    "options": combo,
                    "input_hex": data.hex()[:200],
                }
            )
    families["quoted_printable"] = {
        "assertions": qp_assertions,
        "conditional_text_cases": conditional_cases,
        "lossless_text_cases": lossless_cases,
    }

    # CRC incremental semantics, empty identity, output range, determinism.
    crc_family: dict[str, int] = {}
    crc_datasets = [
        b"",
        b"a",
        b"abc",
        b"123456789",
        ALL_BYTES,
        bytes(range(64)) * 4,
        bytes((index * 29 + 7) % 256 for index in range(1000)),
    ]
    for op_name, op_code, initials in (
        ("crc32", OP_CRC32, (0, 1, 0x12345678, 0x80000000, 0xFFFFFFFF)),
        ("crc_hqx", OP_CRC_HQX, (0, 1, 0x1234, 0x8000, 0xFFFF)),
    ):
        assertions = 0
        # Empty input identity.
        empty_requests = [encode_request(op_code, b"", option1=init) for init in initials]
        empty_values = [_u32(p) for p in _require_ok(_run_mojo_batch(cli, empty_requests), op_name)]
        for init, value in zip(initials, empty_values, strict=True):
            assertions += 1
            if value != init:
                failures.append(
                    {"family": op_name, "kind": "empty_identity", "init": init, "value": value}
                )
        # Whole and first-chunk requests, then second chunk using returned state.
        whole_requests: list[bytes] = []
        split_records: list[tuple[int, int, bytes, bytes]] = []
        for data in crc_datasets:
            for init in initials:
                split_points = sorted(
                    {
                        0,
                        len(data) // 4,
                        len(data) // 2,
                        max(0, len(data) - 1),
                        len(data),
                    }
                )
                for split in split_points:
                    split_records.append((init, split, data[:split], data[split:]))
                    whole_requests.append(encode_request(op_code, data, option1=init))
        whole_values = [_u32(p) for p in _require_ok(_run_mojo_batch(cli, whole_requests), op_name)]
        first_requests = [
            encode_request(op_code, first, option1=init) for init, _, first, _ in split_records
        ]
        first_values = [_u32(p) for p in _require_ok(_run_mojo_batch(cli, first_requests), op_name)]
        second_requests = [
            encode_request(op_code, second, option1=first_value)
            for (_, _, _, second), first_value in zip(split_records, first_values, strict=True)
        ]
        second_values = [
            _u32(p) for p in _require_ok(_run_mojo_batch(cli, second_requests), op_name + "_second")
        ]
        for (_first_value, second_value), whole_value in zip(
            zip(first_values, second_values, strict=True), whole_values, strict=True
        ):
            assertions += 1
            if second_value != whole_value:
                failures.append(
                    {
                        "family": op_name,
                        "kind": "incremental",
                        "whole": whole_value,
                        "incremental": second_value,
                    }
                )
            if op_name == "crc_hqx" and not (0 <= second_value <= 0xFFFF):
                failures.append(
                    {
                        "family": op_name,
                        "kind": "range",
                        "value": second_value,
                    }
                )
            assertions += 1
        # Determinism: repeat a batch and compare raw payloads.
        repeat_requests = [encode_request(op_code, b"abc", option1=init) for init in initials]
        first_run = _run_mojo_batch(cli, repeat_requests)
        second_run = _run_mojo_batch(cli, repeat_requests)
        assertions += 1
        if first_run != second_run:
            failures.append({"family": op_name, "kind": "determinism"})
        crc_family[op_name] = assertions
    families["crc32"] = {"assertions": crc_family["crc32"]}
    families["crc_hqx"] = {"assertions": crc_family["crc_hqx"]}

    total_assertions = sum(int(item["assertions"]) for item in families.values())
    summary = {
        "assertions": total_assertions,
        "passed": total_assertions - len(failures),
        "failed": len(failures),
        "families": families,
    }
    return summary, failures


def adversarial_cases() -> tuple[list[dict], dict[str, int]]:
    cases: list[dict] = []
    counts: dict[str, int] = {"long_runs": 0, "large_inputs": 0, "targeted": 0}
    configs = op_configs()

    run_bytes = (ord("="), ord("\r"), ord("\n"), ord("."), ord(" "), 0, 0xFF)
    run_lengths = (0, 1, 2, 10, 100, 1000, 10000)
    for run_byte in run_bytes:
        for length in run_lengths:
            data = bytes([run_byte]) * length
            for label, op, flags, option1, option2 in configs:
                cases.append(
                    make_case(
                        f"adversarial/run_{run_byte:02x}_{length}/{label}",
                        op,
                        data,
                        flags=flags,
                        option1=option1,
                        option2=option2,
                    )
                )
                counts["long_runs"] += 1

    large_patterns = [
        ("zeros", b"\x00" * 100_000),
        ("ffs", b"\xff" * 100_000),
        ("pattern", bytes((index * 13) % 256 for index in range(100_000))),
        ("ascii", b"abc= \r\n" * 12500),
    ]
    for name, data in large_patterns:
        for label, op, flags, option1, option2 in configs:
            cases.append(
                make_case(
                    f"adversarial/large_{name}/{label}",
                    op,
                    data,
                    flags=flags,
                    option1=option1,
                    option2=option2,
                )
            )
            counts["large_inputs"] += 1

    targeted: list[tuple[str, str, bytes, int, int, int]] = [
        ("base64_pad_runs", "a2b_base64", b"=" * 4096, 0, 0, 0),
        ("base64_pad_runs_strict", "a2b_base64", b"=" * 4096, FLAG_STRICT, 0, 0),
        ("base64_mixed_pad", "a2b_base64", (b"YQ==" * 1024) + b"=" * 16, 0, 0, 0),
        ("qp_equals", "a2b_qp", b"=" * 4096, 0, 0, 0),
        ("qp_equals_header", "a2b_qp", b"=" * 4096, FLAG_HEADER, 0, 0),
        ("uu_odd_cr", "a2b_uu", b"#\r" * 2048, 0, 0, 0),
        ("hex_all_ff", "a2b_hex", b"\xff" * 4096, 0, 0, 0),
        ("hex_long_odd", "a2b_hex", b"a" * 4095, 0, 0, 0),
        ("hex_long_invalid", "a2b_hex", b"g" * 4096, 0, 0, 0),
        (
            "hex_sep_int_min",
            "b2a_hex",
            b"abc",
            FLAG_SEP_PRESENT,
            -(2**31),
            ord(":"),
        ),
        (
            "hex_sep_int_max",
            "b2a_hex",
            b"abc",
            FLAG_SEP_PRESENT,
            2**31 - 1,
            ord(":"),
        ),
        (
            "hex_sep_overflow_pos",
            "b2a_hex",
            b"abc",
            FLAG_SEP_PRESENT,
            2**31,
            ord(":"),
        ),
        (
            "hex_sep_overflow_neg",
            "b2a_hex",
            b"abc",
            FLAG_SEP_PRESENT,
            -(2**31) - 1,
            ord(":"),
        ),
        ("hex_sep_nul", "b2a_hex", b"abcdef", FLAG_SEP_PRESENT, 1, 0),
        ("hex_sep_high", "b2a_hex", b"abcdef", FLAG_SEP_PRESENT, 1, 0xFF),
        ("uu_46", "b2a_uu", b"x" * 46, 0, 0, 0),
        ("uu_45", "b2a_uu", b"x" * 45, 0, 0, 0),
        ("crc32_max_init", "crc32", b"payload", 0, 0xFFFFFFFF, 0),
        ("crc_hqx_max_init", "crc_hqx", b"payload", 0, 0xFFFF, 0),
        ("qp_wrap_spaces", "b2a_qp", (b"a" * 74 + b" ") * 20, FLAG_ISTEXT, 0, 0),
        ("qp_wrap_high", "b2a_qp", b"\xff" * 500, FLAG_ISTEXT, 0, 0),
        ("qp_dot_runs", "b2a_qp", (b".\x00" * 2000), FLAG_ISTEXT, 0, 0),
        ("empty_everything_base64", "b2a_base64", b"", FLAG_NEWLINE, 0, 0),
    ]
    for name, op, data, flags, option1, option2 in targeted:
        cases.append(
            make_case(
                f"adversarial/{name}",
                op,
                data,
                flags=flags,
                option1=option1,
                option2=option2,
            )
        )
        counts["targeted"] += 1
    return cases, counts


def _run_cli_raw(cli: Path, payload: bytes, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(cli)],
        input=payload,
        capture_output=True,
        timeout=timeout,
        cwd=ROOT,
        env=mojo_environment(),
    )


def _decode_single_response(stdout: bytes) -> tuple[int, bytes]:
    responses = parse_responses(stdout)
    if len(responses) != 1:
        raise AssertionError(f"expected one CLI response, got {len(responses)}")
    return responses[0]


def run_adversarial(cli: Path) -> tuple[dict, list[dict]]:
    failures: list[dict] = []
    cases, counts = adversarial_cases()
    mismatches: list[dict] = []
    for offset in range(0, len(cases), 500):
        chunk = cases[offset : offset + 500]
        _, chunk_mismatches = compare_batches(cli, chunk)
        for item in chunk_mismatches:
            mismatches.append({"suite": "adversarial", **item})
    failures.extend(mismatches)

    framing_checks = 0
    framing_failures: list[dict] = []

    def check_framing(name: str, payload: bytes, expect_substring: bytes) -> None:
        nonlocal framing_checks
        framing_checks += 1
        first = _run_cli_raw(cli, payload)
        second = _run_cli_raw(cli, payload)
        if first.returncode != 0 or first.stderr:
            framing_failures.append(
                {
                    "check": name,
                    "kind": "process_error",
                    "returncode": first.returncode,
                    "stderr": first.stderr.decode("utf-8", "replace"),
                }
            )
            return
        if first.stdout != second.stdout:
            framing_failures.append({"check": name, "kind": "nondeterministic"})
            return
        try:
            status, response = _decode_single_response(first.stdout)
        except AssertionError as exc:
            framing_failures.append({"check": name, "kind": "response_parse", "detail": str(exc)})
            return
        if status != STATUS_ERROR or expect_substring not in response:
            framing_failures.append(
                {
                    "check": name,
                    "kind": "unexpected_response",
                    "status": status,
                    "response": response.decode("utf-8", "replace"),
                }
            )

    check_framing("truncated_header", b"\x00\x00", b"truncated header")
    check_framing(
        "truncated_body",
        struct.pack(">I", 10) + b"abc",
        b"truncated body",
    )
    check_framing(
        "frame_too_large",
        struct.pack(">I", 64 * 1024 * 1024 + 1),
        b"frame length exceeds limit",
    )
    check_framing(
        "frame_max_u32",
        struct.pack(">I", 0xFFFFFFFF),
        b"frame length exceeds limit",
    )
    check_framing("empty_body", struct.pack(">I", 0), b"empty body")

    # Recovery after malformed requests: unknown opcode, trailing bytes, bad options.
    def check_recovery(name: str, bad_frame: bytes, expect_substring: bytes) -> None:
        nonlocal framing_checks
        framing_checks += 1
        good = encode_request(OP_A2B_HEX, b"00")
        payload = bad_frame + good
        first = _run_cli_raw(cli, payload)
        second = _run_cli_raw(cli, payload)
        if first.returncode != 0 or first.stderr:
            framing_failures.append(
                {
                    "check": name,
                    "kind": "process_error",
                    "returncode": first.returncode,
                    "stderr": first.stderr.decode("utf-8", "replace"),
                }
            )
            return
        if first.stdout != second.stdout:
            framing_failures.append({"check": name, "kind": "nondeterministic"})
            return
        try:
            responses = parse_responses(first.stdout)
        except AssertionError as exc:
            framing_failures.append({"check": name, "kind": "response_parse", "detail": str(exc)})
            return
        if len(responses) != 2:
            framing_failures.append(
                {"check": name, "kind": "response_count", "count": len(responses)}
            )
            return
        (status0, payload0), (status1, payload1) = responses
        if status0 != STATUS_ERROR or expect_substring not in payload0:
            framing_failures.append(
                {
                    "check": name,
                    "kind": "unexpected_error",
                    "response": payload0.decode("utf-8", "replace"),
                }
            )
            return
        if status1 != STATUS_OK or payload1 != b"\x00":
            framing_failures.append(
                {
                    "check": name,
                    "kind": "recovery_failed",
                    "status": status1,
                    "response_hex": payload1.hex(),
                }
            )

    unknown_body = struct.pack(">BBqqI", 255, 0, 0, 0, 0)
    check_recovery(
        "unknown_opcode",
        struct.pack(">I", len(unknown_body)) + unknown_body,
        b"unknown opcode",
    )
    trailing_body = struct.pack(">BBqqI", OP_A2B_HEX, 0, 0, 0, 2) + b"00" + b"\x00"
    check_recovery(
        "trailing_bytes",
        struct.pack(">I", len(trailing_body)) + trailing_body,
        b"trailing bytes",
    )
    bad_sep_body = (
        struct.pack(
            ">BBqqI",
            OP_B2A_HEX,
            FLAG_SEP_PRESENT,
            1,
            256,
            len(b"ab"),
        )
        + b"ab"
    )
    check_recovery(
        "separator_out_of_range",
        struct.pack(">I", len(bad_sep_body)) + bad_sep_body,
        b"separator byte out of range",
    )
    bad_crc_body = struct.pack(">BBqqI", OP_CRC32, 0, -1, 0, 1) + b"a"
    check_recovery(
        "crc32_init_out_of_range",
        struct.pack(">I", len(bad_crc_body)) + bad_crc_body,
        b"crc32 initial value out of range",
    )
    bad_crc_hqx_body = struct.pack(">BBqqI", OP_CRC_HQX, 0, 1 << 16, 0, 1) + b"a"
    check_recovery(
        "crc_hqx_init_out_of_range",
        struct.pack(">I", len(bad_crc_hqx_body)) + bad_crc_hqx_body,
        b"crc_hqx initial value out of range",
    )

    # Deterministic rerun of a sample of adversarial cases.
    determinism_checked = 0
    sample = cases[:100]
    if sample:
        requests = [request_for_case(case) for case in sample]
        first = run_cli(cli, requests)
        second = run_cli(cli, requests)
        determinism_checked = len(sample)
        if first != second:
            framing_failures.append({"check": "determinism_rerun", "kind": "nondeterministic"})

    failures.extend({"suite": "adversarial_framing", **item} for item in framing_failures)
    summary = {
        "cases": len(cases),
        "passed": len(cases) - len(mismatches),
        "failed": len(mismatches),
        "categories": counts,
        "framing_checks": framing_checks,
        "framing_passed": framing_checks - len(framing_failures),
        "framing_failed": len(framing_failures),
        "determinism_rerun_cases": determinism_checked,
    }
    return summary, failures


def _truncate_mismatches(mismatches: list[dict]) -> tuple[list[dict], bool]:
    if len(mismatches) <= MISMATCH_LIMIT:
        return mismatches, False
    return mismatches[:MISMATCH_LIMIT], True


def main() -> int:
    print("binascii Phase 3: validating toolchain", flush=True)
    versions = validate_toolchain()
    print(
        f"oracle=CPython {versions['oracle']} mojo={versions['mojo']}",
        flush=True,
    )

    import tempfile

    all_mismatches: list[dict] = []
    suites: dict[str, dict] = {}

    with tempfile.TemporaryDirectory(prefix="pyromojo-binascii-phase3-") as temp:
        cli = build_cli(Path(temp) / "binascii_cli")
        print("built private Mojo CLI", flush=True)

        print("running golden corpus", flush=True)
        golden_summary, golden_mismatches = run_golden(cli)
        suites["golden"] = golden_summary
        all_mismatches.extend(golden_mismatches)
        print(
            f"  golden: {golden_summary['passed']}/{golden_summary['cases']} passed",
            flush=True,
        )

        print("running golden drift check", flush=True)
        drift_summary, drift_mismatches = run_golden_drift()
        suites["golden_drift"] = drift_summary
        all_mismatches.extend(drift_mismatches)
        print(
            f"  drift: {drift_summary['matching_files']}/{drift_summary['files']} match",
            flush=True,
        )

        print("running curated live differential", flush=True)
        differential_summary, differential_mismatches = run_curated_differential(cli)
        suites["differential"] = differential_summary
        all_mismatches.extend(differential_mismatches)
        print(
            f"  differential: {differential_summary['passed']}/"
            f"{differential_summary['cases']} passed",
            flush=True,
        )

        print("running exhaustive single-byte coverage", flush=True)
        single_summary, single_mismatches = run_exhaustive_single_byte(cli)
        suites["exhaustive_single_byte"] = single_summary
        all_mismatches.extend(single_mismatches)
        print(
            f"  single-byte: {single_summary['passed']}/{single_summary['cases']} passed",
            flush=True,
        )

        print("running exhaustive two-byte coverage", flush=True)
        pair_summary, pair_mismatches = run_exhaustive_two_byte(cli)
        suites["exhaustive_two_byte"] = pair_summary
        all_mismatches.extend(pair_mismatches)
        print(
            f"  two-byte: {pair_summary['passed']}/{pair_summary['cases']} passed",
            flush=True,
        )

        print("running three-byte partition coverage", flush=True)
        triple_summary, triple_mismatches = run_three_byte_partition(cli)
        suites["three_byte_partition"] = triple_summary
        all_mismatches.extend(triple_mismatches)
        print(
            f"  three-byte partition: {triple_summary['passed']}/{triple_summary['cases']} passed",
            flush=True,
        )

        print("running randomized differential suite", flush=True)
        random_summary, random_mismatches = run_randomized(cli)
        suites["randomized"] = random_summary
        all_mismatches.extend(random_mismatches)
        print(
            f"  randomized: {random_summary['passed']}/{random_summary['cases']} passed",
            flush=True,
        )

        print("running metamorphic suite", flush=True)
        meta_summary, meta_failures = run_metamorphic(cli)
        suites["metamorphic"] = meta_summary
        all_mismatches.extend({"suite": "metamorphic", **item} for item in meta_failures)
        print(
            f"  metamorphic: {meta_summary['passed']}/{meta_summary['assertions']} assertions",
            flush=True,
        )

        print("running adversarial suite", flush=True)
        adversarial_summary, adversarial_failures = run_adversarial(cli)
        suites["adversarial"] = adversarial_summary
        all_mismatches.extend(adversarial_failures)
        print(
            f"  adversarial: {adversarial_summary['passed']}/"
            f"{adversarial_summary['cases']} cases, "
            f"framing {adversarial_summary['framing_passed']}/"
            f"{adversarial_summary['framing_checks']}",
            flush=True,
        )

    driver_version = sys.version.split()[0]
    report = {
        "schema_version": PHASE3_SCHEMA_VERSION,
        "suite_version": PHASE3_SUITE_VERSION,
        "environment": {
            "oracle": {
                "implementation": "cpython",
                "version": versions["oracle"],
                "executable": "/usr/bin/python3.12",
            },
            "mojo": {
                "version": versions["mojo"],
                "executable": ".pixi/envs/default/bin/mojo",
            },
            "driver": {
                "python_version": driver_version,
                "executable": ".venv/bin/python",
            },
            "pixi_available": shutil.which("pixi") is not None,
        },
        "suites": suites,
        "mismatch_count": len(all_mismatches),
        "mismatches": all_mismatches,
        "mismatches_truncated": False,
    }
    displayed, truncated = _truncate_mismatches(all_mismatches)
    report["mismatches"] = displayed
    report["mismatches_truncated"] = truncated
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (REPORTS_DIR / "phase3_results.json").write_text(canonical_json(report), encoding="utf-8")
    print(f"mismatches: {len(all_mismatches)}", flush=True)
    print(f"report: {(REPORTS_DIR / 'phase3_results.json').relative_to(ROOT)}", flush=True)
    if all_mismatches:
        for item in all_mismatches[:10]:
            print(f"  mismatch: {json.dumps(item, sort_keys=True)[:400]}", flush=True)
        return 1
    print("binascii Phase 3: all suites passed", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
