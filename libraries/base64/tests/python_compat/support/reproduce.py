#!/usr/bin/env python3
"""Reproduce and inspect a single base64 differential case.

Examples:
  python support/reproduce.py --family base64 --mode malformed \\
      --seed 20261253 --index 17
  python support/reproduce.py --case-json case.json
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from support.campaign import run_campaign  # noqa: E402
from support.mojo_runner import build_cli  # noqa: E402
from support.oracle import run_reference  # noqa: E402
from support.random_cases import malformed_cases, valid_cases  # noqa: E402
from support.serialization import Case, compare_case  # noqa: E402


def _case_from_json(text: str) -> Case:
    entry = json.loads(text)
    if "expected" in entry:
        return Case.from_golden(entry)
    return Case(
        op=entry["op"],
        data=bytes.fromhex(entry.get("data_hex", "")),
        altchars=(
            bytes.fromhex(entry["altchars_hex"]) if entry.get("altchars_hex") is not None else None
        ),
        map01=(bytes.fromhex(entry["map01_hex"]) if entry.get("map01_hex") is not None else None),
        ignorechars=(
            bytes.fromhex(entry["ignorechars_hex"])
            if entry.get("ignorechars_hex") is not None
            else None
        ),
        validate=bool(entry.get("validate", False)),
        casefold=bool(entry.get("casefold", False)),
        pad=bool(entry.get("pad", False)),
        foldspaces=bool(entry.get("foldspaces", False)),
        adobe=bool(entry.get("adobe", False)),
        wrapcol=int(entry.get("wrapcol", 0)),
        label=entry.get("label", "manual"),
        category=entry.get("category", "manual"),
        seed=entry.get("seed"),
        index=entry.get("index"),
        notes=entry.get("notes", ""),
        deviation=entry.get("deviation", ""),
    )


def _select_case(args: argparse.Namespace) -> Case:
    if args.case_json is not None:
        if args.case_json == "-":
            text = sys.stdin.read()
        else:
            text = Path(args.case_json).read_text(encoding="utf-8")
        return _case_from_json(text)
    if not args.family or not args.mode or args.seed is None or args.index is None:
        raise SystemExit("provide --case-json or all of --family --mode --seed --index")
    if args.index < 0:
        raise SystemExit("--index must be non-negative")
    if args.mode == "valid":
        cases = valid_cases(args.family, args.seed, args.index + 1)
    elif args.mode == "malformed":
        cases = malformed_cases(args.family, args.seed, args.index + 1)
    else:
        raise SystemExit("--mode must be valid or malformed")
    return cases[args.index]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, default=None)
    parser.add_argument("--case-json", default=None)
    parser.add_argument("--family", default=None)
    parser.add_argument("--mode", choices=["valid", "malformed"], default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--index", type=int, default=None)
    args = parser.parse_args()

    case = _select_case(args)
    if args.cli is not None:
        binary = args.cli
    else:
        with tempfile.TemporaryDirectory(prefix="base64-reproduce-") as directory:
            binary = build_cli(Path(directory) / "base64_cli")
            return _run(binary, case)
    return _run(binary, case)


def _run(binary: Path, case: Case) -> int:
    print("case:", case.describe())
    _, reference = run_reference([case])
    campaign = run_campaign(binary, [case], chunk_size=1)
    print("reference:", json.dumps(reference[0], sort_keys=True))
    if campaign.ok:
        print("native: matches reference")
        print("result: OK")
        return 0
    print("result: MISMATCH")
    print("\n\n".join(campaign.failures))
    # Also show raw native output by invoking the comparison path directly.
    try:
        from support.mojo_runner import run_native

        native = run_native(binary, [case])[0]
        print("native:", json.dumps(native, default=repr, sort_keys=True))
        compare_case(case, reference[0], native)
    except AssertionError:
        pass
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
