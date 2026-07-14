# CHANGELOG — every change by every agent, newest first

Append-only. Do not rewrite history. No entry = your PR does not merge.

---

## 2026-07-14 — Ashley support-chat mojibake (partial source fix)

**task_id:** `74cda14d-f492-4b74-9a82-4204d4ecd427`

**Shipped:** display + escalation persistence repair (`support_encoding.py`, `support_escalations.py`, `templates/support.html`).

**Still needed in `app.py` (support chat xAI path):** parse response body as UTF-8 and run `ensure_utf8_text` on the reply before `jsonify`:

```python
data = json.loads(resp.content.decode("utf-8"))
reply = ensure_utf8_text(reply)
```

`app.py` was not in the build-task file bundle; do not invent a full-file rewrite. Wire the two lines at the existing `/studios/support/chat` xAI response parse site, then re-test Ashley em-dashes.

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

### app.py call site — DONE by VP 2026-07-14

`enrich_analysis_with_poyo_bg` wired into `_run_motion_analyze_job` in app.py (source clip → Supabase public URL → PoYo; MediaPipe fallback). Merged + deployed.

### Verify

1. Unit: `python -c "import poyo_client; print(poyo_client.is_configured())"`
2. With key + public test mp4: `poyo_client.remove_video_background("<https url>")` → webm URL.
3. Motion Analyze on live: response JSON includes `engine` / `bg_removal_engine` ∈ {`poyo`,`mediapipe`}.
4. Kill key temporarily → still succeeds via MediaPipe fallback.

### Deploy-sensitive

- Env only: `POYO_API_KEY` (set). No secret invented.
- No route deleted. No page replaced.
- Do not use pollo.ai.

---

## 2026-07-13 · Claude (VP) · system

- What: Created master index + this changelog; log law now enforced at PR review
- Files: HANDOFFS/pages/00_MASTER_INDEX.md, HANDOFFS/pages/CHANGELOG.md
- Why: Nick's order — one place tying every page together, full change history mandatory
- PR: direct (pre-orchestra)
