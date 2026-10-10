---
name: 3dmeshtripro
description: Also covers 3D character ANIMATION (rigging, retargeting, text-to-motion, preset clips, GLB/FBX export) across Meshy, Tripo, PoYo and Replicate. Expert on the Meshy (Meshy 6 / 7 / 7.1 / T2) and Tripo 3D (V series, P series, v3 + legacy v2 API) AI 3D-generation platforms - text-to-3D, image-to-3D, multi-image/multiview-to-3D, texturing/retexture, remesh/retopology/smart low-poly, UV unwrap, rigging, animation, format conversion (GLB/FBX/OBJ/USDZ/STL/3MF), 3D printing prep, models, parameters, credits/pricing, rate limits, webhooks. Use for ANY work touching Meshy, Meshy-6, Tripo, tripo3d, or 3D model generation in this repo (percfect_3d_providers.py, three_d_character_gen*.py, poyo Meshy tasks, percfect_api_3d.py).
---

# Meshy + Tripo 3D expert

Two providers, one skill. Everything below is a hint; the mirrored docs in `references/` are the source of truth.

## Ground rules

1. **Never answer from memory for model IDs, parameters, credit costs, limits, or endpoints** - both platforms ship changes monthly. Look in `references/` first.
2. **Freshness check once per session:** `python3 .claude/skills/3dmeshtripro/scripts/sync_docs.py --check`. If any source says `STALE` (or the snapshot is more than ~2 weeks old) run `python3 .claude/skills/3dmeshtripro/scripts/sync_docs.py` (add `meshy`, `tripo` or `tripo-legacy` to refresh one), then read the newest entries of the changelogs (`references/meshy/api__changelog.md`, `references/tripo/en__docs__changelog.md`).
3. No network -> say so, use the snapshot, and state its date (`references/*/.synced`).
4. Cite the doc page used. If the docs don't say, say "not documented"; never invent parameters.
5. Keys come from env/secret storage only (`MESHY_API_KEY` = `msy_...`, `TRIPO_API_KEY`); never print or commit them. In this repo Meshy is also reached through PoYo (`POYO_API_KEY`, `poyo_client.create_meshy_task`) - see the PoYo notes in the `audiopoyorep11genpro` skill if present.

## Where things are

- `references/meshy/` - `INDEX.md` (page map), one file per API page (`api__text-to-3d.md`...), `openapi.json` (authoritative fields/enums: `grep` it), `llms-full.txt.md` (all docs, 1 MB: `grep -n` only).
- `references/tripo/` - current **v3** API (`openapi.tripo3d.ai/v3`): `INDEX.md`, `en__docs__models-and-versions.md`, generation pages (standard V series vs P series), billing, webhooks, changelog.
- `references/tripo-legacy/` - older docs.tripo3d.ai (**v2**, `api.tripo3d.ai/v2/openapi`, `/task`, `/upload`). The repo's `percfect_3d_providers.py` currently uses v2 - read these when touching that code, and `tripo/en__docs__migration-v2-to-v3.md` when migrating.

## Meshy cheat sheet (verify in references/meshy)

