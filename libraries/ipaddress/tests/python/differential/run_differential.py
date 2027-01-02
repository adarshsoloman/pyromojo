"""Run the Phase 3 CPython 3.12.3 differential tests for mojo_ipaddress."""

from __future__ import annotations

import argparse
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
CLI_SOURCE = ROOT / "libraries/ipaddress/tests/python/cli/ipaddress_cli.mojo"
PACKAGE_INCLUDE = ROOT / "libraries/ipaddress/mojo"
ORACLE_PYTHON = Path("/usr/bin/python3.12")
ORACLE_DRIVER = Path(__file__).resolve().with_name("oracle_driver.py")
EXPECTED_MOJO = "Mojo 1.2.0 (2016d0cd)"
EXPECTED_ORACLE = "3.12.3"
DEFAULT_OUTPUT = Path(__file__).resolve().with_name("results.json")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cases as case_module  # noqa: E402
import normalize  # noqa: E402
import protocol  # noqa: E402

BATCH_SIZE = 150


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
            "import sys; print('.'.join(map(str, sys.version_info[:3])))",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    oracle_version = oracle_probe.stdout.strip()
    if oracle_probe.returncode != 0 or oracle_version != EXPECTED_ORACLE:
        raise SystemExit(f"need CPython {EXPECTED_ORACLE}, got {oracle_version!r}")
    return {
        "mojo_version": mojo_version,
        "oracle_cpython": oracle_version,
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
        raise SystemExit(f"failed to build ipaddress test CLI:\n{result.stdout}\n{result.stderr}")
    return output


def run_oracle(
    all_cases: list[case_module.Case],
) -> dict[str, dict[str, object]]:
    payload = {
        "cases": [
            {
                "id": case.id,
                "kind": case.kind,
                "args": case.args,
                "reference_kind": case.reference_kind,
                "reference_args": case.reference_args,
            }
            for case in all_cases
        ]
    }
    result = subprocess.run(
        [str(ORACLE_PYTHON), str(ORACLE_DRIVER)],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        timeout=600,
        cwd=ROOT,
    )
    if result.returncode != 0:
        raise SystemExit(f"CPython oracle failed:\n{result.stdout}\n{result.stderr}")
    document = json.loads(result.stdout)
    entries = {}
    for entry in document["results"]:
        entries[entry["id"]] = entry
    if len(entries) != len(all_cases):
        raise SystemExit("oracle result count mismatch")
    return entries


def run_cli_batch(
    cli: Path, batch: list[case_module.Case], env: dict[str, str]
) -> dict[str, tuple[int, bytes]]:
    request_bytes = b"".join(case.request for case in batch if case.request is not None)
    result = subprocess.run(
        [str(cli)],
        input=request_bytes,
        capture_output=True,
        timeout=300,
        cwd=ROOT,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"ipaddress CLI exited {result.returncode}: {result.stderr.decode('utf-8', 'replace')}"
        )
    responses = protocol.parse_responses(result.stdout)
    supported = [case for case in batch if case.request is not None]
    if len(responses) != len(supported):
        raise RuntimeError(f"CLI response count {len(responses)} != {len(supported)}")
    return {case.id: response for case, response in zip(supported, responses, strict=True)}


def documented_deviations() -> list[dict[str, str]]:
    return [
        {
            "id": "scoped_address_exploded_reverse",
            "description": (
                "Scoped IPv6 exploded()/reverse_pointer() format the address "
                "value and ignore the scope; CPython 3.12.3 raises "
                "AddressValueError for scoped inputs"
            ),
            "doc": "docs/API_SCOPE.md §5 row 5",
        },
        {
            "id": "scoped_ordering",
            "description": (
                "Scoped IPv6 ordering is a consistent total order "
                "(value, unscoped < scoped, scope text); CPython __lt__/__gt__ "
                "ignore scope and are inconsistent with =="
            ),
            "doc": "docs/API_SCOPE.md §5 row 6",
        },
        {
            "id": "scoped_interface_accessors",
            "description": (
                "Scoped IPv6Interface ip(), with_prefixlen(), with_netmask() "
                "and with_hostmask() retain the scope; CPython 3.12.3 drops it"
            ),
            "doc": "docs/API_SCOPE.md §5 row 20",
        },
        {
            "id": "reverse_pointer_prefix",
            "description": (
                "Network and interface reverse_pointer() format the address "
                "value and ignore prefix and scope; CPython 3.12.3 embeds the "
                "prefix in the first label"
            ),
            "doc": "docs/API_SCOPE.md §5 row 21",
        },
        {
            "id": "scoped_ipv6_network_scope",
            "description": (
                "IPv6Network and IPv6Interface.network() drop a %scope suffix; "
                "CPython 3.12.3 retains it only when the input address "
                "coincides with the network address"
            ),
            "doc": "docs/COMPATIBILITY_MATRIX.md §4 clarification",
        },
        {
            "id": "ipv4_interface_is_unspecified",
            "description": (
                "IPv4Interface.is_unspecified() delegates to the address "
                "value; CPython 3.12.3 returns False for every IPv4Interface "
                "because its equality with a plain IPv4Address is False"
            ),
            "doc": "docs/COMPATIBILITY_MATRIX.md §4 clarification",
        },
        {
            "id": "typed_family_operations",
            "description": (
                "Mixed-family collapse/summarize/ordering and typed integer "
                "range errors are compile-time rejections in the typed Mojo API "
                "instead of CPython TypeError/AddressValueError"
            ),
            "doc": "docs/API_SCOPE.md §5 rows 3, 7; docs/ERROR_MODEL.md §4.6",
        },
        {
            "id": "error_message_wording",
            "description": (
                "Error categories (value/prefix/length/range) are the contract; "
                "message wording is deterministic but not byte-for-byte equal "
                "to CPython"
            ),
            "doc": "docs/API_SCOPE.md §5 row 22",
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
    print(f"ipaddress differential: {len(all_cases)} generated cases", flush=True)

    oracle_entries = run_oracle(all_cases)

    case_records: list[dict[str, object]] = []
    mismatches: list[dict[str, object]] = []
    expected_deviations: list[dict[str, object]] = []
    harness_errors: list[dict[str, object]] = []
    group_stats: dict[str, dict[str, int]] = {}
    error_comparisons = {
        "total": 0,
        "categories_matched": 0,
        "message_bodies_equal": 0,
    }

    def record_group(group: str, outcome: str) -> None:
        stats = group_stats.setdefault(
            group,
            {
                "total": 0,
                "passed": 0,
                "expected_deviations": 0,
                "failed": 0,
                "errors": 0,
            },
        )
        stats["total"] += 1
        if outcome == "pass":
            stats["passed"] += 1
        elif outcome == "expected_deviation":
            stats["expected_deviations"] += 1
        elif outcome == "fail":
            stats["failed"] += 1
        else:
            stats["errors"] += 1

    with tempfile.TemporaryDirectory(prefix="pyromojo-ipaddress-diff-") as temp:
        cli = build_cli(Path(temp) / "ipaddress_cli", env)
        supported_cases = [case for case in all_cases if case.request is not None]
        print(f"build ok; {len(supported_cases)} cases sent to CLI", flush=True)

        mojo_responses: dict[str, tuple[int, bytes]] = {}
        cli_failure: str | None = None
        for start in range(0, len(supported_cases), BATCH_SIZE):
            batch = supported_cases[start : start + BATCH_SIZE]
            if cli_failure is not None:
                continue
            try:
                mojo_responses.update(run_cli_batch(cli, batch, env))
            except Exception as exc:  # noqa: BLE001 - record harness failure
                cli_failure = f"CLI batch starting at {start} failed: {exc}"
                print(cli_failure, flush=True)

    for case in all_cases:
        oracle_entry = oracle_entries[case.id]
        cpython = normalize.normalize_cpython_result(case.kind, case.args, oracle_entry["result"])
        reference = None
        if case.reference_args is not None and "reference" in oracle_entry:
            reference_kind = case.reference_kind or case.kind
            reference = normalize.normalize_cpython_result(
                reference_kind, case.reference_args, oracle_entry["reference"]
            )
        record: dict[str, object] = {
            "id": case.id,
            "group": case.group,
            "description": case.description,
            "kind": case.kind,
            "outcome": "error",
        }
        if case.unsupported is not None:
            mojo = {
                "status": "unsupported",
                "reason": case.unsupported.get("reason", ""),
            }
            evaluation = normalize.evaluate_case(case, cpython, mojo, reference)
        elif case.id not in mojo_responses:
            cli_failure = cli_failure or "missing CLI response"
            evaluation = {
                "outcome": "error",
                "detail": {"reason": cli_failure},
            }
        else:
            try:
                mojo = normalize.normalize_mojo_response(mojo_responses[case.id], case.mode)
            except Exception as exc:  # noqa: BLE001 - malformed CLI response
                evaluation = {
                    "outcome": "error",
                    "detail": {"reason": f"malformed CLI response: {exc}"},
                }
            else:
                if mojo.get("status") == "error" and mojo["error"].get("category") in (
                    "request",
                    "framing",
                ):
                    evaluation = {
                        "outcome": "error",
                        "detail": {
                            "reason": "CLI protocol error",
                            "mojo": mojo,
                        },
                    }
                elif (
                    cpython.get("status") == "error"
                    and cpython["error"].get("type") == "UnknownKind"
                ):
                    evaluation = {
                        "outcome": "error",
                        "detail": {"reason": "oracle unknown kind"},
                    }
                else:
                    evaluation = normalize.evaluate_case(case, cpython, mojo, reference)
        outcome = evaluation["outcome"]
        record["outcome"] = outcome
        detail = evaluation.get("detail")
        if detail:
            record["detail"] = detail
        if evaluation.get("is_error"):
            error_comparisons["total"] += 1
            if detail.get("cpython_category") == detail.get("mojo_category"):
                error_comparisons["categories_matched"] += 1
            if detail.get("message_body_equal"):
                error_comparisons["message_bodies_equal"] += 1
        record_group(case.group, outcome)
        if outcome == "expected_deviation":
            expected_deviations.append(
                {
                    "id": case.id,
                    "group": case.group,
                    "description": case.description,
                    **(detail or {}),
                }
            )
        elif outcome == "fail":
            mismatches.append(
                {
                    "id": case.id,
                    "group": case.group,
                    "description": case.description,
                    "kind": case.kind,
                    "args": case.args,
                    "detail": detail,
                }
            )
            print(f"MISMATCH {case.id} [{case.group}]: {case.description}", flush=True)
        elif outcome == "error":
            harness_errors.append(
                {
                    "id": case.id,
                    "group": case.group,
                    "description": case.description,
                    "detail": detail,
                }
            )
            print(f"ERROR {case.id} [{case.group}]: {detail}", flush=True)
        case_records.append(record)

    summary = {
        "total_cases": len(case_records),
        "passed": sum(1 for item in case_records if item["outcome"] == "pass"),
        "expected_deviations": sum(
            1 for item in case_records if item["outcome"] == "expected_deviation"
        ),
        "failed": sum(1 for item in case_records if item["outcome"] == "fail"),
        "harness_errors": sum(1 for item in case_records if item["outcome"] == "error"),
        "error_comparisons": error_comparisons,
    }
    document: dict[str, object] = {
        "schema_version": 1,
        "tool": "pyromojo-ipaddress-differential",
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
            "random_seeds": case_module.ALL_SEEDS,
            "batch_size": BATCH_SIZE,
            "cpython_oracle": "CPython 3.12.3 only; oracle_driver.py rejects other versions",
            "normalization": (
                "field dictionaries and newline lists are compared exactly; "
                "error comparisons use the documented value/prefix/length/range "
                "categories and record message equality separately"
            ),
            "expected_deviations": (
                "only differences explained by an approved documented deviation "
                "are classified as expected_deviations; each record carries the "
                "deviation reason and documentation reference"
            ),
        },
        "summary": summary,
        "groups": dict(sorted(group_stats.items())),
        "cases": case_records,
        "mismatches": mismatches,
        "expected_deviations": expected_deviations,
        "harness_errors": harness_errors,
        "documented_deviations": documented_deviations(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True), flush=True)
    print(f"results written: {args.output}", flush=True)
    if mismatches or harness_errors:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
