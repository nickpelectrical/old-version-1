#!/usr/bin/env python3
"""
Percfect Motion Analyzer v2 — Production FastAPI Service
Part of PercfectAI.com/studio/motionV2

Fixes all bugs from the original analyzer:
- Missing variable initializations
- Broken np.stack()
- Dict type hint
- Unsafe last-frame reference for video shape
- No metadata / error handling
- No CORS / production concerns

Outputs exactly what the skill requires:
  • character.mp4 (subject only, black bg)
  • background.mp4 (scene only, subject removed)
  • motion_data.json (33-point 3D landmarks per frame + visibility)
  • Plus rich metadata for the frontend

Ready for Render.com deployment (FastAPI + uvicorn).
"""

import os
import uuid
import json
import shutil
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any

import cv2
import mediapipe as mp
import numpy as np
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
import uvicorn

# ============================================================
# CONFIG
# ============================================================
MAX_VIDEO_SECONDS = 45          # Safety limit for Render free tier
MAX_FILE_SIZE_MB = 50
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime", "video/webm", "video/x-matroska"}

OUTPUT_BASE = Path("/tmp/percfect_motion_outputs")
OUTPUT_BASE.mkdir(parents=True, exist_ok=True)

# Mount for serving processed assets publicly
# In production you can later move to Supabase Storage + signed URLs

app = FastAPI(
    title="Percfect Motion Analyzer v2",
    description="Precise motion extraction for PercfectAI Studio /motionV2. Upload performance video → clean character + background + 3D pose track.",
    version="2.0.0"
)

# CORS — allow the PercfectAI Vercel frontend + localhost for dev
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://percfectai.com",
        "https://*.percfectai.com",
        "https://percfectai-site.vercel.app",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"  # tighten in prod if needed
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated videos & json so frontend can fetch them directly
app.mount("/outputs", StaticFiles(directory=str(OUTPUT_BASE)), name="outputs")


