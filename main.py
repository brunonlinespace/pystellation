#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "suite-pythoine-component.json"


def _identity() -> tuple[str, str]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    name = data.get("name")
    version = data.get("version")
    if not isinstance(name, str) or not name.strip():
        raise RuntimeError("component manifest has no valid name")
    if not isinstance(version, str) or not version.strip():
        raise RuntimeError("component manifest has no valid version")
    return name, version


def main() -> int:
    if sys.argv[1:] == ["--version"]:
        name, version = _identity()
        print(f"{name} {version}")
        return 0

    from pystellation.app import main as app_main

    return app_main()


if __name__ == "__main__":
    raise SystemExit(main())
