#!/usr/bin/env python3
"""Deterministic CPython 3.12.3 `ipaddress` API inventory for PyroMojo Phase 1.

This is a reconnaissance/oracle artifact. It is intentionally independent of any
Mojo implementation and uses only the Python standard library. It refuses to run
under any interpreter other than CPython 3.12.3.

Run with the pinned oracle:

    /usr/bin/python3.12 libraries/ipaddress/scripts/probe_cpython.py \
        libraries/ipaddress/probes/cpython_api.json

or use ``--check`` to verify that the stored result file matches a fresh run.
"""

from __future__ import annotations

import argparse
import inspect
import ipaddress
import json
import sys
from pathlib import Path
from typing import Any

ORACLE_VERSION = "3.12.3"
SCHEMA_VERSION = 1
SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT = SCRIPT_DIR.parent / "probes" / "cpython_api.json"

FUNCTIONS = (
    "ip_address",
    "ip_network",
    "ip_interface",
    "summarize_address_range",
    "collapse_addresses",
    "get_mixed_type_key",
    "v4_int_to_packed",
    "v6_int_to_packed",
)

CLASSES = (
    "IPv4Address",
    "IPv6Address",
    "IPv4Network",
    "IPv6Network",
    "IPv4Interface",
    "IPv6Interface",
    "AddressValueError",
    "NetmaskValueError",
)

INSTANCES = {
    "IPv4Address": "192.168.1.10",
    "IPv6Address": "2001:db8::1",
    "IPv4Network": "192.168.1.0/24",
    "IPv6Network": "2001:db8::/32",
    "IPv4Interface": "192.168.1.10/24",
    "IPv6Interface": "2001:db8::1/64",
}


def _require_oracle() -> None:
    if sys.implementation.name != "cpython" or sys.version_info[:3] != (3, 12, 3):
        raise SystemExit(
            "probe_cpython.py requires CPython 3.12.3; got "
            f"{sys.implementation.name} {sys.version.split()[0]}"
        )


def _safe_signature(obj: Any) -> str | None:
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return None


def _class_record(name: str) -> dict[str, Any]:
    cls = getattr(ipaddress, name)
    record: dict[str, Any] = {
        "bases": [base.__name__ for base in cls.__bases__],
        "mro": [base.__name__ for base in cls.__mro__],
        "signature": _safe_signature(cls),
        "module": cls.__module__,
    }
    if name in INSTANCES:
        raw = INSTANCES[name]
        if name.startswith("IPv4Network") or name.startswith("IPv6Network"):
            instance = cls(raw)
        else:
            instance = cls(raw)
        public_attrs = sorted(attr for attr in dir(instance) if not attr.startswith("_"))
        record["public_instance_attributes"] = public_attrs
        record["public_methods"] = sorted(
            attr for attr in public_attrs if callable(getattr(instance, attr))
        )
        record["public_properties"] = sorted(
            attr for attr in public_attrs if not callable(getattr(instance, attr))
        )
    return record


def _constant_table(cls_name: str) -> dict[str, Any]:
    cls = getattr(ipaddress, cls_name)
    table: dict[str, Any] = {}
    for key in sorted(vars(cls)):
        if key.startswith("__"):
            continue
        value = getattr(cls, key)
        if isinstance(value, list):
            table[key] = [str(item) for item in value]
        elif isinstance(value, (str, int, bool)):
            table[key] = value
        else:
            table[key] = str(value)
    return table


def build_results() -> dict[str, Any]:
    _require_oracle()
    public_dir = sorted(name for name in dir(ipaddress) if not name.startswith("_"))
    exported = getattr(ipaddress, "__all__", None)
    module_functions = {name: _safe_signature(getattr(ipaddress, name)) for name in FUNCTIONS}
    classes = {name: _class_record(name) for name in CLASSES}
    constants = {
        "IPV4LENGTH": ipaddress.IPV4LENGTH,
        "IPV6LENGTH": ipaddress.IPV6LENGTH,
    }
    tables = {
        "IPv4Constants": _constant_table("_IPv4Constants"),
        "IPv6Constants": _constant_table("_IPv6Constants"),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "oracle": {
            "implementation": sys.implementation.name,
            "version": ".".join(str(part) for part in sys.version_info[:3]),
            "executable": sys.executable,
            "module_file": ipaddress.__file__,
        },
        "module_dir_public": public_dir,
        "module_all": None if exported is None else list(exported),
        "module_public_api": sorted(set(public_dir) - {"functools"}),
        "module_non_api_names": sorted(set(public_dir) & {"functools"}),
        "functions": module_functions,
        "classes": classes,
        "module_constants": constants,
        "classification_tables": tables,
    }


def canonical_json(document: dict[str, Any]) -> str:
    return json.dumps(document, indent=2, sort_keys=True, ensure_ascii=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"result JSON path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="regenerate and compare against the stored result instead of writing",
    )
    args = parser.parse_args(argv)
    text = canonical_json(build_results())
    if args.check:
        if not args.output.is_file():
            print(f"missing result file: {args.output}", file=sys.stderr)
            return 1
        if args.output.read_text(encoding="utf-8") != text:
            print(f"CPython API result drift detected in {args.output}", file=sys.stderr)
            return 1
        print(f"CPython API results match stored result: {args.output}")
        return 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text, encoding="utf-8")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
