"""Text-to-speech via edge-tts → mp3 bytes."""

from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

from . import config


async def _synth_async(text: str, out_path: Path) -> None:
    import edge_tts

    voice = config.env("EDGE_TTS_VOICE") or "en-US-JennyNeural"
    # Keep spoken replies shorter for Telegram limits
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(str(out_path))


def synthesize(text: str) -> bytes:
    text = (text or "").strip()
    if not text:
        raise ValueError("Empty TTS text")
    # Telegram voice-ish length: trim very long replies for audio
    max_chars = int(config.env("TTS_MAX_CHARS") or "3500")
    if len(text) > max_chars:
        text = text[: max_chars - 20] + "\n\n…(trimmed for voice)"

    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "reply.mp3"
        try:
            asyncio.run(_synth_async(text, out))
        except RuntimeError:
            # nested event loop
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(_synth_async(text, out))
            finally:
                loop.close()
        return out.read_bytes()
