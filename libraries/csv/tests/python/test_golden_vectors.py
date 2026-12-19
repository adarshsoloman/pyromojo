"""Golden-corpus differential tests against CPython 3.12.3."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from csv_diff_support import (
    Outcome,
    assert_equivalent,
    assert_scope_rejected,
    dialect_from_dict,
    native_outcomes,
    oracle_outcomes,
    request_frame,
)
from csv_smoke_support import ORACLE_PYTHON

TESTS_DIR = Path(__file__).resolve().parents[1]
GOLDEN_PATH = TESTS_DIR / "vectors" / "golden_cases.json"
GENERATOR_PATH = TESTS_DIR / "vectors" / "generate_vectors.py"


def _load_golden() -> dict:
    return json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


def _case_frame(case: dict) -> bytes:
    dialect = dialect_from_dict(case["dialect"]) if "dialect" in case else None
    request = case["request"]
    return request_frame(case["op"], dialect, **request)


def _assert_oracle_matches_stored(case: dict, outcome: Outcome) -> None:
    stored = case["oracle"]
    if stored["status"] == "ok":
        assert outcome.ok, f"{case['id']}: live oracle rejected stored-ok case: {outcome}"
        expected = stored.get(
            "rows", stored.get("text", stored.get("dialect", stored.get("names")))
        )
        assert outcome.value == expected, (
            f"{case['id']}: live oracle output drifted from golden: "
            f"expected={expected!r}; actual={outcome.value!r}"
        )
        return
    assert not outcome.ok, f"{case['id']}: live oracle accepted stored-error case"
    assert outcome.error_type == stored["error_type"], (
        f"{case['id']}: oracle error type drifted: {outcome.error_type!r} "
        f"!= {stored['error_type']!r}"
    )
    assert outcome.error == stored["message"], (
        f"{case['id']}: oracle error message drifted: {outcome.error!r} != {stored['message']!r}"
    )


def test_golden_corpus_metadata_and_drift() -> None:
    probe = subprocess.run(
        [str(ORACLE_PYTHON), str(GENERATOR_PATH), "--check"],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert probe.returncode == 0, (
        f"golden drift check failed:\nstdout: {probe.stdout}\nstderr: {probe.stderr}"
    )
    assert "drift check clean" in probe.stdout
    golden = _load_golden()
    assert golden["format"] == "pyromojo-csv-golden-v1"
    assert golden["oracle"] == {"implementation": "CPython", "version": "3.12.3"}
    assert golden["case_count"] == len(golden["cases"])
    ids = [case["id"] for case in golden["cases"]]
    assert len(ids) == len(set(ids)), "golden case ids must be unique"
    for case in golden["cases"]:
        assert case["op"] in {"parse", "write", "get_dialect", "list_dialects"}
        assert case["scope"] in {"supported", "unsupported_quoting"}


def test_golden_corpus_native_and_oracle(csv_cli_binary: Path) -> None:
    golden = _load_golden()
    cases = golden["cases"]
    frames = [_case_frame(case) for case in cases]
    ops = [case["op"] for case in cases]

    native = native_outcomes(csv_cli_binary, frames, ops)
    oracle = oracle_outcomes(frames, ops)
    assert len(native) == len(oracle) == len(cases)

    for case, native_outcome, oracle_outcome in zip(cases, native, oracle, strict=True):
        context = f"golden case {case['id']} op={case['op']}"
        if "dialect" in case:
            context += f" dialect={case['dialect']!r}"
        context += f" request={case['request']!r}"
        _assert_oracle_matches_stored(case, oracle_outcome)
        if case["scope"] == "unsupported_quoting":
            assert_scope_rejected(native_outcome, context=context)
        else:
            assert_equivalent(native_outcome, oracle_outcome, case["op"], context=context)
