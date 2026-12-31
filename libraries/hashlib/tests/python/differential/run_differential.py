"""Run Phase 3 CPython 3.12.3 differential tests for mojo_hashlib."""

from __future__ import annotations

import argparse
import base64
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
MOJO = ROOT / ".pixi/envs/default/bin/mojo"
MODULAR_HOME = ROOT / ".pixi/envs/default/share/max"
CLI_SOURCE = ROOT / "libraries/hashlib/tests/python/cli/hashlib_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/hashlib/mojo"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
ORACLE_DRIVER = Path(__file__).resolve().with_name("oracle_driver.py")
EXPECTED_MOJO = "Mojo 1.2.0 (2016d0cd)"
EXPECTED_ORACLE = "3.12.3"
DEFAULT_OUTPUT = Path(__file__).resolve().with_name("results.json")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cases as case_module  # noqa: E402
import protocol  # noqa: E402


def environment() -> dict[str, str]:
    env = os.environ.copy()
    env["MODULAR_HOME"] = str(MODULAR_HOME)
    return env


def check_toolchain(env: dict[str, str]) -> dict[str, str]:
    if not MOJO.is_file():
        raise SystemExit(f"pinned Mojo missing: {MOJO}")
    if not MODULAR_HOME.is_dir():
        raise SystemExit(f"pinned MODULAR_HOME missing: {MODULAR_HOME}")
    mojo_probe = subprocess.run(
        [str(MOJO), "--version"],
        capture_output=True,
        text=True,
        env=env,
        timeout=30,
    )
    mojo_version = (mojo_probe.stdout + mojo_probe.stderr).strip()
    if mojo_probe.returncode != 0 or mojo_version != EXPECTED_MOJO:
        raise SystemExit(f"need {EXPECTED_MOJO}, got {mojo_version!r}")

    if not ORACLE_PYTHON.is_file():
        raise SystemExit(f"CPython 3.12 oracle missing: {ORACLE_PYTHON}")
    oracle_probe = subprocess.run(
        [
            str(ORACLE_PYTHON),
            "-c",
            (
                "import platform, ssl, sys; "
                "print('.'.join(map(str, sys.version_info[:3]))); "
                "print(ssl.OPENSSL_VERSION)"
            ),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    lines = oracle_probe.stdout.strip().splitlines()
    oracle_version = lines[0] if lines else ""
    openssl_version = lines[1] if len(lines) > 1 else "unknown"
    if oracle_probe.returncode != 0 or oracle_version != EXPECTED_ORACLE:
        raise SystemExit(f"need CPython {EXPECTED_ORACLE}, got {oracle_version!r}")
    return {
        "mojo_version": mojo_version,
        "oracle_cpython": oracle_version,
        "oracle_openssl": openssl_version,
        "python_driver": f"{platform.python_implementation()} {platform.python_version()}",
    }


def build_cli(output: Path, env: dict[str, str]) -> Path:
    output.parent.mkdir(parents=True, exist_ok=True)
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
        env=env,
        text=True,
        capture_output=True,
        timeout=600,
    )
    if result.returncode != 0:
        raise SystemExit(f"failed to build hashlib test CLI:\n{result.stdout}\n{result.stderr}")
    return output


def batches(
    items: list[case_module.Case],
    *,
    max_cases: int = 64,
    max_bytes: int = 4 * 1024 * 1024,
):
    current: list[case_module.Case] = []
    current_bytes = 0
    for item in items:
        size = len(item.request)
        if current and (len(current) >= max_cases or current_bytes + size > max_bytes):
            yield current
            current = []
            current_bytes = 0
        current.append(item)
        current_bytes += size
    if current:
        yield current


def run_requests(
    command: list[str],
    requests: list[bytes],
    *,
    env: dict[str, str] | None = None,
) -> list[tuple[int, bytes]]:
    payload = b"".join(requests)
    result = subprocess.run(
        command,
        input=payload,
        capture_output=True,
        cwd=ROOT,
        env=env,
        timeout=600,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"driver failed with exit {result.returncode}: "
            f"{result.stderr.decode('utf-8', 'replace')}"
        )
    responses = protocol.parse_responses(result.stdout)
    if len(responses) != len(requests):
        raise RuntimeError(f"expected {len(requests)} responses, got {len(responses)}")
    return responses


def request_opcode(request: bytes) -> int:
    return request[4]


def validate_equal_payload(case: case_module.Case, payload: bytes) -> None:
    opcode = request_opcode(case.request)
    if opcode in (
        protocol.OP_GENERIC_ONESHOT,
        protocol.OP_GENERIC_INCREMENTAL,
    ):
        raw, hex_text = protocol.decode_digest_pair(payload)
        if raw.hex() != hex_text:
            raise AssertionError("digest bytes and hexdigest disagree")
    elif opcode == protocol.OP_METADATA:
        name, digest_size, block_size = protocol.decode_metadata(payload)
        if not name or digest_size < 0 or block_size < 0:
            raise AssertionError("invalid metadata payload")
    elif opcode == protocol.OP_COPY_BRANCH:
        pairs = protocol.decode_digest_sequence(payload, 2)
        for raw, hex_text in pairs:
            if raw.hex() != hex_text:
                raise AssertionError("copy digest bytes and hexdigest disagree")
    elif opcode == protocol.OP_ALGORITHMS:
        protocol.decode_algorithm_list(payload)


def mismatch_record(
    case: case_module.Case,
    cpython_response: tuple[int, bytes],
    mojo_response: tuple[int, bytes],
    reason: str,
) -> dict[str, object]:
    cpython_status, cpython_payload = cpython_response
    mojo_status, mojo_payload = mojo_response
    record: dict[str, object] = {
        "id": case.id,
        "group": case.group,
        "algorithm": case.algorithm,
        "description": case.description,
        "comparison": case.comparison,
        "metadata": case.metadata,
        "reason": reason,
        "request_b64": base64.b64encode(case.request).decode("ascii"),
        "cpython_status": cpython_status,
        "mojo_status": mojo_status,
    }
    if cpython_status == protocol.STATUS_ERROR:
        record["cpython_error"] = protocol.decode_oracle_error(cpython_payload)
    else:
        record["cpython_payload_hex"] = cpython_payload.hex()
    if mojo_status == protocol.STATUS_ERROR:
        record["mojo_error"] = protocol.decode_mojo_error(mojo_payload)
    else:
        record["mojo_payload_hex"] = mojo_payload.hex()
    return record


def evaluate_case(
    case: case_module.Case,
    cpython_response: tuple[int, bytes],
    mojo_response: tuple[int, bytes],
) -> tuple[str, dict[str, object]]:
    cpython_status, cpython_payload = cpython_response
    mojo_status, mojo_payload = mojo_response

    if case.comparison == "equal":
        if cpython_status != protocol.STATUS_OK or mojo_status != protocol.STATUS_OK:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    "expected both implementations to succeed",
                ),
            )
        if cpython_payload != mojo_payload:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    "successful payloads differ",
                ),
            )
        try:
            validate_equal_payload(case, cpython_payload)
        except AssertionError as exc:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    f"invalid response payload: {exc}",
                ),
            )
        return "passed", {}

    if case.comparison == "error":
        if cpython_status == protocol.STATUS_OK or mojo_status == protocol.STATUS_OK:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    "expected both implementations to return an error",
                ),
            )
        oracle_error = protocol.decode_oracle_error(cpython_payload)
        cpython_type = str(oracle_error.get("type", "Unknown"))
        mojo_error = protocol.decode_mojo_error(mojo_payload)
        allowed_types = tuple(case.expected.get("cpython_types", ()))
        mojo_prefix = str(case.expected.get("mojo_prefix", ""))
        if cpython_type not in allowed_types or not mojo_error.startswith(mojo_prefix):
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    (
                        f"error mapping mismatch: cpython={cpython_type}, "
                        f"mojo={mojo_error!r}, expected prefix={mojo_prefix!r}"
                    ),
                ),
            )
        return "passed", {
            "cpython_error_type": cpython_type,
            "mojo_error": mojo_error,
        }

    if case.comparison == "deviation":
        expected = case.expected
        cpython_should_ok = bool(expected.get("cpython_ok", True))
        if cpython_should_ok and cpython_status == protocol.STATUS_ERROR:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    "expected CPython to accept the documented deviation case",
                ),
            )
        if mojo_status != protocol.STATUS_ERROR:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    "expected Mojo to reject the documented deviation case",
                ),
            )
        mojo_error = protocol.decode_mojo_error(mojo_payload)
        prefix = str(expected.get("mojo_prefix", ""))
        if not mojo_error.startswith(prefix):
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    f"expected Mojo error prefix {prefix!r}, got {mojo_error!r}",
                ),
            )
        return "expected_deviation", {
            "reason": expected.get("reason", ""),
            "cpython_status": cpython_status,
            "mojo_error": mojo_error,
        }

    if case.comparison == "algorithms_available":
        if cpython_status != protocol.STATUS_OK or mojo_status != protocol.STATUS_OK:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    "expected both implementations to return algorithm lists",
                ),
            )
        cpython_names = set(protocol.decode_algorithm_list(cpython_payload))
        mojo_names = set(protocol.decode_algorithm_list(mojo_payload))
        extra = set(case.expected.get("cpython_extra", ()))
        if cpython_names != mojo_names | extra:
            return (
                "failed",
                mismatch_record(
                    case,
                    cpython_response,
                    mojo_response,
                    "algorithms_available scope deviation did not match documented set",
                ),
            )
        return "expected_deviation", {
            "reason": case.expected.get("reason", ""),
            "cpython_extra": sorted(extra),
        }

    raise AssertionError(f"unknown comparison mode: {case.comparison}")


