#!/usr/bin/env python3
"""
Percfect Motion Analyzer v2 — Production FastAPI Service
Part of PercfectAI.com/studio/motionV2

Supports:
  • 1 character — single-person segmentation + pose track
  • 2 characters — dual-person detection, separate masks + pose tracks

Outputs:
  Single: character.mp4, background.mp4, motion_data.json
  Dual:   character_1.mp4, character_2.mp4, background.mp4,
          motion_data_1.json, motion_data_2.json
"""

import os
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

# ============================================================
# CONFIG
# ============================================================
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

app = FastAPI(
    title="Percfect Motion Analyzer v2",
    description="Precise motion extraction for PercfectAI Studio. Upload performance video → clean character(s) + background + 3D pose track.",
    version="2.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://percfectai.com",
        "https://*.percfectai.com",
        "https://percfectai-site.vercel.app",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=str(OUTPUT_BASE)), name="outputs")


def _ensure_pose_model() -> str:
    if not POSE_MODEL_PATH.exists():
        urllib.request.urlretrieve(POSE_MODEL_URL, POSE_MODEL_PATH)
    return str(POSE_MODEL_PATH)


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
    """Hip midpoint in pixel coordinates (stable torso anchor)."""
    if len(landmarks) < 25:
        xs = [lm.x * width for lm in landmarks]
        ys = [lm.y * height for lm in landmarks]
        return float(np.mean(xs)), float(np.mean(ys))
    left_hip = landmarks[23]
    right_hip = landmarks[24]
    cx = (left_hip.x + right_hip.x) * 0.5 * width
    cy = (left_hip.y + right_hip.y) * 0.5 * height
    return float(cx), float(cy)


def _split_foreground_mask(
    foreground: np.ndarray,
    center_a: Tuple[float, float],
    center_b: Tuple[float, float],
) -> Tuple[np.ndarray, np.ndarray]:
    """Assign foreground pixels to the nearer pose center."""
    h, w = foreground.shape
    yy, xx = np.mgrid[0:h, 0:w]
    fg = foreground > 0
    dist_a = (xx - center_a[0]) ** 2 + (yy - center_a[1]) ** 2
    dist_b = (xx - center_b[0]) ** 2 + (yy - center_b[1]) ** 2
    mask_a = (fg & (dist_a <= dist_b)).astype(np.uint8)
    mask_b = (fg & (dist_b < dist_a)).astype(np.uint8)
    return mask_a, mask_b


