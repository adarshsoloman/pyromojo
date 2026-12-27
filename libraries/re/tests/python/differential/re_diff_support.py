"""Driver-side differential support for mojo_re Phase 3.

This module runs under the driver Python (.venv/bin/python, 3.13) and invokes:
- the pinned Mojo compiler to build the private test CLI;
- the compiled CLI with binary-framed requests;
- /usr/bin/python3.12 for all CPython regex behavior.

It never imports `re` to determine expected regex behavior.
"""

from __future__ import annotations

import json
import os
import struct
import subprocess
import tempfile
from collections.abc import Iterable
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[7]
# Resolve repository root robustly from this file:
# libraries/re/tests/python/differential/re_diff_support.py
for candidate in [Path.cwd(), *Path(__file__).resolve().parents]:
    if (candidate / "libraries/re/mojo/mojo_re").is_dir():
        ROOT = candidate
        break

MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
CLI_SOURCE = ROOT / "libraries/re/tests/python/cli/re_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/re/mojo"
EXPECTED_MOJO_VERSION = "Mojo 1.2.0 (2016d0cd)"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
EXPECTED_ORACLE_VERSION = "3.12.3"
ORACLE_CLI = ROOT / "libraries/re/tests/python/differential/oracle_cli.py"

STATUS_OK = 0
STATUS_ERROR = 1

# CLI opcodes (must match tests/python/cli/re_cli.mojo).
OP_SEARCH = 1
OP_MATCH = 2
OP_FULLMATCH = 3
OP_FINDALL = 4
OP_FINDITER = 5
OP_SPLIT = 6
OP_SUB = 7
OP_SUBN = 8
OP_ESCAPE = 9
OP_COMPILE = 10
OP_EXPAND = 11
OP_GROUP_NAMED = 12
OP_GROUP_INDEX = 13
OP_SEARCH_TOP = 14
OP_MATCH_PREFIX_TOP = 15
OP_FULLMATCH_TOP = 16
OP_FINDALL_TOP = 17
OP_FINDITER_TOP = 18
OP_SPLIT_TOP = 19
OP_SUB_TOP = 20
OP_SUBN_TOP = 21
OP_BUDGET_SEARCH = 22
OP_OUTPUT_GUARD = 23

FLAG_IGNORECASE = 2
FLAG_MULTILINE = 8
FLAG_DOTALL = 16
FLAG_VERBOSE = 64
FLAG_ASCII = 256

MAX_FRAME_BYTES = 64 * 1024 * 1024


def _enc_string(value: str) -> bytes:
    raw = value.encode("utf-8")
    return struct.pack(">I", len(raw)) + raw


def encode_request(
    op: int,
    pattern: str = "",
    *,
    flags: int = 0,
    string: str = "",
    arg1: int = 0,
    arg2: int = -1,
    repl: str = "",
) -> bytes:
    body = (
        bytes([op])
        + _enc_string(pattern)
        + struct.pack(">q", flags)
        + _enc_string(string)
        + struct.pack(">q", arg1)
        + struct.pack(">q", arg2)
        + _enc_string(repl)
    )
    if len(body) > MAX_FRAME_BYTES:
        raise ValueError("differential request exceeds frame limit")
    return struct.pack(">I", len(body)) + body


def op_for_case(case: dict[str, Any]) -> int:
    operation = case["operation"]
    api = case.get("api", "pattern")
    mapping = {
        ("search", "pattern"): OP_SEARCH,
        ("search", "top_level"): OP_SEARCH_TOP,
        ("match", "pattern"): OP_MATCH,
        ("match_prefix", "top_level"): OP_MATCH_PREFIX_TOP,
        ("fullmatch", "pattern"): OP_FULLMATCH,
        ("fullmatch", "top_level"): OP_FULLMATCH_TOP,
        ("findall", "pattern"): OP_FINDALL,
        ("findall", "top_level"): OP_FINDALL_TOP,
        ("finditer", "pattern"): OP_FINDITER,
        ("finditer", "top_level"): OP_FINDITER_TOP,
        ("split", "pattern"): OP_SPLIT,
        ("split", "top_level"): OP_SPLIT_TOP,
        ("sub", "pattern"): OP_SUB,
        ("sub", "top_level"): OP_SUB_TOP,
        ("subn", "pattern"): OP_SUBN,
        ("subn", "top_level"): OP_SUBN_TOP,
        ("escape", "top_level"): OP_ESCAPE,
        ("escape", "pattern"): OP_ESCAPE,
        ("compile", "pattern"): OP_COMPILE,
        ("compile", "top_level"): OP_COMPILE,
        ("expand", "pattern"): OP_EXPAND,
        ("group_named", "pattern"): OP_GROUP_NAMED,
        ("group_index", "pattern"): OP_GROUP_INDEX,
    }
    try:
        return mapping[(operation, api)]
    except KeyError as exc:
        raise ValueError(f"unsupported operation/api: {operation}/{api}") from exc


