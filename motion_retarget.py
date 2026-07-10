"""
Percfect Motion — skeletal overlay (CGI / greenscreen-style plate composite)

Pipeline (what Viggle-class products do conceptually, without a foundation model):
  1. Analyze roster character SHOT with MediaPipe Pose → skeletal structure
  2. Load motion_data.json track from performance extract → per-frame skeleton
  3. Per frame: scale + translate cutout so character skeleton maps onto motion skeleton
  4. Composite onto extracted / green-stage background plate

CPU only. MediaPipe Tasks Pose Landmarker (IMAGE) for character analysis.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import tempfile
import urllib.request
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image

os.environ.setdefault("MEDIAPIPE_DISABLE_GPU", "1")

NOSE = 0
L_SHOULDER, R_SHOULDER = 11, 12
L_HIP, R_HIP = 23, 24
L_ANKLE, R_ANKLE = 27, 28

POSE_MODEL_PATH = Path(os.environ.get("POSE_MODEL_PATH", "/tmp/pose_landmarker_heavy.task"))
POSE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task"
)

_landmarker = None


def _ensure_pose_model() -> str:
    if not POSE_MODEL_PATH.exists():
        POSE_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(POSE_MODEL_URL, POSE_MODEL_PATH)
    return str(POSE_MODEL_PATH)


def _get_image_landmarker():
    global _landmarker
    if _landmarker is not None:
        return _landmarker
    import mediapipe as mp  # noqa: F401
    from mediapipe.tasks import python as mp_tasks
    from mediapipe.tasks.python import vision

    base = mp_tasks.BaseOptions(
        model_asset_path=_ensure_pose_model(),
        delegate=mp_tasks.BaseOptions.Delegate.CPU,
    )
    opts = vision.PoseLandmarkerOptions(
        base_options=base,
        running_mode=vision.RunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=0.35,
        min_pose_presence_confidence=0.35,
        min_tracking_confidence=0.35,
    )
    _landmarker = vision.PoseLandmarker.create_from_options(opts)
    return _landmarker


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


def default_profile() -> dict:
    return {
        "version": 1,
        "source": "default",
        "anchor": {
            "feet_y": 0.94,
            "center_x": 0.5,
            "head_y": 0.08,
            "body_height_norm": 0.86,
            "hip_y": 0.55,
        },
        "landmarks": None,
        "quality": 0.0,
    }


def _pt(lm_list, idx: int) -> Optional[Tuple[float, float, float]]:
    if not lm_list or idx >= len(lm_list):
        return None
    p = lm_list[idx]
    if isinstance(p, dict):
        try:
            return float(p["x"]), float(p["y"]), float(p.get("visibility", 1) or 1)
        except Exception:
            return None
    try:
        return float(p.x), float(p.y), float(getattr(p, "visibility", 1) or 1)
    except Exception:
        return None


def _mid(a, b):
    if a and b:
        return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, min(a[2], b[2])
    return a or b


def skeleton_anchors(landmarks) -> dict:
    """Feet / hips / head / body_height from MediaPipe 33 landmarks (normalized 0–1)."""
    nose = _pt(landmarks, NOSE)
    l_hip, r_hip = _pt(landmarks, L_HIP), _pt(landmarks, R_HIP)
    l_ank, r_ank = _pt(landmarks, L_ANKLE), _pt(landmarks, R_ANKLE)
    l_sh, r_sh = _pt(landmarks, L_SHOULDER), _pt(landmarks, R_SHOULDER)

    feet = _mid(l_ank, r_ank)
    hips = _mid(l_hip, r_hip)
    shoulders = _mid(l_sh, r_sh)
    head = nose or shoulders

    if not feet or not head:
        return {
            "feet_y": 0.94,
            "center_x": 0.5,
            "head_y": 0.08,
            "body_height_norm": 0.86,
            "hip_y": 0.55,
            "quality": 0.0,
        }

    head_y = float(head[1])
    feet_y = float(feet[1])
    center_x = float(hips[0]) if hips else float(feet[0])
    hip_y = float(hips[1]) if hips else (head_y + feet_y) * 0.55
    body_h = max(0.18, min(0.98, feet_y - head_y))
    q_pts = [p for p in (nose, l_hip, r_hip, l_ank, r_ank, l_sh, r_sh) if p]
    quality = len(q_pts) / 7.0
    return {
        "feet_y": feet_y,
        "center_x": center_x,
        "head_y": head_y,
        "body_height_norm": body_h,
        "hip_y": hip_y,
        "quality": quality,
    }


def landmarks_to_list(pose_landmarks) -> List[dict]:
    return [
        {
            "x": float(lm.x),
            "y": float(lm.y),
            "z": float(lm.z),
            "visibility": float(getattr(lm, "visibility", 1.0) or 1.0),
        }
        for lm in pose_landmarks
    ]


def analyze_character_image(im: Image.Image) -> dict:
    """MediaPipe Pose on roster still → skeletal structure for retarget.

    Never raises — always returns a usable profile so overlay cannot die on pose.
    """
    rgb = np.array(im.convert("RGB"))
    h, w = rgb.shape[:2]
    profile = default_profile()
    profile["image_size"] = {"width": int(w), "height": int(h)}

    try:
        import mediapipe as mp

        landmarker = _get_image_landmarker()
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
        result = landmarker.detect(mp_image)
        if not result.pose_landmarks:
            profile["source"] = "default_no_pose"
            return profile
        lms = landmarks_to_list(result.pose_landmarks[0])
        anchors = skeleton_anchors(lms)
        profile["source"] = "mediapipe_image"
        profile["anchor"] = {
            "feet_y": anchors["feet_y"],
            "center_x": anchors["center_x"],
            "head_y": anchors["head_y"],
            "body_height_norm": anchors["body_height_norm"],
            "hip_y": anchors["hip_y"],
        }
        profile["landmarks"] = lms
        profile["quality"] = anchors["quality"]
        return profile
    except Exception as e:
        profile["source"] = "default_error"
        profile["error"] = str(e)[:200]
        return profile


def make_cutout_bgra(im: Image.Image, key_out_white: Optional[Callable] = None) -> np.ndarray:
    """Character cutout BGRA — never fully transparent."""
    base = im.convert("RGBA")
    arr = np.array(base)
    arr[:, :, 3] = 255

    if key_out_white is not None:
        try:
            k = key_out_white(base.copy()).convert("RGBA")
            ka = np.array(k)
            cov = float((ka[:, :, 3] > 20).mean())
            if 0.06 < cov < 0.98:
                arr = ka
        except Exception:
            pass

    if float((arr[:, :, 3] > 20).mean()) < 0.06:
        rgb = arr[:, :, :3].astype(np.float32)
        dist = np.linalg.norm(rgb - 255.0, axis=2)
        corners = [dist[1, 1], dist[1, -2], dist[-2, 1], dist[-2, -2]]
        if float(np.mean(corners)) < 50:
            alpha = np.clip((dist - 22) / 50.0, 0, 1)
            arr[:, :, 3] = (alpha * 255).astype(np.uint8)
        if float((arr[:, :, 3] > 20).mean()) < 0.06:
            arr[:, :, 3] = 255

    return arr[:, :, [2, 1, 0, 3]].copy()


def prepare_cutout(im: Image.Image, key_out_white: Optional[Callable] = None) -> Image.Image:
    bgra = make_cutout_bgra(im, key_out_white)
    return Image.fromarray(bgra[:, :, [2, 1, 0, 3]], "RGBA")


def _overlay_bgra(frame_bgr: np.ndarray, cut_bgra: np.ndarray, x: int, y: int) -> np.ndarray:
    out = frame_bgr
    fh, fw = out.shape[:2]
    ch, cw = cut_bgra.shape[:2]
    x0, y0 = int(x), int(y)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1 = cw - max(0, x0 + cw - fw)
    sy1 = ch - max(0, y0 + ch - fh)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(fw, x0 + cw), min(fh, y0 + ch)
    if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
        return out
    roi = out[dy0:dy1, dx0:dx1].astype(np.float32)
    patch = cut_bgra[sy0:sy1, sx0:sx1].astype(np.float32)
    if roi.shape[:2] != patch.shape[:2]:
        return out
    alpha = patch[:, :, 3:4] / 255.0
    if float(alpha.mean()) < 0.02:
        alpha = np.ones_like(alpha)
    out[dy0:dy1, dx0:dx1] = np.clip(
        patch[:, :, :3] * alpha + roi * (1.0 - alpha), 0, 255
    ).astype(np.uint8)
    return out


def skeletal_place(
    frame_h: int,
    frame_w: int,
    cut_h: int,
    cut_w: int,
    roster_profile: dict,
    motion_landmarks,
) -> Tuple[int, int, int, int, dict]:
    """
    Align roster cutout into frame by matching skeletal anchors.

    scale  = motion_body_height_px / roster_body_height_px
    place so roster feet_y, center_x land on motion feet_y, hip center_x
    """
    r = (roster_profile or default_profile()).get("anchor") or default_profile()["anchor"]
    r_feet_y = float(r.get("feet_y") or 0.94)
    r_cx = float(r.get("center_x") or 0.5)
    r_body = float(r.get("body_height_norm") or 0.86)
    r_body = max(0.15, r_body)

    info: Dict[str, Any] = {"mode": "skeletal"}

    m = None
    if motion_landmarks and len(motion_landmarks) >= 25:
        m = skeleton_anchors(motion_landmarks)

    if m and m.get("quality", 0) >= 0.3:
        m_body = max(0.15, float(m["body_height_norm"]))
        m_feet_y = float(m["feet_y"])
        m_cx = float(m["center_x"])

        motion_body_px = m_body * frame_h
        roster_body_px = r_body * cut_h
        scale = motion_body_px / max(1.0, roster_body_px)
        scale = max(0.2, min(scale, 4.0))

        new_h = max(32, int(round(cut_h * scale)))
        new_w = max(32, int(round(cut_w * scale)))

        # Keep in frame bounds
        max_h = int(frame_h * 0.92)
        max_w = int(frame_w * 0.92)
        if new_h > max_h:
            s = max_h / new_h
            new_h, new_w = int(new_h * s), int(new_w * s)
        if new_w > max_w:
            s = max_w / new_w
            new_h, new_w = int(new_h * s), int(new_w * s)
        new_h, new_w = max(32, new_h), max(32, new_w)

        # Feet + hip lock (CGI plate composite)
        place_x = int(round(m_cx * frame_w - r_cx * new_w))
        place_y = int(round(m_feet_y * frame_h - r_feet_y * new_h))

        info.update({
            "scale": round(scale, 4),
            "motion_body_h": round(m_body, 4),
            "roster_body_h": round(r_body, 4),
            "motion_feet_y": round(m_feet_y, 4),
            "motion_center_x": round(m_cx, 4),
            "roster_source": (roster_profile or {}).get("source"),
        })
    else:
        info["mode"] = "geometric"
        target_h = int(frame_h * 0.72)
        scale = target_h / max(1, cut_h)
        new_h = max(32, int(round(cut_h * scale)))
        new_w = max(32, int(round(cut_w * scale)))
        if new_h > int(frame_h * 0.9):
            s = (frame_h * 0.9) / new_h
            new_h, new_w = int(new_h * s), int(new_w * s)
        place_x = (frame_w - new_w) // 2
        place_y = int(frame_h - r_feet_y * new_h)

    # Keep usable on plate (soft clamp)
    place_x = int(np.clip(place_x, -new_w * 0.1, frame_w - new_w * 0.9))
    place_y = int(np.clip(place_y, 0, frame_h - new_h * 0.2))
    place_x = int(np.clip(place_x, 0, max(0, frame_w - new_w)))
    place_y = int(np.clip(place_y, 0, max(0, frame_h - new_h)))

    return place_x, place_y, new_w, new_h, info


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
        elif isinstance(entry, list) and entry and isinstance(entry[0], dict):
            out.append({"frame": len(out), "landmarks": entry})
        elif isinstance(entry, dict):
            out.append(entry)
    return out


def _landmarks_from_entry(entry) -> Optional[list]:
    if not entry:
        return None
    if isinstance(entry, dict):
        lm = entry.get("landmarks") or entry.get("pose")
        if isinstance(lm, list) and len(lm) >= 25:
            return lm
    if isinstance(entry, list) and len(entry) >= 25:
        return entry
    return None


def _overlay_bgra(frame_bgr: np.ndarray, cut_bgra: np.ndarray, x: int, y: int) -> np.ndarray:
    out = frame_bgr
    fh, fw = out.shape[:2]
    ch, cw = cut_bgra.shape[:2]
    x0, y0 = int(x), int(y)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1 = cw - max(0, x0 + cw - fw)
    sy1 = ch - max(0, y0 + ch - fh)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(fw, x0 + cw), min(fh, y0 + ch)
    if sx1 <= sx0 or sy1 <= sy0 or dx1 <= dx0 or dy1 <= dy0:
        return out
    roi = out[dy0:dy1, dx0:dx1].astype(np.float32)
    patch = cut_bgra[sy0:sy1, sx0:sx1].astype(np.float32)
    if roi.shape[:2] != patch.shape[:2]:
        return out
    alpha = patch[:, :, 3:4] / 255.0
    if float(alpha.mean()) < 0.02:
        alpha = np.ones_like(alpha)
    out[dy0:dy1, dx0:dx1] = np.clip(
        patch[:, :, :3] * alpha + roi * (1.0 - alpha), 0, 255
    ).astype(np.uint8)
    return out


def retarget_video(
    background_video_path: str,
    tracks: Sequence,
    cutouts: Sequence,
    profiles: Sequence[dict],
    *,
    fps_override: Optional[float] = None,
    max_frames: int = 900,
    key_out_white: Optional[Callable] = None,
    character_images: Optional[Sequence[Image.Image]] = None,
) -> bytes:
    """
    CGI-style plate overlay:
      analyze character skeleton → map to motion skeleton → composite on plate
    """
    if not cutouts:
        raise ValueError("Need at least one character.")

    cut_list = list(cutouts)
    n = len(cut_list)
    cut_bgra: List[np.ndarray] = []
    final_profiles: List[dict] = []

    for i, c in enumerate(cut_list):
        if isinstance(c, Image.Image):
            pil = c.convert("RGBA")
            src_for_pose = (
                character_images[i].convert("RGB")
                if character_images and i < len(character_images)
                else c.convert("RGB")
            )
        elif isinstance(c, np.ndarray) and c.ndim == 3 and c.shape[2] == 4:
            pil = Image.fromarray(c[:, :, [2, 1, 0, 3]], "RGBA")
            src_for_pose = pil.convert("RGB")
        else:
            raise ValueError("Cutouts must be PIL Images or BGRA arrays")

        cut_bgra.append(make_cutout_bgra(pil, key_out_white))

        # ALWAYS analyze character shot skeleton for placement (Viggle-class step)
        try:
            prof = analyze_character_image(src_for_pose)
        except Exception:
            prof = (profiles[i] if profiles and i < len(profiles) else None) or default_profile()
        # Merge stored profile only if analysis failed
        if prof.get("source") == "default_no_pose" and profiles and i < len(profiles):
            stored = profiles[i] or {}
            if stored.get("anchor") and stored.get("source") not in (None, "default"):
                prof = stored
        final_profiles.append(prof)

    tracks_n = [_normalize_track(t) for t in (tracks or [])]
    while len(tracks_n) < n:
        tracks_n.append(tracks_n[0] if tracks_n else [])
    tracks_n = tracks_n[:n]

    cap = cv2.VideoCapture(background_video_path)
    if not cap.isOpened():
        raise ValueError("Could not open background plate video.")

    fps = fps_override or cap.get(cv2.CAP_PROP_FPS) or 24.0
    if not fps or fps < 1:
        fps = 24.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1280)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 720)
    if width % 2:
        width -= 1
    if height % 2:
        height -= 1

    tmp = Path(tempfile.mkdtemp(prefix="percfect_skel_overlay_"))
    raw_mp4 = tmp / "overlay_raw.mp4"
    writer = None
    for name, fourcc, ext in (
        ("mp4v", "mp4v", ".mp4"),
        ("avc1", "avc1", ".mp4"),
        ("XVID", "XVID", ".avi"),
        ("MJPG", "MJPG", ".avi"),
    ):
        raw_mp4 = tmp / f"overlay_raw{ext}"
        writer = cv2.VideoWriter(
            str(raw_mp4), cv2.VideoWriter_fourcc(*fourcc), float(fps), (width, height)
        )
        if writer.isOpened():
            break
        writer.release()
        writer = None
    if writer is None or not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not open video writer (tried mp4v/avc1/XVID/MJPG).")

    last_box: List[Optional[Tuple[int, int, int, int]]] = [None] * n
    written = painted = skeletal = 0

    try:
        while written < max_frames:
            ok, frame = cap.read()
            if not ok:
                break
            if frame.shape[1] != width or frame.shape[0] != height:
                frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
            out = frame.copy()

            for ti in range(n):
                track = tracks_n[ti]
                entry = track[written] if written < len(track) else (track[-1] if track else None)
                motion_lm = _landmarks_from_entry(entry)

                ch0, cw0 = cut_bgra[ti].shape[:2]
                if motion_lm is None and last_box[ti] is not None:
                    x, y, nw, nh = last_box[ti]
                    mode = "hold"
                else:
                    x, y, nw, nh, info = skeletal_place(
                        height, width, ch0, cw0, final_profiles[ti], motion_lm
                    )
                    mode = info.get("mode", "?")
                    if mode == "skeletal":
                        skeletal += 1

                cut = cut_bgra[ti]
                if (nh, nw) != (ch0, cw0):
                    cut = cv2.resize(cut, (max(8, nw), max(8, nh)), interpolation=cv2.INTER_LINEAR)

                mean_before = float(out.mean())
                out = _overlay_bgra(out, cut, x, y)
                if abs(float(out.mean()) - mean_before) > 0.005:
                    painted += 1
                else:
                    # Force visible center-bottom opaque overlay
                    cut2 = cut.copy()
                    cut2[:, :, 3] = 255
                    x2 = max(0, (width - cut2.shape[1]) // 2)
                    y2 = max(0, height - cut2.shape[0])
                    out = _overlay_bgra(out, cut2, x2, y2)
                    painted += 1
                    x, y, nw, nh = x2, y2, cut2.shape[1], cut2.shape[0]
                last_box[ti] = (x, y, nw, nh)

            writer.write(out)
            written += 1
    finally:
        cap.release()
        writer.release()

    if written == 0:
        raise ValueError("Background plate had no frames.")
    if painted == 0:
        raise ValueError("Overlay painted 0 frames — character never appeared on plate.")

    meta = {
        "written": written,
        "painted": painted,
        "skeletal_frames": skeletal,
        "profiles": [
            {
                "source": p.get("source"),
                "anchor": p.get("anchor"),
                "quality": p.get("quality"),
            }
            for p in final_profiles
        ],
    }
    try:
        (tmp / "overlay_meta.json").write_text(json.dumps(meta, indent=2))
    except Exception:
        pass

    h264 = tmp / "overlay.mp4"
    if _try_h264(raw_mp4, h264):
        return h264.read_bytes()
    return raw_mp4.read_bytes()


def estimate_retarget_credits(duration_sec: float, video_rate: int = 6) -> int:
    d = max(1.0, min(float(duration_sec or 6), 45.0))
    return max(6, min(90, int(math.ceil(d * video_rate * 0.5))))