def run_mojo_guard_checks(cli: Path, env: dict[str, str]) -> list[dict[str, object]]:
    guard_specs = [
        (
            "shake_128_digest_guard",
            "shake_128",
            1,
            1073741825,
            "size: requested digest output exceeds 1073741824 bytes",
        ),
        (
            "shake_128_hex_guard",
            "shake_128",
            1,
            536870913,
            "size: requested digest output exceeds 1073741824 bytes",
        ),
        (
            "shake_256_digest_guard",
            "shake_256",
            1,
            1073741825,
            "size: requested digest output exceeds 1073741824 bytes",
        ),
        (
            "shake_256_hex_guard",
            "shake_256",
            1,
            536870913,
            "size: requested digest output exceeds 1073741824 bytes",
        ),
    ]
    requests: list[bytes] = []
    for _, name, mode, length, _ in guard_specs:
        spec = protocol.encode_spec(kind=protocol.SPEC_NAME, name=name)
        requests.append(
            protocol.encode_generic_hash_request(
                protocol.OP_GENERIC_ONESHOT,
                spec,
                [b"abc"],
                mode=mode,
                length=length,
            )
        )
    responses = run_requests([str(cli)], requests, env=env)
    results: list[dict[str, object]] = []
    for (label, name, mode, length, expected_fragment), (status, payload) in zip(
        guard_specs, responses, strict=True
    ):
        message = protocol.decode_mojo_error(payload) if status != 0 else ""
        passed = status == protocol.STATUS_ERROR and expected_fragment in message
        results.append(
            {
                "id": f"mojo_guard/{label}",
                "algorithm": name,
                "mode": mode,
                "length": length,
                "status": "passed" if passed else "failed",
                "mojo_status": status,
                "mojo_error": message,
                "expected_fragment": expected_fragment,
                "note": (
                    "Mojo-only check; not sent to CPython because CPython may "
                    "attempt a multi-hundred-MiB allocation"
                ),
            }
        )
    return results


