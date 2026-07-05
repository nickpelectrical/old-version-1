"""Perchance Bot engine — live perchance.org/o3m0yoyo03 generate + capture.

Used by perchance_bot.py. Visible Chrome only (headless gets 403 on image API).
"""
from __future__ import annotations

import asyncio
import base64
from io import BytesIO
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import requests
from PIL import Image

from perchance_princess import (
    DEFAULT_COUNT,
    PERCHANCE_URL,
    PRINCESSES,
    normalize_princess_key,
)

MIN_IMAGE_BYTES = 10_000
BATCH_TIMEOUT_SEC = 300
POLL_INTERVAL_SEC = 2
CF_WAIT_SEC = 240
PROFILE_DIR = Path.home() / ".perchance_bot_chrome"
HOOKS_FILE = Path(__file__).resolve().parent / "static" / "perchance" / "capture_hooks.js"
USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
STEALTH_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-infobars",
    "--window-size=1440,900",
]
STEALTH_INIT = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
window.chrome = window.chrome || { runtime: {} };
Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3] });
Object.defineProperty(navigator, 'languages', { get: () => ['en-US', 'en'] });
"""

_ALLOWED_HOSTS = (
    "user-uploads.perchance.org",
    "user.uploads.dev",
    "image.pollinations.ai",
    "image-generation.perchance.org",
    "i.pollinations.ai",
    "cdn.pollinations.ai",
)


def _url_allowed(url: str) -> bool:
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return False
    return any(host == h or host.endswith("." + h) for h in _ALLOWED_HOSTS)


def validate_image_bytes(data: bytes, min_size: int = MIN_IMAGE_BYTES) -> bool:
    if not data or len(data) < min_size:
        return False
    try:
        img = Image.open(BytesIO(data))
        img.verify()
        fmt = (img.format or "").upper()
        return fmt in ("JPEG", "JPG", "PNG", "WEBP")
    except Exception:
        return False


def _download_url(url: str) -> Optional[bytes]:
    if not _url_allowed(url):
        return None
    try:
        resp = requests.get(url, timeout=120, headers={"User-Agent": "PercfectStudios/1.0"})
        if resp.ok and validate_image_bytes(resp.content):
            return resp.content
    except Exception:
        pass
    return None


def _data_url_to_bytes(data_url: str) -> Optional[bytes]:
    if not data_url or not data_url.startswith("data:image/"):
        return None
    try:
        _header, _comma, b64 = data_url.partition(",")
        raw = base64.b64decode(b64)
        return raw if validate_image_bytes(raw) else None
    except Exception:
        return None


async def _inject_stealth(page) -> None:
    await page.add_init_script(STEALTH_INIT)


async def _nudge_cloudflare(page) -> bool:
    """Try to click Turnstile / verify UI inside Cloudflare iframes."""
    clicked = False
    for frame in page.frames:
        url = (frame.url or "").lower()
        if "cloudflare" not in url and "turnstile" not in url:
            continue
        for sel in (
            "input[type=checkbox]",
            ".ctp-checkbox-label",
            "#challenge-stage",
            "label.ctp-checkbox-label",
            "button",
        ):
            try:
                loc = frame.locator(sel).first
                if await loc.count() > 0:
                    await loc.click(timeout=1500, force=True)
                    clicked = True
                    await asyncio.sleep(2)
            except Exception:
                continue
    try:
        body = page.locator("body")
        box = await body.bounding_box()
        if box:
            await page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    except Exception:
        pass
    return clicked


async def _wait_cloudflare_clear(page, *, label: str = "page") -> bool:
    """Wait until Cloudflare interstitial is gone (or timeout)."""
    elapsed = 0
    warned = False
    last_title = ""
    while elapsed < CF_WAIT_SEC:
        try:
            title = await page.title()
        except Exception:
            title = ""
        if title != last_title:
            print(f"  CF [{label}]: {title or '(loading)'}")
            last_title = title

        if not await _is_cloudflare(page):
            return True

        if not warned:
            print("  >>> Cloudflare bouncer — click the checkbox in Chrome if you see it <<<")
            warned = True

        await _nudge_cloudflare(page)
        if elapsed > 0 and elapsed % 30 == 0:
            try:
                await page.reload(wait_until="domcontentloaded", timeout=60000)
            except Exception:
                pass

        await asyncio.sleep(2)
        elapsed += 2

    return not await _is_cloudflare(page)


async def _sneak_to_generator(page, target_url: str):
    """Warm perchance.org cookies, then load generator past Cloudflare."""
    print("  Sneaking past Cloudflare (warm session on perchance.org)...")
    await page.goto("https://perchance.org", wait_until="domcontentloaded", timeout=120000)
    await _wait_cloudflare_clear(page, label="perchance.org")
    await _dismiss_content_warning(page)
    await asyncio.sleep(1.5)
    print(f"  Loading generator {target_url}...")
    await page.goto(target_url, wait_until="domcontentloaded", timeout=120000)
    await _wait_cloudflare_clear(page, label="percfectper")


async def _is_cloudflare(page) -> bool:
    try:
        title = (await page.title()).lower()
    except Exception:
        return True
    blocked = (
        "just a moment",
        "checking your browser",
        "attention required",
        "please wait",
        "ddos",
    )
    return any(token in title for token in blocked)


async def _dismiss_content_warning(page) -> bool:
    """Click through Perchance age/content gates when present."""
    for frame in page.frames:
        try:
            clicked = await frame.evaluate(
                """() => {
                    const words = [
                        'enter', 'continue', 'yes', 'i understand', 'accept',
                        'proceed', 'view content', 'i am 18', '18+'
                    ];
                    for (const el of document.querySelectorAll('button, a, [role=button]')) {
                        const t = (el.textContent || '').trim().toLowerCase();
                        if (!t) continue;
                        if (words.some(w => t.includes(w))) {
                            el.click();
                            return true;
                        }
                    }
                    return false;
                }"""
            )
            if clicked:
                await asyncio.sleep(2)
                return True
        except Exception:
            continue
    return False


async def _find_generator_frame(page):
    """Return the frame that hosts the real princess generator (not devtools selects)."""
    for candidate in [page, *page.frames]:
        try:
            has_ui = await candidate.evaluate(
                """() => !!(
                    document.getElementById('princessInput')
                    && document.getElementById('generateBtn')
                )"""
            )
            if has_ui:
                return candidate
        except Exception:
            continue
    return None


async def _wait_for_generator(page, timeout_sec: int = CF_WAIT_SEC):
    """Wait out Cloudflare and content warnings until the generator UI loads."""
    elapsed = 0
    last_title = ""
    warned = False
    while elapsed < timeout_sec:
        try:
            title = await page.title()
        except Exception:
            title = ""
        if title != last_title:
            print(f"  Page: {title or '(loading)'}")
            last_title = title

        if await _is_cloudflare(page):
            if not warned:
                print("  >>> Click Cloudflare checkbox in Chrome — bot is waiting <<<")
                warned = True
            await _nudge_cloudflare(page)
            await asyncio.sleep(2)
            elapsed += 2
            continue

        await _dismiss_content_warning(page)
        frame = await _find_generator_frame(page)
        if frame:
            print("  Generator UI ready.")
            return frame

        await asyncio.sleep(2)
        elapsed += 2

    return None


async def _select_princess(frame, princess_key: str) -> None:
    key = normalize_princess_key(princess_key)
    desc = PRINCESSES.get(key, "")
    picked = await frame.evaluate(
        """([key, desc]) => {
            const sel = document.getElementById('princessInput') || document.querySelector('select');
            if (!sel) return false;
            const keyLow = (key || '').toLowerCase();
            const descLow = (desc || '').toLowerCase();
            for (const opt of sel.options) {
                const t = (opt.text || '').toLowerCase();
                const v = (opt.value || '').toLowerCase();
                if (t === keyLow || v === keyLow || t.includes(keyLow) || v.includes(keyLow)
                    || (descLow && (v === descLow || v.includes(descLow.slice(0, 24))))) {
                    sel.value = opt.value;
                    sel.dispatchEvent(new Event('change', { bubbles: true }));
                    return true;
                }
            }
            return false;
        }""",
        [key, desc],
    )
    if not picked:
        raise RuntimeError(f"Could not select princess '{key}' in generator.")


async def _click_generate(frame) -> None:
    btn = await frame.query_selector("#generateBtn")
    if btn:
        await btn.click(force=True)
        return
    clicked = await frame.evaluate("""() => {
        const b = document.getElementById('generateBtn')
            || [...document.querySelectorAll('button')].find(x => (x.textContent || '').includes('Generate'));
        if (!b) return false;
        b.click();
        return true;
    }""")
    if not clicked:
        raise RuntimeError("Generate button not found on Perchance generator.")


async def _install_capture_hooks(page) -> None:
    await page.evaluate(
        """() => {
            window.__percfectCaptured = window.__percfectCaptured || [];
            window.__percfectBlobData = window.__percfectBlobData || [];
            if (window.__percfectHookInstalled) return;
            window.__percfectHookInstalled = true;
            window.addEventListener('message', (e) => {
                const d = e && e.data;
                if (!d) return;
                if (d.type === 'percfect-studio-image' && d.url) {
                    window.__percfectCaptured.push(d.url);
                }
                if (d.type === 'percfect-studio-blob' && d.data) {
                    window.__percfectBlobData.push(d.data);
                }
            });
        }"""
    )
    if HOOKS_FILE.exists():
        hooks = HOOKS_FILE.read_text(encoding="utf-8")
        await page.add_init_script(hooks + "\n")


async def _collect_hook_urls(page) -> list[str]:
    try:
        urls = await page.evaluate("() => window.__percfectCaptured || []")
        return [u for u in urls if isinstance(u, str) and _url_allowed(u)]
    except Exception:
        return []


async def _collect_hook_blobs(page) -> list[bytes]:
    try:
        blobs = await page.evaluate("() => window.__percfectBlobData || []")
        out: list[bytes] = []
        for data_url in blobs:
            raw = _data_url_to_bytes(data_url)
            if raw:
                out.append(raw)
        await page.evaluate("() => { window.__percfectBlobData = []; }")
        return out
    except Exception:
        return []


async def _collect_inline_data_images(page, frame) -> list[bytes]:
    out: list[bytes] = []
    for candidate in [frame, page, *page.frames]:
        try:
            data_urls = await candidate.evaluate(
                """() => [...document.querySelectorAll('img[src^=\"data:image\"]')]
                    .map(i => i.src).filter(s => s && s.length > 500)"""
            )
            for data_url in data_urls:
                raw = _data_url_to_bytes(data_url)
                if raw:
                    out.append(raw)
        except Exception:
            continue
    return out


async def _download_via_context(context, url: str) -> Optional[bytes]:
    """Download using browser session cookies (not bare requests)."""
    try:
        resp = await context.request.get(url, timeout=120_000)
        if resp.ok:
            body = await resp.body()
            if validate_image_bytes(body):
                return body
    except Exception:
        pass
    return None


async def _collect_dom_urls(page, frame) -> list[str]:
    urls: list[str] = []
    for candidate in [frame, page, *page.frames]:
        try:
            found = await candidate.evaluate(
                """() => {
                    const out = [];
                    const seen = new Set();
                    const add = (u) => {
                        if (!u || seen.has(u)) return;
                        seen.add(u);
                        out.push(u);
                    };
                    document.querySelectorAll(
                        '#imageGridCtn img, [id*="imageGrid"] img, img[src]'
                    ).forEach((img) => {
                        if (img.naturalWidth > 80 || img.width > 80) add(img.src);
                    });
                    return out;
                }"""
            )
            urls.extend(found)
        except Exception:
            continue
    out: list[str] = []
    seen: set[str] = set()
    for u in urls:
        if not u or u in seen:
            continue
        seen.add(u)
        if u.startswith("data:image/"):
            continue
        if _url_allowed(u):
            out.append(u)
    return out


async def _collect_data_urls(page) -> list:
    found = []
    for frame in page.frames:
        try:
            data_url = await frame.evaluate(
                "() => typeof textToImagePluginOutput !== 'undefined'"
                " && textToImagePluginOutput.dataUrl"
                " ? textToImagePluginOutput.dataUrl : null",
                timeout=1000,
            )
            if data_url:
                raw = _data_url_to_bytes(data_url)
                if raw:
                    found.append(raw)
        except Exception:
            pass
    return found


def _ensure_chromium() -> None:
    """Install Chromium on first run if Render build cache missed it."""
    import os
    import subprocess
    import sys

    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
    try:
        from playwright._impl._driver import compute_driver_executable
        from playwright._impl._browser_type import BrowserType

        driver = compute_driver_executable()
        subprocess.run(
            [sys.executable, driver, "install", "chromium"],
            check=False,
            capture_output=True,
            timeout=120,
        )
    except Exception:
        subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            check=False,
            capture_output=True,
            timeout=120,
        )


async def _open_browser(pw, headless: bool):
    """Real Chrome + persistent profile — CF cookies survive between runs."""
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    kwargs = {
        "headless": headless,
        "args": STEALTH_ARGS,
        "ignore_default_args": ["--enable-automation"],
        "viewport": {"width": 1440, "height": 900},
        "locale": "en-US",
        "user_agent": USER_AGENT,
    }
    for channel in ("chrome", None):
        try:
            if channel:
                ctx = await pw.chromium.launch_persistent_context(
                    str(PROFILE_DIR), channel=channel, **kwargs
                )
            else:
                ctx = await pw.chromium.launch_persistent_context(str(PROFILE_DIR), **kwargs)
            await ctx.add_init_script(STEALTH_INIT)
            return ctx
        except Exception:
            continue
    raise RuntimeError("Could not launch Chrome for Perchance Bot.")


async def _batch_async(
    princess_key: str,
    count: int = DEFAULT_COUNT,
    *,
    headless: bool = True,
    perchance_url: str | None = None,
) -> list:
    from playwright.async_api import async_playwright

    _ensure_chromium()
    count = max(1, min(10, int(count)))
    target_url = perchance_url or PERCHANCE_URL
    url_set = set()
    byte_list = []
    seen_hashes = set()

    def _add_bytes(data: bytes) -> None:
        if not validate_image_bytes(data):
            return
        digest = str(len(data)) + data[:64].hex()
        if digest in seen_hashes:
            return
        seen_hashes.add(digest)
        byte_list.append(data)

    if headless:
        print("Perchance Bot requires visible Chrome (headless blocked by Perchance).")
        headless = False

    async with async_playwright() as pw:
        context = await _open_browser(pw, headless=False)
        page = context.pages[0] if context.pages else await context.new_page()
        await _inject_stealth(page)
        await _install_capture_hooks(page)
        embed_403 = 0

        async def on_response(response):
            nonlocal embed_403
            url = response.url
            if "image-generation.perchance.org" in url and response.status == 403:
                embed_403 += 1
            if not _url_allowed(url):
                return
            ct = (response.headers.get("content-type") or "").lower()
            if "image" in ct and response.status == 200:
                try:
                    body = await response.body()
                    _add_bytes(body)
                except Exception:
                    url_set.add(url.split("?")[0])

        page.on("response", on_response)
        await _sneak_to_generator(page, target_url)

        frame = await _wait_for_generator(page)
        if not frame:
            await context.close()
            raise RuntimeError(
                f"Generator not found on {target_url}. "
                "Click through any warning in Chrome, then run again."
            )

        await _select_princess(frame, princess_key)
        print(f"Generating {count} images for {princess_key}...")
        await _click_generate(frame)

        elapsed = 0
        while len(byte_list) < count and elapsed < BATCH_TIMEOUT_SEC:
            await asyncio.sleep(POLL_INTERVAL_SEC)
            elapsed += POLL_INTERVAL_SEC
            for raw in await _collect_data_urls(page):
                _add_bytes(raw)
            for raw in await _collect_inline_data_images(page, frame):
                _add_bytes(raw)
            for raw in await _collect_hook_blobs(page):
                _add_bytes(raw)
            for url in await _collect_hook_urls(page):
                norm = url.split("?")[0]
                if norm in url_set:
                    continue
                data = await _download_via_context(context, url) or _download_url(url)
                if data:
                    url_set.add(norm)
                    _add_bytes(data)
            for url in await _collect_dom_urls(page, frame):
                norm = url.split("?")[0]
                if norm in url_set:
                    continue
                data = await _download_via_context(context, url) or _download_url(url)
                if data:
                    url_set.add(norm)
                    _add_bytes(data)
            if byte_list:
                print(f"  Captured {len(byte_list)}/{count}...")

        await context.close()

    if not byte_list:
        hint = (
            "Perchance image API returned 403 — click through warnings in Chrome and retry."
            if embed_403 > 0
            else "No images appeared — wait for Generate to finish or click Generate yourself."
        )
        raise RuntimeError(
            f"No images captured from {target_url} within {BATCH_TIMEOUT_SEC}s. {hint}"
        )
    return byte_list[:count]


def run_princess_batch(
    princess_key: str,
    count: int = DEFAULT_COUNT,
    *,
    headless: bool = False,
    perchance_url: str | None = None,
) -> list:
    def _run() -> list:
        return asyncio.run(
            _batch_async(
                princess_key,
                count,
                headless=headless,
                perchance_url=perchance_url,
            )
        )

    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                return pool.submit(_run).result()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(
        _batch_async(
            princess_key,
            count,
            headless=headless,
            perchance_url=perchance_url,
        )
    )
