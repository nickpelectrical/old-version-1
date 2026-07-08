#!/usr/bin/env python3
"""
Percfect Motion Analyzer v2 — MediaPipe Tasks API (no mp.solutions).
Supports 1 or 2 characters.
"""

import os

os.environ.setdefault("MEDIAPIPE_DISABLE_GPU", "1")

import uuid
import json
import shutil
import urllib.request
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

app = FastAPI(
    title="Percfect Motion Analyzer v2",
    description="Precise motion extraction for PercfectAI Studio.",
    version="2.2.2",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://percfectai.com",
        "https://*.percfectai.com",
        "https://percfectai-site.vercel.app",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*",
    ],
    allow_credentials=True,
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


def _foreground_mask_from_segmentation(seg_result, threshold: float = 0.5) -> Optional[np.ndarray]:
    if not seg_result.confidence_masks:
        return None
    mask = seg_result.confidence_masks[0].numpy_view()
    return (mask > threshold).astype(np.uint8)


def _split_foreground_mask(
    foreground: np.ndarray,
    center_a: Tuple[float, float],
    center_b: Tuple[float, float],
) -> Tuple[np.ndarray, np.ndarray]:
    h, w = foreground.shape
    yy, xx = np.mgrid[0:h, 0:w]
    fg = foreground > 0
    dist_a = (xx - center_a[0]) ** 2 + (yy - center_a[1]) ** 2
    dist_b = (xx - center_b[0]) ** 2 + (yy - center_b[1]) ** 2
    mask_a = (fg & (dist_a <= dist_b)).astype(np.uint8)
    mask_b = (fg & (dist_b < dist_a)).astype(np.uint8)
    return mask_a, mask_b


