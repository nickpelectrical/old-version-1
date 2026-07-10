"""
Percfect Motion retarget — plug roster characters into a user's uploaded performance.

CPU-only: scale+translate (rigid) each roster cutout onto the analyzer background plate
using motion_data.json landmarks (MediaPipe). No GPU, no local diffusion.

Pipeline:
  upload video → analyzer (background.mp4 + motion_data*.json)
  → this module places keyed roster PNGs at feet/hip anchors per frame
  → H.264 MP4 bytes
"""

from __future__ import annotations

import math
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image


MIN_VIS = 0.45
# MediaPipe indices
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
    return landmarks[idx]


def _vis_ok(landmarks: Sequence[dict], indices: Sequence[int]) -> bool:
    for i in indices:
        p = _lm(landmarks, i)
        if not p or float(p.get("visibility", 0)) < MIN_VIS:
            return False
    return True


def key_joint_quality(landmarks: Sequence[dict]) -> float:
    joints = (11, 12, 15, 16, 23, 24)
    if not landmarks or len(landmarks) < 25:
        return 0.0
    vals = [float(landmarks[i].get("visibility", 0)) for i in joints]
    return sum(vals) / len(vals)


def feet_xy(landmarks: Sequence[dict]) -> Tuple[float, float]:
    la, ra = _lm(landmarks, L_ANKLE), _lm(landmarks, R_ANKLE)
    if not la or not ra:
        return 0.5, 0.92
    return (float(la["x"]) + float(ra["x"])) / 2, (float(la["y"]) + float(ra["y"])) / 2


def hip_x(landmarks: Sequence[dict]) -> float:
    lh, rh = _lm(landmarks, L_HIP), _lm(landmarks, R_HIP)
    if not lh or not rh:
        return 0.5
    return (float(lh["x"]) + float(rh["x"])) / 2


def head_y(landmarks: Sequence[dict]) -> float:
    n = _lm(landmarks, NOSE)
    return float(n["y"]) if n else 0.12


def body_height_norm(landmarks: Sequence[dict]) -> float:
    _, fy = feet_xy(landmarks)
    hy = head_y(landmarks)
    return max(0.05, fy - hy)


def default_profile() -> dict:
    return {
        "version": 1,
        "source": "default",
        "anchor": {
            "feet_y": 0.92,
            "center_x": 0.5,
            "head_y": 0.12,
            "body_height_norm": 0.80,
        },
    }


def prepare_cutout(
    im: Image.Image,
    key_out_white: Callable[[Image.Image], Image.Image],
) -> Image.Image:
    """RGBA cutout of roster character on transparent background."""
    return key_out_white(im.convert("RGBA")).convert("RGBA")


def place_cutout_on_frame(
    frame_bgr: np.ndarray,
    cutout_rgba: Image.Image,
    landmarks: Sequence[dict],
    profile: dict,
    last_placement: Optional[Tuple[int, int, int, int]] = None,
) -> Tuple[np.ndarray, Optional[Tuple[int, int, int, int]]]:
    """
    Rigid scale+translate: match body height, lock ankles to floor, hips for X.
    Returns (composited BGR frame, placement tuple (x, y, w, h) or last).
    """
    h, w = frame_bgr.shape[:2]
    anchor = (profile or default_profile()).get("anchor") or default_profile()["anchor"]
    roster_h_norm = float(anchor.get("body_height_norm") or 0.8)
    roster_feet_y = float(anchor.get("feet_y") or 0.92)
    roster_cx = float(anchor.get("center_x") or 0.5)

    quality = key_joint_quality(landmarks)
    if quality < 0.35 or not _vis_ok(landmarks, (L_ANKLE, R_ANKLE, NOSE)):
        if last_placement is None:
            return frame_bgr, None
        x, y, cw, ch = last_placement
        return _alpha_paste_bgr(frame_bgr, cutout_rgba.resize((cw, ch), Image.LANCZOS), x, y), last_placement

    motion_h = body_height_norm(landmarks)
    motion_feet_x, motion_feet_y = feet_xy(landmarks)
    motion_hip_x = hip_x(landmarks)

    # Target body height in pixels from motion skeleton
    target_body_px = motion_h * h
    # Roster body height if image is full height of cutout
    cut_w0, cut_h0 = cutout_rgba.size
    roster_body_px = max(1.0, roster_h_norm * cut_h0)
    scale = target_body_px / roster_body_px
    # Clamp wild scales (bad detections)
    scale = max(0.15, min(scale, 3.5))

    new_w = max(8, int(round(cut_w0 * scale)))
    new_h = max(8, int(round(cut_h0 * scale)))
    resized = cutout_rgba.resize((new_w, new_h), Image.LANCZOS)

    # Align feet + center
    place_x = int(round(motion_hip_x * w - roster_cx * new_w))
    place_y = int(round(motion_feet_y * h - roster_feet_y * new_h))

    out = _alpha_paste_bgr(frame_bgr, resized, place_x, place_y)
    return out, (place_x, place_y, new_w, new_h)


