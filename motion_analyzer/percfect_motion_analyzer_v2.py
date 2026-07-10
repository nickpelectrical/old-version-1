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
DEFAULT_SAMPLE_EVERY_N = 2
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
    version="2.5.3",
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

        target_frames = sorted(frame_map.keys())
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
                    recheck_lm = _landmarks_to_dict(poses[0])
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
                    if not poses or len(poses) < 2:
                        frame_idx += 1
                        continue
                    poses = list(poses[:2])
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

        updated_tracks = []
        for track in motion_tracks:
            by_frame = {e["frame"]: e for e in track}
            updated_tracks.append([by_frame[f] for f in target_frames if f in by_frame])

        return updated_tracks, {
            "ran": True,
            "frames_checked": checked,
            "frames_corrected": corrected,
            "max_drift": round(max_drift_seen, 4),
            "drift_threshold": RECHECK_DRIFT_THRESHOLD,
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
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        cap, fps, width, height, _total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )
        proc_w, proc_h = _processing_dimensions(width, height)
        segmenter = self._get_segmenter()
        landmarker = self._get_landmarker(1)
        motion_data = []
        frame_idx = processed_count = 0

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
                if frame_idx % sample_every_n != 0 and sample_every_n > 1:
                    frame_idx += 1
                    continue
                frame = _resize_for_processing(frame, proc_w, proc_h)
                mask, poses = self._detect_frame(segmenter, landmarker, frame, frame_idx, fps)
                if mask is None:
                    frame_idx += 1
                    continue
                char_writer.write(cv2.bitwise_and(frame, frame, mask=mask))
                bg_writer.write(
                    cv2.bitwise_and(frame, frame, mask=_as_2d_mask(1 - mask))
                )
                if poses:
                    motion_data.append({
                        "frame": frame_idx,
                        "landmarks": _landmarks_to_dict(poses[0]),
                    })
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
            "motion_frames": len(motion_data),
            "duration_sec": round(duration_sec, 2),
            "sample_every_n": sample_every_n,
            "coordinate_validation": validation_report,
            "has_pose_data": len(motion_data) > 0,
            "character_video": str(char_path.name),
            "background_video": str(bg_path.name),
            "motion_data": str(json_path.name),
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
            "motion_frames": len(motion_data),
            "coordinate_validation": validation_report,
            "fps": round(fps, 3),
            "resolution": f"{proc_w}x{proc_h}",
            "source_resolution": f"{width}x{height}",
            "duration_sec": round(duration_sec, 2),
        }

    def _process_dual(self, video_path, output_dir, sample_every_n, max_seconds):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        cap, fps, width, height, _total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )
        proc_w, proc_h = _processing_dimensions(width, height)
        segmenter = self._get_segmenter()
        landmarker = self._get_landmarker(2)
        motion_data_1, motion_data_2 = [], []
        frame_idx = processed_count = frames_with_two_poses = 0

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

        try:
            while cap.isOpened():
                ret, frame = cap.read()
                if not ret:
                    break
                if frame_idx % sample_every_n != 0 and sample_every_n > 1:
                    frame_idx += 1
                    continue
                frame = _resize_for_processing(frame, proc_w, proc_h)
                mask, poses = self._detect_frame(segmenter, landmarker, frame, frame_idx, fps)
                if mask is None:
                    # Keep timeline aligned; hold last dual pose if we have one
                    char1_writer.write(np.zeros_like(frame))
                    char2_writer.write(np.zeros_like(frame))
                    bg_writer.write(frame)
                    if last_poses is not None:
                        motion_data_1.append(
                            {"frame": frame_idx, "landmarks": _landmarks_to_dict(last_poses[0])}
                        )
                        motion_data_2.append(
                            {"frame": frame_idx, "landmarks": _landmarks_to_dict(last_poses[1])}
                        )
                    frame_idx += 1
                    processed_count += 1
                    continue

                poses_list = list(poses) if poses else []
                dual_ready = False
                centers = None

                if len(poses_list) >= 2:
                    poses_list = poses_list[:2]
                    centers = [_pose_center(p, proc_w, proc_h) for p in poses_list]
                    # Stable L/R: lower center_x = character 1 (left)
                    if centers[0][0] > centers[1][0]:
                        poses_list = [poses_list[1], poses_list[0]]
                        centers = [centers[1], centers[0]]
                    # Reject near-identical "two" poses (same body counted twice)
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
                    # One body this frame but dual was locked earlier — hold last dual layout
                    poses_list = last_poses
                    centers = last_centers
                    dual_ready = True

                if dual_ready and poses_list and centers and len(poses_list) >= 2:
                    mask1, mask2 = _split_foreground_mask(mask, centers[0], centers[1])
                    both_people = _as_2d_mask(mask1 | mask2)
                    bg_mask = _as_2d_mask(1 - both_people)
                    char1_writer.write(cv2.bitwise_and(frame, frame, mask=mask1))
                    char2_writer.write(cv2.bitwise_and(frame, frame, mask=mask2))
                    bg_writer.write(cv2.bitwise_and(frame, frame, mask=bg_mask))
                    motion_data_1.append(
                        {"frame": frame_idx, "landmarks": _landmarks_to_dict(poses_list[0])}
                    )
                    motion_data_2.append(
                        {"frame": frame_idx, "landmarks": _landmarks_to_dict(poses_list[1])}
                    )
                elif len(poses_list) == 1 and mask is not None:
                    # Only one person so far — NEVER clone onto track 2 (that made both
                    # plates + both skeletons the same person).
                    fg = _as_2d_mask(mask)
                    char1_writer.write(cv2.bitwise_and(frame, frame, mask=fg))
                    char2_writer.write(np.zeros_like(frame))
                    bg_writer.write(cv2.bitwise_and(frame, frame, mask=_as_2d_mask(1 - fg)))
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
            "motion_frames_1": len(motion_data_1),
            "motion_frames_2": len(motion_data_2),
            "frames_with_two_poses": frames_with_two_poses,
            "duration_sec": round(duration_sec, 2),
            "sample_every_n": sample_every_n,
            "coordinate_validation": validation_report,
            "character_1_video": str(char1_path.name),
            "character_2_video": str(char2_path.name),
            "background_video": str(bg_path.name),
            "motion_data_1": str(json1_path.name),
            "motion_data_2": str(json2_path.name),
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
            "motion_frames": len(motion_data_1),
            "motion_frames_1": len(motion_data_1),
            "motion_frames_2": len(motion_data_2),
            "frames_with_two_poses": frames_with_two_poses,
            "coordinate_validation": validation_report,
            "fps": round(fps, 3),
            "resolution": f"{proc_w}x{proc_h}",
            "source_resolution": f"{width}x{height}",
            "duration_sec": round(duration_sec, 2),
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
        "version": "2.5.3",
        "mediapipe": mp.__version__,
        "api": "tasks",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)