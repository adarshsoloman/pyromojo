#!/usr/bin/env python3
"""Validate ipaddress probe JSON, TOML and Markdown local-link artifacts."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LIBRARY = ROOT / "libraries/ipaddress"
EXPECTED_ORACLE = "3.12.3"
EXPECTED_MOJO_VERSION = "Mojo 1.2.0 (2016d0cd)"


def validate_json() -> int:
    count = 0
    for path in sorted(LIBRARY.rglob("*.json")):
        document = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(document, dict):
            raise SystemExit(f"json root is not an object: {path}")
        oracle = document.get("oracle")
        if (
            isinstance(oracle, dict)
            and "version" in oracle
            and oracle["version"] != EXPECTED_ORACLE
        ):
            raise SystemExit(f"unexpected oracle version in {path}: {oracle['version']}")
        toolchain = document.get("toolchain")
        if (
            isinstance(toolchain, dict)
            and "mojo_version" in toolchain
            and toolchain["mojo_version"] != EXPECTED_MOJO_VERSION
        ):
            raise SystemExit(f"unexpected Mojo version in {path}: {toolchain['mojo_version']}")
        print(f"json ok: {path.relative_to(ROOT)}")
        count += 1
    return count


def validate_toml() -> int:
    count = 0
    for path in sorted(LIBRARY.rglob("*.toml")):
        tomllib.loads(path.read_text(encoding="utf-8"))
        print(f"toml ok: {path.relative_to(ROOT)}")
        count += 1
    return count


def validate_markdown_links() -> int:
    checked = 0
    broken: list[tuple[str, str]] = []
    for markdown in sorted(LIBRARY.rglob("*.md")):
        # Ignore code spans so examples such as [UInt64](name) are not links.
        text = re.sub(r"`[^`]*`", "", markdown.read_text(encoding="utf-8"))
        for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", text):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            checked += 1
            if not (markdown.parent / target).resolve().exists():
                broken.append((str(markdown.relative_to(ROOT)), target))
    if broken:
        for markdown, target in broken:
            print(f"broken link: {markdown} -> {target}")
        raise SystemExit(1)
    print(f"markdown local links ok: {checked}")
    return checked


def main() -> int:
    json_count = validate_json()
    toml_count = validate_toml()
    link_count = validate_markdown_links()
    print(f"summary: json={json_count} toml={toml_count} markdown_links={link_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
