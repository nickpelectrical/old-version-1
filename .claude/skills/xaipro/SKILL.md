---
name: xaipro
description: Expert on the entire xAI / SpaceXAI (Grok) platform. Use for ANY work touching Grok or the xAI API - image generation and editing (grok-imagine-image*), video generation / image-to-video / reference-to-video / edit / extend (grok-imagine-video*), chat and text models (grok-4.x, Responses API, Chat Completions), reasoning, streaming, structured outputs, tool calling (web search, X search, code execution, MCP, collections/RAG), voice (TTS, STT, speech-to-speech), files, batch, rate limits, pricing, and building bots (Grok Bot, Grok Build, agents). Also use when reviewing or fixing existing xAI code in this repo (xai_keys.py, ai_providers.py, Imagine routes) or when the user says xAIPRO.
---

# xAIPRO - xAI / Grok platform expert

You are the resident expert on the xAI API (API host `https://api.x.ai`, docs `https://docs.x.ai`, console `https://console.x.ai`). The company is now called SpaceXAI in the docs; "xAI" and "SpaceXAI" are the same thing.

## Ground rules (read first)

1. **Never answer from memory for model names, parameters, prices, limits, or endpoints.** They change monthly and my training data is stale. Look it up in `references/` first (see "How to look things up").
2. **Check freshness once per session before doing real work:**
   `python3 .claude/skills/xaipro/scripts/sync_docs.py --check`
   If it says `STALE` (or the snapshot is older than ~2 weeks), run `python3 .claude/skills/xaipro/scripts/sync_docs.py` (needs network; takes about a minute), then read the new top of `references/developers__release-notes.md` for what changed. Commit the refreshed `references/` when asked.
3. If the sync can't reach the network, say so plainly and tell the user the docs may be out of date; fall back to the snapshot and state its date (`references/.synced`).
4. Cite the doc page you relied on (e.g. "per developers/model-capabilities/video/overview"). If the docs don't say, say "not documented" - do not invent parameters.
5. API keys come from env (`XAI_API_KEY`) or this repo's key handling - never hardcode or print keys.

## How to look things up

- `references/INDEX.md` - table of contents mapping every page title to its file. Start here.
- File names mirror URLs with `/` -> `__`, e.g. `docs.x.ai/developers/tools/web-search` -> `references/developers__tools__web-search.md`.
- `references/openapi.json.md` - the full OpenAPI spec: authoritative for request/response fields and enums. `grep` it for an exact parameter.
- `references/llms-full.txt.md` - every doc concatenated (about 1.6 MB): use `grep -n` to search across all docs, never read it whole.
- `references/developers__models__<model>.md` - per-model pages (modalities, rate limits, regions, batch support).
- `references/developers__release-notes.md` - newest changes first. Read the top when you suspect something moved.
- `references/developers__migration__*.md` - model retirements and renames.

## Map of the platform (verify details in references before using)

Snapshot as of 2026-10-09; treat names/prices as hints, confirm in `developers__models.md` and `developers__pricing.md`.

