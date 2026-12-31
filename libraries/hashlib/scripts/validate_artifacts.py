"""Validate hashlib JSON, TOML, and Markdown local-link artifacts."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LIBRARY = ROOT / "libraries/hashlib"


def validate_json() -> int:
    count = 0
    for path in sorted(LIBRARY.rglob("*.json")):
        json.loads(path.read_text())
        print(f"json ok: {path.relative_to(ROOT)}")
        count += 1
    return count


def validate_toml() -> int:
    count = 0
    for path in (ROOT / "pixi.toml", ROOT / "libraries/binascii/pixi.toml"):
        if path.exists():
            tomllib.loads(path.read_text())
            print(f"toml ok: {path.relative_to(ROOT)}")
            count += 1
    return count


def validate_markdown_links() -> int:
    checked = 0
    broken: list[tuple[str, str]] = []
    for md in sorted(LIBRARY.rglob("*.md")):
        # Ignore code spans so examples such as [UInt64](name) are not links.
        text = re.sub(r"`[^`]*`", "", md.read_text())
        for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", text):
            target = match.group(1).strip()
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            checked += 1
            if not (md.parent / target).resolve().exists():
                broken.append((str(md.relative_to(ROOT)), target))
    if broken:
        for md, target in broken:
            print(f"broken link: {md} -> {target}")
        raise SystemExit(1)
    print(f"markdown local links ok: {checked}")
    return checked


def main() -> int:
    validate_json()
    validate_toml()
    validate_markdown_links()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