def encode_case(case: dict[str, Any]) -> bytes:
    op = op_for_case(case)
    operation = case["operation"]
    api = case.get("api", "pattern")
    arg1 = int(case.get("pos", 0))
    arg2 = int(case.get("endpos", -1))
    if operation in {"split"}:
        arg1 = int(case.get("maxsplit", 0))
        arg2 = -1
    elif operation in {"sub", "subn"}:
        arg1 = int(case.get("count", 0))
        arg2 = -1
    elif operation == "group_index":
        arg1 = int(case.get("group_index", 1))
        arg2 = -1
    elif api == "top_level":
        arg1 = (
            int(case.get("maxsplit", 0))
            if operation == "split"
            else int(case.get("count", 0))
            if operation in {"sub", "subn"}
            else 0
        )
        arg2 = -1
    return encode_request(
        op,
        case.get("pattern", ""),
        flags=int(case.get("flags", 0)),
        string=case.get("string", ""),
        arg1=arg1,
        arg2=arg2,
        repl=case.get("repl", ""),
    )


def encode_budget_case(case: dict[str, Any]) -> bytes:
    """Encode an adversarial step-budget request (budget in arg1)."""
    return encode_request(
        OP_BUDGET_SEARCH,
        case.get("pattern", ""),
        flags=int(case.get("flags", 0)),
        string=case.get("string", ""),
        arg1=int(case.get("budget", 100)),
        arg2=int(case.get("endpos", -1)),
        repl="",
    )


def parse_responses(data: bytes) -> list[tuple[int, str]]:
    responses: list[tuple[int, str]] = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 4:
            raise AssertionError(f"truncated response frame header at {offset}")
        length = struct.unpack_from(">I", data, offset)[0]
        offset += 4
        if length < 5:
            raise AssertionError(f"response frame too short: {length}")
        if len(data) - offset < length:
            raise AssertionError(
                f"truncated response body: need {length}, have {len(data) - offset}"
            )
        body = data[offset : offset + length]
        offset += length
        status = body[0]
        payload_length = struct.unpack_from(">I", body, 1)[0]
        if payload_length != len(body) - 5:
            raise AssertionError(f"bad payload length {payload_length} for body {len(body)}")
        responses.append((status, body[5:].decode("utf-8")))
    if offset != len(data):
        raise AssertionError(f"trailing response bytes: {len(data) - offset}")
    return responses


def mojo_environment() -> dict[str, str]:
    if not MOJO.is_file():
        raise AssertionError(f"pinned Mojo compiler missing: {MOJO}")
    if not MODULAR_HOME.is_dir():
        raise AssertionError(f"pinned MODULAR_HOME missing: {MODULAR_HOME}")
    environment = os.environ.copy()
    environment["MODULAR_HOME"] = str(MODULAR_HOME)
    return environment


def check_pinned_toolchain() -> str:
    probe = subprocess.run(
        [str(MOJO), "--version"],
        capture_output=True,
        text=True,
        timeout=30,
        env=mojo_environment(),
    )
    version = (probe.stdout + probe.stderr).strip()
    if probe.returncode != 0 or version != EXPECTED_MOJO_VERSION:
        raise AssertionError(f"need pinned {EXPECTED_MOJO_VERSION} at {MOJO}; got {version!r}")
    return version


