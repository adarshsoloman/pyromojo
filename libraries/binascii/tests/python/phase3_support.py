"""Shared helpers for Phase 3 CPython differential testing of mojo_binascii."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

from smoke_support import (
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
    OP_HEXLIFY,
    OP_UNHEXLIFY,
    ORACLE_PYTHON,
    ROOT,
    STATUS_ERROR,
    STATUS_OK,
    check_oracle_python,
    check_pinned_toolchain,
    encode_request,
    parse_responses,
    run_cli,
)

ORACLE_SCRIPT = ROOT / "libraries/binascii/tests/python/oracle_cli.py"
GOLDEN_DIR = ROOT / "libraries/binascii/tests/python/golden"
REPORTS_DIR = ROOT / "libraries/binascii/tests/python/reports"
PHASE3_SCHEMA_VERSION = 1
PHASE3_SUITE_VERSION = "1"

OP_NAMES = {
    "a2b_uu": OP_A2B_UU,
    "b2a_uu": OP_B2A_UU,
    "a2b_base64": OP_A2B_BASE64,
    "b2a_base64": OP_B2A_BASE64,
    "a2b_qp": OP_A2B_QP,
    "b2a_qp": OP_B2A_QP,
    "a2b_hex": OP_A2B_HEX,
    "b2a_hex": OP_B2A_HEX,
    "hexlify": OP_HEXLIFY,
    "unhexlify": OP_UNHEXLIFY,
    "crc32": OP_CRC32,
    "crc_hqx": OP_CRC_HQX,
}

CHECKSUM_OPS = frozenset({OP_CRC32, OP_CRC_HQX})

CPYTHON_ERROR_CATEGORIES = {
    "Odd-length string": "length",
    "Non-hexadecimal digit found": "alphabet",
    "Illegal char": "alphabet",
    "Trailing garbage": "length",
    "At most 45 bytes at once": "length",
    "Incorrect padding": "padding",
    "Leading padding not allowed": "padding",
    "Discontinuous padding not allowed": "padding",
    "Excess data after padding": "padding",
    "Only base64 data is allowed": "alphabet",
}

_BASE64_LENGTH_RE = re.compile(
    r"Invalid base64-encoded string: number of data characters \((\d+)\) "
    r"cannot be 1 more than a multiple of 4"
)


def require_oracle_script() -> Path:
    if not ORACLE_SCRIPT.is_file():
        raise AssertionError(f"oracle script missing: {ORACLE_SCRIPT}")
    return ORACLE_SCRIPT


def run_oracle(requests: list[bytes], *, timeout: int = 600) -> list[tuple[int, bytes]]:
    """Run the pinned CPython 3.12.3 oracle on framed requests."""
    check_oracle_python()
    require_oracle_script()
    result = subprocess.run(
        [str(ORACLE_PYTHON), str(ORACLE_SCRIPT)],
        input=b"".join(requests),
        capture_output=True,
        timeout=timeout,
        cwd=ROOT,
    )
    if result.returncode != 0:
        raise AssertionError(
            f"oracle failed with exit {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')}"
        )
    return parse_responses(result.stdout)


def request_for_case(case: dict) -> bytes:
    return encode_request(
        OP_NAMES[case["op"]],
        bytes.fromhex(case["data_hex"]),
        flags=case["flags"],
        option1=case["option1"],
        option2=case["option2"],
    )


def classify_cpython_error(payload: bytes) -> tuple[str, str]:
    text = payload.decode("utf-8", "replace")
    if text.startswith("Error: "):
        message = text[len("Error: ") :]
        if _BASE64_LENGTH_RE.fullmatch(message):
            return "length", text
        if message in CPYTHON_ERROR_CATEGORIES:
            return CPYTHON_ERROR_CATEGORIES[message], text
    if text.startswith("OverflowError: "):
        return "overflow", text
    return "other", text


def mojo_error_category(payload: bytes) -> str:
    text = payload.decode("utf-8", "replace")
    category = text.split(":", 1)[0]
    if category in {"alphabet", "padding", "length", "overflow", "size", "buffer"}:
        return category
    return "other"


def detail_mismatch(oracle_payload: bytes, mojo_payload: bytes) -> dict | None:
    """Compare tracked diagnostics CPython embeds in Base64 length errors."""
    oracle_text = oracle_payload.decode("utf-8", "replace")
    match = _BASE64_LENGTH_RE.search(oracle_text)
    if match is None:
        return None
    count = match.group(1)
    mojo_text = mojo_payload.decode("utf-8", "replace")
    if f"({count})" not in mojo_text:
        return {"oracle_data_count": count, "mojo_message": mojo_text}
    return None


def compare_pair(
    oracle_response: tuple[int, bytes],
    mojo_response: tuple[int, bytes],
) -> dict | None:
    """Return a mismatch record or None when responses are compatible."""
    oracle_status, oracle_payload = oracle_response
    mojo_status, mojo_payload = mojo_response
    if oracle_status == STATUS_OK and mojo_status == STATUS_OK:
        if oracle_payload == mojo_payload:
            return None
        return {
            "kind": "output_mismatch",
            "oracle_output_hex": oracle_payload.hex(),
            "mojo_output_hex": mojo_payload.hex(),
        }
    if oracle_status == STATUS_ERROR and mojo_status == STATUS_ERROR:
        oracle_category, oracle_text = classify_cpython_error(oracle_payload)
        mojo_category = mojo_error_category(mojo_payload)
        if oracle_category == "other":
            return {
                "kind": "unmapped_oracle_error",
                "oracle_error": oracle_text,
                "mojo_error": mojo_payload.decode("utf-8", "replace"),
            }
        if oracle_category != mojo_category:
            return {
                "kind": "error_category_mismatch",
                "oracle_category": oracle_category,
                "mojo_category": mojo_category,
                "oracle_error": oracle_text,
                "mojo_error": mojo_payload.decode("utf-8", "replace"),
            }
        detail = detail_mismatch(oracle_payload, mojo_payload)
        if detail is not None:
            return {"kind": "error_detail_mismatch", **detail}
        return None
    return {
        "kind": "accept_reject_mismatch",
        "oracle_status": oracle_status,
        "mojo_status": mojo_status,
        "oracle_payload_hex": oracle_payload.hex(),
        "mojo_payload_hex": mojo_payload.hex(),
    }


def compare_batches(
    cli: Path,
    cases: list[dict],
    *,
    oracle_responses: list[tuple[int, bytes]] | None = None,
    timeout: int = 600,
) -> tuple[int, list[dict]]:
    """Run cases through both implementations and compare exact results."""
    requests = [request_for_case(case) for case in cases]
    mojo_responses = run_cli(cli, requests)
    if oracle_responses is None:
        oracle_responses = run_oracle(requests, timeout=timeout)
    if not (len(requests) == len(mojo_responses) == len(oracle_responses)):
        raise AssertionError(
            "response count mismatch: "
            f"requests={len(requests)} mojo={len(mojo_responses)} "
            f"oracle={len(oracle_responses)}"
        )
    mismatches: list[dict] = []
    for case, oracle_response, mojo_response in zip(
        cases, oracle_responses, mojo_responses, strict=True
    ):
        mismatch = compare_pair(oracle_response, mojo_response)
        if mismatch is not None:
            mismatches.append({"case": case, "mismatch": mismatch})
    return len(cases), mismatches


def expected_from_oracle(
    case: dict,
    response: tuple[int, bytes],
) -> dict:
    status, payload = response
    if status == STATUS_OK:
        if OP_NAMES[case["op"]] in CHECKSUM_OPS:
            return {"ok": True, "value": int.from_bytes(payload, "big")}
        return {"ok": True, "output_hex": payload.hex()}
    category, text = classify_cpython_error(payload)
    if category == "other":
        raise AssertionError(f"unmapped oracle error for {case['id']}: {text!r}")
    return {"ok": False, "error_category": category, "cpython_error": text}


def check_mojo_response(case: dict, response: tuple[int, bytes]) -> dict | None:
    expected = case["expected"]
    status, payload = response
    if expected["ok"]:
        if status != STATUS_OK:
            return {
                "kind": "expected_success_got_error",
                "mojo_error": payload.decode("utf-8", "replace"),
            }
        if "value" in expected:
            if len(payload) != 4:
                return {"kind": "bad_int_payload", "mojo_output_hex": payload.hex()}
            actual = int.from_bytes(payload, "big")
            if actual != expected["value"]:
                return {"kind": "output_mismatch", "expected": expected["value"], "actual": actual}
            return None
        actual = payload.hex()
        if actual != expected["output_hex"]:
            return {
                "kind": "output_mismatch",
                "expected_output_hex": expected["output_hex"],
                "mojo_output_hex": actual,
            }
        return None
    if status != STATUS_ERROR:
        return {"kind": "expected_error_got_success", "mojo_output_hex": payload.hex()}
    category = mojo_error_category(payload)
    if category != expected["error_category"]:
        return {
            "kind": "error_category_mismatch",
            "expected_category": expected["error_category"],
            "mojo_category": category,
            "mojo_error": payload.decode("utf-8", "replace"),
        }
    return None


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(obj: object) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, indent=2) + "\n"


def validate_toolchain() -> dict[str, str]:
    mojo_version = check_pinned_toolchain()
    oracle_version = check_oracle_python()
    return {"mojo": mojo_version, "oracle": oracle_version}
