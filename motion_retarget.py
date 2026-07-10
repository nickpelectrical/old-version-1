"""
Percfect Motion retarget — plug roster characters into a user's uploaded performance.

CPU-only: scale+translate (rigid) each roster cutout onto the analyzer background plate
using motion_data.json landmarks (MediaPipe). No GPU, no local diffusion.
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import Callable, List, Optional, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image


MIN_VIS = 0.15  # soft — Tasks API often reports low ankle visibility
NOSE, L_HIP, R_HIP, L_ANKLE, R_ANKLE = 0, 23, 24, 27, 28


def _try_h264(in_path: Path, out_path: Path) -> bool:
    try:
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(in_path),
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                str(out_path),
            ],
            check=True,
            timeout=300,
        )
        return out_path.is_file() and out_path.stat().st_size > 0
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
        return False


def _lm(landmarks: Sequence[dict], idx: int) -> Optional[dict]:
    if not landmarks or idx >= len(landmarks):
        return None
    p = landmarks[idx]
    if isinstance(p, dict):
        return p
    # object-style landmark
    try:
        return {
            "x": float(p.x),
            "y": float(p.y),
            "z": float(getattr(p, "z", 0) or 0),
            "visibility": float(getattr(p, "visibility", 1) or 1),
        }
    except Exception:
        return None


def _vis(landmarks: Sequence[dict], idx: int) -> float:
    p = _lm(landmarks, idx)
    if not p:
        return 0.0
    v = p.get("visibility")
    if v is None:
        return 1.0  # missing visibility → trust coordinates
    try:
        return float(v)
    except (TypeError, ValueError):
        return 1.0


def key_joint_quality(landmarks: Sequence[dict]) -> float:
    joints = (11, 12, 15, 16, 23, 24, 27, 28, 0)
    if not landmarks or len(landmarks) < 25:
        return 0.0
    vals = [_vis(landmarks, i) for i in joints]
    return sum(vals) / max(1, len(vals))


def feet_xy(landmarks: Sequence[dict]) -> Tuple[float, float]:
    la, ra = _lm(landmarks, L_ANKLE), _lm(landmarks, R_ANKLE)
    # Prefer ankles; fall back to hips then nose-based estimate
    if la and ra and (_vis(landmarks, L_ANKLE) >= MIN_VIS or _vis(landmarks, R_ANKLE) >= MIN_VIS):
        return (float(la["x"]) + float(ra["x"])) / 2, (float(la["y"]) + float(ra["y"])) / 2
    lh, rh = _lm(landmarks, L_HIP), _lm(landmarks, R_HIP)
    if lh and rh:
        hx = (float(lh["x"]) + float(rh["x"])) / 2
        hy = (float(lh["y"]) + float(rh["y"])) / 2
        return hx, min(0.98, hy + 0.28)
    n = _lm(landmarks, NOSE)
    if n:
        return float(n["x"]), min(0.98, float(n["y"]) + 0.65)
    return 0.5, 0.92


def hip_x(landmarks: Sequence[dict]) -> float:
    lh, rh = _lm(landmarks, L_HIP), _lm(landmarks, R_HIP)
    if lh and rh:
        return (float(lh["x"]) + float(rh["x"])) / 2
    la, ra = _lm(landmarks, L_ANKLE), _lm(landmarks, R_ANKLE)
    if la and ra:
        return (float(la["x"]) + float(ra["x"])) / 2
    n = _lm(landmarks, NOSE)
    if n:
        return float(n["x"])
    return 0.5


def head_y(landmarks: Sequence[dict]) -> float:
    n = _lm(landmarks, NOSE)
    if n:
        return float(n["y"])
    # shoulders
    ls, rs = _lm(landmarks, 11), _lm(landmarks, 12)
    if ls and rs:
        return (float(ls["y"]) + float(rs["y"])) / 2 - 0.08
    return 0.12


def body_height_norm(landmarks: Sequence[dict]) -> float:
    _, fy = feet_xy(landmarks)
    hy = head_y(landmarks)
    return max(0.12, min(0.95, fy - hy))


def default_profile() -> dict:
    return {
        "version": 1,
        "source": "default",
        "anchor": {
            "feet_y": 0.95,
            "center_x": 0.5,
            "head_y": 0.08,
            "body_height_norm": 0.87,
        },
    }


def _opaque_rgba(im: Image.Image) -> Image.Image:
    im = im.convert("RGBA")
    arr = np.array(im)
    arr[:, :, 3] = 255
    return Image.fromarray(arr, "RGBA")


def _alpha_coverage(im: Image.Image) -> float:
    arr = np.array(im.convert("RGBA"))
    if arr.size == 0:
        return 0.0
    return float((arr[:, :, 3] > 16).mean())


def prepare_cutout(
    im: Image.Image,
    key_out_white: Optional[Callable[[Image.Image], Image.Image]] = None,
) -> Image.Image:
    """
    RGBA cutout. Prefer mild white-card key, but prefer VISIBLE character over perfect key.
    """
    base = im.convert("RGBA")
    if key_out_white is None:
        return _opaque_rgba(base)

    try:
        keyed = key_out_white(base).convert("RGBA")
    except Exception:
        return _opaque_rgba(base)

    cov = _alpha_coverage(keyed)
    # Too transparent → key failed; use full opaque
    if cov < 0.08:
        return _opaque_rgba(base)
    # Healthy cutout
    if 0.08 <= cov <= 0.95:
        return keyed
    # Almost no keying happened — still OK (white box around character)
    return keyed


def _fallback_place(frame_h: int, frame_w: int, cut_w: int, cut_h: int) -> Tuple[int, int, int, int]:
    """Reliable default: ~75% of frame height, feet on bottom, centered."""
    target_h = max(48, int(frame_h * 0.75))
    scale = target_h / max(1, cut_h)
    nw = max(16, int(round(cut_w * scale)))
    nh = max(16, int(round(cut_h * scale)))
    # Never exceed frame
    if nw > frame_w:
        s = frame_w / nw
        nw = frame_w
        nh = max(16, int(nh * s))
    x = (frame_w - nw) // 2
    y = max(0, frame_h - nh)
    return x, y, nw, nh


def place_cutout_on_frame(
    frame_bgr: np.ndarray,
    cutout_rgba: Image.Image,
    landmarks: Optional[Sequence[dict]],
    profile: dict,
    last_placement: Optional[Tuple[int, int, int, int]] = None,
) -> Tuple[np.ndarray, Optional[Tuple[int, int, int, int]]]:
    """
    Rigid scale+translate onto frame. Always paints something if cutout has pixels.
    """
    h, w = frame_bgr.shape[:2]
    cut_w0, cut_h0 = cutout_rgba.size
    if cut_w0 < 2 or cut_h0 < 2:
        return frame_bgr, last_placement

    anchor = (profile or default_profile()).get("anchor") or default_profile()["anchor"]
    roster_h_norm = float(anchor.get("body_height_norm") or 0.87)
    roster_feet_y = float(anchor.get("feet_y") or 0.95)
    roster_cx = float(anchor.get("center_x") or 0.5)

    use_skeleton = bool(landmarks) and len(landmarks) >= 25
    if use_skeleton:
        # Soft gate — only fall back to last/center if coordinates are garbage
        quality = key_joint_quality(landmarks)
        has_xy = _lm(landmarks, NOSE) is not None or _lm(landmarks, L_HIP) is not None
        if not has_xy and quality < 0.05:
            use_skeleton = False

    if use_skeleton:
        motion_h = body_height_norm(landmarks)
        _, motion_feet_y = feet_xy(landmarks)
        motion_hip_x = hip_x(landmarks)

        # Prefer skeleton height, but never go tiny — floor at 45% frame height
        target_body_px = max(h * 0.45, motion_h * h)
        roster_body_px = max(1.0, roster_h_norm * cut_h0)
        scale = target_body_px / roster_body_px
        scale = max(0.25, min(scale, 3.5))

        new_w = max(24, int(round(cut_w0 * scale)))
        new_h = max(24, int(round(cut_h0 * scale)))
        if new_h > int(h * 0.92):
            s2 = (h * 0.92) / new_h
            new_w = max(24, int(new_w * s2))
            new_h = max(24, int(new_h * s2))
        if new_w > int(w * 0.95):
            s2 = (w * 0.95) / new_w
            new_w = max(24, int(new_w * s2))
            new_h = max(24, int(new_h * s2))

        place_x = int(round(motion_hip_x * w - roster_cx * new_w))
        place_y = int(round(motion_feet_y * h - roster_feet_y * new_h))
        # Keep fully usable on-screen (prefer visible over perfect feet lock)
        place_x = int(max(0, min(place_x, w - new_w)))
        place_y = int(max(0, min(place_y, h - new_h)))
    elif last_placement is not None:
        place_x, place_y, new_w, new_h = last_placement
    else:
        place_x, place_y, new_w, new_h = _fallback_place(h, w, cut_w0, cut_h0)

    resized = cutout_rgba.resize((new_w, new_h), Image.LANCZOS)
    # If still fully transparent after resize, force opaque
    if _alpha_coverage(resized) < 0.02:
        resized = _opaque_rgba(resized)

    out = _alpha_paste_bgr(frame_bgr, resized, place_x, place_y)
    return out, (place_x, place_y, new_w, new_h)


def _alpha_paste_bgr(frame_bgr: np.ndarray, rgba: Image.Image, x: int, y: int) -> np.ndarray:
    """Paste RGBA PIL image onto BGR OpenCV frame at (x,y), clipped to bounds."""
    fh, fw = frame_bgr.shape[:2]
    cw, ch = rgba.size
    x0, y0 = x, y
    x1, y1 = x + cw, y + ch
    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    sx1 = cw - max(0, x1 - fw)
    sy1 = ch - max(0, y1 - fh)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    dx1 = min(fw, x1)
    dy1 = min(fh, y1)
    if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
        return frame_bgr

    crop = rgba.crop((sx0, sy0, sx1, sy1))
    arr = np.array(crop)
    if arr.ndim != 3 or arr.shape[2] < 3:
        return frame_bgr
    if arr.shape[2] == 3:
        alpha = np.ones(arr.shape[:2], dtype=np.float32)
        rgb = arr
    else:
        alpha = arr[:, :, 3].astype(np.float32) / 255.0
        rgb = arr[:, :, :3]
        # If alpha is ~0, force visible (debug-proof)
        if float(alpha.mean()) < 0.02:
            alpha = np.ones_like(alpha)

    bgr = rgb[:, :, ::-1].astype(np.float32)
    roi = frame_bgr[dy0:dy1, dx0:dx1].astype(np.float32)
    if roi.shape[:2] != bgr.shape[:2]:
        return frame_bgr
    a = alpha[..., None]
    blended = bgr * a + roi * (1.0 - a)
    frame_bgr[dy0:dy1, dx0:dx1] = np.clip(blended, 0, 255).astype(np.uint8)
    return frame_bgr


def _normalize_track(track) -> List[dict]:
    if track is None:
        return []
    if isinstance(track, dict):
        track = track.get("frames") or track.get("motion") or track.get("landmarks") or []
    if not isinstance(track, list):
        return []
    out = []
    for entry in track:
        if isinstance(entry, dict) and "landmarks" in entry:
            out.append(entry)
        elif isinstance(entry, list):
            out.append({"frame": len(out), "landmarks": entry})
        elif isinstance(entry, dict) and "x" in entry:
            # bare landmark list incorrectly passed as dict entries — skip
            continue
        else:
            out.append(entry if isinstance(entry, dict) else {"landmarks": entry})
    return out


def _motion_entry_for_index(track: List[dict], index: int) -> Optional[dict]:
    """Plate video is sample-stripped; motion_data is 1:1 sequential."""
    if not track:
        return None
    if 0 <= index < len(track):
        return track[index]
    return track[-1]


def retarget_video(
    background_video_path: str,
    tracks: Sequence,
    cutouts: Sequence[Image.Image],
    profiles: Sequence[dict],
    *,
    fps_override: Optional[float] = None,
    max_frames: int = 900,
) -> bytes:
    """
    Composite roster cutouts onto background video following skeleton tracks.
    """
    if not cutouts:
        raise ValueError("Need at least one character cutout.")
    tracks = [_normalize_track(t) for t in (tracks or [])]
    if not tracks or all(len(t) == 0 for t in tracks):
        # No skeleton — still layover centered on every frame
        tracks = [[] for _ in cutouts]

    n = min(len(cutouts), max(1, len(tracks)))
    cutouts = list(cutouts[:n])
    while len(tracks) < n:
        tracks.append([])
    tracks = list(tracks[:n])
    if not profiles:
        profiles = [default_profile()] * n
    else:
        profiles = list(profiles[:n])
        while len(profiles) < n:
            profiles.append(default_profile())

    # Ensure cutouts are RGBA and not fully transparent
    fixed = []
    for c in cutouts:
        c = c.convert("RGBA")
        if _alpha_coverage(c) < 0.02:
            c = _opaque_rgba(c)
        fixed.append(c)
    cutouts = fixed

    cap = cv2.VideoCapture(background_video_path)
    if not cap.isOpened():
        raise ValueError("Could not open background plate video.")

    fps = fps_override or cap.get(cv2.CAP_PROP_FPS) or 24.0
    if fps < 1:
        fps = 24.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)

    tmp = Path(tempfile.mkdtemp(prefix="percfect_retarget_"))
    raw_mp4 = tmp / "retarget_raw.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(raw_mp4), fourcc, float(fps), (width, height))
    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not open video writer for retarget.")

    last_places: List[Optional[Tuple[int, int, int, int]]] = [None] * n
    frame_i = 0
    written = 0
    pastes = 0
    try:
        while written < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            out = frame.copy()
            for ti in range(n):
                entry = _motion_entry_for_index(tracks[ti], frame_i) if tracks[ti] else None
                lm = None
                if isinstance(entry, dict):
                    lm = entry.get("landmarks") or entry.get("pose")
                elif isinstance(entry, list):
                    lm = entry
                out, place = place_cutout_on_frame(
                    out, cutouts[ti], lm, profiles[ti], last_places[ti]
                )
                if place:
                    last_places[ti] = place
                    pastes += 1
            writer.write(out)
            frame_i += 1
            written += 1
    finally:
        cap.release()
        writer.release()

    if written == 0:
        raise ValueError("Background plate had no frames.")
    if pastes == 0:
        raise ValueError(
            "Layover painted 0 character pixels — cutout or placement failed. "
            "Try a different roster front shot."
        )

    h264 = tmp / "retarget.mp4"
    if _try_h264(raw_mp4, h264):
        return h264.read_bytes()
    return raw_mp4.read_bytes()


def estimate_retarget_credits(duration_sec: float, video_rate: int = 6) -> int:
    d = max(1.0, min(float(duration_sec or 6), 45.0))
    return max(6, min(90, int(math.ceil(d * video_rate * 0.5))))
