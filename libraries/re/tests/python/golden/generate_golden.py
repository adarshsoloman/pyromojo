#!/usr/bin/env python3
"""Generate or drift-check the deterministic mojo_re golden corpus.

Run strictly with CPython 3.12.3:

    /usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --write
    /usr/bin/python3.12 libraries/re/tests/python/golden/generate_golden.py --check

Expected results come from CPython 3.12.3 through
`differential.re_oracle_model`. Explicitly unsupported/deferred cases record
their required deterministic Mojo rejection contract instead; their CPython
outcome is still recorded in `oracle_accepts`/`oracle_error_*`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import unicodedata
import warnings
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
PYTHON_ROOT = HERE.parent
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))

from differential.re_oracle_model import (  # noqa: E402
    ensure_oracle_interpreter,
    evaluate_case_result,
)

from golden.case_definitions import GOLDEN_FILES, build_cases  # noqa: E402

GOLDEN_DIR = HERE
FORMAT = "pyromojo-re-golden-v1"


def build_golden_cases() -> dict[str, list[dict[str, Any]]]:
    raw = build_cases()
    generated: dict[str, list[dict[str, Any]]] = {}
    for filename in GOLDEN_FILES:
        out_cases: list[dict[str, Any]] = []
        for spec in raw[filename]:
            base = {
                key: spec[key]
                for key in (
                    "id",
                    "category",
                    "operation",
                    "api",
                    "pattern",
                    "flags",
                    "string",
                    "pos",
                    "endpos",
                    "maxsplit",
                    "count",
                    "repl",
                    "group_index",
                    "notes",
                )
                if key in spec
            }
            oracle = evaluate_case_result(spec)
            override = spec.get("expected_error_override")
            if override is not None:
                base["expected"] = None
                base["expected_error"] = override
                base["expected_error_contains"] = spec.get("expected_error_contains")
            elif oracle["ok"]:
                base["expected"] = oracle["value"]
                base["expected_error"] = None
                base["expected_error_contains"] = None
            else:
                base["expected"] = None
                base["expected_error"] = oracle["category"]
                base["expected_error_contains"] = spec.get("expected_error_contains")
            base["oracle_accepts"] = bool(oracle["ok"])
            base["oracle_error_type"] = oracle["error_type"]
            base["oracle_error_message"] = oracle["message"]
            out_cases.append(base)
        generated[filename] = out_cases
    return generated


def write_corpus(target: Path, files: dict[str, list[dict[str, Any]]]) -> None:
    target.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for filename in GOLDEN_FILES:
        cases = files[filename]
        counts[filename] = len(cases)
        with (target / filename).open("w", encoding="utf-8", newline="\n") as handle:
            for case in cases:
                handle.write(json.dumps(case, ensure_ascii=False, sort_keys=True) + "\n")
    metadata = {
        "format": FORMAT,
        "oracle": "CPython",
        "oracle_python": sys.executable,
        "oracle_version": ".".join(map(str, sys.version_info[:3])),
        "re_version": re.__version__,
        "unicode_version": unicodedata.unidata_version,
        "generator": "libraries/re/tests/python/golden/generate_golden.py",
        "files": counts,
        "total_cases": sum(counts.values()),
        "schema": {
            "id": "stable unique case id",
            "category": "corpus file/category",
            "operation": (
                "compile|search|match|match_prefix|fullmatch|findall|finditer|"
                "split|sub|subn|escape|expand|group_named|group_index"
            ),
            "api": "pattern|top_level",
            "pattern_flags_string_args": "operation inputs",
            "expected": "adapted CPython 3.12.3 observable value or null on error",
            "expected_error": "Mojo deterministic error category prefix (or null)",
            "expected_error_contains": (
                "required feature-reason substring for deferred/unsupported rejections"
            ),
            "oracle_accepts": "whether CPython 3.12.3 accepted the inputs",
            "oracle_error_type_or_message": "CPython exception detail when applicable",
        },
    }
    with (target / "metadata.json").open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(metadata, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def compare_dirs(expected: Path, actual: Path) -> list[str]:
    problems: list[str] = []
    names = [*GOLDEN_FILES, "metadata.json"]
    for name in names:
        left = expected / name
        right = actual / name
        if not left.is_file():
            problems.append(f"missing golden file: {left}")
            continue
        if left.read_bytes() != right.read_bytes():
            problems.append(f"golden drift in {name}")
    return problems


def main() -> int:
    ensure_oracle_interpreter()
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true", help="write corpus files")
    parser.add_argument("--check", action="store_true", help="verify corpus drift")
    parser.add_argument("--out", default=str(GOLDEN_DIR))
    args = parser.parse_args()
    if not args.write and not args.check:
        parser.error("choose --write or --check")
    if args.write and args.check:
        parser.error("--write and --check are mutually exclusive")
    warnings.simplefilter("ignore")
    files = build_golden_cases()
    target = Path(args.out)
    if args.write:
        write_corpus(target, files)
        print(
            "wrote golden corpus: "
            + ", ".join(f"{name}={len(files[name])}" for name in GOLDEN_FILES)
            + f", total={sum(len(v) for v in files.values())}"
        )
        return 0
    with tempfile.TemporaryDirectory(prefix="mojo-re-golden-check-") as temp:
        temp_dir = Path(temp)
        write_corpus(temp_dir, files)
        problems = compare_dirs(target, temp_dir)
        if problems:
            for problem in problems:
                print(problem)
            return 1
    print(
        "golden corpus drift check: OK "
        f"({sum(len(v) for v in files.values())} cases across {len(GOLDEN_FILES)} files)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
