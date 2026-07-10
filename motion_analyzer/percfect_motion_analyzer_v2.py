#!/usr/bin/env python3
"""
Percfect Motion Analyzer v2 — MediaPipe Tasks API (no mp.solutions).
Supports 1 or 2 characters. One analyzer instance per request (VIDEO mode state).
"""

import os

os.environ.setdefault("MEDIAPIPE_DISABLE_GPU", "1")

import uuid
import json
import shutil
import urllib.request
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

import cv2
import mediapipe as mp
import numpy as np
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import uvicorn

from mediapipe.tasks import python as mp_tasks
from mediapipe.tasks.python import vision

MAX_VIDEO_SECONDS = 45
MAX_FILE_SIZE_MB = 50
MAX_PROCESS_WIDTH = 1280
MAX_PROCESS_HEIGHT = 720
DEFAULT_SAMPLE_EVERY_N = 1
VALIDATION_JOINTS = (11, 12, 15, 16, 23, 24)
RECHECK_DRIFT_THRESHOLD = 0.08
LOW_VISIBILITY_THRESHOLD = 0.45
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/webm", "video/x-matroska"}

OUTPUT_BASE = Path("/tmp/percfect_motion_outputs")
OUTPUT_BASE.mkdir(parents=True, exist_ok=True)

POSE_MODEL_PATH = Path("/tmp/pose_landmarker_heavy.task")
POSE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task"
)

SEG_MODEL_PATH = Path("/tmp/selfie_segmenter.tflite")
SEG_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/image_segmenter/"
    "selfie_segmenter/float16/latest/selfie_segmenter.tflite"
)