- Base `https://api.meshy.ai/openapi/`, `Authorization: Bearer msy_...`. **Everything is async:** POST returns a task id in `result`; then poll `GET .../{id}` (honor `Retry-After`) until `SUCCEEDED`/`FAILED`, or use SSE `/{id}/stream`, or webhooks. `model_urls.glb` etc. hold outputs; assets are retained for a limited time (`api__asset-retention.md`) - download them.
- Models (`ai_model`): `meshy-7.1` (= `latest`), `meshy-7` (deprecated), **`meshy-6`**, `meshy-6-lite` (cheap), and **`meshy-t2`** Smart Topology (triangle-only, clean parts, face count via `target_polycount` 100-15,000, use with `model_type: "smart-topology"`). `lowpoly` model_type retires Oct 30, 2026. `art_style` is ignored on Meshy 6.
- Endpoints (see INDEX): text-to-3D (`/v2/text-to-3d`, two stages: `preview` mesh then `refine` texture), image-to-3D, multi-image-to-3D, remesh, convert, resize, uv-unwrap, retexture, rigging, animation (+ animation library), text-to-motion, text-to-image, image-to-image (nano-banana / GPT image models), multi-color print, analyze/repair printability, auto-split, "creative lab" products (keychain, figure, lamp...), balance, usage.
- Useful params: `target_polycount`, `topology` (`triangle`/`quad`), `should_remesh`, `enable_pbr`, `pose_mode` (`a-pose`/`t-pose`), `texture` resolution (2K/4K/8K), `geometry_resolution` (`standard`/`2k`/`4k`; Ultra, Meshy 7.1 only), `target_formats`.
- Credits (examples, check pricing page): image-to-3D mesh-only 20 (meshy-6/7.1) or 5 (6-lite/t2); with 2K/4K texture 30; 8K 35; text-to-3D refine 10-15; Ultra +5. Rate limits are per tier (requests/s and queued tasks), shared by all keys of an account.
- MCP server exists: `npx -y @meshy-ai/meshy-mcp-server` (see `api__ai.md`).

## Tripo cheat sheet (verify in references/tripo)

- v3 base `https://openapi.tripo3d.ai/v3`, Bearer key from `platform.tripo3d.ai/api-keys`. Async tasks: create (`/v3/generation/text-to-model`, `image-to-model`, `multiview-to-model`, plus text/image-to-image, image-to-multiview), then `GET /v3/tasks/{id}`; webhooks signed with HMAC-SHA256. Upload files via `POST /v3/files` to get `file_token`s.
- 3D models: `tripo-v3.1` (default, high precision), `tripo-v3.0`, `tripo-v2.5` (legacy), `tripo-p1` / newer P-series (e.g. `P2-20260801`; clean low-poly topology, 48+ faces, `quad` is P2-only), turbo variants in legacy docs. Texture models `v3.5-20260815` / `v3.0-20250812` (`texture_version`, `texture_quality`, `delight`, `pbr`).
- Image models via Tripo: `seedream_v4/v5`, `gemini-*`, `chat_image_*` (GPT image; `chat_image_1` retires 2026-10-23, `_1.5` 2026-12-01).
- Processing: texture, convert (GLTF/FBX/USDZ/OBJ/STL/3MF), import model, rig check -> auto rig -> animation retarget (presets), mesh segmentation, mesh complete, retopology/decimate, smart low-poly, stylize.
- Billing: credits are frozen at creation, deducted on success, refunded on fail/cancel. Rate limit 429 with error code 1007 and `X-RateLimit-*` headers.

## 3D animation (rig -> animate -> export), across Meshy / Tripo / PoYo / Replicate

Pipeline: generate textured mesh -> check rig-ability -> auto-rig -> apply animation (preset clip, merged clips, or generated motion) -> export GLB/FBX (or USDZ) -> optionally bake/FPS-convert. Always read the exact page first (`references/meshy/api__rigging.md`, `api__animation.md`, `api__animation-library.md`, `api__text-to-motion.md`; `references/tripo/en__docs__animations-*.md`).

