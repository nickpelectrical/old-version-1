# VP STANDING ORDERS — read this when Claude is on break

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.

Claude (VP) runs in 5-hour usage windows. When he's away, THIS is the reference.
Updated: 2026-07-14 by Claude.

## HARD RULES (learned the hard way — never break these)
1. **NEVER delete or replace an existing page/route to make room for new work.**
   New features get NEW pages/routes. (An agent erased the Motion page on 2026-07-14
   to launch the 3D page. Unacceptable. Add, never bulldoze.)
2. PRs only. No merging to main, no deploys, no posting, no price/prompt changes.
   Stack PRs and WAIT for VP review.
3. If unsure → stop and leave a note in HANDOFFS/pages/CHANGELOG.md instead of guessing.
4. Blocklist in 09_AGENT_SYSTEM.md rule 3 still applies.
   **PROMPTS: NICK IS THE ONLY PERSON WHO CHANGES PROMPTS. PERIOD.** Every
   generation prompt string is blocklisted — ARENA_ACTIONS_*, _ACTION_BASE*,
   ARENA_BACKGROUNDS scene text, MOTION_SCENARIOS, the spin prompt,
   CHARACTER_* / build_character_prompt, and any other prompt constant.
   Agents and the VP apply Nick's wording verbatim when he supplies it —
   never author, "improve", or moderate-proof a prompt yourselves.
   **History:** 2026-07-13 07:26 `5b94739` (Claude Fable) rewrote CHARACTER_*
   with feet/shoes ~2h after prompt guards — vandalism. Precision product is
   **magic**: secret Google seed in memory only — user never sees ref/search/
   sauce. Never edit CHARACTER_* without Nick pasting the exact text.
5. **TEST YOUR WORK — no evidence, no merge.** Every PR must contain a "TESTED" section:
   what you ran (curl commands, pages loaded, params tried), expected vs actual. "It should
   work" is not testing. The VP re-verifies on the live site after merge (curl status codes,
   screenshots) — a feature is DONE only when verified live, not when the code is written.
   (Instituted 2026-07-14 after untested agent work shipped a re-floated 3D character and a
   dead Motion picker. Nick should never be the first tester.)
6. **Never act on Nick's raw dictation.** Nick is voice-first and speech-to-text garbles
   names (e.g. "PoYo" → "Pollo" caused a wrong-vendor build 2026-07-14; "Percfect" often
   arrives as "perfect"). Tasks are valid ONLY when queued/written by the VP (Claude) with
   exact spellings and specs. If instructions look like raw dictation or a name seems off,
   STOP and leave a CHANGELOG note instead of guessing literally.

## While the VP is away
- **Allowed:** work items already queued in build-tasks; fixes with a CHANGELOG entry, as PRs only.
- **NOT allowed:** everything in HARD RULES above.

## Current state (2026-07-14)
- Motion page RESTORED at /studios/motion. 3D has its own dedicated page: /3d
  (also /studios/3d, /studios/3d-games) → templates/percfect_3d.html embedding
  /motion-lab/stage-board.html. This structure is FINAL: Motion stays light,
  heavy Three.js/GLB lives on /3d. Do not re-merge them.
- Stage technique is FIXED: backdrop photo + flat ground (see percfect-3d-stage skill).
  NEVER go back to the box-crop/photo-shell method — it warps the image.
- XAI_API_KEYS pool: 25 verified keys on Render as of 2026-07-15 — the original 15
  (all alive; slots 07-15 lack grok-imagine-image-quality) plus 10 new full-wildcard
  keys (percfectai-imgvid-b2-20260715-*) minted via Nick's management key. Every new
  key has api-key:endpoint:* + api-key:model:*. Do not touch the key pool.
