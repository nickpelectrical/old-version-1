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


def _bg_frame_score(frame_bgr: np.ndarray) -> float:
    """Higher = better BG reference: sharp, real scene detail, not empty black."""
    if frame_bgr is None:
        return -1.0
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    holes = float((gray < 10).mean())
    content = float((gray > 18).mean())
    sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    # Prefer visible environment over pure cutout void
    return sharp * 2.0 + content * 8000.0 - holes * 12000.0


def frames_start_mid_end_background(video_path: str, n: int = 3) -> list:
    """Three BG plate frames from start / mid / end thirds.

    Same timing idea as character seeds (thirds of the clip). In each third pick
    the sharpest frame with the most real scene (fewest black removal holes).
    Order best-scene first so multi-image fill's primary ref isn't a black void.
    """
    n = max(1, min(3, int(n)))
    frames = _read_all_frames(video_path)
    total = len(frames)
    regions = []
    for k in range(n):
        a = int(total * k / n)
        b = max(a + 1, int(total * (k + 1) / n))
        regions.append((a, b))

    picked = []
    for lo, hi in regions:
        best_f, best_s = None, -1e18
        for i in range(lo, hi):
            s = _bg_frame_score(frames[i])
            if s > best_s:
                best_s, best_f = s, frames[i]
        if best_f is None:
            best_f = frames[min(total - 1, (lo + hi) // 2)]
            best_s = _bg_frame_score(best_f)
        picked.append((best_f.copy(), float(best_s)))

    # Best scene first (not a near-black end frame)
    picked.sort(key=lambda x: x[1], reverse=True)
    out, seen = [], set()
    for fr, sc in picked:
        key = (fr.shape, int(fr.mean()), int(fr.std() * 10))
        if key in seen:
            continue
        seen.add(key)
        out.append(fr)
        if len(out) >= n:
            break
    while len(out) < n:
        out.append(frames[len(out) * total // (n + 1)].copy())
    return out[:n]


def background_seed_triple_jpegs(video_path: str) -> list:
    """Up to 3 JPEG seeds (start/mid/end regions) for multi-image BG fill."""
    frames = frames_start_mid_end_background(video_path, n=3)
    return [bgr_to_jpeg_bytes(f, quality=93) for f in frames]


def character_seed_jpeg(video_path: str) -> bytes:
    frame = best_frame_bgr(video_path, prefer_content=True)
    return character_seed_on_white(frame)


def _face_score(frame_bgr: np.ndarray, face_clf=None) -> float:
    """Higher = better identity reference. Faceless frames score near 0 face-wise."""
    if frame_bgr is None:
        return -1.0
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    mask = gray > 12
    content = float(mask.sum())
    if content < 500:
        return -1.0
    sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    face = 0.0
    clf = face_clf if face_clf is not None else _face_cascade()
    if clf is not None:
        faces = clf.detectMultiScale(
            gray, scaleFactor=1.08, minNeighbors=3, minSize=(28, 28),
        )
        for (_x, _y, w, h) in faces:
            face += float(w * h) * 12.0 + 120000.0
    # Without a face, still score body for variety — but much weaker
    return face + sharp * 40.0 + content * 0.001


def _read_all_frames(video_path: str, max_frames: int = 240) -> list:
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError("Could not open extract video.")
    frames = []
    try:
        while len(frames) < max_frames:
            ok, fr = cap.read()
            if not ok:
                break
            frames.append(fr)
    finally:
        cap.release()
    if not frames:
        raise ValueError("Extract video had no frames.")
    return frames


def frames_start_mid_end_with_faces(video_path: str, n: int = 3) -> list:
    """Three refs from start / mid / end *regions*, face-aware.

    User wants start + middle + end coverage — but NEVER use a faceless last frame
    as a primary identity ref. For each third of the clip we pick the best
    face-containing frame in that third. If a third has no face (common at the
    end when they turn away), we search nearby thirds, then the whole clip.
    Results are ordered best-face first so multi-image edit's first image
    always carries identity.
    """
    n = max(1, min(3, int(n)))
    frames = _read_all_frames(video_path)
    total = len(frames)
    face_clf = _face_cascade()

    # Regions: early / middle / late (thirds of the timeline)
    regions = []
    for k in range(n):
        a = int(total * k / n)
        b = max(a + 1, int(total * (k + 1) / n))
        regions.append((a, b))

    def best_in_range(lo: int, hi: int, require_face: bool):
        best_f, best_s = None, -1.0
        for i in range(max(0, lo), min(total, hi)):
            s = _face_score(frames[i], face_clf)
            if require_face and s < 50000:  # no face component
                continue
            if s > best_s:
                best_s, best_f = s, frames[i]
        return best_f, best_s

    picked = []  # list of (frame, score, region_label)
    labels = ["start", "mid", "end"][:n]
    for ri, (lo, hi) in enumerate(regions):
        # Prefer a face in this third
        fr, sc = best_in_range(lo, hi, require_face=True)
        if fr is None:
            # Expand ± half a third
            span = max(2, (hi - lo))
            fr, sc = best_in_range(lo - span, hi + span, require_face=True)
        if fr is None:
            # Any face in whole clip as last resort for this slot
            fr, sc = best_in_range(0, total, require_face=True)
        if fr is None:
            # No faces anywhere — fall back to sharpest body in region
            fr, sc = best_in_range(lo, hi, require_face=False)
        if fr is None:
            fr, sc = frames[min(total - 1, (lo + hi) // 2)], 0.0
        picked.append((fr.copy(), float(sc), labels[ri] if ri < len(labels) else f"t{ri}"))

    # Drop near-duplicates (same frame index effectively via score+content) and
    # order: faces first (highest face score), so first ref is never faceless end.
    picked.sort(key=lambda x: x[1], reverse=True)

    # If still have faceless (score < face threshold) after a face, keep at most
    # one body-only angle for clothing/pose variety at the end of the list.
    with_face = [p for p in picked if p[1] >= 50000]
    without = [p for p in picked if p[1] < 50000]
    ordered = with_face + without
    # Unique by id of array data
    out, seen = [], set()
    for fr, sc, lab in ordered:
        key = (fr.shape, int(fr.mean()), int(fr.std() * 10))
        if key in seen:
            continue
        seen.add(key)
        out.append(fr)
        if len(out) >= n:
            break
    while len(out) < n and frames:
        out.append(frames[len(out) * len(frames) // (n + 1)].copy())
    return out[:n]


def character_seed_triple_pngs(video_path: str) -> list:
    """Up to 3 white-card PNGs: start/mid/end regions, face-first order for identity."""
    frames = frames_start_mid_end_with_faces(video_path, n=3)
    return [character_seed_on_white(f, as_png=True) for f in frames]