def documented_deviations() -> list[dict[str, str]]:
    return [
        {
            "id": "host_only_algorithms",
            "description": (
                "md5-sha1, ripemd160, and sm3 are accepted by host CPython "
                "through OpenSSL but omitted from PyroMojo v0.1.0"
            ),
            "rationale": "approved native scope excludes OpenSSL/host-dependent algorithms",
        },
        {
            "id": "shake_output_limit",
            "description": ("MAX_OUTPUT_BYTES=1073741824 is enforced before SHAKE/hex allocation"),
            "rationale": (
                "logical resource guard; CPython may attempt arbitrarily large allocations"
            ),
        },
        {
            "id": "error_identity",
            "description": (
                "Mojo deterministic Error categories replace Python "
                "ValueError/TypeError/OverflowError/SystemError identities"
            ),
            "rationale": "typed Mojo error model documented in Phase 2",
        },
        {
            "id": "binary_input_types",
            "description": (
                "Only Span[UInt8, _] is accepted; Python str, non-contiguous "
                "memoryview, and Python buffer objects are not representable"
            ),
            "rationale": "typed binary-safe API",
        },
        {
            "id": "blake2_node_offset_unsigned",
            "description": "BLAKE2 node_offset is UInt64; negative values are not representable",
            "rationale": "typed public API; CPython rejects negative node_offset with ValueError",
        },
        {
            "id": "blake2_node_offset_b_overflow",
            "description": "BLAKE2b node_offset above 2^64-1 cannot be represented in UInt64",
            "rationale": "typed public API; CPython rejects larger values with OverflowError",
        },
        {
            "id": "blake2_last_node_bool",
            "description": "BLAKE2 last_node is Bool rather than Python truthiness",
            "rationale": "typed public API",
        },
        {
            "id": "new_blake2_kwargs",
            "description": (
                "Parameterized BLAKE2 uses Blake2bOptions/Blake2sOptions; "
                "new() supports default BLAKE2 parameters only"
            ),
            "rationale": "Mojo has no dynamic **kwargs forwarding",
        },
        {
            "id": "usedforsecurity",
            "description": (
                "usedforsecurity is a typed Bool no-op; no FIPS provider behavior is implemented"
            ),
            "rationale": "non-FIPS host; documented compatibility parameter",
        },
        {
            "id": "excluded_apis",
            "description": "pbkdf2_hmac, scrypt, and file_digest are outside v0.1.0",
            "rationale": "approved Phase 1 exclusions and deferrals",
        },
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="path for machine-readable differential results JSON",
    )
    args = parser.parse_args()

    env = environment()
    toolchain = check_toolchain(env)
    all_cases = case_module.build_cases()
    print(f"hashlib differential: {len(all_cases)} generated cases", flush=True)

    with tempfile.TemporaryDirectory(prefix="pyromojo-hashlib-diff-") as temp:
        cli = build_cli(Path(temp) / "hashlib_cli", env)
        guard_results = run_mojo_guard_checks(cli, env)

        case_records: list[dict[str, object]] = []
        mismatches: list[dict[str, object]] = []
        expected_deviations: list[dict[str, object]] = []
        group_stats: dict[str, dict[str, int]] = {}
        processed = 0

        for batch in batches(all_cases):
            requests = [case.request for case in batch]
            cpython_responses = run_requests(
                [str(ORACLE_PYTHON), str(ORACLE_DRIVER)],
                requests,
            )
            mojo_responses = run_requests([str(cli)], requests, env=env)
            for case, cpython_response, mojo_response in zip(
                batch, cpython_responses, mojo_responses, strict=True
            ):
                outcome, detail = evaluate_case(case, cpython_response, mojo_response)
                stats = group_stats.setdefault(
                    case.group, {"total": 0, "passed": 0, "failed": 0, "expected_deviations": 0}
                )
                stats["total"] += 1
                if outcome == "passed":
                    stats["passed"] += 1
                elif outcome == "expected_deviation":
                    stats["expected_deviations"] += 1
                    expected_deviations.append(
                        {
                            "id": case.id,
                            "group": case.group,
                            "algorithm": case.algorithm,
                            "description": case.description,
                            "metadata": case.metadata,
                            **detail,
                        }
                    )
                else:
                    stats["failed"] += 1
                    mismatch = detail
                    mismatches.append(mismatch)
                    print(f"MISMATCH {case.id}: {mismatch.get('reason')}", flush=True)
                record: dict[str, object] = {
                    "id": case.id,
                    "group": case.group,
                    "algorithm": case.algorithm,
                    "description": case.description,
                    "comparison": case.comparison,
                    "outcome": outcome,
                    "metadata": case.metadata,
                }
                if detail and outcome != "expected_deviation":
                    record["detail"] = detail
                case_records.append(record)
                processed += 1
            print(f"processed {processed}/{len(all_cases)}", flush=True)

    guard_failures = [item for item in guard_results if item["status"] != "passed"]
    summary = {
        "total_cases": len(case_records),
        "passed": sum(1 for item in case_records if item["outcome"] == "passed"),
        "failed": sum(1 for item in case_records if item["outcome"] == "failed"),
        "expected_deviations": sum(
            1 for item in case_records if item["outcome"] == "expected_deviation"
        ),
        "mojo_guard_checks_total": len(guard_results),
        "mojo_guard_checks_passed": len(guard_results) - len(guard_failures),
        "mojo_guard_checks_failed": len(guard_failures),
    }
    document: dict[str, object] = {
        "schema_version": 1,
        "tool": "pyromojo-hashlib-differential",
        "environment": {
            **toolchain,
            "mojo_path": str(MOJO.relative_to(ROOT)),
            "modular_home": str(MODULAR_HOME.relative_to(ROOT)),
            "oracle_executable": str(ORACLE_PYTHON),
            "os": f"{platform.system()} {platform.release()}",
            "machine": platform.machine(),
            "pixi_validation": "unavailable; pixi CLI not found",
        },
        "methodology": {
            "random_seeds": {
                "basic": case_module.BASIC_RANDOM_SEED,
                "incremental": case_module.INCREMENTAL_RANDOM_SEED,
                "blake2": case_module.BLAKE2_RANDOM_SEED,
            },
            "batch_limits": {"max_cases": 64, "max_bytes": 4 * 1024 * 1024},
            "cpython_oracle": "CPython 3.12.3 only; oracle_driver.py rejects other versions",
            "binary_protocol": (
                "length-prefixed binary frames; digest payloads contain raw bytes "
                "plus lowercase hex"
            ),
            "note": (
                "Expected deviations are explicit scope/typed deviations, "
                "not silently accepted mismatches."
            ),
        },
        "summary": summary,
        "groups": dict(sorted(group_stats.items())),
        "cases": case_records,
        "mismatches": mismatches,
        "expected_deviations": expected_deviations,
        "mojo_guard_checks": guard_results,
        "documented_deviations": documented_deviations(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True), flush=True)
    print(f"results written: {args.output}", flush=True)
    if mismatches or guard_failures:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
