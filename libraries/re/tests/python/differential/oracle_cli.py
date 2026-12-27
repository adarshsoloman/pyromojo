"""JSONL CPython 3.12.3 oracle runner for mojo_re Phase 3.

Run strictly with /usr/bin/python3.12:

    /usr/bin/python3.12 libraries/re/tests/python/differential/oracle_cli.py \
        --input cases.jsonl --output results.jsonl

It reads one case per JSON line and writes one oracle result per JSON line.
The driver Python (3.13) never evaluates regex behavior itself.
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

PYTHON_ROOT = Path(__file__).resolve().parents[1]
if str(PYTHON_ROOT) not in sys.path:
    sys.path.insert(0, str(PYTHON_ROOT))

from differential.re_oracle_model import (  # noqa: E402
    ensure_oracle_interpreter,
    evaluate_case_result,
)


def main() -> int:
    ensure_oracle_interpreter()
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="JSONL case input path")
    parser.add_argument("--output", required=True, help="JSONL result output path")
    args = parser.parse_args()
    warnings.simplefilter("ignore")
    source = Path(args.input)
    target = Path(args.output)
    results = []
    with source.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            case = json.loads(line)
            results.append(evaluate_case_result(case))
    with target.open("w", encoding="utf-8", newline="\n") as handle:
        for result in results:
            handle.write(json.dumps(result, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
