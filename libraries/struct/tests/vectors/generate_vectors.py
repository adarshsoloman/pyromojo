#!/usr/bin/env python3
"""Generate or drift-check the struct golden vector corpus.

The corpus is always produced by the exact CPython 3.12.3 oracle at
``/usr/bin/python3.12`` through the independent reference runner. The Mojo
implementation is never imported or executed by this script.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[4]
COMPAT = ROOT / "libraries/struct/tests/python_compat"
OUTPUT = Path(__file__).resolve().with_name("golden_cases.json")

if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.generators import GOLDEN_SEED, golden_cases  # noqa: E402
from support.oracle import run_reference  # noqa: E402
from support.serialization import cpython_error_category  # noqa: E402

SCHEMA_VERSION = 1


def build_document() -> dict[str, Any]:
    cases = golden_cases()
    environment, results = run_reference(cases)
    records: list[dict[str, Any]] = []
    for index, (case, result) in enumerate(zip(cases, results, strict=True)):
        expected = dict(result)
        if expected.get("ok"):
            category = None
        else:
            category = cpython_error_category(
                str(expected.get("error_type", "")),
                str(expected.get("error_message", "")),
            )
        records.append(
            {
                "id": f"{index:03d}-{case.label}",
                "index": index,
                "label": case.label,
                "category": case.category,
                "op": case.op,
                "format": case.format,
                "values": case.values,
                "buffer_hex": case.buffer.hex(),
                "offset": case.offset,
                "seed": case.seed,
                "deviation": case.deviation,
                "notes": case.notes,
                "expected": expected,
                "expected_category": category,
            }
        )
    return {
        "schema_version": SCHEMA_VERSION,
        "generator": "libraries/struct/tests/vectors/generate_vectors.py",
        "seed": GOLDEN_SEED,
        "reference": {
            "version": environment["version"],
            "executable": environment["executable"],
            # Store only the module file name: the absolute stdlib path is
            # host-specific and would make the drift check machine-dependent.
            "struct_file": Path(environment["struct_file"]).name,
        },
        "case_count": len(records),
        "cases": records,
    }


def render(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, ensure_ascii=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the checked-in golden corpus matches the CPython 3.12.3 oracle",
    )
    args = parser.parse_args()

    document = build_document()
    rendered = render(document)

    if args.check:
        if not OUTPUT.is_file():
            print(f"missing golden vector corpus: {OUTPUT}", file=sys.stderr)
            return 1
        existing = OUTPUT.read_text(encoding="utf-8")
        if existing != rendered:
            print(
                "golden vector drift detected: regenerate "
                "libraries/struct/tests/vectors/golden_cases.json with "
                "/usr/bin/python3.12",
                file=sys.stderr,
            )
            return 1
        print(
            f"golden vectors: {document['case_count']} cases match "
            f"CPython {document['reference']['version']}",
            flush=True,
        )
        return 0

    OUTPUT.write_text(rendered, encoding="utf-8")
    print(
        f"wrote {document['case_count']} golden cases to {OUTPUT.relative_to(ROOT)}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