CORS_ORIGINS = [
    "https://percfectai.com",
    "https://www.percfectai.com",
    "https://percfectai-site.vercel.app",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield


app = FastAPI(
    title="Percfect Motion Analyzer v2",
    description="Precise motion extraction for PercfectAI Studio.",
    version="2.6.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=str(OUTPUT_BASE)), name="outputs")


def _ensure_model(path: Path, url: str) -> str:
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    return str(path)


def _ensure_pose_model() -> str:
    return _ensure_model(POSE_MODEL_PATH, POSE_MODEL_URL)


def _ensure_seg_model() -> str:
    return _ensure_model(SEG_MODEL_PATH, SEG_MODEL_URL)


def _cpu_base_options(model_asset_path: str) -> mp_tasks.BaseOptions:
    return mp_tasks.BaseOptions(
        model_asset_path=model_asset_path,
        delegate=mp_tasks.BaseOptions.Delegate.CPU,
    )


def _landmarks_to_dict(landmarks) -> List[Dict[str, float]]:
    return [
        {
            "x": float(lm.x),
            "y": float(lm.y),
            "z": float(lm.z),
            "visibility": float(getattr(lm, "visibility", 1.0)),
        }
        for lm in landmarks
    ]


def _pose_center(landmarks, width: int, height: int) -> Tuple[float, float]:
    if len(landmarks) < 25:
        xs = [lm.x * width for lm in landmarks]
        ys = [lm.y * height for lm in landmarks]
        return float(np.mean(xs)), float(np.mean(ys))
    left_hip = landmarks[23]
    right_hip = landmarks[24]
    cx = (left_hip.x + right_hip.x) * 0.5 * width
    cy = (left_hip.y + right_hip.y) * 0.5 * height
    return float(cx), float(cy)


def _as_2d_mask(mask: np.ndarray) -> np.ndarray:
    """Force masks to (H, W). NumPy 2.x cannot broadcast (H, W) with (H, W, 1)."""
    arr = np.asarray(mask)
    while arr.ndim > 2:
        if arr.shape[-1] == 1:
            arr = arr[..., 0]
        else:
            arr = np.squeeze(arr)
            if arr.ndim > 2:
                arr = arr[..., 0]
    if arr.ndim != 2:
        raise ValueError(f"Expected 2D mask, got {np.asarray(mask).shape}")
    return np.ascontiguousarray((arr > 0).astype(np.uint8))


def _foreground_mask_from_segmentation(seg_result, threshold: float = 0.5) -> Optional[np.ndarray]:
    if not seg_result.confidence_masks:
        return None
    mask = seg_result.confidence_masks[0].numpy_view()
    return _as_2d_mask(mask > threshold)


def _processing_dimensions(width: int, height: int) -> Tuple[int, int]:
    if width <= MAX_PROCESS_WIDTH and height <= MAX_PROCESS_HEIGHT:
        return width, height
    scale = min(MAX_PROCESS_WIDTH / width, MAX_PROCESS_HEIGHT / height)
    proc_w = max(2, int(width * scale) // 2 * 2)
    proc_h = max(2, int(height * scale) // 2 * 2)
    return proc_w, proc_h


def _resize_for_processing(frame: np.ndarray, proc_w: int, proc_h: int) -> np.ndarray:
    h, w = frame.shape[:2]
    if w == proc_w and h == proc_h:
        return frame
    return cv2.resize(frame, (proc_w, proc_h), interpolation=cv2.INTER_AREA)


def _key_joint_quality(landmarks: List[Dict[str, float]]) -> float:
    if len(landmarks) < 25:
        return 0.0
    vis = [landmarks[i].get("visibility", 0.0) for i in VALIDATION_JOINTS]
    return float(sum(vis) / len(vis))


def _landmark_drift(
    a: List[Dict[str, float]], b: List[Dict[str, float]]
) -> float:
    if not a or not b:
        return 1.0
    max_delta = 0.0
    for idx in VALIDATION_JOINTS:
        if idx >= len(a) or idx >= len(b):
            continue
        dx = a[idx]["x"] - b[idx]["x"]
        dy = a[idx]["y"] - b[idx]["y"]
        max_delta = max(max_delta, float((dx * dx + dy * dy) ** 0.5))
    return max_delta


def _landmarks_in_range(landmarks: List[Dict[str, float]]) -> bool:
    for idx in VALIDATION_JOINTS:
        if idx >= len(landmarks):
            return False
        lm = landmarks[idx]
        if not (-0.25 <= lm["x"] <= 1.25 and -0.25 <= lm["y"] <= 1.25):
            return False
    return True


def _split_foreground_mask(
    foreground: np.ndarray,
    center_a: Tuple[float, float],
    center_b: Tuple[float, float],
) -> Tuple[np.ndarray, np.ndarray]:
    foreground = _as_2d_mask(foreground)
    h, w = foreground.shape
    yy, xx = np.mgrid[0:h, 0:w]
    fg = foreground > 0
    dist_a = (xx - center_a[0]) ** 2 + (yy - center_a[1]) ** 2
    dist_b = (xx - center_b[0]) ** 2 + (yy - center_b[1]) ** 2
    mask_a = (fg & (dist_a <= dist_b)).astype(np.uint8)
    mask_b = (fg & (dist_b < dist_a)).astype(np.uint8)
    return mask_a, mask_b


# ── Primary person isolation (ignore background movers) ────────────────────
# Seed body outline from pose joints + grow by LAB color differentials so
# moving backgrounds / extra people are not treated as the character skeleton.

# Torso + limbs seed joints (MediaPipe 33)
_BODY_SEED_JOINTS = (0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28)
COLOR_LAB_TOLERANCE = 32.0
COLOR_REFINE_ITERS = 28
COLOR_REFINE_WINDOW = 7
# Secondary poses smaller than this fraction of primary are treated as background
BG_POSE_SCALE_RATIO = 0.48


def _pose_body_height_px(landmarks, height: int) -> float:
    """Approximate body height in pixels from shoulders/hips to ankles."""
    if landmarks is None or len(landmarks) < 29:
        return 0.0

    def y(i):
        lm = landmarks[i]
        vis = float(getattr(lm, "visibility", 1.0) or 1.0)
        if vis < 0.2:
            return None
        return float(lm.y) * height

    tops = [y(i) for i in (0, 11, 12)]
    bots = [y(i) for i in (27, 28, 25, 26)]
    tops = [v for v in tops if v is not None]
    bots = [v for v in bots if v is not None]
    if not tops or not bots:
        return 0.0
    return max(0.0, float(max(bots) - min(tops)))


def _pose_visibility(landmarks) -> float:
    if landmarks is None or len(landmarks) < 25:
        return 0.0
    vis = []
    for i in VALIDATION_JOINTS:
        if i < len(landmarks):
            vis.append(float(getattr(landmarks[i], "visibility", 0.0) or 0.0))
    return float(sum(vis) / max(1, len(vis)))


def _pose_primary_score(landmarks, width: int, height: int) -> float:
    """Higher = more likely the intended foreground performer (not a tiny BG person)."""
    body_h = _pose_body_height_px(landmarks, height)
    if body_h < height * 0.12:
        return 0.0
    vis = _pose_visibility(landmarks)
    cx, cy = _pose_center(landmarks, width, height)
    # Prefer larger bodies near frame center (hero performer)
    center_bonus = 1.0 - min(1.0, abs(cx / max(1, width) - 0.5) * 1.4)
    y_bonus = 1.0 - min(1.0, abs(cy / max(1, height) - 0.55) * 0.8)
    return body_h * (0.45 + 0.55 * vis) * (0.55 + 0.45 * center_bonus) * (0.7 + 0.3 * y_bonus)


def _select_primary_poses(poses: Optional[List], width: int, height: int, n: int = 1) -> List:
    """Keep only the top-N real performers; drop tiny / edge background people."""
    if not poses:
        return []
    n = max(1, min(int(n), 2))
    scored = [(_pose_primary_score(p, width, height), p) for p in poses]
    scored = [(s, p) for s, p in scored if s > 0]
    if not scored:
        return list(poses)[:n]
    scored.sort(key=lambda t: t[0], reverse=True)
    primary_score = scored[0][0]
    kept = [scored[0][1]]
    for s, p in scored[1:]:
        if len(kept) >= n:
            break
        # Reject far-away / tiny extras that would pollute skeleton
        if s < primary_score * BG_POSE_SCALE_RATIO:
            continue
        # Reject nearly-overlapping same body
        c0 = _pose_center(kept[0], width, height)
        c1 = _pose_center(p, width, height)
        if abs(c0[0] - c1[0]) < width * 0.07 and abs(c0[1] - c1[1]) < height * 0.1:
            continue
        kept.append(p)
    return kept


def _pose_seed_mask(landmarks, width: int, height: int) -> np.ndarray:
    """Rough body seed from joint circles (torso + limbs) for color grow."""
    seed = np.zeros((height, width), dtype=np.uint8)
    if landmarks is None or len(landmarks) < 25:
        return seed
    body_h = max(24.0, _pose_body_height_px(landmarks, height))
    r_core = max(6, int(body_h * 0.07))
    r_limb = max(4, int(body_h * 0.045))
    for i in _BODY_SEED_JOINTS:
        if i >= len(landmarks):
            continue
        lm = landmarks[i]
        if float(getattr(lm, "visibility", 1.0) or 0.0) < 0.25:
            continue
        x = int(np.clip(lm.x * width, 0, width - 1))
        y = int(np.clip(lm.y * height, 0, height - 1))
        rad = r_core if i in (0, 11, 12, 23, 24) else r_limb
        cv2.circle(seed, (x, y), rad, 1, -1)
    # Connect shoulders–hips–ankles so seed is one connected body
    def pt(i):
        if i >= len(landmarks):
            return None
        lm = landmarks[i]
        if float(getattr(lm, "visibility", 1.0) or 0.0) < 0.25:
            return None
        return (int(np.clip(lm.x * width, 0, width - 1)), int(np.clip(lm.y * height, 0, height - 1)))

    for a, b in ((11, 12), (11, 23), (12, 24), (23, 24), (23, 27), (24, 28), (11, 15), (12, 16)):
        pa, pb = pt(a), pt(b)
        if pa and pb:
            cv2.line(seed, pa, pb, 1, thickness=max(3, r_limb))
    return seed


def _refine_mask_color_lab(
    frame_bgr: np.ndarray,
    seed_mask: np.ndarray,
    allow_mask: Optional[np.ndarray] = None,
    lab_tol: float = COLOR_LAB_TOLERANCE,
    iterations: int = COLOR_REFINE_ITERS,
) -> np.ndarray:
    """Grow person outline by LAB color differential from seed (not background motion)."""
    refined = _as_2d_mask(seed_mask)
    if refined.sum() == 0:
        return refined
    if allow_mask is not None:
        allow = _as_2d_mask(allow_mask)
        refined = _as_2d_mask(refined & allow)
    if refined.sum() == 0:
        return refined

    lab = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2LAB).astype(np.float32)
    kernel = np.ones((3, 3), np.uint8)
    window = max(3, COLOR_REFINE_WINDOW | 1)

    for _ in range(max(1, iterations)):
        dilated = _as_2d_mask(cv2.dilate(refined, kernel, iterations=1))
        candidates = np.logical_and(dilated > 0, refined == 0)
        if allow_mask is not None:
            candidates = np.logical_and(candidates, allow > 0)
        if not np.any(candidates):
            break
        refined_f = refined.astype(np.float32)
        neighbor_w = cv2.blur(refined_f, (window, window))
        local_lab = np.zeros_like(lab)
        for ch in range(3):
            blurred = cv2.blur(lab[:, :, ch] * refined_f, (window, window))
            local_lab[:, :, ch] = blurred / (neighbor_w + 1e-6)
        dist = np.linalg.norm(lab - local_lab, axis=2)
        add = np.logical_and(candidates, dist <= lab_tol)
        if not np.any(add):
            break
        refined[add] = 1

    # Keep only largest blob that overlaps the original seed
    refined = _as_2d_mask(refined)
    seed = _as_2d_mask(seed_mask)
    num, labels, stats, _ = cv2.connectedComponentsWithStats(refined, connectivity=8)
    if num <= 1:
        return refined
    best_lab, best_area = 0, 0
    for lab_i in range(1, num):
        area = int(stats[lab_i, cv2.CC_STAT_AREA])
        overlap = int(np.logical_and(labels == lab_i, seed > 0).sum())
        if overlap <= 0:
            continue
        if area > best_area:
            best_area = area
            best_lab = lab_i
    if best_lab == 0:
        return seed
    out = np.where(labels == best_lab, 1, 0).astype(np.uint8)
    # Light close to fill small holes inside body
    out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), iterations=1)
    return _as_2d_mask(out)


def _person_mask_from_pose(
    frame_bgr: np.ndarray,
    landmarks,
    fg_mask: Optional[np.ndarray],
) -> np.ndarray:
    """Person-only outline: pose seed + color differentials, clipped to selfie FG."""
    h, w = frame_bgr.shape[:2]
    seed = _pose_seed_mask(landmarks, w, h)
    if seed.sum() < 20:
        # Fallback: small disk at hip center
        cx, cy = _pose_center(landmarks, w, h)
        cv2.circle(seed, (int(cx), int(cy)), max(20, h // 12), 1, -1)
    allow = _as_2d_mask(fg_mask) if fg_mask is not None else None
    # Soften allow: dilate FG so color grow can reach limbs selfie seg missed
    if allow is not None:
        allow = _as_2d_mask(cv2.dilate(allow, np.ones((7, 7), np.uint8), iterations=2))
    person = _refine_mask_color_lab(frame_bgr, seed, allow_mask=allow)
    if person.sum() < seed.sum() * 0.5:
        # Color grow failed — use dilated seed ∩ FG
        person = seed
        if allow is not None:
            person = _as_2d_mask(person & allow)
        person = _as_2d_mask(cv2.dilate(person, np.ones((9, 9), np.uint8), iterations=2))
    return person


class PercfectMotionAnalyzer:
    """Fresh instance per request — MediaPipe VIDEO mode tracks timestamps per object."""

    def __init__(self):
        self._segmenter = None
        self._landmarkers: Dict[int, vision.PoseLandmarker] = {}
        self._image_landmarkers: Dict[int, vision.PoseLandmarker] = {}

    def _get_segmenter(self) -> vision.ImageSegmenter:
        if self._segmenter is None:
            base_options = _cpu_base_options(_ensure_seg_model())
            options = vision.ImageSegmenterOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO,
                output_confidence_masks=True,
            )
            self._segmenter = vision.ImageSegmenter.create_from_options(options)
        return self._segmenter

    def _get_landmarker(self, num_poses: int) -> vision.PoseLandmarker:
        if num_poses not in self._landmarkers:
            confidence = 0.65 if num_poses == 1 else 0.5
            base_options = _cpu_base_options(_ensure_pose_model())
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO,
                num_poses=num_poses,
                min_pose_detection_confidence=confidence,
                min_pose_presence_confidence=confidence,
                min_tracking_confidence=confidence,
            )
            self._landmarkers[num_poses] = vision.PoseLandmarker.create_from_options(options)
        return self._landmarkers[num_poses]

    def _get_image_landmarker(self, num_poses: int) -> vision.PoseLandmarker:
        if num_poses not in self._image_landmarkers:
            confidence = 0.65 if num_poses == 1 else 0.5
            base_options = _cpu_base_options(_ensure_pose_model())
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.IMAGE,
                num_poses=num_poses,
                min_pose_detection_confidence=confidence,
                min_pose_presence_confidence=confidence,
                min_tracking_confidence=confidence,
            )
            self._image_landmarkers[num_poses] = vision.PoseLandmarker.create_from_options(
                options
            )
        return self._image_landmarkers[num_poses]

    def _detect_poses_image(
        self, landmarker: vision.PoseLandmarker, frame: np.ndarray
    ) -> Optional[List]:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        pose_result = landmarker.detect(mp_image)
        if not pose_result.pose_landmarks:
            return None
        return list(pose_result.pose_landmarks)

    def _verify_motion_coordinates(
        self,
        video_path: str,
        motion_tracks: List[List[Dict[str, Any]]],
        fps: float,
        proc_w: int,
        proc_h: int,
        num_poses: int,
    ) -> Tuple[List[List[Dict[str, Any]]], Dict[str, Any]]:
        """Second pass: re-detect pose per stored frame and fix suspect coordinates."""
        if not motion_tracks or not motion_tracks[0]:
            return motion_tracks, {
                "ran": False,
                "frames_checked": 0,
                "frames_corrected": 0,
            }

        frame_map: Dict[int, List[Dict[str, Any]]] = {}
        for track in motion_tracks:
            for entry in track:
                frame_map[entry["frame"]] = entry

        all_frames = sorted(frame_map.keys())
        # Dense tracks (full-duration extract) — recheck evenly spaced subset only
        max_recheck = 80
        if len(all_frames) > max_recheck:
            step = max(1, len(all_frames) // max_recheck)
            target_frames = all_frames[::step]
        else:
            target_frames = all_frames
        landmarker = self._get_image_landmarker(num_poses)
        checked = corrected = 0
        max_drift_seen = 0.0

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return motion_tracks, {"ran": False, "error": "cannot_open_video_for_recheck"}

        try:
            frame_idx = 0
            target_set = set(target_frames)
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                if frame_idx not in target_set:
                    frame_idx += 1
                    continue

                frame = _resize_for_processing(frame, proc_w, proc_h)
                poses = self._detect_poses_image(landmarker, frame)
                checked += 1

                if num_poses == 1:
                    if not poses:
                        frame_idx += 1
                        continue
                    primary = _select_primary_poses(poses, proc_w, proc_h, n=1)
                    if not primary:
                        frame_idx += 1
                        continue
                    recheck_lm = _landmarks_to_dict(primary[0])
                    stored_lm = frame_map[frame_idx]["landmarks"]
                    drift = _landmark_drift(stored_lm, recheck_lm)
                    max_drift_seen = max(max_drift_seen, drift)
                    use_recheck = (
                        drift > RECHECK_DRIFT_THRESHOLD
                        or not _landmarks_in_range(stored_lm)
                        or _key_joint_quality(recheck_lm)
                        > _key_joint_quality(stored_lm) + 0.1
                    )
                    if use_recheck:
                        frame_map[frame_idx]["landmarks"] = recheck_lm
                        corrected += 1
                else:
                    if not poses:
                        frame_idx += 1
                        continue
                    primary = _select_primary_poses(poses, proc_w, proc_h, n=2)
                    if len(primary) < 2:
                        frame_idx += 1
                        continue
                    poses = list(primary[:2])
                    centers = [_pose_center(p, proc_w, proc_h) for p in poses]
                    if centers[0][0] > centers[1][0]:
                        poses = [poses[1], poses[0]]
                    for track_idx, pose in enumerate(poses):
                        if track_idx >= len(motion_tracks):
                            break
                        recheck_lm = _landmarks_to_dict(pose)
                        stored_entry = next(
                            (e for e in motion_tracks[track_idx] if e["frame"] == frame_idx),
                            None,
                        )
                        if not stored_entry:
                            continue
                        stored_lm = stored_entry["landmarks"]
                        drift = _landmark_drift(stored_lm, recheck_lm)
                        max_drift_seen = max(max_drift_seen, drift)
                        use_recheck = (
                            drift > RECHECK_DRIFT_THRESHOLD
                            or not _landmarks_in_range(stored_lm)
                            or _key_joint_quality(recheck_lm)
                            > _key_joint_quality(stored_lm) + 0.1
                        )
                        if use_recheck:
                            stored_entry["landmarks"] = recheck_lm
                            corrected += 1

                frame_idx += 1
                if checked >= len(target_frames):
                    break
        finally:
            cap.release()

        # Keep full-duration tracks; dual corrections already applied in-place
        updated_tracks = []
        for track in motion_tracks:
            by_frame = {e["frame"]: e for e in track}
            if num_poses == 1:
                for f, entry in frame_map.items():
                    if f in by_frame:
                        by_frame[f] = entry
            ordered = sorted(by_frame.keys())
            updated_tracks.append([by_frame[f] for f in ordered])

        return updated_tracks, {
            "ran": True,
            "frames_checked": checked,
            "frames_corrected": corrected,
            "max_drift": round(max_drift_seen, 4),
            "drift_threshold": RECHECK_DRIFT_THRESHOLD,
            "recheck_frames": len(target_frames),
            "track_frames": len(all_frames),
        }

    def close(self):
        if self._segmenter is not None:
            try:
                self._segmenter.close()
            except Exception:
                pass
            self._segmenter = None
        for landmarker in list(self._landmarkers.values()) + list(
            self._image_landmarkers.values()
        ):
            try:
                landmarker.close()
            except Exception:
                pass
        self._landmarkers.clear()
        self._image_landmarkers.clear()

    def process_video(
        self,
        video_path: str,
        output_dir: str = "output",
        sample_every_n: int = 1,
        max_seconds: int = MAX_VIDEO_SECONDS,
        character_count: int = 1,
    ) -> Dict[str, Any]:
        try:
            character_count = int(character_count)
        except (TypeError, ValueError):
            character_count = 1
        character_count = 2 if character_count == 2 else 1
        if character_count == 2:
            return self._process_dual(video_path, output_dir, sample_every_n, max_seconds)
        return self._process_single(video_path, output_dir, sample_every_n, max_seconds)

    def _read_video_meta(self, video_path: str, max_seconds: int):
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if fps <= 0:
            fps = 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        duration_sec = total_frames / fps if fps > 0 else 0
        if duration_sec > max_seconds:
            cap.release()
            raise ValueError(
                f"Video too long ({duration_sec:.1f}s). Max allowed: {max_seconds}s for stability."
            )
        return cap, fps, width, height, total_frames, duration_sec

    def _detect_frame(
        self,
        segmenter: vision.ImageSegmenter,
        landmarker: vision.PoseLandmarker,
        frame: np.ndarray,
        frame_idx: int,
        fps: float,
    ) -> Tuple[Optional[np.ndarray], Optional[List]]:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        timestamp_ms = int((frame_idx / fps) * 1000)
        seg_results = segmenter.segment_for_video(mp_image, timestamp_ms)
        mask = _foreground_mask_from_segmentation(seg_results)
        if mask is None:
            return None, None
        pose_result = landmarker.detect_for_video(mp_image, timestamp_ms)
        poses = list(pose_result.pose_landmarks) if pose_result.pose_landmarks else None
        return mask, poses

    def _process_single(self, video_path, output_dir, sample_every_n, max_seconds):
        """Full-duration extract: every source frame is written at source fps.
        sample_every_n only thins MediaPipe re-detect cost; non-sample frames
        hold last person mask + pose so output length ≈ source length.
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        cap, fps, width, height, _total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )
        proc_w, proc_h = _processing_dimensions(width, height)
        segmenter = self._get_segmenter()
        # Detect up to 3 poses so BG people can be discarded by primary scoring
        landmarker = self._get_landmarker(3)
        motion_data = []
        frame_idx = processed_count = detect_count = 0
        last_mask = None
        last_pose = None
        sample_every_n = max(1, int(sample_every_n or 1))

        char_path = output_dir / "character.mp4"
        bg_path = output_dir / "background.mp4"
        json_path = output_dir / "motion_data.json"
        meta_path = output_dir / "metadata.json"
        char_writer = self._open_video_writer(char_path, proc_w, proc_h, fps)
        bg_writer = self._open_video_writer(bg_path, proc_w, proc_h, fps)

        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                frame = _resize_for_processing(frame, proc_w, proc_h)
                run_detect = (
                    sample_every_n <= 1
                    or (frame_idx % sample_every_n == 0)
                    or last_mask is None
                )
                if run_detect:
                    fg_mask, poses = self._detect_frame(
                        segmenter, landmarker, frame, frame_idx, fps
                    )
                    detect_count += 1
                    if fg_mask is not None:
                        primary = _select_primary_poses(poses, proc_w, proc_h, n=1)
                        if primary:
                            person = _person_mask_from_pose(frame, primary[0], fg_mask)
                            if person is not None and int(person.sum()) > 0:
                                last_mask = person
                                last_pose = primary[0]
                            else:
                                last_mask = _as_2d_mask(fg_mask)
                                last_pose = primary[0]
                        else:
                            # No scored pose — still use selfie FG as plate
                            last_mask = _as_2d_mask(fg_mask)
                            last_pose = poses[0] if poses else last_pose

                # Always write a frame so wall-clock duration is preserved
                if last_mask is not None:
                    mask = _as_2d_mask(last_mask)
                    char_writer.write(cv2.bitwise_and(frame, frame, mask=mask))
                    bg_writer.write(
                        cv2.bitwise_and(frame, frame, mask=_as_2d_mask(1 - mask))
                    )
                    if last_pose is not None:
                        motion_data.append({
                            "frame": frame_idx,
                            "landmarks": _landmarks_to_dict(last_pose),
                        })
                else:
                    char_writer.write(np.zeros_like(frame))
                    bg_writer.write(frame)

                processed_count += 1
                frame_idx += 1
                if processed_count > (max_seconds * fps * 1.5):
                    break
        finally:
            cap.release()
            if processed_count == 0:
                self._write_empty_video(char_writer, proc_w, proc_h)
                self._write_empty_video(bg_writer, proc_w, proc_h)
            char_writer.release()
            bg_writer.release()

        validation_report = {"ran": False}
        if motion_data:
            [motion_data], validation_report = self._verify_motion_coordinates(
                video_path,
                [motion_data],
                fps,
                proc_w,
                proc_h,
                num_poses=1,
            )

        output_duration_sec = round(processed_count / fps, 2) if fps > 0 else 0.0
        with open(json_path, "w") as f:
            json.dump(motion_data, f, indent=2)
        metadata = {
            "character_count": 1,
            "fps": round(fps, 3),
            "source_width": width,
            "source_height": height,
            "width": proc_w,
            "height": proc_h,
            "total_frames": frame_idx,
            "processed_frames": processed_count,
            "detect_frames": detect_count,
            "motion_frames": len(motion_data),
            "source_duration_sec": round(duration_sec, 2),
            "output_duration_sec": output_duration_sec,
            "duration_sec": output_duration_sec,
            "sample_every_n": sample_every_n,
            "coordinate_validation": validation_report,
            "has_pose_data": len(motion_data) > 0,
            "character_video": str(char_path.name),
            "background_video": str(bg_path.name),
            "motion_data": str(json_path.name),
            "analyzer_version": "2.6.0",
        }
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=2)
        job = output_dir.name
        return {
            "status": "success",
            "character_count": 1,
            "job_id": job,
            "character_video": f"/outputs/{job}/character.mp4",
            "background_video": f"/outputs/{job}/background.mp4",
            "motion_data": f"/outputs/{job}/motion_data.json",
            "metadata": f"/outputs/{job}/metadata.json",
            "total_frames": frame_idx,
            "processed_frames": processed_count,
            "motion_frames": len(motion_data),
            "coordinate_validation": validation_report,
            "fps": round(fps, 3),
            "resolution": f"{proc_w}x{proc_h}",
            "source_resolution": f"{width}x{height}",
            "source_duration_sec": round(duration_sec, 2),
            "output_duration_sec": output_duration_sec,
            "duration_sec": output_duration_sec,
        }

    def _process_dual(self, video_path, output_dir, sample_every_n, max_seconds):
        """Full-duration dual extract. sample_every_n thins detect only; every frame written."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        cap, fps, width, height, _total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )
        proc_w, proc_h = _processing_dimensions(width, height)
        segmenter = self._get_segmenter()
        landmarker = self._get_landmarker(3)
        motion_data_1, motion_data_2 = [], []
        frame_idx = processed_count = detect_count = frames_with_two_poses = 0
        sample_every_n = max(1, int(sample_every_n or 1))

        char1_path = output_dir / "character_1.mp4"
        char2_path = output_dir / "character_2.mp4"
        bg_path = output_dir / "background.mp4"
        json1_path = output_dir / "motion_data_1.json"
        json2_path = output_dir / "motion_data_2.json"
        meta_path = output_dir / "metadata.json"
        char1_writer = self._open_video_writer(char1_path, proc_w, proc_h, fps)
        char2_writer = self._open_video_writer(char2_path, proc_w, proc_h, fps)
        bg_writer = self._open_video_writer(bg_path, proc_w, proc_h, fps)
        last_poses = None
        last_centers = None
        last_mask1 = last_mask2 = None
        last_mode = None  # "dual" | "single" | None

        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                frame = _resize_for_processing(frame, proc_w, proc_h)
                run_detect = (
                    sample_every_n <= 1
                    or (frame_idx % sample_every_n == 0)
                    or last_mode is None
                )

                if run_detect:
                    mask, poses = self._detect_frame(
                        segmenter, landmarker, frame, frame_idx, fps
                    )
                    detect_count += 1
                    dual_ready = False
                    poses_list = []
                    centers = None

                    if mask is not None:
                        primary = _select_primary_poses(poses, proc_w, proc_h, n=2)
                        poses_list = list(primary) if primary else []

                        if len(poses_list) >= 2:
                            centers = [
                                _pose_center(p, proc_w, proc_h) for p in poses_list
                            ]
                            # Stable L/R: lower center_x = character 1 (left)
                            if centers[0][0] > centers[1][0]:
                                poses_list = [poses_list[1], poses_list[0]]
                                centers = [centers[1], centers[0]]
                            dx = abs(centers[0][0] - centers[1][0])
                            dy = abs(centers[0][1] - centers[1][1])
                            if dx >= proc_w * 0.08 or dy >= proc_h * 0.12:
                                last_poses = poses_list
                                last_centers = centers
                                frames_with_two_poses += 1
                                dual_ready = True
                            elif last_poses is not None:
                                poses_list = last_poses
                                centers = last_centers
                                dual_ready = True
                            else:
                                poses_list = [poses_list[0]]
                                centers = [centers[0]]

                        if not dual_ready and len(poses_list) == 1 and last_poses is not None:
                            poses_list = last_poses
                            centers = last_centers
                            dual_ready = True

                        if dual_ready and poses_list and centers and len(poses_list) >= 2:
                            m1 = _person_mask_from_pose(frame, poses_list[0], mask)
                            m2 = _person_mask_from_pose(frame, poses_list[1], mask)
                            if int(m1.sum()) < 50 or int(m2.sum()) < 50:
                                m1, m2 = _split_foreground_mask(
                                    mask, centers[0], centers[1]
                                )
                            both = _as_2d_mask(m1 & m2)
                            if both.sum() > 0:
                                yy, xx = np.where(both > 0)
                                d1 = (xx - centers[0][0]) ** 2 + (yy - centers[0][1]) ** 2
                                d2 = (xx - centers[1][0]) ** 2 + (yy - centers[1][1]) ** 2
                                nearer1 = d1 <= d2
                                m1[yy[~nearer1], xx[~nearer1]] = 0
                                m2[yy[nearer1], xx[nearer1]] = 0
                            last_mask1 = _as_2d_mask(m1)
                            last_mask2 = _as_2d_mask(m2)
                            last_poses = poses_list
                            last_centers = centers
                            last_mode = "dual"
                        elif len(poses_list) == 1 and mask is not None:
                            # Only one real primary — never clone onto track 2
                            m1 = _person_mask_from_pose(frame, poses_list[0], mask)
                            if int(m1.sum()) < 50:
                                m1 = _as_2d_mask(mask)
                            last_mask1 = m1
                            last_mask2 = np.zeros((proc_h, proc_w), dtype=np.uint8)
                            last_mode = "single"
                        else:
                            pass

                # Always write timeline
                if last_mode == "dual" and last_mask1 is not None and last_mask2 is not None:
                    both_people = _as_2d_mask(last_mask1 | last_mask2)
                    bg_mask = _as_2d_mask(1 - both_people)
                    char1_writer.write(
                        cv2.bitwise_and(frame, frame, mask=last_mask1)
                    )
                    char2_writer.write(
                        cv2.bitwise_and(frame, frame, mask=last_mask2)
                    )
                    bg_writer.write(cv2.bitwise_and(frame, frame, mask=bg_mask))
                    if last_poses is not None and len(last_poses) >= 2:
                        motion_data_1.append({
                            "frame": frame_idx,
                            "landmarks": _landmarks_to_dict(last_poses[0]),
                        })
                        motion_data_2.append({
                            "frame": frame_idx,
                            "landmarks": _landmarks_to_dict(last_poses[1]),
                        })
                elif last_mode == "single" and last_mask1 is not None:
                    char1_writer.write(
                        cv2.bitwise_and(frame, frame, mask=last_mask1)
                    )
                    char2_writer.write(np.zeros_like(frame))
                    bg_writer.write(
                        cv2.bitwise_and(
                            frame, frame, mask=_as_2d_mask(1 - last_mask1)
                        )
                    )
                else:
                    char1_writer.write(np.zeros_like(frame))
                    char2_writer.write(np.zeros_like(frame))
                    bg_writer.write(frame)

                processed_count += 1
                frame_idx += 1
                if processed_count > (max_seconds * fps * 1.5):
                    break
        finally:
            cap.release()
            if processed_count == 0:
                self._write_empty_video(char1_writer, proc_w, proc_h)
                self._write_empty_video(char2_writer, proc_w, proc_h)
                self._write_empty_video(bg_writer, proc_w, proc_h)
            char1_writer.release()
            char2_writer.release()
            bg_writer.release()

        if frames_with_two_poses < 1 or len(motion_data_1) < 1 or len(motion_data_2) < 1:
            raise ValueError(
                "2-character mode needs BOTH people visible in the same frames. "
                "Only one body was tracked, so dual plates would be the same person twice. "
                "Use a side-by-side / duel clip with both fully in view, or switch to 1 Character."
            )

        validation_report = {"ran": False}
        if motion_data_1:
            [motion_data_1, motion_data_2], validation_report = (
                self._verify_motion_coordinates(
                    video_path,
                    [motion_data_1, motion_data_2],
                    fps,
                    proc_w,
                    proc_h,
                    num_poses=2,
                )
            )

        output_duration_sec = round(processed_count / fps, 2) if fps > 0 else 0.0
        with open(json1_path, "w") as f:
            json.dump(motion_data_1, f, indent=2)
        with open(json2_path, "w") as f:
            json.dump(motion_data_2, f, indent=2)
        metadata = {
            "character_count": 2,
            "fps": round(fps, 3),
            "source_width": width,
            "source_height": height,
            "width": proc_w,
            "height": proc_h,
            "total_frames": frame_idx,
            "processed_frames": processed_count,
            "detect_frames": detect_count,
            "motion_frames_1": len(motion_data_1),
            "motion_frames_2": len(motion_data_2),
            "frames_with_two_poses": frames_with_two_poses,
            "source_duration_sec": round(duration_sec, 2),
            "output_duration_sec": output_duration_sec,
            "duration_sec": output_duration_sec,
            "sample_every_n": sample_every_n,
            "coordinate_validation": validation_report,
            "character_1_video": str(char1_path.name),
            "character_2_video": str(char2_path.name),
            "background_video": str(bg_path.name),
            "motion_data_1": str(json1_path.name),
            "motion_data_2": str(json2_path.name),
            "analyzer_version": "2.6.0",
        }
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=2)
        job = output_dir.name
        return {
            "status": "success",
            "character_count": 2,
            "job_id": job,
            "character_1_video": f"/outputs/{job}/character_1.mp4",
            "character_2_video": f"/outputs/{job}/character_2.mp4",
            "background_video": f"/outputs/{job}/background.mp4",
            "motion_data_1": f"/outputs/{job}/motion_data_1.json",
            "motion_data_2": f"/outputs/{job}/motion_data_2.json",
            "motion_data": f"/outputs/{job}/motion_data_1.json",
            "metadata": f"/outputs/{job}/metadata.json",
            "total_frames": frame_idx,
            "processed_frames": processed_count,
            "motion_frames": len(motion_data_1),
            "motion_frames_1": len(motion_data_1),
            "motion_frames_2": len(motion_data_2),
            "frames_with_two_poses": frames_with_two_poses,
            "coordinate_validation": validation_report,
            "fps": round(fps, 3),
            "resolution": f"{proc_w}x{proc_h}",
            "source_resolution": f"{width}x{height}",
            "source_duration_sec": round(duration_sec, 2),
            "output_duration_sec": output_duration_sec,
            "duration_sec": output_duration_sec,
        }

    def _open_video_writer(self, output_path, width, height, fps):
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        return cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))

    def _write_empty_video(self, writer, width, height):
        writer.write(np.zeros((height, width, 3), dtype=np.uint8))


