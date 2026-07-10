"""
Helpers for Motion 4.5 extract → product assets:
  - Best still from character plate video → roster build seed
  - Best still from background plate → fill removal holes/shadows → Arena still
"""

from __future__ import annotations

from io import BytesIO
from typing import Optional, Tuple

import cv2
import numpy as np
from PIL import Image


def best_frame_bgr(video_path: str, prefer_content: bool = True) -> np.ndarray:
    """Pick the richest frame from a plate video (most non-black / most detail)."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Could not open extract video.")
    best = None
    best_score = -1.0
    idx = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if prefer_content:
                # Character plate: count non-black pixels + variance (detail)
                mask = gray > 12
                score = float(mask.sum()) + float(gray.std()) * 100.0
            else:
                # Background plate: prefer frames with fewer pure-black holes
                holes = (gray < 8).mean()
                score = float(gray.std()) - holes * 5000.0
            if score > best_score:
                best_score = score
                best = frame.copy()
            idx += 1
            if idx > 400:
                break
    finally:
        cap.release()
    if best is None:
        raise ValueError("Extract video had no frames.")
    return best


def bgr_to_jpeg_bytes(frame_bgr: np.ndarray, quality: int = 92) -> bytes:
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    im = Image.fromarray(rgb)
    buf = BytesIO()
    im.save(buf, format="JPEG", quality=quality)
    return buf.getvalue()


# Same square card size as Percfect Character roster / profile shots (1:1).
CHARACTER_CARD_SIZE = 1024


def character_seed_on_white(
    frame_bgr: np.ndarray,
    size: int = CHARACTER_CARD_SIZE,
) -> bytes:
    """
    Character plate still → clean square white card for Percfect Character build.

    xAI image-edit inherits the *input* aspect ratio for single-image edits, so a
    widescreen video frame would produce non-square roster shots. We key the person
    onto pure white and letterbox/center into size×size (default 1024²) so the pack
    matches Character generate-one dimensions.
    """
    size = max(256, int(size))
    frame = frame_bgr.copy()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Soft mask of person (non-black plate)
    person = (gray > 10).astype(np.uint8) * 255
    person = cv2.morphologyEx(person, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=2)
    person = cv2.GaussianBlur(person, (5, 5), 0)
    alpha = person.astype(np.float32) / 255.0
    white = np.full_like(frame, 255)
    a = alpha[..., None]
    composited = (frame.astype(np.float32) * a + white.astype(np.float32) * (1.0 - a)).astype(np.uint8)

    # Tight crop around the person with margin, then fit into square white card
    ys, xs = np.where(person > 20)
    if len(xs) > 50 and len(ys) > 50:
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        bw, bh = max(1, x1 - x0), max(1, y1 - y0)
        pad = int(max(bw, bh) * 0.12) + 8
        h, w = composited.shape[:2]
        x0 = max(0, x0 - pad)
        y0 = max(0, y0 - pad)
        x1 = min(w, x1 + pad)
        y1 = min(h, y1 + pad)
        crop = composited[y0:y1, x0:x1]
    else:
        crop = composited

    ch, cw = crop.shape[:2]
    # Contain: scale so full character fits inside the square with white padding
    scale = min(size / max(1, cw), size / max(1, ch))
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    resized = cv2.resize(crop, (nw, nh), interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)

    canvas = np.full((size, size, 3), 255, dtype=np.uint8)
    ox = (size - nw) // 2
    oy = (size - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = resized
    return bgr_to_jpeg_bytes(canvas, quality=94)


def fill_background_holes(frame_bgr: np.ndarray) -> np.ndarray:
    """
    Fill black / near-black holes left by character removal (shadows/holes)
    using OpenCV inpaint so the still can be used as an Arena backdrop.
    """
    frame = frame_bgr.copy()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Primary hole mask: near black
    mask = (gray < 12).astype(np.uint8) * 255
    # Also catch very dark green-screen leftovers
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    # Expand holes so edges blend
    mask = cv2.dilate(mask, np.ones((7, 7), np.uint8), iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8), iterations=2)
    if mask.mean() < 0.5:
        # Almost no holes — still lightly inpaint tiny specs
        mask = (gray < 6).astype(np.uint8) * 255
    filled = cv2.inpaint(frame, mask, inpaintRadius=5, flags=cv2.INPAINT_TELEA)
    # Second pass for remaining dark blotches
    gray2 = cv2.cvtColor(filled, cv2.COLOR_BGR2GRAY)
    mask2 = (gray2 < 10).astype(np.uint8) * 255
    mask2 = cv2.dilate(mask2, np.ones((5, 5), np.uint8), iterations=1)
    if mask2.mean() > 0.2:
        filled = cv2.inpaint(filled, mask2, inpaintRadius=4, flags=cv2.INPAINT_NS)
    return filled


def background_still_jpeg(video_path: str) -> bytes:
    """Legacy OpenCV inpaint still (fallback). Prefer photo-system fill via seed."""
    frame = best_frame_bgr(video_path, prefer_content=False)
    filled = fill_background_holes(frame)
    return bgr_to_jpeg_bytes(filled, quality=90)


def background_seed_jpeg(video_path: str) -> bytes:
    """Best plate frame with removal holes left for xAI fill-in-the-blanks."""
    frame = best_frame_bgr(video_path, prefer_content=False)
    return bgr_to_jpeg_bytes(frame, quality=92)


def character_seed_jpeg(video_path: str) -> bytes:
    frame = best_frame_bgr(video_path, prefer_content=True)
    return character_seed_on_white(frame)
