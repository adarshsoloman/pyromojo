"""Golden vector oracle drift and native comparison tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

COMPAT = Path(__file__).resolve().parent
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.mojo_runner import run_native  # noqa: E402
from support.oracle import run_reference  # noqa: E402
from support.serialization import Case, compare_case  # noqa: E402

ROOT = Path(__file__).resolve().parents[4]
GOLDEN = ROOT / "libraries/base64/tests/vectors/golden_cases.json"


def _load() -> tuple[dict[str, object], list[dict[str, object]]]:
    document = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert document["schema_version"] == 1
    reference = document["reference"]
    assert reference["implementation"] == "CPython"
    assert reference["version"] == "3.12.3"
    return document, document["cases"]


def test_golden_metadata_and_count() -> None:
    document, entries = _load()
    assert document["generator"].endswith("generate_vectors.py")
    assert document["reference"]["interpreter"] == "/usr/bin/python3.12"
    assert len(entries) >= 4000
    categories = {entry["category"] for entry in entries}
    for category in [
        "base16",
        "base32",
        "base32hex",
        "base64",
        "base64_altchars",
        "base64_validate",
        "urlsafe",
        "multiline",
        "base85",
        "ascii85",
        "observed_quirks",
        "boundaries",
        "errors",
    ]:
        assert category in categories, f"missing golden category: {category}"


def test_golden_vectors_match_exact_oracle() -> None:
    _, entries = _load()
    cases = [Case.from_golden(entry) for entry in entries]
    _, results = run_reference(cases)
    for entry, result in zip(entries, results, strict=True):
        expected = entry["expected"]
        assert result == expected, f"oracle drift for {entry['label']}"


def test_golden_vectors_match_native_cli(base64_cli: Path) -> None:
    _, entries = _load()
    cases = [Case.from_golden(entry) for entry in entries]
    native_results = run_native(base64_cli, cases)
    failures: list[str] = []
    for entry, case, native in zip(entries, cases, native_results, strict=True):
        try:
            compare_case(case, entry["expected"], native)
        except AssertionError as exc:
            failures.append(str(exc))
    if failures:
        raise AssertionError(f"{len(failures)} golden mismatch(es):\n" + "\n\n".join(failures))
