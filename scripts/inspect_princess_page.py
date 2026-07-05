#!/usr/bin/env python3
"""Mirror what Inspect Element / console show on the princess page."""
from __future__ import annotations

import json
import sys

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "https://percfectai.com/percper"


def main() -> int:
    logs: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("console", lambda m: logs.append(f"[{m.type}] {m.text}"))
        page.on("pageerror", lambda e: logs.append(f"[pageerror] {e}"))

        page.goto(BASE, wait_until="domcontentloaded", timeout=120_000)
        page.wait_for_timeout(3000)

        iframe_src = page.locator("iframe").first.get_attribute("src") or ""
        frame = page.frame_locator("iframe").first

        engine_info = {
            "page_url": page.url,
            "iframe_src": iframe_src,
            "title": page.title(),
            "pp_status": page.locator("#pp-status").inner_text(timeout=5000)
            if page.locator("#pp-status").count()
            else "",
            "pp_err_visible": page.locator("#pp-err").is_visible()
            if page.locator("#pp-err").count()
            else False,
            "pp_err_text": page.locator("#pp-err").inner_text(timeout=2000)
            if page.locator("#pp-err").is_visible()
            else "",
        }

        # Inside iframe (what Inspect → iframe shows)
        iframe_dom = {}
        try:
            iframe_dom["location"] = frame.locator("body").evaluate(
                "() => window.location.href"
            )
            iframe_dom["generateBtn"] = frame.locator("#generateBtn").count() > 0
            iframe_dom["princessInput"] = frame.locator("#princessInput").count() > 0
            iframe_dom["h1"] = (
                frame.locator("h1").first.inner_text(timeout=8000)
                if frame.locator("h1").count()
                else ""
            )
            iframe_dom["red_errors"] = frame.locator(
                "span.loading[style*='color:red'], .perchance-error, [class*='error']"
            ).all_inner_texts()[:5]
            iframe_dom["perchance_error_overlay"] = frame.locator("body").evaluate(
                """() => {
                  const t = document.body.innerText || '';
                  const hits = [];
                  for (const kw of ['content filter','disallowed','moderat','An error has occurred','18 or older','needs_adult']) {
                    if (t.toLowerCase().includes(kw.toLowerCase())) hits.push(kw);
                  }
                  return hits;
                }"""
            )
        except Exception as e:
            iframe_dom["inspect_error"] = str(e)

        print(json.dumps({"engine_info": engine_info, "iframe_dom": iframe_dom}, indent=2))
        print("\n--- console (last 25) ---")
        for line in logs[-25:]:
            print(line)

        browser.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())