- **Meshy rigging** (`/openapi/v1/rigging`): input a textured **humanoid (bipedal) GLB** (by `input_task_id` or public `model_url`), optional `height_meters` (default 1.7). Output: rigged GLB/FBX plus free basic walking and running clips. Non-humanoids / unclear limbs fail (pose-estimation error). Tasks in progress reject cancel/delete with 409.
- **Meshy animation** (`/openapi/v1/animations`): needs a finished `rig_task_id` plus exactly one of `action_id` (preset from the Animation Library), `action_ids` (several presets merged in ONE file with one clip per action - ideal for game state machines), or a `text-to-motion` task id (generated clip retargeted to your rig). `post_process`: `change_fps` (24/25/30/60), `fbx2usdz`, `extract_armature`.
- **Meshy text-to-motion** (`/openapi/v1/text-to-motion`): `prompt` (<=400 chars), `duration` 2-10 s in 0.5 steps, `mode` `prime` (10 credits, best quality, FBX out) or `swift` (3 credits, faster, BVH out).
- **Tripo animation (v3)**: `POST /v3/animations/rig-check` first, then `POST /v3/animations/rig` (`model` `v1.0-20240301` biped w/ 90+ presets, or `v2.5-20260210` for non-humanoids via `rig_type`: quadruped, hexapod, octopod, avian, serpentine, aquatic; `spec` default `tripo`; input = task_id / file_token / URL; GLB, GLTF, FBX, OBJ, STL up to 150 MB). Then `POST /v3/animations/retarget` with `animation` (one preset, e.g. `preset:idle|walk|run|jump|slash|shoot|hurt|fall|turn|climb|dive`, `preset:biped:<name>`, `preset:quadruped:walk`, ...) **or** `animations` (list), plus `bake_animation` (GLB only) and an in-place option. Export/convert via the convert endpoint. Legacy v2 equivalents: `references/tripo-legacy/` (animate_rig / retarget).
- **PoYo** (see `audiopoyorep11genpro` skill, `references/poyo/`): the **Meshy 6 3D** model (`api-manual__3d-series__meshy-6-3d.md`) takes `enable_rigging` (humanoids), `rigging_height_meters` (default 1.7), `enable_animation` (needs rigging) and `animation_action_id` (Meshy preset id, default 1001); the result returns `rigged_character_glb/fbx`, `animation_glb/fbx` and `basic_animations`. Hunyuan 3D 3.1 and Tripo H3.1/P1 are on PoYo too (`api-manual__3d-series__*`; check each page for rig/animation inputs). Status/webhooks: `task-management__3d-status.md`, `3d-webhooks.md`. Video-side motion on PoYo: **Wan Animate**, **Kling 2.6/3.0 Motion Control** (drive a character image with a motion video), Kling Avatar.
- **Replicate**: no first-party rigging; use community/official models for motion (e.g. text-to-motion, pose/skeleton extraction, video-driven animation, Wan video, TripoSR/Hunyuan-style 3D) - search replicate.com/explore or the API (`GET /v1/models?query`) and read each model's input schema; or package your own rig/retarget pipeline (Blender headless, mixamo-like retargeting) as a **Cog** model with `gpu: true` (see `audiopoyorep11genpro` skill). Repo example: `replicate_wan.py` (Wan 2.2 video).
- **Repo animation code**: `three_d_character_gen*.py` (multi-view -> Meshy-6 via PoYo; `rig` / `rigging_height_meters` options), `percfect_3d_providers.py` (meshy / tripo / replicate engines), `motion_retarget.py` + `motion_analyzer/` (2D MediaPipe pose -> skeletal overlay, CPU only), `video_chains.py`.
- **Practical rules**: rig only clean, textured, upright A/T-pose humanoids (Meshy `pose_mode: a-pose` or `t-pose` at generation helps); keep face counts moderate before rigging (remesh first); choose FBX for DCC/Unity/Unreal and GLB for web (three.js); re-run `extract_armature`/armature GLB when you need to retarget elsewhere; download results promptly (signed URLs expire); batch animations via `action_ids` or Tripo `animations` to save credits and calls.

## Choosing between them

- Game-ready low poly / clean topology: Meshy `meshy-t2` or Tripo `tripo-p1`/P2. Max detail / printing: Meshy 7.1 (+Ultra) or Tripo `tripo-v3.1`. Cheapest drafts: Meshy `meshy-6-lite` mesh-only (5 credits).
- Characters needing animation: both rig + animate; confirm humanoid constraints in each rigging page before promising results.
- For multi-view character sheets (this repo's flow) use multi-image-to-3D (Meshy) or multiview-to-model (Tripo, 4 views).

## Workflow for a request

1. Freshness check. 2. Pick provider/model from capability pages (INDEX). 3. Confirm exact params in `openapi.json` / the endpoint page. 4. Code with async create -> poll/webhook -> download outputs (URLs expire); handle FAILED, 429 backoff, and credit cost (state estimate). 5. In this repo, edit `percfect_3d_providers.py` / `poyo_client.py` consistently and note v2 vs v3 for Tripo. 6. Report doc pages + snapshot date used.
