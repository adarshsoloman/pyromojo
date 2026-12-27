"""Randomized differential tests for mojo_re Phase 3."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

from differential.re_diff_support import compare_cases, run_oracle_cases

from randomized.random_cases import (
    SEEDS,
    build_random_cases_for_seed,
)


def run_randomized_suite(cli: Path) -> dict[str, Any]:
    cases: list[dict[str, Any]] = []
    per_seed = []
    for seed in SEEDS:
        block = build_random_cases_for_seed(seed)
        per_seed.append(
            {
                "seed": seed,
                "patterns": block["patterns"],
                "input_strings": block["input_strings"],
                "operations": len(block["cases"]),
            }
        )
        cases.extend(block["cases"])
    oracle_results = run_oracle_cases(cases)
    total, mismatches = compare_cases(cli, cases, oracle_results=oracle_results)
    mismatch_ids = {m["id"] for m in mismatches}
    oracle_by_id = {record["id"]: record for record in oracle_results}
    accepted_cases = sum(1 for record in oracle_results if record["ok"])
    rejected_cases = total - accepted_cases
    accepted_matched = sum(
        1 for case in cases if oracle_by_id[case["id"]]["ok"] and case["id"] not in mismatch_ids
    )
    rejected_matched = sum(
        1 for case in cases if not oracle_by_id[case["id"]]["ok"] and case["id"] not in mismatch_ids
    )
    operations = Counter(case["operation"] for case in cases)
    return {
        "suite": "randomized",
        "seeds": list(SEEDS),
        "per_seed": per_seed,
        "patterns": sum(item["patterns"] for item in per_seed),
        "input_strings": sum(item["input_strings"] for item in per_seed),
        "cases": total,
        "passed": total - len(mismatches),
        "failed": len(mismatches),
        "accepted_cases": accepted_cases,
        "rejected_cases": rejected_cases,
        "accepted_matched": accepted_matched,
        "rejected_matched": rejected_matched,
        "oracle_errors": [
            {
                "id": record["id"],
                "error_type": record["error_type"],
                "message": record["message"],
                "category": record["category"],
            }
            for record in oracle_results
            if not record["ok"]
        ][:50],
        "by_operation": dict(sorted(operations.items())),
        "mismatches": mismatches[:50],
        "mismatch_count": len(mismatches),
    }


def test_randomized_differential(re_cli: Path) -> None:
    stats = run_randomized_suite(re_cli)
    assert stats["cases"] > 0
    assert stats["failed"] == 0, (
        f"{stats['failed']} randomized mismatches; first: {stats['mismatches'][:5]}"
    )
