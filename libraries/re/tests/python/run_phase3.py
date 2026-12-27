#!/usr/bin/env python3
"""Run all Phase 3 suites and write a machine-readable results report.

Run with the driver Python (3.13):

    .venv/bin/python libraries/re/tests/python/run_phase3.py

All CPython behavior is obtained through /usr/bin/python3.12 subprocesses via
`differential.re_diff_support`.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

PYTHON_ROOT = Path(__file__).resolve().parent
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))

from adversarial.test_adversarial import run_adversarial_suite  # noqa: E402
from differential.re_diff_support import (  # noqa: E402
    build_cli,
    check_oracle_python,
    check_pinned_toolchain,
)
from differential.test_differential import run_differential_suite  # noqa: E402
from differential.test_unicode_matrix import run_unicode_matrix_suite  # noqa: E402
from golden.checks import run_golden_suite  # noqa: E402
from metamorphic.test_metamorphic import run_metamorphic_suite  # noqa: E402
from randomized.test_randomized import run_randomized_suite  # noqa: E402
from test_unicode_tables import run_unicode_table_check  # noqa: E402

REPORT_PATH = Path(__file__).resolve().parents[1] / "reports" / "phase3_results.json"


def main() -> int:
    mojo_version = check_pinned_toolchain()
    oracle_version = check_oracle_python()
    with tempfile.TemporaryDirectory(prefix="mojo-re-phase3-cli-") as temp:
        cli = build_cli(Path(temp) / "re_cli")
        golden = run_golden_suite(cli)
        differential = run_differential_suite(cli)
        unicode_matrix = run_unicode_matrix_suite(cli)
        randomized = run_randomized_suite(cli)
        metamorphic = run_metamorphic_suite(cli)
        adversarial = run_adversarial_suite(cli)
    unicode_tables = run_unicode_table_check()

    failed_suites = []
    for name, result in [
        ("golden", golden),
        ("differential_api", differential),
        ("unicode_matrix", unicode_matrix),
        ("randomized", randomized),
        ("metamorphic", metamorphic),
        ("adversarial", adversarial),
    ]:
        if result.get("failed", 0) != 0:
            failed_suites.append(name)
    if not unicode_tables["passed"]:
        failed_suites.append("unicode_tables")

    report: dict[str, Any] = {
        "format": "pyromojo-re-phase3-results-v1",
        "environment": {
            "mojo_version": mojo_version,
            "oracle_python": "/usr/bin/python3.12",
            "oracle_version": oracle_version,
            "driver_python": ".".join(map(str, sys.version_info[:3])),
            "unicode_version": unicode_tables["unicode_version"],
        },
        "summary": {
            "golden_cases": golden["cases"],
            "golden_passed": golden["passed"],
            "golden_failed": golden["failed"],
            "differential_operations": differential["cases"],
            "differential_failed": differential["failed"],
            "unicode_matrix_operations": unicode_matrix["cases"],
            "unicode_matrix_failed": unicode_matrix["failed"],
            "differential_total_operations": differential["cases"] + unicode_matrix["cases"],
            "differential_total_failed": differential["failed"] + unicode_matrix["failed"],
            "randomized_seeds": randomized["seeds"],
            "randomized_operations": randomized["cases"],
            "randomized_failed": randomized["failed"],
            "metamorphic_operations": metamorphic["operations"],
            "metamorphic_checks": metamorphic["checks"],
            "metamorphic_failed": metamorphic["failed"],
            "adversarial_cases": adversarial["cases"],
            "adversarial_failed": adversarial["failed"],
            "unsupported_cases": golden["by_file"]["unsupported"]["cases"],
            "unsupported_passed": golden["by_file"]["unsupported"]["passed"],
            "failed_suites": failed_suites,
        },
        "suites": {
            "golden": golden,
            "differential_api": differential,
            "unicode_matrix": unicode_matrix,
            "randomized": randomized,
            "metamorphic": metamorphic,
            "adversarial": adversarial,
            "unicode_tables": unicode_tables,
        },
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        "Phase 3 summary: "
        f"golden={golden['passed']}/{golden['cases']} "
        f"differential={differential['passed']}/{differential['cases']} "
        f"unicode_matrix={unicode_matrix['passed']}/{unicode_matrix['cases']} "
        f"randomized={randomized['passed']}/{randomized['cases']} "
        f"metamorphic checks={metamorphic['passed']}/{metamorphic['checks']} "
        f"adversarial={adversarial['passed']}/{adversarial['cases']} "
        f"unicode_tables={'OK' if unicode_tables['passed'] else 'FAIL'}"
    )
    print(f"phase 3 report written: {REPORT_PATH}")
    if failed_suites:
        print(f"FAILED SUITES: {', '.join(failed_suites)}")
        return 1
    print("re phase 3: all suites passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
