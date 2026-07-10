#!/usr/bin/env python3
"""Smoke test Street View preview + capture helpers."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import _streets_playwright_capture  # noqa: E402


def main():
    payload = {
        "mode": "streetview",
        "lat": 40.7580,
        "lng": -73.9855,
        "heading": 34,
        "pitch": 10,
        "fov": 90,
    }
    print("preview…")
    prev, err = _streets_playwright_capture(payload, preview=True)
    if err:
        print("PREVIEW FAIL:", err)
        return 1
    print(f"preview ok: {len(prev)} bytes")

    print("capture…")
    full, err = _streets_playwright_capture(payload, preview=False)
    if err:
        print("CAPTURE FAIL:", err)
        return 1
    print(f"capture ok: {len(full)} bytes")
    out = ROOT / "output" / "street_capture_test.jpg"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(full)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())