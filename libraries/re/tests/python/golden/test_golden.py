"""Golden compatibility corpus tests for mojo_re Phase 3."""

from __future__ import annotations

import subprocess
from pathlib import Path

from differential.re_diff_support import EXPECTED_ORACLE_VERSION, ORACLE_PYTHON

from golden.checks import GOLDEN_DIR, load_golden, run_golden_suite


def test_golden_metadata_and_ids() -> None:
    cases, metadata, counts = load_golden()
    assert metadata["format"] == "pyromojo-re-golden-v1"
    assert metadata["oracle_version"] == EXPECTED_ORACLE_VERSION
    assert metadata["total_cases"] == len(cases)
    assert all(count > 0 for count in counts.values())
    assert len({case["id"] for case in cases}) == len(cases)


def test_golden_corpus_drift_check() -> None:
    generator = GOLDEN_DIR / "generate_golden.py"
    result = subprocess.run(
        [str(ORACLE_PYTHON), str(generator), "--check"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "golden corpus drift check: OK" in result.stdout


def test_golden_corpus_matches_mojo(re_cli: Path) -> None:
    stats = run_golden_suite(re_cli)
    assert stats["cases"] > 0
    assert stats["failed"] == 0, (
        f"{stats['failed']} golden mismatches; first: {stats['mismatches'][:5]}"
    )
