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


def _face_cascade():
    try:
        path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        c = cv2.CascadeClassifier(path)
        if c.empty():
            return None
        return c
    except Exception:
        return None


def best_frame_bgr(video_path: str, prefer_content: bool = True) -> np.ndarray:
    """Pick the best frame from a plate video.

    Character plates: prefer sharp frames with a detectable face (identity for
    Character generate-one). BG plates: fewer black holes + more detail.
    """
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Could not open extract video.")
    best = None
    best_score = -1.0
    idx = 0
    face_clf = _face_cascade() if prefer_content else None
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if prefer_content:
                mask = gray > 12
                content = float(mask.sum())
                sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                # Prefer upright full-ish body (taller blob than wide)
                ys, xs = np.where(mask)
                aspect_bonus = 0.0
                if len(xs) > 80:
                    bh = float(ys.max() - ys.min() + 1)
                    bw = float(xs.max() - xs.min() + 1)
                    if bh > bw * 1.15:
                        aspect_bonus = 25000.0
                face_bonus = 0.0
                if face_clf is not None:
                    faces = face_clf.detectMultiScale(
                        gray, scaleFactor=1.08, minNeighbors=4, minSize=(36, 36),
                    )
                    for (_x, _y, w, h) in faces:
                        # Bigger face = stronger identity signal
                        face_bonus += float(w * h) * 8.0 + 80000.0
                score = content + sharp * 180.0 + aspect_bonus + face_bonus
            else:
                holes = (gray < 8).mean()
                score = float(gray.std()) - holes * 5000.0
            if score > best_score:
                best_score = score
                best = frame.copy()
            idx += 1
            if idx > 500:
                break
    finally:
        cap.release()
    if best is None:
        raise ValueError("Extract video had no frames.")
    return best


def bgr_to_jpeg_bytes(frame_bgr: np.ndarray, quality: int = 95) -> bytes:
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    im = Image.fromarray(rgb)
    buf = BytesIO()
    im.save(buf, format="JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def bgr_to_png_bytes(frame_bgr: np.ndarray) -> bytes:
    """Lossless seed for character image-edit (better identity than JPEG)."""
    rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
    im = Image.fromarray(rgb)
    buf = BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


# Same square card size as Percfect Character roster / profile shots (1:1).
CHARACTER_CARD_SIZE = 1024


def character_seed_on_white(
    frame_bgr: np.ndarray,
    size: int = CHARACTER_CARD_SIZE,
    as_png: bool = True,
) -> bytes:
    """
    Character plate still → clean square white card for Character generate-one.

    Keeps face/clothing pixels intact (hard matte, no heavy blur) so identity
    matches the extract better when the same CHARACTER_IMAGE_PROMPT runs.
    """
    size = max(256, int(size))
    frame = frame_bgr.copy()
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    # Hard matte of person (non-black plate) — no Gaussian bleed into face
    person = (gray > 10).astype(np.uint8) * 255
    person = cv2.morphologyEx(person, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=2)
    person = cv2.morphologyEx(person, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8), iterations=1)
    # Keep largest blob only (drop noise)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(person, connectivity=8)
    if num > 1:
        # label 0 is background
        areas = stats[1:, cv2.CC_STAT_AREA]
        best_i = 1 + int(np.argmax(areas))
        person = np.where(labels == best_i, 255, 0).astype(np.uint8)

    alpha = (person > 0).astype(np.float32)[..., None]
    white = np.full_like(frame, 255)
    composited = (frame.astype(np.float32) * alpha + white.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)

    ys, xs = np.where(person > 0)
    if len(xs) > 50 and len(ys) > 50:
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        bw, bh = max(1, x1 - x0), max(1, y1 - y0)
        pad = int(max(bw, bh) * 0.14) + 12
        h, w = composited.shape[:2]
        x0 = max(0, x0 - pad)
        y0 = max(0, y0 - pad)
        x1 = min(w, x1 + pad)
        y1 = min(h, y1 + pad)
        crop = composited[y0:y1, x0:x1]
    else:
        crop = composited

    ch, cw = crop.shape[:2]
    # Contain into square white card (same framing Character page expects)
    scale = min(size / max(1, cw), size / max(1, ch))
    nw = max(1, int(round(cw * scale)))
    nh = max(1, int(round(ch * scale)))
    interp = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    resized = cv2.resize(crop, (nw, nh), interpolation=interp)

    canvas = np.full((size, size, 3), 255, dtype=np.uint8)
    ox = (size - nw) // 2
    oy = (size - nh) // 2
    canvas[oy : oy + nh, ox : ox + nw] = resized
    if as_png:
        return bgr_to_png_bytes(canvas)
    return bgr_to_jpeg_bytes(canvas, quality=96)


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