def _alpha_paste_bgr(frame_bgr: np.ndarray, rgba: Image.Image, x: int, y: int) -> np.ndarray:
    """Paste RGBA PIL image onto BGR OpenCV frame at (x,y), clipped to bounds."""
    fh, fw = frame_bgr.shape[:2]
    cw, ch = rgba.size
    # Destination rectangle
    x0, y0 = x, y
    x1, y1 = x + cw, y + ch
    # Clip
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
    if arr.shape[2] == 3:
        alpha = np.ones(arr.shape[:2], dtype=np.float32)
        rgb = arr
    else:
        alpha = arr[:, :, 3].astype(np.float32) / 255.0
        rgb = arr[:, :, :3]
    # PIL RGB → BGR
    bgr = rgb[:, :, ::-1].astype(np.float32)
    roi = frame_bgr[dy0:dy1, dx0:dx1].astype(np.float32)
    a = alpha[..., None]
    blended = bgr * a + roi * (1.0 - a)
    frame_bgr[dy0:dy1, dx0:dx1] = blended.astype(np.uint8)
    return frame_bgr


def _motion_entry_for_index(track: List[dict], index: int) -> Optional[dict]:
    """Map plate-video frame index → landmarks.

    Analyzer background.mp4 only contains *processed* frames (sample_every_n already
    applied). motion_data.json is one entry per processed frame in the same order —
    use sequential index, NOT the original source ``frame`` number (those skip).
    """
    if not track:
        return None
    if 0 <= index < len(track):
        return track[index]
    return track[-1]


def retarget_video(
    background_video_path: str,
    tracks: Sequence[List[dict]],
    cutouts: Sequence[Image.Image],
    profiles: Sequence[dict],
    *,
    fps_override: Optional[float] = None,
    max_frames: int = 900,
) -> bytes:
    """
    Composite roster cutouts onto background video following skeleton tracks.

    tracks/cutouts/profiles are parallel lists (1 or 2 characters).
    Returns MP4 bytes.
    """
    if not cutouts or not tracks:
        raise ValueError("Need at least one character cutout and motion track.")
    n = min(len(cutouts), len(tracks), len(profiles) or len(cutouts))
    cutouts = list(cutouts[:n])
    tracks = list(tracks[:n])
    if not profiles:
        profiles = [default_profile()] * n
    else:
        profiles = list(profiles[:n])
        while len(profiles) < n:
            profiles.append(default_profile())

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
    try:
        while written < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            out = frame
            for ti in range(n):
                entry = _motion_entry_for_index(tracks[ti], frame_i)
                # Also try matching source frame number if present
                if entry is None:
                    entry = _motion_entry_for_index(tracks[ti], written)
                lm = None
                if isinstance(entry, dict):
                    lm = entry.get("landmarks") or entry.get("pose")
                if not lm:
                    if last_places[ti]:
                        x, y, cw, ch = last_places[ti]
                        out = _alpha_paste_bgr(
                            out, cutouts[ti].resize((cw, ch), Image.LANCZOS), x, y
                        )
                    continue
                out, place = place_cutout_on_frame(
                    out, cutouts[ti], lm, profiles[ti], last_places[ti]
                )
                if place:
                    last_places[ti] = place
            writer.write(out)
            frame_i += 1
            written += 1
    finally:
        cap.release()
        writer.release()

    if written == 0:
        raise ValueError("Background plate had no frames.")

    h264 = tmp / "retarget.mp4"
    if _try_h264(raw_mp4, h264):
        return h264.read_bytes()
    return raw_mp4.read_bytes()


def estimate_retarget_credits(duration_sec: float, video_rate: int = 6) -> int:
    """Cheaper than full cloud video gen — CPU puppet on user's plate."""
    d = max(1.0, min(float(duration_sec or 6), 45.0))
    # Half the cloud video rate, floor 6, cap 90
    return max(6, min(90, int(math.ceil(d * video_rate * 0.5))))