class PercfectMotionAnalyzer:
    def __init__(self):
        self._segmenter = None
        self._single_landmarker = None
        self._dual_landmarker = None

    def _get_segmenter(self):
        if self._segmenter is None:
            base_options = _cpu_base_options(_ensure_seg_model())
            options = vision.ImageSegmenterOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO,
                output_confidence_masks=True,
            )
            self._segmenter = vision.ImageSegmenter.create_from_options(options)
        return self._segmenter

    def _get_single_landmarker(self):
        if self._single_landmarker is None:
            base_options = _cpu_base_options(_ensure_pose_model())
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO,
                num_poses=1,
                min_pose_detection_confidence=0.65,
                min_pose_presence_confidence=0.65,
                min_tracking_confidence=0.65,
            )
            self._single_landmarker = vision.PoseLandmarker.create_from_options(options)
        return self._single_landmarker

    def _get_dual_landmarker(self):
        if self._dual_landmarker is None:
            base_options = _cpu_base_options(_ensure_pose_model())
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO,
                num_poses=2,
                min_pose_detection_confidence=0.5,
                min_pose_presence_confidence=0.5,
                min_tracking_confidence=0.5,
            )
            self._dual_landmarker = vision.PoseLandmarker.create_from_options(options)
        return self._dual_landmarker

    def close(self):
        for attr in ("_segmenter", "_single_landmarker", "_dual_landmarker"):
            obj = getattr(self, attr)
            if obj is not None:
                try:
                    obj.close()
                except Exception:
                    pass
                setattr(self, attr, None)

    def process_video(
        self,
        video_path: str,
        output_dir: str = "output",
        sample_every_n: int = 1,
        max_seconds: int = MAX_VIDEO_SECONDS,
        character_count: int = 1,
    ) -> Dict[str, Any]:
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

    def _process_single(self, video_path, output_dir, sample_every_n, max_seconds):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        cap, fps, width, height, total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )
        segmenter = self._get_segmenter()
        landmarker = self._get_single_landmarker()
        motion_data = []
        clean_character_frames = []
        clean_background_frames = []
        frame_idx = 0
        processed_count = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            if frame_idx % sample_every_n != 0 and sample_every_n > 1:
                frame_idx += 1
                continue
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            timestamp_ms = int((frame_idx / fps) * 1000)
            seg_results = segmenter.segment_for_video(mp_image, timestamp_ms)
            mask = _foreground_mask_from_segmentation(seg_results)
            if mask is None:
                frame_idx += 1
                continue
            clean_character_frames.append(cv2.bitwise_and(frame, frame, mask=mask))
            clean_background_frames.append(
                cv2.bitwise_and(frame, frame, mask=(1 - mask).astype(np.uint8))
            )
            pose_result = landmarker.detect_for_video(mp_image, timestamp_ms)
            if pose_result.pose_landmarks:
                motion_data.append({
                    "frame": frame_idx,
                    "landmarks": _landmarks_to_dict(pose_result.pose_landmarks[0]),
                })
            processed_count += 1
            frame_idx += 1
            if processed_count > (max_seconds * fps * 1.5):
                break

        cap.release()
        char_path = output_dir / "character.mp4"
        bg_path = output_dir / "background.mp4"
        json_path = output_dir / "motion_data.json"
        meta_path = output_dir / "metadata.json"
        self._save_video(clean_character_frames, char_path, width, height, fps)
        self._save_video(clean_background_frames, bg_path, width, height, fps)
        with open(json_path, "w") as f:
            json.dump(motion_data, f, indent=2)
        metadata = {
            "character_count": 1,
            "fps": round(fps, 3),
            "width": width,
            "height": height,
            "total_frames": frame_idx,
            "processed_frames": len(clean_character_frames),
            "motion_frames": len(motion_data),
            "duration_sec": round(duration_sec, 2),
            "sample_every_n": sample_every_n,
            "has_pose_data": len(motion_data) > 0,
            "character_video": str(char_path.name),
            "background_video": str(bg_path.name),
            "motion_data": str(json_path.name),
        }
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=2)
        return {
            "status": "success",
            "character_count": 1,
            "job_id": output_dir.name,
            "character_video": f"/outputs/{output_dir.name}/character.mp4",
            "background_video": f"/outputs/{output_dir.name}/background.mp4",
            "motion_data": f"/outputs/{output_dir.name}/motion_data.json",
            "metadata": f"/outputs/{output_dir.name}/metadata.json",
            "total_frames": frame_idx,
            "motion_frames": len(motion_data),
            "fps": round(fps, 3),
            "resolution": f"{width}x{height}",
            "duration_sec": round(duration_sec, 2),
        }

    def _process_dual(self, video_path, output_dir, sample_every_n, max_seconds):
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        cap, fps, width, height, total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )
        segmenter = self._get_segmenter()
        landmarker = self._get_dual_landmarker()
        motion_data_1, motion_data_2 = [], []
        char1_frames, char2_frames, clean_background_frames = [], [], []
        frame_idx = processed_count = frames_with_two_poses = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            if frame_idx % sample_every_n != 0 and sample_every_n > 1:
                frame_idx += 1
                continue
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            timestamp_ms = int((frame_idx / fps) * 1000)
            seg_results = segmenter.segment_for_video(mp_image, timestamp_ms)
            mask = _foreground_mask_from_segmentation(seg_results)
            if mask is None:
                frame_idx += 1
                continue
            foreground = mask
            pose_result = landmarker.detect_for_video(mp_image, timestamp_ms)
            if not pose_result.pose_landmarks or len(pose_result.pose_landmarks) < 2:
                char1_frames.append(np.zeros_like(frame))
                char2_frames.append(np.zeros_like(frame))
                clean_background_frames.append(frame.copy())
                frame_idx += 1
                processed_count += 1
                continue
            poses = list(pose_result.pose_landmarks[:2])
            centers = [_pose_center(p, width, height) for p in poses]
            if centers[0][0] > centers[1][0]:
                poses = [poses[1], poses[0]]
                centers = [centers[1], centers[0]]
            mask1, mask2 = _split_foreground_mask(foreground, centers[0], centers[1])
            both_people = (mask1 | mask2).astype(np.uint8)
            bg_mask = (1 - both_people).astype(np.uint8)
            char1_frames.append(cv2.bitwise_and(frame, frame, mask=mask1))
            char2_frames.append(cv2.bitwise_and(frame, frame, mask=mask2))
            clean_background_frames.append(cv2.bitwise_and(frame, frame, mask=bg_mask))
            motion_data_1.append({"frame": frame_idx, "landmarks": _landmarks_to_dict(poses[0])})
            motion_data_2.append({"frame": frame_idx, "landmarks": _landmarks_to_dict(poses[1])})
            frames_with_two_poses += 1
            processed_count += 1
            frame_idx += 1
            if processed_count > (max_seconds * fps * 1.5):
                break

        cap.release()
        if frames_with_two_poses < 3:
            raise ValueError(
                "Could not detect two people consistently in this video. "
                "Try a clearer side-by-side or duel clip, or switch to 1 Character mode."
            )
        char1_path = output_dir / "character_1.mp4"
        char2_path = output_dir / "character_2.mp4"
        bg_path = output_dir / "background.mp4"
        json1_path = output_dir / "motion_data_1.json"
        json2_path = output_dir / "motion_data_2.json"
        meta_path = output_dir / "metadata.json"
        self._save_video(char1_frames, char1_path, width, height, fps)
        self._save_video(char2_frames, char2_path, width, height, fps)
        self._save_video(clean_background_frames, bg_path, width, height, fps)
        with open(json1_path, "w") as f:
            json.dump(motion_data_1, f, indent=2)
        with open(json2_path, "w") as f:
            json.dump(motion_data_2, f, indent=2)
        metadata = {
            "character_count": 2,
            "fps": round(fps, 3),
            "width": width,
            "height": height,
            "total_frames": frame_idx,
            "processed_frames": len(char1_frames),
            "motion_frames_1": len(motion_data_1),
            "motion_frames_2": len(motion_data_2),
            "frames_with_two_poses": frames_with_two_poses,
            "duration_sec": round(duration_sec, 2),
            "sample_every_n": sample_every_n,
            "character_1_video": str(char1_path.name),
            "character_2_video": str(char2_path.name),
            "background_video": str(bg_path.name),
            "motion_data_1": str(json1_path.name),
            "motion_data_2": str(json2_path.name),
        }
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=2)
        return {
            "status": "success",
            "character_count": 2,
            "job_id": output_dir.name,
            "character_1_video": f"/outputs/{output_dir.name}/character_1.mp4",
            "character_2_video": f"/outputs/{output_dir.name}/character_2.mp4",
            "background_video": f"/outputs/{output_dir.name}/background.mp4",
            "motion_data_1": f"/outputs/{output_dir.name}/motion_data_1.json",
            "motion_data_2": f"/outputs/{output_dir.name}/motion_data_2.json",
            "motion_data": f"/outputs/{output_dir.name}/motion_data_1.json",
            "metadata": f"/outputs/{output_dir.name}/metadata.json",
            "total_frames": frame_idx,
            "motion_frames": len(motion_data_1),
            "motion_frames_1": len(motion_data_1),
            "motion_frames_2": len(motion_data_2),
            "fps": round(fps, 3),
            "resolution": f"{width}x{height}",
            "duration_sec": round(duration_sec, 2),
        }

    def _save_video(self, frames, output_path, width, height, fps):
        if not frames:
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            out = cv2.VideoWriter(
                str(output_path), fourcc, max(fps, 24),
                (max(width, 640), max(height, 360)),
            )
            out.write(np.zeros((max(height, 360), max(width, 640), 3), dtype=np.uint8))
            out.release()
            return
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
        for frame in frames:
            out.write(frame)
        out.release()


analyzer_instance: Optional[PercfectMotionAnalyzer] = None


def get_analyzer() -> PercfectMotionAnalyzer:
    global analyzer_instance
    if analyzer_instance is None:
        analyzer_instance = PercfectMotionAnalyzer()
    return analyzer_instance


@app.on_event("shutdown")
def shutdown_event():
    global analyzer_instance
    if analyzer_instance:
        analyzer_instance.close()


@app.post("/analyze-motion")
async def analyze_motion_endpoint(
    video: UploadFile = File(...),
    character_count: int = Form(1),
    sample_every_n: int = Form(1),
    background_tasks: BackgroundTasks = None,
):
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
    try:
        result = get_analyzer().process_video(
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


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "service": "percfect-motion-analyzer-v2",
        "version": "2.2.2",
        "mediapipe": mp.__version__,
        "api": "tasks",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)