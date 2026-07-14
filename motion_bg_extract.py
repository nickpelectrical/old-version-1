"""Motion video background extraction — PoYo primary, MediaPipe fallback.

Used by the /api/analyze-motion pipeline (see app.py MOTION_ANALYZER_URL path).

Flow:
  1. If POYO_API_KEY set and source video has a public https URL → PoYo
     model poyo-ai/video-background-removal (transparent webm_vp9).
  2. On any PoYo failure → existing analyzer character plate (MediaPipe).
  3. Always report which engine produced the character plate.

Does not replace skeletal / dual-track / stage analysis — only the
background-removal (character plate) step.
"""

from __future__ import annotations

import logging
from typing import Any, Callable, Dict, Optional

log = logging.getLogger(__name__)


def try_poyo_character_plate(video_url: str) -> Dict[str, Any]:
    """Attempt PoYo BG removal. Raises on failure (caller falls back)."""
    import poyo_client

    if not poyo_client.is_configured():
        raise RuntimeError("POYO_API_KEY not configured")

    result = poyo_client.remove_video_background(
        video_url,
        output_container_and_codec="webm_vp9",
        preserve_audio=True,
        background_color="Transparent",
    )
    return {
        "character_video": result["video_url"],
        "bg_removal_engine": "poyo",
        "engine": "poyo",
        "poyo_task_id": result.get("task_id"),
        "poyo_model": result.get("model") or poyo_client.POYO_MODEL_BG_REMOVAL,
    }


def apply_poyo_bg_removal(
    analysis: Dict[str, Any],
    source_video_url: str,
    *,
    rehost: Optional[Callable[[str, str], str]] = None,
) -> Dict[str, Any]:
    """Overlay PoYo character plate onto an analyzer result dict.

    Parameters
    ----------
    analysis:
        Result from MOTION_ANALYZER_URL /analyze-motion (or local analyzer).
        Must be a mutable dict; character_video / character_1_video keys updated.
    source_video_url:
        Public https URL of the *original* uploaded clip (not the plate).
    rehost:
        Optional ``rehost(url, kind) -> public_url`` (e.g. app._rehost_motion_asset
        or _persist_video) so the PoYo CDN URL is stored durably.

    Returns
    -------
    Same analysis dict with:
      - character plate URL(s) possibly replaced
      - bg_removal_engine: "poyo" | "mediapipe"
      - engine: same (top-level convenience for clients)
      - poyo_fallback_reason: str (only when fallback used)
    """
    out = analysis if isinstance(analysis, dict) else {}
    # Default: analyzer path already ran
    if not out.get("bg_removal_engine"):
        out["bg_removal_engine"] = "mediapipe"
    if not out.get("engine"):
        out["engine"] = out.get("bg_removal_engine") or "mediapipe"

    src = (source_video_url or "").strip()
    if not src.startswith("https://"):
        out["poyo_fallback_reason"] = "source video is not a public https URL"
        out["bg_removal_engine"] = out.get("bg_removal_engine") or "mediapipe"
        out["engine"] = out["bg_removal_engine"]
        return out

    try:
        import poyo_client

        if not poyo_client.is_configured():
            out["poyo_fallback_reason"] = "POYO_API_KEY not set"
            out["bg_removal_engine"] = "mediapipe"
            out["engine"] = "mediapipe"
            return out

        plate = try_poyo_character_plate(src)
        plate_url = plate["character_video"]

        if rehost and plate_url:
            try:
                plate_url = rehost(plate_url, "video")
            except TypeError:
                # rehost(url) only
                try:
                    plate_url = rehost(plate_url)  # type: ignore[call-arg, misc]
                except Exception as rh_err:
                    log.warning("PoYo plate rehost failed (using CDN URL): %s", rh_err)
            except Exception as rh_err:
                log.warning("PoYo plate rehost failed (using CDN URL): %s", rh_err)

        # Single-character analyzer shape
        if out.get("character_video") is not None or out.get("character_count") == 1:
            out["character_video"] = plate_url
            out["character_video_poyo"] = plate_url
            # Keep analyzer plate for debugging / dual-compare
            if out.get("character_video") and "character_video_mediapipe" not in out:
                pass  # already overwritten — mediapipe URL was previous value

        # Dual: PoYo is whole-frame BG removal (one subject emphasis).
        # Apply to character_1 only; leave character_2 on MediaPipe split.
        if out.get("character_1_video") is not None:
            out["character_1_video_mediapipe"] = out.get("character_1_video")
            out["character_1_video"] = plate_url

        # Remember prior mediapipe plate if we still have it in nested paths
        out["bg_removal_engine"] = "poyo"
        out["engine"] = "poyo"
        out["poyo_task_id"] = plate.get("poyo_task_id")
        out["poyo_model"] = plate.get("poyo_model")
        out.pop("poyo_fallback_reason", None)
        log.info(
            "motion BG removal engine=poyo task=%s", plate.get("poyo_task_id")
        )
        return out

    except Exception as e:
        reason = str(e)[:300]
        log.warning("PoYo BG removal failed — using MediaPipe plate: %s", reason)
        out["bg_removal_engine"] = "mediapipe"
        out["engine"] = "mediapipe"
        out["poyo_fallback_reason"] = reason
        return out


def tag_mediapipe_engine(analysis: Dict[str, Any]) -> Dict[str, Any]:
    """Mark analyzer-only result (no PoYo attempt)."""
    if not isinstance(analysis, dict):
        return analysis
    analysis.setdefault("bg_removal_engine", "mediapipe")
    analysis.setdefault("engine", analysis.get("bg_removal_engine") or "mediapipe")
    return analysis