# ============================================================
# CORE CLASS
# ============================================================
class PercfectMotionAnalyzer:
    def __init__(self):
        self.mp_selfie = mp.solutions.selfie_segmentation
        self.mp_pose = mp.solutions.pose

        self.selfie_segmenter = self.mp_selfie.SelfieSegmentation(model_selection=1)
        self.pose_detector = self.mp_pose.Pose(
            model_complexity=2,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.65,
            smooth_landmarks=True
        )
        self._dual_landmarker = None

    def _get_dual_landmarker(self):
        if self._dual_landmarker is None:
            base_options = mp_tasks.BaseOptions(model_asset_path=_ensure_pose_model())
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
        try:
            self.selfie_segmenter.close()
            self.pose_detector.close()
        except Exception:
            pass
        if self._dual_landmarker is not None:
            try:
                self._dual_landmarker.close()
            except Exception:
                pass
            self._dual_landmarker = None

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
            return self._process_dual(
                video_path, output_dir, sample_every_n, max_seconds
            )
        return self._process_single(
            video_path, output_dir, sample_every_n, max_seconds
        )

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

    def _process_single(
        self,
        video_path: str,
        output_dir: str,
        sample_every_n: int,
        max_seconds: int,
    ) -> Dict[str, Any]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        cap, fps, width, height, total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )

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

            seg_results = self.selfie_segmenter.process(rgb_frame)
            if seg_results.segmentation_mask is None:
                frame_idx += 1
                continue

            mask = (seg_results.segmentation_mask > 0.5).astype(np.uint8)
            clean_character = cv2.bitwise_and(frame, frame, mask=mask)
            mask_inv = (1 - mask).astype(np.uint8)
            clean_background = cv2.bitwise_and(frame, frame, mask=mask_inv)

            clean_character_frames.append(clean_character)
            clean_background_frames.append(clean_background)

            pose_results = self.pose_detector.process(rgb_frame)
            if pose_results.pose_landmarks:
                landmarks = _landmarks_to_dict(pose_results.pose_landmarks.landmark)
                motion_data.append({"frame": frame_idx, "landmarks": landmarks})

            processed_count += 1
            frame_idx += 1
            if processed_count > (max_seconds * fps * 1.5):
                break

        cap.release()
        actual_total_frames = frame_idx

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
            "total_frames": actual_total_frames,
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
            "total_frames": actual_total_frames,
            "motion_frames": len(motion_data),
            "fps": round(fps, 3),
            "resolution": f"{width}x{height}",
            "duration_sec": round(duration_sec, 2),
        }

    def _process_dual(
        self,
        video_path: str,
        output_dir: str,
        sample_every_n: int,
        max_seconds: int,
    ) -> Dict[str, Any]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        cap, fps, width, height, total_frames, duration_sec = self._read_video_meta(
            video_path, max_seconds
        )
        landmarker = self._get_dual_landmarker()

        motion_data_1 = []
        motion_data_2 = []
        char1_frames = []
        char2_frames = []
        clean_background_frames = []
        frame_idx = 0
        processed_count = 0
        frames_with_two_poses = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            if frame_idx % sample_every_n != 0 and sample_every_n > 1:
                frame_idx += 1
                continue

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            seg_results = self.selfie_segmenter.process(rgb_frame)
            if seg_results.segmentation_mask is None:
                frame_idx += 1
                continue

            foreground = (seg_results.segmentation_mask > 0.5).astype(np.uint8)

            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
            timestamp_ms = int((frame_idx / fps) * 1000)
            pose_result = landmarker.detect_for_video(mp_image, timestamp_ms)

            if not pose_result.pose_landmarks or len(pose_result.pose_landmarks) < 2:
                # Keep frame alignment — black chars, full background
                char1_frames.append(np.zeros_like(frame))
                char2_frames.append(np.zeros_like(frame))
                clean_background_frames.append(frame.copy())
                frame_idx += 1
                processed_count += 1
                continue

            poses = list(pose_result.pose_landmarks[:2])
            centers = [_pose_center(p, width, height) for p in poses]
            # Left person = character 1, right person = character 2
            if centers[0][0] > centers[1][0]:
                poses = [poses[1], poses[0]]
                centers = [centers[1], centers[0]]

            mask1, mask2 = _split_foreground_mask(foreground, centers[0], centers[1])
            both_people = (mask1 | mask2).astype(np.uint8)
            bg_mask = (1 - both_people).astype(np.uint8)

            char1_frames.append(cv2.bitwise_and(frame, frame, mask=mask1))
            char2_frames.append(cv2.bitwise_and(frame, frame, mask=mask2))
            clean_background_frames.append(cv2.bitwise_and(frame, frame, mask=bg_mask))

            motion_data_1.append({
                "frame": frame_idx,
                "landmarks": _landmarks_to_dict(poses[0]),
            })
            motion_data_2.append({
                "frame": frame_idx,
                "landmarks": _landmarks_to_dict(poses[1]),
            })
            frames_with_two_poses += 1

            processed_count += 1
            frame_idx += 1
            if processed_count > (max_seconds * fps * 1.5):
                break

        cap.release()
        actual_total_frames = frame_idx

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
            "total_frames": actual_total_frames,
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
            "total_frames": actual_total_frames,
            "motion_frames": len(motion_data_1),
            "motion_frames_1": len(motion_data_1),
            "motion_frames_2": len(motion_data_2),
            "fps": round(fps, 3),
            "resolution": f"{width}x{height}",
            "duration_sec": round(duration_sec, 2),
        }

    def _save_video(self, frames: list, output_path: Path, width: int, height: int, fps: float):
        if not frames:
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(
                str(output_path), fourcc, max(fps, 24),
                (max(width, 640), max(height, 360))
            )
            out.write(np.zeros((max(height, 360), max(width, 640), 3), dtype=np.uint8))
            out.release()
            return

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(output_path), fourcc, fps, (width, height))
        for frame in frames:
            out.write(frame)
        out.release()


# ============================================================
# FASTAPI ENDPOINTS
# ============================================================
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
    video: UploadFile = File(..., description="Performance video (mp4/webm/mov, max ~45s recommended)"),
    character_count: int = Form(1, description="1 for single person, 2 for dual person"),
    sample_every_n: int = Form(1),
    background_tasks: BackgroundTasks = None,
):
    if character_count not in (1, 2):
        raise HTTPException(status_code=400, detail="character_count must be 1 or 2.")

    if video.content_type not in ALLOWED_VIDEO_TYPES and not video.filename.lower().endswith(
        ('.mp4', '.mov', '.webm', '.mkv')
    ):
        raise HTTPException(status_code=400, detail="Unsupported video format. Use MP4, MOV, or WebM.")

    contents = await video.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"Video too large ({size_mb:.1f}MB). Max {MAX_FILE_SIZE_MB}MB.",
        )

    job_id = str(uuid.uuid4())[:8]
    job_dir = OUTPUT_BASE / job_id
    job_dir.mkdir(parents=True, exist_ok=True)

    input_path = job_dir / f"input_{video.filename}"
    with open(input_path, "wb") as f:
        f.write(contents)

    try:
        analyzer = get_analyzer()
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


@app.get("/health")
async def health():
    return {"status": "ok", "service": "percfect-motion-analyzer-v2", "version": "2.1.0"}


@app.get("/")
async def root():
    return {
        "message": "Percfect Motion Analyzer v2",
        "docs": "/docs",
        "endpoint": "POST /analyze-motion (multipart: video, character_count=1|2)",
        "outputs_served_at": "/outputs/{job_id}/...",
    }


if __name__ == "__main__":
    print("Starting Percfect Motion Analyzer v2 on http://0.0.0.0:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)