def check_oracle_python() -> str:
    probe = subprocess.run(
        [
            str(ORACLE_PYTHON),
            "-c",
            "import sys; print('.'.join(map(str, sys.version_info[:3])))",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    version = probe.stdout.strip()
    if probe.returncode != 0 or version != EXPECTED_ORACLE_VERSION:
        raise AssertionError(
            f"need CPython {EXPECTED_ORACLE_VERSION} at {ORACLE_PYTHON}; got {version!r}"
        )
    return version


def build_cli(output: Path) -> Path:
    check_pinned_toolchain()
    result = subprocess.run(
        [
            str(MOJO),
            "build",
            str(CLI_SOURCE),
            "-I",
            str(PACKAGE_INCLUDE),
            "-o",
            str(output),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=600,
        env=mojo_environment(),
    )
    if result.returncode != 0:
        raise AssertionError(
            "failed to build re differential CLI\n"
            f"exit: {result.returncode}\nstdout:\n{result.stdout[-4000:]}\n"
            f"stderr:\n{result.stderr[-4000:]}"
        )
    if result.stderr.strip():
        raise AssertionError(f"re CLI build produced stderr:\n{result.stderr[-4000:]}")
    if not output.is_file():
        raise AssertionError(f"re CLI binary missing after build: {output}")
    return output


def run_mojo_batch(binary: Path, frames: Iterable[bytes]) -> list[tuple[int, str]]:
    payload = b"".join(frames)
    result = subprocess.run(
        [str(binary)],
        input=payload,
        capture_output=True,
        timeout=180,
        env=mojo_environment(),
    )
    if result.returncode != 0:
        raise AssertionError(
            f"re CLI exited {result.returncode}\n"
            f"stderr:\n{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    if result.stderr:
        raise AssertionError(
            f"re CLI wrote stderr:\n{result.stderr.decode('utf-8', 'replace')[-4000:]}"
        )
    return parse_responses(result.stdout)


def run_mojo_cases(binary: Path, cases: list[dict[str, Any]]) -> list[tuple[int, str]]:
    return run_mojo_batch(binary, [encode_case(case) for case in cases])


def run_oracle_cases(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    check_oracle_python()
    with tempfile.TemporaryDirectory(prefix="mojo-re-oracle-") as temp:
        in_path = Path(temp) / "cases.jsonl"
        out_path = Path(temp) / "results.jsonl"
        with in_path.open("w", encoding="utf-8", newline="\n") as handle:
            for case in cases:
                handle.write(json.dumps(case, ensure_ascii=False, sort_keys=True) + "\n")
        result = subprocess.run(
            [
                str(ORACLE_PYTHON),
                str(ORACLE_CLI),
                "--input",
                str(in_path),
                "--output",
                str(out_path),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=180,
        )
        if result.returncode != 0:
            raise AssertionError(
                f"oracle runner exited {result.returncode}\n"
                f"stdout:\n{result.stdout[-4000:]}\nstderr:\n{result.stderr[-4000:]}"
            )
        if result.stderr.strip():
            raise AssertionError(f"oracle runner wrote stderr:\n{result.stderr[-4000:]}")
        records = []
        with out_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
        if len(records) != len(cases):
            raise AssertionError(f"oracle result count {len(records)} != case count {len(cases)}")
        return records


def parse_mojo_payload(status: int, payload: str) -> dict[str, Any]:
    if status == STATUS_OK:
        return {"ok": True, "value": json.loads(payload), "error": None}
    return {"ok": False, "value": None, "error": payload}


def compare_case(
    case: dict[str, Any],
    mojo_response: tuple[int, str],
    oracle_result: dict[str, Any],
    *,
    expected_error_override: str | None = None,
    expected_error_contains: str | None = None,
) -> dict[str, Any] | None:
    """Return a mismatch record or None when the case matches the contract."""
    status, payload = mojo_response
    mojo = parse_mojo_payload(status, payload)

    if expected_error_override is not None:
        if mojo["ok"]:
            return {
                "id": case.get("id"),
                "reason": "expected_error_but_matched",
                "expected_error": expected_error_override,
                "actual": mojo,
                "case": case,
            }
        if not mojo["error"].startswith(expected_error_override):
            return {
                "id": case.get("id"),
                "reason": "wrong_error_category",
                "expected_error": expected_error_override,
                "actual": mojo,
                "case": case,
            }
        if expected_error_contains and expected_error_contains not in mojo["error"]:
            return {
                "id": case.get("id"),
                "reason": "wrong_error_reason",
                "expected_error_contains": expected_error_contains,
                "actual": mojo,
                "case": case,
            }
        return None

    if oracle_result.get("ok"):
        expected = oracle_result["value"]
        if not mojo["ok"]:
            return {
                "id": case.get("id"),
                "reason": "expected_success_but_error",
                "expected": expected,
                "actual": mojo,
                "case": case,
            }
        if mojo["value"] != expected:
            return {
                "id": case.get("id"),
                "reason": "value_mismatch",
                "expected": expected,
                "actual": mojo["value"],
                "case": case,
            }
        return None

    expected_category = oracle_result.get("category")
    if mojo["ok"]:
        return {
            "id": case.get("id"),
            "reason": "expected_error_but_matched",
            "expected_error": expected_category,
            "oracle_error": {
                "type": oracle_result.get("error_type"),
                "message": oracle_result.get("message"),
            },
            "actual": mojo,
            "case": case,
        }
    if not mojo["error"].startswith(expected_category or "<unknown>"):
        return {
            "id": case.get("id"),
            "reason": "wrong_error_category",
            "expected_error": expected_category,
            "oracle_error": {
                "type": oracle_result.get("error_type"),
                "message": oracle_result.get("message"),
            },
            "actual": mojo,
            "case": case,
        }
    if expected_error_contains and expected_error_contains not in mojo["error"]:
        return {
            "id": case.get("id"),
            "reason": "wrong_error_reason",
            "expected_error_contains": expected_error_contains,
            "actual": mojo,
            "case": case,
        }
    return None


def compare_golden_case(
    case: dict[str, Any], mojo_response: tuple[int, str]
) -> dict[str, Any] | None:
    """Compare a Mojo response against a stored golden expected record."""
    status, payload = mojo_response
    mojo = parse_mojo_payload(status, payload)
    expected_error = case.get("expected_error")
    if expected_error is not None:
        if mojo["ok"]:
            return {
                "id": case.get("id"),
                "reason": "expected_error_but_matched",
                "expected_error": expected_error,
                "actual": mojo,
                "case": case,
            }
        if not mojo["error"].startswith(expected_error):
            return {
                "id": case.get("id"),
                "reason": "wrong_error_category",
                "expected_error": expected_error,
                "actual": mojo,
                "case": case,
            }
        contains = case.get("expected_error_contains")
        if contains and contains not in mojo["error"]:
            return {
                "id": case.get("id"),
                "reason": "wrong_error_reason",
                "expected_error_contains": contains,
                "actual": mojo,
                "case": case,
            }
        return None
    expected = case.get("expected")
    if not mojo["ok"]:
        return {
            "id": case.get("id"),
            "reason": "expected_success_but_error",
            "expected": expected,
            "actual": mojo,
            "case": case,
        }
    if mojo["value"] != expected:
        return {
            "id": case.get("id"),
            "reason": "value_mismatch",
            "expected": expected,
            "actual": mojo["value"],
            "case": case,
        }
    return None


def compare_cases(
    binary: Path,
    cases: list[dict[str, Any]],
    *,
    oracle_results: list[dict[str, Any]] | None = None,
) -> tuple[int, list[dict[str, Any]]]:
    """Compare a batch of cases against CPython 3.12.3.

    Cases with `expected_error_override` are checked against the documented
    Mojo rejection contract; others are compared against live CPython results.
    Returns (case_count, mismatches).
    """
    mojo_responses = run_mojo_cases(binary, cases)
    needs_oracle = [case for case in cases if case.get("expected_error_override") is None]
    if oracle_results is None:
        oracle_results = run_oracle_cases(needs_oracle)
    oracle_by_id = {record["id"]: record for record in oracle_results}
    mismatches: list[dict[str, Any]] = []
    for case, response in zip(cases, mojo_responses, strict=True):
        if case.get("expected_error_override") is not None:
            oracle_result = {
                "id": case.get("id"),
                "ok": False,
                "value": None,
                "error_type": None,
                "message": None,
                "category": case["expected_error_override"],
            }
        else:
            oracle_result = oracle_by_id[case["id"]]
        mismatch = compare_case(
            case,
            response,
            oracle_result,
            expected_error_override=case.get("expected_error_override"),
            expected_error_contains=case.get("expected_error_contains"),
        )
        if mismatch is not None:
            mismatches.append(mismatch)
    return len(cases), mismatches
