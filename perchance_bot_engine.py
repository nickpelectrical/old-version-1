"""Perchance Bot engine — image-generation.perchance.org API (proxy download fix)."""
from __future__ import annotations

import asyncio
import importlib
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

STUDIOS = Path(__file__).resolve().parent
PATCH_SRC = STUDIOS / "perchance_api_imagegenerator.py"
GENERATOR_PATCH_SRC = STUDIOS / "perchance_api_generator.py"
CONDA_PYTHON = Path("/usr/local/Caskroom/miniconda/base/bin/python3")
MIN_IMAGE_BYTES = 10_000
MAX_RETRIES = 4
RETRY_DELAY_SEC = 5.0
BETWEEN_IMAGES_SEC = 2.5


def _python_exe() -> str:
    return str(CONDA_PYTHON if CONDA_PYTHON.exists() else sys.executable)


def ensure_dependencies() -> None:
    """Ensure perchance + playwright are importable (Chromium installed at build time)."""
    try:
        import perchance  # noqa: F401
        import playwright  # noqa: F401
        return
    except ImportError:
        pass
    py = _python_exe()
    print("Installing perchance + playwright...")
    subprocess.check_call([py, "-m", "pip", "install", "perchance", "playwright", "-q"])


def _patch_perchance_module(src: Path, dest_name: str, marker: str, label: str) -> None:
    if not src.exists():
        raise RuntimeError(f"Missing patch file: {src}")

    import perchance

    dest = Path(perchance.__file__).parent / dest_name
    src_text = src.read_text(encoding="utf-8")
    dest_text = dest.read_text(encoding="utf-8") if dest.exists() else ""
    if dest_text == src_text:
        return

    shutil.copy2(src, dest)
    print(f"Applied Perchance {label} patch.")


def apply_api_patch() -> None:
    """Patch pip perchance package with proxy download + Chrome auth fixes."""
    _patch_perchance_module(
        PATCH_SRC,
        "imagegenerator.py",
        "_find_proxy_download",
        "API proxy-download",
    )
    _patch_perchance_module(
        GENERATOR_PATCH_SRC,
        "generator.py",
        "_PERCHANCE_BOT_PATCH",
        "Chrome auth",
    )
    importlib.reload(importlib.import_module("perchance.generator"))
    importlib.reload(importlib.import_module("perchance.imagegenerator"))


def bootstrap() -> None:
    ensure_dependencies()
    apply_api_patch()


_loop: asyncio.AbstractEventLoop | None = None
_loop_thread: threading.Thread | None = None
_loop_lock = threading.Lock()
_gen = None
_gen_lock = threading.Lock()


def _start_async_loop() -> asyncio.AbstractEventLoop:
    global _loop, _loop_thread

    def _run() -> None:
        global _loop
        _loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_loop)
        _loop.run_forever()

    _loop_thread = threading.Thread(target=_run, name="perchance-loop", daemon=True)
    _loop_thread.start()
    for _ in range(200):
        if _loop is not None:
            return _loop
        time.sleep(0.05)
    raise RuntimeError("Failed to start async loop for princess generate")


def _run_coro(coro, *, timeout: float = 240.0):
    global _loop
    with _loop_lock:
        if _loop is None or not _loop.is_running():
            _start_async_loop()
    assert _loop is not None
    return asyncio.run_coroutine_threadsafe(coro, _loop).result(timeout=timeout)


async def _shared_generator():
    """One browser per worker — reused across generate requests."""
    global _gen
    with _gen_lock:
        if _gen is not None:
            return _gen
        bootstrap()
        from perchance import ImageGenerator
        from perchance.imagegenerator import ImageGenerator as IG, _prime_adult_consent

        gen = ImageGenerator()
        await gen._start()
        if gen._context and not IG._adult_primed:
            await _prime_adult_consent(gen._context)
            IG._adult_primed = True
        _gen = gen
        return _gen


def generate_one_sync(
    prompt: str,
    *,
    negative_prompt: str,
    shape: str = "square",
) -> bytes:
    async def _do() -> bytes:
        gen = await _shared_generator()
        return await generate_one(gen, prompt, negative_prompt=negative_prompt, shape=shape)

    return _run_coro(_do())


async def generate_one(
    gen,
    prompt: str,
    *,
    negative_prompt: str,
    shape: str = "square",
) -> bytes:
    from perchance import errors as pc_errors

    last_err: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            result = await gen.image(
                prompt,
                negative_prompt=negative_prompt,
                shape=shape,
                guidance_scale=7.0,
            )
            bio = await result.download()
            data = bio.getvalue()
            if len(data) < MIN_IMAGE_BYTES:
                raise RuntimeError(f"Image too small ({len(data)} bytes)")
            return data
        except pc_errors.RateLimitError as e:
            last_err = e
            wait = RETRY_DELAY_SEC * attempt
            print(f"       rate limited — retry in {wait:.0f}s ({attempt}/{MAX_RETRIES})")
            await asyncio.sleep(wait)
        except Exception as e:
            last_err = e
            if attempt < MAX_RETRIES:
                wait = RETRY_DELAY_SEC
                print(f"       error: {e} — retry in {wait:.0f}s ({attempt}/{MAX_RETRIES})")
                await asyncio.sleep(wait)
            else:
                raise
    raise RuntimeError(f"Failed after {MAX_RETRIES} attempts: {last_err}")


async def generate_batch(
    princess: str,
    count: int,
    *,
    build_prompts,
    neg_prompt: str,
) -> list[bytes]:
    bootstrap()

    # Import after patch
    from perchance import ImageGenerator

    prompts = build_prompts(princess, count)
    images: list[bytes] = []

    print(f"Perchance API: generating {count} images...")
    async with ImageGenerator() as gen:
        for i, prompt in enumerate(prompts, 1):
            print(f"  [{i}/{count}] {prompt[:72]}...")
            if i > 1:
                await asyncio.sleep(BETWEEN_IMAGES_SEC)
            data = await generate_one(gen, prompt, negative_prompt=neg_prompt)
            images.append(data)
            print(f"       {len(data) // 1024} KB OK")

    return images


async def verify() -> bool:
    """Generate one test image to confirm the bot works."""
    sys.path.insert(0, str(STUDIOS))
    from perchance_princess import NEG_PROMPT, build_princess_prompts

    images = await generate_batch(
        "Jasmine",
        1,
        build_prompts=build_princess_prompts,
        neg_prompt=NEG_PROMPT,
    )
    return len(images) == 1 and len(images[0]) >= MIN_IMAGE_BYTES