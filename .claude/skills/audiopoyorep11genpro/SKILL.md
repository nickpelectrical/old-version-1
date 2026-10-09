---
name: audiopoyorep11genpro
description: Expert on speech, music, avatar/video and multi-model generation APIs - HeyGen (avatars, Video Agent, translation, lipsync), ElevenLabs (TTS Eleven v3/v4, STT Scribe, music, voice cloning, agents), Suno (music generation V6 via the sunoapi.org API; extend, cover, stems, lyrics, personas), PoYo (poyo.ai unified async API - image, video, music/TTS, chat, 3D models), and Replicate (predictions API, model hardware/GPU pricing, webhooks, deployments) plus Cog (cog.yaml, predict.py, CUDA/GPU packaging and pushing models). Use for ANY work on voices, narration, songs, talking avatars, lip-sync, PoYo or Replicate calls, or building/pushing a Cog model, including this repo's poyo_client.py, replicate_wan.py, telegram_voice_bot, studio_worker.py and video/audio jobs.
---

# audiopoyorep11genpro - speech / music / avatar / PoYo / Replicate / Cog expert

(Name = **audio, PoYo, Replicate, ElevenLabs (11), gen, pro**.) Everything below is a hint: the mirrored docs in `references/` are the source of truth.

## Ground rules

1. **Never answer from memory** for model IDs, parameters, prices, limits, or endpoints; they change monthly. Look in `references/` first.
2. **Freshness check once per session:** `python3 .claude/skills/audiopoyorep11genpro/scripts/sync_docs.py --check`. If any source says `STALE` (or the snapshot is more than ~2 weeks old) run `python3 .claude/skills/audiopoyorep11genpro/scripts/sync_docs.py [source ...]` (sources: `heygen elevenlabs suno poyo replicate cog`; the full run takes several minutes, ElevenLabs alone is ~1,400 pages), then read each source's changelog / newest pages.
3. No network -> say so, use the snapshot, state its date (`references/*/.synced`).
4. Cite the doc page used. If the docs don't say, say "not documented"; never invent parameters.
5. Keys only from env/secret storage (`HEYGEN_API_KEY`, `ELEVENLABS_API_KEY`, `POYO_API_KEY`, `REPLICATE_API_TOKEN`, Suno-API key); never print or commit them. Don't put provider keys in browser code.

## Where things are (`references/<source>/INDEX.md` lists every page)

- `heygen/` - 214 pages: quick start, API key, Video Agent (prompt-to-video), direct video (Avatar V/IV/III, Live Avatar, digital twin, photo avatar, image/audio-to-video), translation, lipsync, batch, assets, webhooks, MCP, CLI, usage limits. `llms-full.txt.md` = everything (grep only).
- `elevenlabs/` - ~1,370 pages. `docs__overview__models.md` (model IDs), `docs__api-reference__*` (every endpoint), capability and how-to guides (TTS, STT, voice changer, isolator, sound effects, music, dubbing, agents).
- `suno/` - **sunoapi.org** docs. NOTE: Suno has no official public developer API; this is a third-party gateway. Say so when advising, and check ToS/pricing.
- `poyo/` - PoYo docs: `index.md` (lifecycle), `api-manual__*` for each model (image, video, music, chat, 3D), task status, webhooks, errors, uploads, balance.
- `replicate/` - guides + `docs__reference__http.md`, `openapi.json` (authoritative fields), billing, hardware, predictions, webhooks, deployments, push-a-model guides.
- `cog/` - Cog docs: `replicate__cog__main__docs__yaml.md` (cog.yaml), `...python.md` (predictor API), `...http.md`, `...deploy.md`, training, plus `cog.run-llms.txt.md`.

## Quick maps (verify in references)

### Common generation shape: submit -> task id -> poll/webhook -> download
All of these are async (except short TTS/chat). Persist the id, honor rate limits/429 backoff, download output URLs (they expire), and report estimated cost.

### PoYo (`https://api.poyo.ai`, NOT `/v1`, NOT pollo.ai)
- `Authorization: Bearer $POYO_API_KEY`. `POST /api/generate/submit` with `{"model": "<slug>", "input": {...}}` -> `task_id`; `GET /api/generate/status/{task_id}`; optional webhook callback. Uploads via file-series endpoints; balance endpoint.
- Series: image (GPT Image 2/2.5, Nano Banana family, Flux, Seedream, Grok Imagine, Qwen, Wan image, Kling o-series), video (Veo 3.1, Kling 2.x/3.0 incl. motion control and avatar, Wan 2.x/3.0 + Wan Animate, Seedance, Hailuo, Runway Gen-4.5, Grok Imagine, Happy Horse...), music/audio (Suno-style generate/extend/cover/stems/lyrics/voice, MiniMax Music, ElevenLabs Music/TTS, Gemini TTS, xAI TTS), chat (OpenAI-compatible, Responses, Claude Messages, Gemini native), **3D** (Meshy 6, Hunyuan 3D 3.1, Tripo H3.1, Tripo P1). Prices are on poyo.ai/pricing (typically 30-80% below official). Model pages hold exact `input` schemas - read the page for the slug before coding.
- Repo: `poyo_client.py` (Meshy-6 + background removal), `studio_worker.py`, `studio_task_handlers.py`.