@app.post("/analyze-motion")
async def analyze_motion_endpoint(
    video: UploadFile = File(...),
    character_count: int = Form(1),
    sample_every_n: int = Form(DEFAULT_SAMPLE_EVERY_N),
    background_tasks: BackgroundTasks = None,
):
    try:
        character_count = int(character_count)
    except (TypeError, ValueError):
        character_count = 1
    if character_count not in (1, 2):
        raise HTTPException(status_code=400, detail="character_count must be 1 or 2.")
    if video.content_type not in ALLOWED_VIDEO_TYPES and not video.filename.lower().endswith(
        (".mp4", ".mov", ".webm", ".mkv")
    ):
        raise HTTPException(status_code=400, detail="Unsupported video format.")
    contents = await video.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(status_code=413, detail=f"Video too large ({size_mb:.1f}MB).")
    job_id = str(uuid.uuid4())[:8]
    job_dir = OUTPUT_BASE / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    input_path = job_dir / f"input_{video.filename}"
    with open(input_path, "wb") as f:
        f.write(contents)

    analyzer = PercfectMotionAnalyzer()
    try:
        result = analyzer.process_video(
            str(input_path),
            output_dir=str(job_dir),
            sample_every_n=max(1, min(sample_every_n, 5)),
            max_seconds=MAX_VIDEO_SECONDS,
            character_count=character_count,
        )
        if background_tasks:
            background_tasks.add_task(os.unlink, input_path)
        return JSONResponse(content=result)
    except ValueError as ve:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise HTTPException(status_code=500, detail=f"Motion analysis failed: {str(e)}")
    finally:
        analyzer.close()


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "percfect-motion-analyzer-v2",
        "version": "2.6.0",
        "mediapipe": mp.__version__,
        "api": "tasks",
        "duration_policy": "write_every_frame",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)