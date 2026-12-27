"""Golden corpus loading and Mojo comparison helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from differential.re_diff_support import (
    compare_golden_case,
    run_mojo_cases,
)

from golden.case_definitions import GOLDEN_FILES

GOLDEN_DIR = Path(__file__).resolve().parent


def load_golden() -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, int]]:
    metadata = json.loads((GOLDEN_DIR / "metadata.json").read_text(encoding="utf-8"))
    cases: list[dict[str, Any]] = []
    counts: dict[str, int] = {}
    ids: set[str] = set()
    for filename in GOLDEN_FILES:
        file_cases: list[dict[str, Any]] = []
        with (GOLDEN_DIR / filename).open("r", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                case = json.loads(line)
                if case["id"] in ids:
                    raise AssertionError(f"duplicate golden id: {case['id']}")
                ids.add(case["id"])
                file_cases.append(case)
        counts[filename] = len(file_cases)
        if metadata["files"].get(filename) != len(file_cases):
            raise AssertionError(f"metadata count mismatch for {filename}")
        cases.extend(file_cases)
    if metadata["total_cases"] != len(cases):
        raise AssertionError("metadata total_cases mismatch")
    return cases, metadata, counts


def run_golden_suite(cli: Path) -> dict[str, Any]:
    cases, metadata, counts = load_golden()
    responses = run_mojo_cases(cli, cases)
    mismatches: list[dict[str, Any]] = []
    by_file: dict[str, dict[str, int]] = {
        filename.removesuffix(".jsonl"): {"cases": 0, "passed": 0, "failed": 0}
        for filename in GOLDEN_FILES
    }
    for case, response in zip(cases, responses, strict=True):
        mismatch = compare_golden_case(case, response)
        entry = by_file[case["category"]]
        entry["cases"] += 1
        if mismatch is not None:
            entry["failed"] += 1
            mismatches.append(mismatch)
        else:
            entry["passed"] += 1
    return {
        "suite": "golden",
        "format": metadata["format"],
        "oracle_version": metadata["oracle_version"],
        "re_version": metadata["re_version"],
        "unicode_version": metadata["unicode_version"],
        "files": counts,
        "by_file": by_file,
        "cases": len(cases),
        "passed": len(cases) - len(mismatches),
        "failed": len(mismatches),
        "mismatches": mismatches[:50],
        "mismatch_count": len(mismatches),
    }