### Replicate
- `POST https://api.replicate.com/v1/models/{owner}/{name}/predictions` (official models) or `/v1/predictions` with a `version`; header `Prefer: wait` for sync up to a limit; otherwise poll `GET /v1/predictions/{id}` (status `starting|processing|succeeded|failed|canceled`) or use webhooks (verify signatures). Output files are served from `replicate.delivery` and **expire** (data-retention page) - copy them. Python/Node clients wrap this (`replicate.run`).
- **Hardware & billing:** pay per second of compute on the model's hardware (e.g. `gpu-t4`, `gpu-l40s`, `gpu-a40-small/large`, A100/H100 tiers - exact list and per-second prices at replicate.com/pricing and each model's "Run time and cost"); public models bill only active prediction time (but you share a queue / cold boot), private models and deployments run on dedicated hardware and bill setup+idle time too. Deployments let you pick hardware and `min_instances`/`max_instances` (API: PATCH deployment `hardware`); there is no API to change hardware for plain models (web settings only).
- Repo: `replicate_wan.py` (Wan 2.2 via `replicate.run`, version lookup fallback).

### Cog (packaging a model as a container, deploys to Replicate or your own infra)
- `cog.yaml`: `build: {gpu: true, python_version, python_packages, system_packages, cuda (optional override)}`, `predict: "predict.py:Predictor"`. `gpu: true` selects an NVIDIA CUDA base image and Cog picks compatible CUDA/cuDNN/PyTorch; `cog predict`/`cog run` pass `--gpus=all` automatically; for a built image use `docker run --gpus all -p 5000:5000 image` and POST to `/predictions`.
- `predict.py`: `class Predictor(BasePredictor)` with `setup()` (load weights once -> keeps predictions fast) and `predict(self, prompt: str = Input(...), image: Path = Input(...)) -> Path` (use typed inputs; `Path` for files; async runners and `@cog.concurrent(max=N)` for concurrency; `cog.yaml concurrency` is deprecated). Push with `cog login` then `cog push r8.im/<owner>/<model>`; pick hardware in model settings after the push.
- GPU usage tips from docs: load weights in `setup()` not `predict()`, keep weights in the image or fetch cached, consider `torch.compile` and Pruna guides, test locally with `cog predict -i prompt=...` before pushing.

### ElevenLabs
- `POST /v1/text-to-speech/{voice_id}` (+ `/stream`, `/with-timestamps`, websocket multi-stream input), header `xi-api-key`. TTS models include `eleven_v4` / `eleven_v4_turbo`, `eleven_v3` (expressive, audio tags), `eleven_multilingual_v2`, `eleven_flash_v2_5` (low latency), `eleven_turbo_v2_5`; STT `scribe_v2` (+ realtime, medical); speech-to-speech/voice changer, voice isolator, sound effects, music, dubbing, voice design/cloning (instant vs professional), pronunciation dictionaries, request stitching, conversational AI agents. Confirm the live list in `docs__overview__models.md` and `docs__api-reference__models__list.md`.

### Suno (via sunoapi.org)
- Models `V6` (default), `V6_MINI`, `V6_WILD`; V5/V4.5/V4 deprecated. Flows: generate music (custom vs simple mode, `instrumental`, `style`, `title`, `duration` 10-360 s on V6 family, personas), extend, upload-and-cover/extend, add vocals/instrumental, replace section, stem split / vocal remover, timestamped lyrics, WAV convert, music video, lyrics generation, callbacks (webhooks). PoYo also exposes a Suno-style music series. Prompt/style character limits are per model - read `suno-api__generate-music.md`.

### HeyGen
- Video Agent (prompt-to-video with styles and interactive sessions) vs direct video with avatars (Avatar V/IV/III, photo avatar, digital twin, audio-to-video lipsync), video translation, batch jobs, assets/folders, webhooks, usage limits and burst concurrency, CLI + MCP. Check `models.md` and `endpoint-version-comparison.md` before choosing an endpoint version.

## Choosing a stack for a job (default recommendations; confirm costs first)

- Narration / voice-over: ElevenLabs TTS (quality, voices) or PoYo's ElevenLabs/Gemini/xAI TTS (cheaper, one key).
- Song / jingle: Suno V6 (via sunoapi.org or PoYo music series) or ElevenLabs Music / MiniMax Music.
- Talking-head avatar: HeyGen (best lip-sync/translation) or PoYo Kling Avatar / audio-to-video; for custom open models, a Cog model on Replicate.
- Open/custom models or fine-tunes: Replicate (+ Cog).
- Combine: script -> ElevenLabs voice -> HeyGen/Kling avatar or PoYo video -> ffmpeg mux; store intermediates because provider URLs expire.

## Workflow for a request

1. Freshness check. 2. Find the capability page via `INDEX.md`; confirm model/endpoint exist. 3. Confirm exact params (`openapi.json` for Replicate; model page `input` for PoYo; API reference for ElevenLabs/HeyGen). 4. Write async submit/poll/webhook code with retries, 429 backoff, and output download. 5. State cost/GPU-time estimate. 6. Report doc pages + snapshot date used.
