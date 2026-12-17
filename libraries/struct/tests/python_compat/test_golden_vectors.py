"""Golden vector validation against CPython 3.12.3 and the native CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from support.generators import GOLDEN_SEED, golden_cases
from support.mojo_runner import run_native
from support.oracle import run_reference
from support.serialization import Case, compare_case

ROOT = Path(__file__).resolve().parents[4]
VECTORS = ROOT / "libraries/struct/tests/vectors/golden_cases.json"


@pytest.fixture(scope="module")
def golden_document() -> dict:
    return json.loads(VECTORS.read_text(encoding="utf-8"))


def _case_from_record(record: dict) -> Case:
    return Case(
        op=record["op"],
        format=record["format"],
        values=record["values"],
        buffer=bytes.fromhex(record["buffer_hex"]),
        offset=record["offset"],
        label=record["label"],
        category=record["category"],
        seed=record["seed"],
        index=record["index"],
        notes=record["notes"],
        deviation=record["deviation"],
    )


def test_golden_corpus_metadata(golden_document: dict) -> None:
    document = golden_document
    assert document["schema_version"] == 1
    assert document["seed"] == GOLDEN_SEED
    assert document["reference"]["version"] == "3.12.3"
    assert document["reference"]["executable"] == "/usr/bin/python3.12"
    assert document["reference"]["struct_file"] == "struct.py"
    assert document["case_count"] == len(document["cases"])
    assert document["case_count"] == len(golden_cases())

    categories = {record["category"] for record in document["cases"]}
    assert {
        "integer",
        "float",
        "bool",
        "string",
        "padding",
        "parsing",
        "repeated",
        "offsets",
        "buffers",
        "iteration",
        "errors",
        "deviations",
    }.issubset(categories)


def test_golden_generator_matches_checked_in_vector_identity(golden_document: dict) -> None:
    records = golden_document["cases"]
    for index, (case, record) in enumerate(zip(golden_cases(), records, strict=True)):
        assert record["index"] == index
        assert record["id"] == f"{index:03d}-{case.label}"
        assert record["label"] == case.label
        assert record["category"] == case.category
        assert record["op"] == case.op
        assert record["format"] == case.format
        assert record["values"] == case.values
        assert record["buffer_hex"] == case.buffer.hex()
        assert record["offset"] == case.offset
        assert record["deviation"] == case.deviation


def test_golden_vectors_match_exact_oracle(golden_document: dict) -> None:
    records = golden_document["cases"]
    cases = [_case_from_record(record) for record in records]
    environment, results = run_reference(cases)
    assert environment["version"] == "3.12.3"
    assert environment["executable"] == "/usr/bin/python3.12"
    problems: list[str] = []
    for record, result in zip(records, results, strict=True):
        if result != record["expected"]:
            problems.append(
                f"golden drift for {record['id']}:\n"
                f"stored: {record['expected']!r}\n"
                f"actual: {result!r}"
            )
    assert not problems, "\n\n".join(problems)


def test_golden_vectors_match_native(struct_cli: Path, golden_document: dict) -> None:
    records = golden_document["cases"]
    cases = [_case_from_record(record) for record in records]
    actual = run_native(struct_cli, cases)
    failures: list[str] = []
    for case, record, result in zip(cases, records, actual, strict=True):
        try:
            compare_case(case, record["expected"], result)
        except AssertionError as exc:
            failures.append(str(exc))
    assert not failures, "\n\n".join(failures)
