"""Chunked differential campaign runner with reproducible failure reporting."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from .mojo_runner import run_native
from .oracle import run_reference
from .random_cases import MALFORMED_SEEDS, VALID_SEEDS, malformed_cases, valid_cases
from .serialization import Case, compare_case

DEFAULT_CHUNK_SIZE = 2000


@dataclass
class CampaignResult:
    total: int = 0
    failure_count: int = 0
    failures: list[str] = field(default_factory=list)
    reference_ok: int = 0
    chunks: int = 0

    @property
    def ok(self) -> bool:
        return self.failure_count == 0


def run_campaign(
    binary: Path,
    cases: Sequence[Case],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    max_failures: int = 25,
) -> CampaignResult:
    """Run cases through exact CPython 3.12.3 and the native CLI, then compare."""
    result = CampaignResult()
    if not cases:
        return result
    for start in range(0, len(cases), chunk_size):
        chunk = list(cases[start : start + chunk_size])
        _, reference_results = run_reference(chunk)
        native_results = run_native(binary, chunk)
        result.chunks += 1
        result.total += len(chunk)
        for case, reference, native in zip(chunk, reference_results, native_results, strict=True):
            if reference["ok"]:
                result.reference_ok += 1
            try:
                if case.op in {"standard_b64decode", "urlsafe_b64decode"} and case.validate:
                    raise AssertionError(
                        "CPython wrappers do not accept validate; "
                        "wrapper differential cases must use validate=False\n" + case.describe()
                    )
                compare_case(case, reference, native)
            except AssertionError as exc:
                result.failure_count += 1
                if len(result.failures) < max_failures:
                    result.failures.append(
                        f"[{case.category}] {case.label} "
                        f"(seed={case.seed!r}, index={case.index!r})\n{exc}"
                    )
    return result


def run_generated_campaign(binary: Path, family: str, mode: str, count: int) -> CampaignResult:
    if mode == "valid":
        cases = valid_cases(family, VALID_SEEDS[family], count)
    elif mode == "malformed":
        cases = malformed_cases(family, MALFORMED_SEEDS[family], count)
    else:
        raise ValueError(f"unknown campaign mode: {mode!r}")
    return run_campaign(binary, cases)


def assert_campaign_ok(result: CampaignResult, *, expected_total: int | None = None) -> None:
    if expected_total is not None:
        assert result.total == expected_total, (
            f"expected {expected_total} cases, ran {result.total}"
        )
    if result.failure_count:
        raise AssertionError(
            f"{result.failure_count} differential mismatch(es) across "
            f"{result.total} cases:\n" + "\n\n".join(result.failures)
        )
