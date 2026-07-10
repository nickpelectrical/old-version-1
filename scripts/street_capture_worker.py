#!/usr/bin/env python3
"""Isolated Playwright worker — no Google API key; separate from iframe Maps JS key."""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import _streets_playwright_capture  # noqa: E402


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"error": "missing payload", "status": 500}))
        return 1
    preview = "--preview" in sys.argv
    payload_path = Path(sys.argv[-1])
    data = json.loads(payload_path.read_text())
    image_bytes, err = _streets_playwright_capture(data, preview=preview)
    if err:
        print(json.dumps({"error": err[0], "status": err[1]}))
        return 0
    print(json.dumps({
        "image_b64": base64.b64encode(image_bytes).decode("ascii"),
        "status": 200,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())