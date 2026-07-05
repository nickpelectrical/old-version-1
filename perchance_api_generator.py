"""Patched perchance Generator — visible Chrome + persistent profile (Cloudflare bypass)."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Self

from playwright.async_api import Browser, BrowserContext, Playwright, async_playwright

_PERCHANCE_BOT_PATCH = True

PROFILE_DIR = Path(os.getenv("PERCHANCE_PROFILE_DIR", str(Path.home() / ".perchance_bot_chrome")))
HEADLESS = os.getenv("PERCHANCE_HEADLESS", "0").strip().lower() in ("1", "true", "yes")
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
STEALTH_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--no-sandbox",
    "--disable-dev-shm-usage",
]
STEALTH_INIT = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
window.chrome = window.chrome || { runtime: {} };
"""


class Generator:
    def __init__(self) -> None:
        super().__init__()

        self._pw: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.close()

    async def _start(self) -> None:
        if not self._pw:
            self._pw = await async_playwright().start()
        if self._context:
            return

        PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        kwargs = {
            "headless": HEADLESS,
            "args": STEALTH_ARGS,
            "viewport": {"width": 1440, "height": 900},
            "locale": "en-US",
            "user_agent": USER_AGENT,
        }
        last_err: Exception | None = None
        channels = (None,) if HEADLESS else ("chrome", None)
        for channel in channels:
            try:
                if channel:
                    self._context = await self._pw.chromium.launch_persistent_context(
                        str(PROFILE_DIR), channel=channel, **kwargs
                    )
                else:
                    self._context = await self._pw.chromium.launch_persistent_context(
                        str(PROFILE_DIR), **kwargs
                    )
                await self._context.add_init_script(STEALTH_INIT)
                return
            except Exception as e:
                last_err = e
                continue

        raise RuntimeError(
            f"Could not launch Chrome for Perchance API ({last_err}). "
            "Install Google Chrome or run: playwright install chromium"
        )

    async def close(self) -> None:
        """Close the generator and release resources."""
        if self._context:
            await self._context.close()
            self._context = None
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._pw:
            await self._pw.stop()
            self._pw = None