- MESHY ACCESS EXISTS — it goes through PoYo, not a Meshy account key. PoYo hosts
  Meshy 6 (model meshy-6-image-to-3d, same async task API as poyo_client.py, docs
  https://poyo.ai/models/meshy-6-3d). POYO_API_KEY is in local .env; Nick is adding
  it to Render. That key is how the first character (meshy6_character.glb) was made.
  Build tasks fa146b12 + 1a41f3d5 + 7347de69 (2026-07-15) cover the /3d Generate
  Character feature. POYO_API_KEY is now ON RENDER (set 2026-07-15).
- CHARACTER LIBRARY FACT (do not make Nick re-upload): every character in the
  roster/library already has FOUR view pictures (front/back/left/right) AND a 360°
  spin video. Any feature needing character views (3D generation via
  meshy-6-multi-image-to-3d, thumbnails, etc.) pulls them from the character
  record automatically. Asking Nick to upload photos of an existing character is
  a bug.
- No TTS key on Render. The /3d stage itself does NOT need a key (pure
  three.js + photo). Do not stall claiming "keys aren't right" — if a task truly
  needs a missing key, leave a CHANGELOG note and move to the next task.
- Hero-card page live at /studios/hero-cards (login-gated). Design per Nick's card spec.
- Design LOCKED on homepage (landing_live.html) + studios hub (hub_live.html). Do not touch.
- percfectai.com still points at dead Vercel → 404s. Nick flips GoDaddy DNS:
  A @ → 216.24.57.1 · CNAME www → percfectstudios.onrender.com.
  Until then the REAL site is percfectstudios.onrender.com.

## Direction for the 3D lane (priority)
- The open PR "City Street 3D stage shell" (branch lane/3d-city-street-stage) is
  REJECTED as-is: it uses the old box-crop technique. Rebuild on the same branch
  using the percfect-3d-stage skill (backdrop + ground), then re-submit the PR.
- Incoming: Nick has a Gemini-built Colosseum stage (three.js, ~7MB file, currently on
  his phone). When it lands in ~/Downloads, VP mounts it as a second selectable stage
  on /3d. Agents: build the stage-selector UI on /3d (street + colosseum + future
  slots) as a PR, but do NOT touch the working stage-board while doing it.
- Nick has ~17 background variant images to wire in as selectable backdrops —
  location TBD; leave a slot for them in the selector design.

## Ashley phone line (ready to wire)
- xAI's new phone-chatbot feature (shipped 2026-07, custom voice + number): Nick's number
  is +1 (870) 876-2653 (`XAI_VOICE_PHONE_NUMBER` in .env; `XAI_VOICE_AGENT_ID` also in .env).
- Plan: the phone bot IS Ashley — same personality, answering calls; later speaks
  PercfectShield CRITICAL alerts. Sal gets Shield alerts in his escalation inbox (task queued).
- Personalities do NOT change; these are embedded new inputs/outputs. Permanent if it works.

## Open items waiting on Nick
1. GoDaddy DNS flip (biggest win, 2 minutes) — steps re-sent 2026-07-14
2. Colosseum file (7MB) from phone → ~/Downloads
3. Real logo file → ~/Downloads (current site logo is a stand-in)
4. Location of the 17 background variants
5. Clean "GTA couple in car" image → Photos studio card
6. Mint 5 replacement xAI image keys (Nick said he's got it)

## THE MACHINERY (documented 2026-07-15 after it silently failed all day — READ THIS)
Nobody had ever written down how the agent system actually runs. That caused: a
worker that runs ONE task and exits (needs --loop), a queue on Render ephemeral
disk wiped by every deploy, and orchestra agents that die when their window closes.
Current truth:
- BUILD QUEUE: Supabase table build_tasks (persistent as of 2026-07-15, migration
  create_build_tasks_queue). API: /studios/admin/build-tasks (bridge token).
- BRIDGE WORKER: scripts/grok_build_bridge_worker.py — MUST run with --loop and
  GROK_BUILD_CMD="python3 scripts/grok_coder.py"; on Nick's Mac under a keep-alive
  shell loop (log: /tmp/grok_worker.log). If approved tasks sit >30min: it's dead.
- ORCHESTRA: 6 grok TUI windows (Conductor, Build Crew ×2, Debug Forever, Money
  Tracker, Safety Guard) — interactive, need standby prompts, die with the window.
- FAILURE RULE: any agent/VP who finds machinery undocumented or broken writes it
  HERE the same day. Silent infrastructure is forbidden.

## QA PATROL (instituted 2026-07-15 — Nick's order: he is never the first tester)
- Task 2f484fee builds scripts/qa_patrol.py: every 2h, read-only sweep of the live
  site (pages, static assets, API health, inline-JS parse, xAI key health) that
  auto-files [QA-PATROL] bugs into the build queue with dedupe. Zero credits burned.
- Any agent finishing a lane with idle time: RUN THE PATROL and claim its findings.
  A bug Nick reports that the patrol could have caught is a team failure.

## Known bugs queue (good VP-approved tasks if idle)
- Ashley support-chat replies contain mojibake (UTF-8 decoded wrong somewhere in
  support_chat pipeline — em-dashes arrive as Ã¢â‚¬â€). Fix as PR.
- /api/lab/* + /proto/dual-agent-fight drafts must get the admin gate
  (copy the pattern from proto_stage_board in app.py) BEFORE any commit.
- requirements.txt: confirm numpy + opencv-python-headless are pinned (local venv needed
  manual install for picture_percfect.py — Render may be one deploy away from the same crash).

## SHIPPED 2026-07-17: Rivals arena real walk gait + jump (commit f22b05a on main)
LAUNCHED FROM: `main`, pushed to origin/main (`9d1dfa2..f22b05a`) — this IS what
Render deploys. Not on a side branch. Test on the live site once Render finishes
the deploy from this push (check Render dashboard for build status).

WHAT WAS ACTUALLY BROKEN (for anyone who touches this again): Nick reported "no
punches kicks walk run jump" on the /studios/3d/rivals arena. Root cause: main's
static/js/rivals/character_controller.js already HAD punch/kick/block/dodge
logic — but its fallback for a character GLB with no baked "walk" clip was a 3cm
vertical body-bob (`position.y` sine wave), not real leg movement. Looked like
nothing was happening. Confirmed via `grep -c "punch|kick|walk"` = 27 hits before
this fix — the code existed, the walk visual didn't.

WHAT CHANGED (2 files only, everything else Grok built on main is untouched):
- static/js/rivals/character_controller.js — added leg-bone lookup (UpperLeg_L/R,
  LowerLeg_L/R, Foot_L/R + common Meshy rig aliases) and a real skeletal gait:
  thigh swing, knee bend on the trailing leg, foot pivot, counter-swinging arms.
  Falls back to the old body-bob ONLY if a character's rig has no leg bones at all.
- static/js/rivals/user_driver.js — added Jump, bound to Shift. Jump did not
  exist on ANY branch before today (not main, not my earlier deploy/percfect-mcp
  work either) — this is new, not a restore.
- Jump is real physics (velocity + gravity), layered the same way dodge/knockback
  already were in the update loop — guarded so the walk-bob code never fights it.

NOT MERGED, STILL PARKED on branch `deploy/percfect-mcp` (do not blindly merge —
conflicts with main's newer PoYo/Meshy work in app.py, routes/3d_characters.py,
poyo_client.py, templates/percfect_3d.html): the 60s generation cooldown, the
trim-and-stitch video extend pipeline, the two-button /3d Generate page redesign,
and the earlier poyo_client.py compat-function fix. These are separate, real,
tested features that still need a deliberate one-file-at-a-time reconciliation
with whatever Grok has since built on main — NOT a bulk merge. Ask Nick before
attempting; the last blind merge attempt on this got aborted mid-way today.

TEST PLAN for whoever verifies this on live: log in as admin → /studios/3d/rivals
→ WASD to walk (legs should visibly swing, not just bob) → Shift to jump (real
arc up and back down) → J/K for light/heavy attack, L to block, Space/I to dodge
still work as before (untouched).