# ============================================================
# CORE CLASS — FIXED & ENHANCED
# ============================================================
class PercfectMotionAnalyzer:
    def __init__(self):
        self.mp_selfie = mp.solutions.selfie_segmentation
        self.mp_pose = mp.solutions.pose

        # High quality models (good for character extraction)
        self.selfie_segmenter = self.mp_selfie.SelfieSegmentation(model_selection=1)
        self.pose_detector = self.mp_pose.Pose(
            model_complexity=2,
            min_detection_confidence=0.65,
            min_tracking_confidence=0.65,
            smooth_landmarks=True
        )

    def close(self):
        """Release MediaPipe resources (good practice)"""
        try:
            self.selfie_segmenter.close()
            self.pose_detector.close()
        except Exception:
            pass

    def process_video(
        self,
        video_path: str,
        output_dir: str = "output",
        sample_every_n: int = 1,          # 1 = every frame (accurate but heavy). Use 2 for speed.
        max_seconds: int = MAX_VIDEO_SECONDS
    ) -> Dict[str, Any]:
        """
        Main entry point. Returns dict with paths + full metadata.
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")

        # === VIDEO METADATA (robust) ===
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        if fps <= 0:
            fps = 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 0
        duration_sec = total_frames / fps if fps > 0 else 0

        if duration_sec > max_seconds:
            cap.release()
            raise ValueError(f"Video too long ({duration_sec:.1f}s). Max allowed: {max_seconds}s for stability.")

        # === PROCESSING BUFFERS ===
        motion_data = []
        clean_character_frames = []
        clean_background_frames = []
        frame_idx = 0
        processed_count = 0

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            # Optional frame skipping for performance (still record motion_data at full rate if needed)
            if frame_idx % sample_every_n != 0 and sample_every_n > 1:
                frame_idx += 1
                continue

            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            # 1. Selfie Segmentation (high quality person mask)
            seg_results = self.selfie_segmenter.process(rgb_frame)
            if seg_results.segmentation_mask is None:
                frame_idx += 1
                continue

            mask = (seg_results.segmentation_mask > 0.5).astype(np.uint8)

            # 2. Clean character (person only — black background)
            clean_character = cv2.bitwise_and(frame, frame, mask=mask)

            # 3. Clean background (scene only)
            mask_inv = (1 - mask).astype(np.uint8)
            clean_background = cv2.bitwise_and(frame, frame, mask=mask_inv)

            clean_character_frames.append(clean_character)
            clean_background_frames.append(clean_background)

            # 4. Precise 3D Pose Landmarks (33 points)
            pose_results = self.pose_detector.process(rgb_frame)
            if pose_results.pose_landmarks:
                landmarks = [
                    {
                        "x": float(lm.x),
                        "y": float(lm.y),
                        "z": float(lm.z),
                        "visibility": float(lm.visibility)
                    }
                    for lm in pose_results.pose_landmarks.landmark
                ]
                motion_data.append({
                    "frame": frame_idx,
                    "landmarks": landmarks
                })

            processed_count += 1
            frame_idx += 1

            # Safety break if somehow runaway
            if processed_count > (max_seconds * fps * 1.5):
                break

        cap.release()

        actual_total_frames = frame_idx

        # === SAVE OUTPUTS ===
        char_path = output_dir / "character.mp4"
        bg_path = output_dir / "background.mp4"
        json_path = output_dir / "motion_data.json"
        meta_path = output_dir / "metadata.json"

        self._save_video(clean_character_frames, char_path, width, height, fps)
        self._save_video(clean_background_frames, bg_path, width, height, fps)

        with open(json_path, "w") as f:
            json.dump(motion_data, f, indent=2)

        # Rich metadata for frontend / later motion transfer
        metadata = {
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
            "motion_data": str(json_path.name)
        }
        with open(meta_path, "w") as f:
            json.dump(metadata, f, indent=2)

        return {
            "status": "success",
            "job_id": output_dir.name,
            "character_video": f"/outputs/{output_dir.name}/character.mp4",
            "background_video": f"/outputs/{output_dir.name}/background.mp4",
            "motion_data": f"/outputs/{output_dir.name}/motion_data.json",
            "metadata": f"/outputs/{output_dir.name}/metadata.json",
            "total_frames": actual_total_frames,
            "motion_frames": len(motion_data),
            "fps": round(fps, 3),
            "resolution": f"{width}x{height}",
            "duration_sec": round(duration_sec, 2)
        }

    def _save_video(self, frames: list, output_path: Path, width: int, height: int, fps: float):
        if not frames:
            # Create empty placeholder so frontend doesn't 404
            fourcc = cv2.VideoWriter_fourcc(*'mp4v')
            out = cv2.VideoWriter(str(output_path), fourcc, max(fps, 24), (max(width, 640), max(height, 360)))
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
    sample_every_n: int = 1,
    background_tasks: BackgroundTasks = None
):
    """
    Main endpoint used by PercfectAI frontend.
    Returns JSON with relative URLs the frontend can fetch from /outputs/...
    """
    # Validation
    if video.content_type not in ALLOWED_VIDEO_TYPES and not video.filename.lower().endswith(('.mp4', '.mov', '.webm', '.mkv')):
        raise HTTPException(status_code=400, detail="Unsupported video format. Use MP4, MOV, or WebM.")

    # Size check (approximate)
    contents = await video.read()
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(status_code=413, detail=f"Video too large ({size_mb:.1f}MB). Max {MAX_FILE_SIZE_MB}MB.")

    # Create isolated job folder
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
            sample_every_n=max(1, min(sample_every_n, 5)),  # clamp
            max_seconds=MAX_VIDEO_SECONDS
        )

        # Optional: schedule cleanup of input file (keep outputs for now)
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
    return {"status": "ok", "service": "percfect-motion-analyzer-v2", "version": "2.0.0"}


@app.get("/")
async def root():
    return {
        "message": "Percfect Motion Analyzer v2 — Ready for /studio/motionV2",
        "docs": "/docs",
        "endpoint": "POST /analyze-motion (multipart form, field 'video')",
        "outputs_served_at": "/outputs/{job_id}/..."
    }


# ============================================================
# LOCAL DEV RUN
# ============================================================
if __name__ == "__main__":
    print("🚀 Starting Percfect Motion Analyzer v2 on http://0.0.0.0:8000")
    print("   POST /analyze-motion with multipart 'video'")
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
