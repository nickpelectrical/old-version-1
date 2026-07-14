# Pages / pipeline CHANGELOG (agent notes when VP away)

Append-only. Do not rewrite history.

---

## 2026-07-14 — Motion: PoYo video background removal

**task_id:** `155c9183-2a20-4f36-bdad-70f0fb9ccf04`

### What landed (this PR)

- **`poyo_client.py`** — PoYo (poyo.ai) async client for model `poyo-ai/video-background-removal`.
  - Auth: `POYO_API_KEY` (already on Render).
  - Optional: `POYO_API_BASE` (default `https://api.poyo.ai/v1`), `POYO_POLL_INTERVAL`, `POYO_POLL_TIMEOUT`.
  - Request input: `video_url`, `output_container_and_codec=webm_vp9`, `preserve_audio=true`, `background_color=Transparent`.
- **`motion_bg_extract.py`** / **`motion_analyze_poyo.py`** — try PoYo first; on any failure keep MediaPipe analyzer character plate; always set `engine` + `bg_removal_engine`.
- **Analyzer v2.8.2** — tags local plates as `bg_removal_engine=mediapipe` (hook for main-app upgrade).

### app.py still needs one call site (surgical)

Full `app.py` was not in the agent file pack (too large to rewrite blindly). After the existing `/api/analyze-motion` proxy to `MOTION_ANALYZER_URL` returns JSON, add:

```python
from motion_analyze_poyo import enrich_analysis_with_poyo_bg

data = enrich_analysis_with_poyo_bg(
    data,
    public_source_url,  # durable https of the uploaded source clip
    rehost_video=lambda url, kind="video": _rehost_motion_asset(url, kind=kind),
)
```

Requirements for PoYo path:
1. Source clip rehosted to a **public https** URL before the call.
2. `POYO_API_KEY` present (already set).

If PoYo fails or key missing → response keeps analyzer plates and `engine=mediapipe` + `poyo_fallback_reason`.

### Verify

1. Unit: `python -c "import poyo_client; print(poyo_client.is_configured())"`
2. With key + public test mp4: `poyo_client.remove_video_background("<https url>")` → webm URL.
3. Motion Analyze on live: response JSON includes `engine` / `bg_removal_engine` ∈ {`poyo`,`mediapipe`}.
4. Kill key temporarily → still succeeds via MediaPipe fallback.

### Deploy-sensitive

- Env only: `POYO_API_KEY` (set). No secret invented.
- No route deleted. No page replaced.
- Do not use pollo.ai.
