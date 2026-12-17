"""Seeded randomized differential campaign for multiline helpers."""

from __future__ import annotations

import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.campaign import (  # noqa: E402
    assert_campaign_ok,
    run_generated_campaign,
)

CASE_COUNT = 10_000


def test_multiline_valid_campaign_matches_cpython(base64_cli: Path) -> None:
    result = run_generated_campaign(base64_cli, "multiline", "valid", CASE_COUNT)
    assert result.reference_ok == CASE_COUNT
    assert_campaign_ok(result, expected_total=CASE_COUNT)


def test_multiline_malformed_campaign_matches_cpython(base64_cli: Path) -> None:
    result = run_generated_campaign(base64_cli, "multiline", "malformed", CASE_COUNT)
    assert 0 < result.reference_ok < CASE_COUNT
    assert_campaign_ok(result, expected_total=CASE_COUNT)
