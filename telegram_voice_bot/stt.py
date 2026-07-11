"""Speech-to-text for Telegram voice notes (.ogg)."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import config


def _ffmpeg_to_wav(src: Path, dst: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg not found — install ffmpeg to use voice notes.")
    subprocess.run(
        [ffmpeg, "-y", "-i", str(src), "-ar", "16000", "-ac", "1", str(dst)],
        check=True,
        capture_output=True,
    )


def transcribe(ogg_bytes: bytes, *, filename: str = "voice.ogg") -> str:
    """Return text from Telegram voice/audio bytes."""
    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        src = td_path / filename
        wav = td_path / "voice.wav"
        src.write_bytes(ogg_bytes)

        # 1) OpenAI Whisper API
        oai = config.env("OPENAI_API_KEY")
        if oai:
            try:
                _ffmpeg_to_wav(src, wav)
            except Exception:
                wav = src  # try raw
            import httpx

            with httpx.Client(timeout=120.0) as client:
                with open(wav, "rb") as f:
                    r = client.post(
                        "https://api.openai.com/v1/audio/transcriptions",
                        headers={"Authorization": f"Bearer {oai}"},
                        files={"file": (wav.name, f, "application/octet-stream")},
                        data={"model": "whisper-1"},
                    )
                if r.status_code >= 400:
                    raise RuntimeError(f"OpenAI STT {r.status_code}: {r.text[:200]}")
                text = (r.json() or {}).get("text") or ""
                if text.strip():
                    return text.strip()

        # 2) Groq Whisper (OpenAI-compatible)
        groq = config.env("GROQ_API_KEY")
        if groq:
            _ffmpeg_to_wav(src, wav)
            import httpx

            with httpx.Client(timeout=120.0) as client:
                with open(wav, "rb") as f:
                    r = client.post(
                        "https://api.groq.com/openai/v1/audio/transcriptions",
                        headers={"Authorization": f"Bearer {groq}"},
                        files={"file": (wav.name, f, "application/octet-stream")},
                        data={"model": "whisper-large-v3"},
                    )
                if r.status_code >= 400:
                    raise RuntimeError(f"Groq STT {r.status_code}: {r.text[:200]}")
                text = (r.json() or {}).get("text") or ""
                if text.strip():
                    return text.strip()

        # 3) Local openai-whisper if installed
        try:
            import whisper  # type: ignore

            _ffmpeg_to_wav(src, wav)
            model_name = config.env("WHISPER_MODEL") or "base"
            model = whisper.load_model(model_name)
            result = model.transcribe(str(wav))
            text = (result or {}).get("text") or ""
            if text.strip():
                return text.strip()
        except ImportError:
            pass
        except Exception as e:
            raise RuntimeError(f"Local whisper failed: {e}") from e

    raise RuntimeError(
        "No speech-to-text configured. Set OPENAI_API_KEY (Whisper) or GROQ_API_KEY, "
        "or install openai-whisper. You can still send text messages."
    )
