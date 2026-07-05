from __future__ import annotations

import asyncio
import base64
import io
import random
from typing import Any, Literal
from urllib.parse import urljoin

import aiofiles

from . import errors
from .generator import Generator

CF_WAIT_SEC = 90


def _find_proxy_download(value: Any) -> str | None:
    """Find the proxy image download path or token in a generate response."""
    if isinstance(value, str):
        if "downloadTemporaryImageViaProxy" in value:
            return value
        if value.startswith("v1.") and len(value) > 80:
            return f"/downloadTemporaryImageViaProxy?t={value}"
        return None

    if isinstance(value, dict):
        for item in value.values():
            result = _find_proxy_download(item)
            if result:
                return result
        return None

    if isinstance(value, list):
        for item in value:
            result = _find_proxy_download(item)
            if result:
                return result

    return None


def _extract_user_key(content: str) -> str | None:
    key_entry = content.find('"userKey":"')
    if key_entry == -1:
        return None
    start_index = key_entry + len('"userKey":"')
    end_index = content.find('"', start_index)
    if end_index == -1:
        return None
    key = content[start_index:end_index]
    return key or None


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


async def _wait_for_user_key(page) -> str:
    """Poll verifyUser until userKey appears (Cloudflare may need a moment)."""
    elapsed = 0
    last_title = ""
    while elapsed < CF_WAIT_SEC:
        content = await page.content()
        key = _extract_user_key(content)
        if key:
            return key
        if "too_many_requests" in content:
            raise errors.RateLimitError("Rate limit exceeded")

        try:
            title = await page.title()
        except Exception:
            title = ""
        if title != last_title:
            print(f"       verifyUser: {title or '(loading)'}")
            last_title = title
        if await _is_cloudflare(page):
            if elapsed == 0:
                print("       Chrome opened — click through Cloudflare if you see a check")
            await asyncio.sleep(2)
            elapsed += 2
            continue

        await asyncio.sleep(1)
        elapsed += 1

    raise errors.AuthenticationError(
        "Failed to retrieve user key (Cloudflare timeout). "
        "Run again and complete any browser check."
    )


class ImageResult:
    """Image generation result."""

    def __init__(
        self,
        *,
        generator: "ImageGenerator",
        image_id: str,
        file_extension: str,
        seed: int,
        prompt: str,
        width: int,
        height: int,
        guidance_scale: float,
        negative_prompt: str | None,
        maybe_nsfw: bool,
        proxy_download: str | None = None,
    ) -> None:
        self._generator: ImageGenerator = generator
        self.image_id: str = image_id
        self.file_extension: str = file_extension
        self.seed: int = seed
        self.prompt: str = prompt
        self.width: int = width
        self.height: int = height
        self.guidance_scale: float = guidance_scale
        self.negative_prompt: str | None = negative_prompt
        self.maybe_nsfw: bool = maybe_nsfw
        self.proxy_download: str | None = proxy_download

    def __str__(self) -> str:
        return f"{self.image_id}.{self.file_extension}"

    @property
    def size(self) -> tuple[int, int]:
        return self.width, self.height

    async def download(self) -> io.BytesIO:
        urls = []
        if self.proxy_download:
            urls.append(urljoin(self._generator.BASE_URL + "/", self.proxy_download))
        urls.append(
            f"{self._generator.BASE_URL}/downloadTemporaryImage"
            f"?imageId={self.image_id}"
        )

        async with await self._generator._context.new_page() as page:
            await page.goto(
                f"{self._generator.BASE_URL}/verifyUser"
                f"?thread=0"
                f"&__cacheBust={random.random()}"
            )

            response_data = await page.evaluate(
                """
                async (urls) => {
                    const failures = [];
                    for (const url of urls) {
                        const response = await fetch(url);
                        if (!response.ok) {
                            failures.push(`${response.status} ${url}`);
                            continue;
                        }
                        const blob = await response.blob();
                        const base64 = await new Promise(resolve => {
                            const reader = new FileReader();
                            reader.onloadend = () => {
                                resolve(reader.result.split(",")[1]);
                            };
                            reader.readAsDataURL(blob);
                        });
                        return { ok: true, data: base64 };
                    }
                    return { ok: false, failures };
                }
                """,
                urls,
            )

            if not response_data["ok"]:
                raise errors.ConnectionError(
                    f"Failed to download image: {response_data['failures']}"
                )

            data = base64.b64decode(response_data["data"])
            return io.BytesIO(data)

    async def save(self, filename: str | None = None) -> None:
        file = filename or f"{self.image_id}.{self.file_extension}"
        async with aiofiles.open(file, "wb") as f:
            img = await self.download()
            await f.write(img.read())


class ImageGenerator(Generator):
    """AI image generator — Perchance image-generation.perchance.org API."""

    BASE_URL = "https://image-generation.perchance.org/api"

    async def image(
        self,
        prompt: str,
        *,
        negative_prompt: str | None = None,
        seed: int = -1,
        shape: Literal["portrait", "square", "landscape"] = "square",
        guidance_scale: float = 7.0,
    ) -> ImageResult:
        if shape == "portrait":
            resolution = "512x768"
        elif shape == "square":
            resolution = "768x768"
        elif shape == "landscape":
            resolution = "768x512"
        else:
            raise ValueError(f"Invalid shape: {shape}")

        await self._start()

        async with await self._context.new_page() as page:
            await page.goto(
                f"{self.BASE_URL}/verifyUser"
                f"?thread=0"
                f"&__cacheBust={random.random()}",
                wait_until="domcontentloaded",
            )
            key = await _wait_for_user_key(page)

            url = (
                f"{self.BASE_URL}/generate"
                f"?userKey={key}"
                f"&requestId=aiImageCompletion{random.randint(0, 2**30)}"
                f"&__cacheBust={random.random()}"
            )
            body = {
                "generatorName": "ai-image-generator",
                "channel": "ai-text-to-image-generator",
                "subChannel": "public",
                "prompt": prompt,
                "negativePrompt": negative_prompt or "",
                "seed": seed,
                "resolution": resolution,
                "guidanceScale": guidance_scale,
            }

            response = await page.evaluate(
                """
                async ({ url, body }) => {
                    const response = await fetch(url, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(body)
                    });
                    return await response.json();
                }
                """,
                {"url": url, "body": body},
            )

            return ImageResult(
                generator=self,
                image_id=response["imageId"],
                file_extension=response["fileExtension"],
                seed=response["seed"],
                prompt=response["prompt"],
                width=response["width"],
                height=response["height"],
                guidance_scale=response["guidanceScale"],
                negative_prompt=response["negativePrompt"],
                maybe_nsfw=response["maybeNsfw"],
                proxy_download=_find_proxy_download(response),
            )