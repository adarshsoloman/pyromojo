#!/usr/bin/env python3
"""Generate or drift-check the base64 golden vector corpus.

Run generation mode or ``--check`` with the repository's pinned CPython
interpreter; the actual oracle calls are always executed by /usr/bin/python3.12
through support.oracle.run_reference.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMPAT = HERE.parent / "python_compat"
if str(COMPAT) not in sys.path:
    sys.path.insert(0, str(COMPAT))

from support.generators import golden_cases  # noqa: E402
from support.oracle import run_reference  # noqa: E402

GOLDEN_PATH = HERE / "golden_cases.json"
SCHEMA_VERSION = 1
SEED = 20261240


def build_document() -> dict[str, object]:
    cases = golden_cases()
    environment, results = run_reference(cases)
    entries = []
    for case, result in zip(cases, results, strict=True):
        entry = case.to_golden()
        entry["expected"] = result
        entries.append(entry)
    return {
        "schema_version": SCHEMA_VERSION,
        "reference": {
            "implementation": "CPython",
            "version": environment["version"],
            "module": "base64",
            "interpreter": environment["executable"],
            "base64_file": Path(environment["base64_file"]).name,
        },
        "generator": "libraries/base64/tests/vectors/generate_vectors.py",
        "seed": SEED,
        "cases": entries,
    }


def canonical_text(document: dict[str, object]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def main() -> int:
    check = len(sys.argv) == 2 and sys.argv[1] == "--check"
    if len(sys.argv) > 1 and not check:
        raise SystemExit("usage: generate_vectors.py [--check]")

    document = build_document()
    text = canonical_text(document)
    if check:
        if not GOLDEN_PATH.is_file():
            raise SystemExit(f"missing golden vector file: {GOLDEN_PATH}")
        existing = GOLDEN_PATH.read_text(encoding="utf-8")
        if existing != text:
            raise SystemExit(
                "base64 golden vector drift detected; regenerate with "
                "/usr/bin/python3.12 libraries/base64/tests/vectors/generate_vectors.py"
            )
        print(f"golden vectors: {len(document['cases'])} cases, drift check clean")
        return 0

    GOLDEN_PATH.write_text(text, encoding="utf-8")
    print(f"wrote {GOLDEN_PATH}: {len(document['cases'])} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