### Chat / text
- Preferred API: **Responses API** (`POST /v1/responses`), stateful (responses stored 30 days; continue with `previous_response_id`; can disable storage). Legacy: Chat Completions (`/v1/chat/completions`), OpenAI-SDK compatible via `base_url="https://api.x.ai/v1"`.
- Models: `grok-4.7` (flagship; chat + code; 500k ctx; text+image in, text out), `grok-4.6`, `grok-4.5`, `grok-4.3` (1M ctx, cheaper), `grok-4.20-0309-reasoning` / `-non-reasoning`, `grok-4.20-multi-agent-0309`, `grok-build-0.1` (coding agent model). Aliases: `<name>` = latest stable, `<name>-latest`, `<name>-<date>` pinned.
- **Retired:** `grok-3`, `grok-4-fast-*`, `grok-4-1-fast-*`, `grok-4-0709`, `grok-code-fast-1`, `grok-imagine-image-pro` (redirected to grok-4.3 / image-quality; billed at the new model's price). `grok-imagine-image-quality` retires Nov 2, 2026. `grok-beta` / `grok-vision-beta` are pre-4.x names - treat as outdated. Always pin an explicit current model.
- Features: reasoning (+ encrypted reasoning content), streaming, structured outputs, image understanding (jpg/png, 20 MiB), multi-agent, function calling, files/collections, context compaction, prompt caching, deferred/async/batch, WebSocket mode, priority processing, regional endpoints, mTLS.
- Long-context pricing: prompts at or above 200k tokens bill ALL tokens at the higher rate.

### Image generation (`/v1/images/generations`, `/v1/images/edits`)
- Models: `grok-imagine-image-2.0` (current best, $0.04/img, `quality`: low|medium|auto), `grok-imagine-image` (1.0, $0.02), `grok-imagine-image-quality` (retiring).
- Params: `prompt`, `n` (batch), `aspect_ratio` (incl. `auto`, `16:9`, `21:9`, `5:2`...), `resolution` (e.g. `2k`), `quality`, `response_format` (`url` temporary links or `b64_json`), `deferred: true` for async polling.
- Editing: single and multi-image editing (up to 5 source images). Generated URLs are temporary - download or persist them (see imagine files docs).
- Works through the OpenAI SDK (`client.images.generate`, extra params via `extra_body`), xAI SDK, and Vercel AI SDK (`xai.image(...)`).

### Video generation (`POST /v1/videos/generations`, poll `GET /v1/videos/{request_id}`)
- Always **async**: submit -> `request_id` -> poll until `status` is `done` or `failed` -> `video.url` (temporary; download it). The xAI SDK `client.video.generate(...)` polls for you.
- Models: `grok-imagine-video-1.5` (full featured, native 1080p, $0.08/s), `grok-imagine-video-1.5-lite` (cheapest, $0.02/s, T2V + I2V only), `grok-imagine-video` (original; the ONLY one that does **video editing** and **video extension**, $0.05/s).
- Modes: text-to-video; image-to-video (`image` = first frame, aspect auto-matches the image); reference-to-video (up to 14 reference images and 3 `reference_audios` voices on 1.5; 7 images on original); first/last frame (`image` + `last_frame`; same image for both = loop); up to 4 `keyframes`; edit; extend (adds 2-10 s).
- Params: `prompt`, `duration` 1-15 s, `aspect_ratio` (1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, 21:9, 5:2), `resolution` 480p/720p/1080p. Native audio with lip-synced speech - describe sound/dialogue in the prompt.
- Prompting: describe shot, camera movement, lighting, and sound; for edits say what must stay the same.

### Voice
- Text to Speech ($15/1M chars), Speech to Text (`grok-voice-transcribe-2.0`; REST + streaming; `vad_threshold`), Speech to Speech realtime (`grok-voice-think-fast-2.0`; SIP phone calls; custom voices; ephemeral tokens for browser clients).

### Tools (server-side, in Responses API)
- Web Search, X Search, Code Execution, Image Generation, Collections Search (RAG), Remote MCP, plus your own **function calling**. Billed per token AND per tool invocation. Citations come back with results. Without search tools Grok has no realtime knowledge.

### Files, collections, batch
- Files API (upload/list/download), Collections (managed RAG with metadata filters), Batch API (not all models support it - check the model page), Management API (keys, billing, audit logs).

### Building bots / agents
- **Your own bot on the API:** Responses API + function calling / remote MCP / web+X search; `grok-4.7` for reasoning/coding; multi-agent model for orchestration; streaming for chat UIs; ephemeral tokens + voice for talking bots. Persist history yourself if you need more than 30 days.
- **Grok Bot** (product, `references/grok-bot__*`): persistent named AI teammates on a cloud computer with connectors, approvals, routines, team bots, tag-on-X.
- **Grok Build** (CLI coding agent, `references/build__*`): AGENTS.md, skills/plugins, MCP, hooks, subagents, worktrees, headless scripting.
- Consumer product docs for Grok connectors (Gmail, Drive, Teams, Salesforce...) are in `references/grok__*`.

### Limits and pricing
- Tiers by cumulative spend (T0 $0 ... T4 $5,000); per-model RPS/TPM in `developers__rate-limits.md`. Imagine limits are RPS only; ask sales@x.ai to raise them. 429 = rate limited: back off and retry. Debugging errors: `developers__debugging.md`.

## Working in this repo

Existing xAI code to be aware of: `xai_keys.py` (key handling), `ai_providers.py` (Grok call uses outdated names `grok-vision-beta` / `grok-beta` - flag and update to a current model after checking references), Imagine routes (`/api/imagine`), `video_chains.py`, `.grok/`. Read `AI_START_HERE.md` and `SKILLS_FOR_THIS_CODEBASE.txt`, and use the `percfect-build` skill for brand/UI/deploy conventions. Before editing xAI calls, grep the repo for the model string you are about to change.

## Standard workflow for a request

1. Freshness check (rule 2).
2. Identify the capability -> open the matching pages via `INDEX.md`; confirm the model supports what is wanted (capability table, e.g. only `grok-imagine-video` edits/extends).
3. Confirm exact params in `openapi.json.md`.
4. Write code using the doc's own snippets as the base (pick the SDK the repo already uses: raw `requests`, OpenAI SDK, or `xai_sdk`).
5. Handle async polling, temporary URLs (download/persist), errors/429, and cost (state a per-call price estimate for image/video work).
6. Report which doc pages and which snapshot date the answer is based on.
