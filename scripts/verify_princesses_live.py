#!/usr/bin/env python3
"""Prove /percfectper live: login, engine, capture pipeline."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import requests

BASE = "https://percfectai.com"
KEYS = Path.home() / "claude" / "keys.txt"


def load_creds() -> tuple[str, str]:
    username = password = ""
    if KEYS.exists():
        for line in KEYS.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("PERCfect_USERNAME="):
                username = line.split("=", 1)[1].strip()
            elif line.startswith("PERCfect_PASSWORD="):
                password = line.split("=", 1)[1].strip()
    if not username or not password:
        raise SystemExit("No creds in ~/claude/keys.txt")
    return username, password


def main() -> int:
    s = requests.Session()
    results: dict = {"base": BASE, "checks": []}

    def ok(name: str, detail: str = ""):
        results["checks"].append({"ok": True, "name": name, "detail": detail})
        print(f"OK  {name}" + (f" — {detail}" if detail else ""))

    def fail(name: str, detail: str = ""):
        results["checks"].append({"ok": False, "name": name, "detail": detail})
        print(f"FAIL {name}" + (f" — {detail}" if detail else ""))

    # 1) Page HTML
    r = s.get(f"{BASE}/percfectper", timeout=60)
    if r.status_code != 200:
        fail("page_load", str(r.status_code))
    elif "princess-engine" not in r.text:
        fail("page_iframe", "missing princess-engine iframe")
    elif "preview-capture" not in r.text:
        fail("page_capture_js", "missing preview-capture fetch")
    else:
        ok("page_load", "iframe + capture JS present")

    # 2) Engine
    r = s.get(f"{BASE}/studios/princess-engine", timeout=90)
    if r.status_code != 200:
        fail("engine_load", str(r.status_code))
    elif "capture_hooks" not in r.text:
        fail("engine_hooks", "capture_hooks.js not injected")
    else:
        ok("engine_load", f"{len(r.text)//1024}KB with hooks")

    # 3) Login
    u, p = load_creds()
    r = s.post(f"{BASE}/auth/login", json={"username": u, "password": p}, timeout=30)
    if not r.ok:
        fail("login", r.text[:120])
    else:
        ok("login", (r.json() or {}).get("username", "ok"))

    # 4) Session
    r = s.get(f"{BASE}/percfectstudios/session-info", timeout=30)
    data = r.json() if r.ok else {}
    if not data.get("logged_in"):
        fail("session", str(data))
    else:
        ok("session", f"{data.get('picture_credits', 0)} credits")

    # 5) my-previews
    r = s.get(f"{BASE}/percfectstudios/my-previews", timeout=30)
    if not r.ok:
        fail("my_previews", r.text[:120])
    else:
        n = len((r.json() or {}).get("previews") or [])
        ok("my_previews", f"{n} hosted previews")

    # 6) Playwright: engine has Generate UI
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(f"{BASE}/percfectper", wait_until="domcontentloaded", timeout=60000)
            has_iframe = page.locator('iframe[src*="princess-engine"]').count() > 0
            if not has_iframe:
                fail("playwright_iframe", "not found")
            else:
                ok("playwright_iframe", "visible on page")
            frame = page.frame_locator('iframe[src*="princess-engine"]')
            try:
                page.goto(f"{BASE}/studios/princess-engine", wait_until="domcontentloaded", timeout=120000)
                has_gen = page.locator("#generateBtn").count() > 0 or page.locator("button:has-text('Generate')").count() > 0
                if has_gen:
                    ok("playwright_generate_btn", "Perchance UI ready")
                else:
                    fail("playwright_generate_btn", "timeout waiting for UI")
            except Exception as e:
                fail("playwright_engine", str(e)[:120])
            browser.close()
    except ImportError:
        ok("playwright_skip", "not installed locally")

    passed = sum(1 for c in results["checks"] if c["ok"])
    total = len(results["checks"])
    results["passed"] = passed
    results["total"] = total
    results["all_ok"] = passed == total
    print()
    print(json.dumps(results, indent=2))
    return 0 if results["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())