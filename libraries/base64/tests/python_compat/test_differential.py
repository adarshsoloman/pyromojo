"""Golden and seeded differential smoke checks against CPython 3.12.3."""

from __future__ import annotations

import random
import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.generators import golden_cases  # noqa: E402
from support.mojo_runner import run_native  # noqa: E402
from support.oracle import run_reference  # noqa: E402
from support.serialization import Case, compare_case  # noqa: E402


def _run_and_compare(binary: Path, cases: list[Case]) -> None:
    _, expected = run_reference(cases)
    actual = run_native(binary, cases)
    failures: list[str] = []
    for case, expected_result, actual_result in zip(cases, expected, actual, strict=True):
        try:
            compare_case(case, expected_result, actual_result)
        except AssertionError as exc:
            failures.append(str(exc))
    if failures:
        raise AssertionError(
            f"{len(failures)} differential mismatch(es):\n" + "\n\n".join(failures)
        )


def test_representative_feature_cases_match_cpython(base64_cli: Path) -> None:
    _run_and_compare(base64_cli, golden_cases())


def test_seeded_roundtrip_smoke_matches_cpython(base64_cli: Path) -> None:
    rng = random.Random(20261240)
    cases: list[Case] = []
    for index in range(40):
        length = rng.randrange(0, 48)
        data = bytes(rng.randrange(256) for _ in range(length))
        for op in [
            "b16encode",
            "b32encode",
            "b32hexencode",
            "b64encode",
            "urlsafe_b64encode",
            "encodebytes",
            "b85encode",
        ]:
            cases.append(
                Case(
                    op=op,
                    data=data,
                    label=f"smoke_{op}_{index}",
                    category="smoke",
                    seed=20261240,
                    index=index,
                )
            )
    _run_and_compare(base64_cli, cases)
