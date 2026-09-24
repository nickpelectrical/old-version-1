# PercfectAI — Site Fixes Handoff (2026-09-24)

From: Nick (founder@percfectai.com). Fixes on pages that are ALREADY LIVE.
Read `claude/card-design-locked.md` and `claude/site-map.md` first. Do not relitigate locked decisions.

**Owner tags:** [CODE] = Coding Grok (routes, logic, wiring, deploys) · [VISUAL] = Template Grok (layout, CSS, logo chrome, backgrounds)

**Ground rules for this batch**
- Fix what's listed. Do not "improve" anything else on these pages.
- Page layouts Nick made are frozen by default. Big structural changes only when Nick says so.
- Trim feature on the videos page works great — DO NOT TOUCH IT.
- Verify every fix on the live site before marking it done.

---

## 0. GLOBAL (affects every page)

- [ ] **[CODE] One sound at a time, site-wide.** Shared playback state: when any video or audio starts (top player, bottom/extend player, jukebox, music player), everything else pauses.
- [ ] **[CODE] Music persists across navigation.** Player lives at the app-shell level, above routed pages. Changing pages must never pause or restart the song.
- [x] **[VISUAL] Correct logo on every page.** The approved PercfectAI logo already used on the newer pages (Build / Create) must replace the old logo on: Photos, Videos, Productions (check), Post. Use the same asset file — do not recreate it.
- [ ] **[CODE] Video thumbnails everywhere.** Videos show blank tiles in: the Library pop-up, the Library page, and the "my videos" list at the bottom of the Videos page. One shared fix: generate a poster frame when a video is saved (and backfill existing videos).
- [ ] **[CODE] Drag from Library pop-up works.** The whole point of the pop-up is dragging items straight onto reference slots / drop zones. Currently broken. Fix for images AND videos.

## 1. HOME (the diner scene)

- [ ] **[CODE/VISUAL] Remove the duplicate player.** Two players are stacked: one jukebox skin, one plain. Delete the plain one. Keep ONE player, jukebox skin.
- [ ] Jukebox visual appears on the Home page ONLY. Audio keeps playing on every other page (see Global).

## 2. PHOTOS PAGE

- [ ] **[VISUAL] New look.** Photos and Videos pages share the same design feel. Keep the existing layout structure; update background/styling + correct logo.
- [x] **[CODE] Edit button on every photo** → lands on the reference page with that photo loaded as the reference. Verify it actually works.
- [ ] **[CODE] Reference check.** Confirm references are attached correctly to generations.
- [x] **[CODE] Split-screen buttons.** The 4-way / 6-way split-screen button stopped doing anything — Nick has to type "four-way/six-way split screen" into the prompt manually. Verify the button appends its instruction to the prompt before sending, and fix it.
- [x] **[CODE] Crop tool.** Add a manual crop (drag a box, save as new image) at the BOTTOM of the photos page. Do not touch the top of the page. (Auto 4/6-way splitter = maybe later, not now.)

## 3. VIDEOS PAGE (Nick uses this most — be careful)

- [ ] **[VISUAL] Redesign** to match the Photos page feel. Same logo fix.
- [ ] **[VISUAL] Swap bottom corners ON THIS PAGE ONLY:** Library launcher → bottom-LEFT. Music player → bottom-right (or wherever it doesn't collide). Reason: the Library pop-up currently covers the reference slots on the right so you can't drag onto them. The pop-up must not cover references or videos. Every other page keeps Library bottom-right.
- [ ] **[CODE] Extend output goes to ONE place only** — the bottom/extend player. It must NEVER take over the top player or interrupt what's playing up top.
- [ ] **[CODE] Top and bottom players are independent**, and only one plays at a time (see Global).
- [ ] **[CODE] Bottom player click bug.** Clicking the player (to pause etc.) opens the computer's file picker. Cause: the empty-state drop zone stays mounted under the loaded video. Unmount it / disable its pointer events once a video is loaded. Clicking must control playback.
- [ ] **[CODE] Replace click-the-empty-box upload** with two explicit buttons under the extend player: **"Upload from computer"** and **"Choose from Library"** (opens the Library pop-up, bottom-left).
- [ ] **[CODE] Auto-group video chains.** When a video is extended, trimmed, re-rolled, or started from its last frame, group all of it together automatically (collapsible — one tile in the library, not fifteen). Each group keeps: clips in order + every prompt used, readable as plain text.
- [ ] **Stitcher on the bottom of the Videos page:** currently broken (no way to add videos). Nick is LEANING toward removing it from this page and keeping stitching only on Productions. **Nick to confirm before removing.** Don't spend time fixing it here.

## 4. PRODUCTIONS PAGE (the real video editor)

Goal: the simple CapCut features people actually use. Nothing pro. Simple.

- [ ] **[CODE] Add videos any time.** Right now the only way into the stitcher is a one-time "use this as a stitch?" prompt after generation — miss it and the video's gone. Add an **Add videos** button: upload from computer + pull from Library (drag works too).
- [ ] **[CODE] Timeline accuracy.** It shows wrong durations (e.g. ~20s for a 6s clip). Fix duration reading. (Nick may have fixed this already — check first.)
- [ ] **[CODE] Timeline zoom** — expand/zoom the time axis for precise cuts.
- [ ] **[CODE] Multi-track timeline:**
  - Main video track
  - Separate audio track — mute/remove the original video audio, drop in your own song, position it on the timeline
  - 2–3 overlay video tracks
  - Text overlay (e.g. "Subscribe for the rest of the video")
- [ ] **[CODE] Watermark.** Upload a custom logo once → saved to the account forever. Place it anywhere on the video, adjust transparency.
- [ ] **[CODE] Saved text presets.** Write common text once (disclaimers, promo lines) with the font/style you want, saved next to the logo. Reuse any time. Text stays when you edit the style — change the font, the words are still there.
- **Phase 2 (not now):** Generate-in-gap on the timeline — pick a gap, use the last frame of the clip before + first frame of the clip after + both prompts, call the video backend and drop the bridge clip in. Depends on whether Grok's start-frame/end-frame feature is available in the API.

## 5. LIBRARY

- [ ] **[CODE/VISUAL] Library gets its own full page**, reachable from the **Re-Up** button (listed alongside API). The pop-up stays too.
- [ ] **[CODE] Pagination.** It stops at ~120 items with no page 2. Add pages / load more.
- [ ] **[CODE] Delete.** Select-all exists but only "clear selection" — add a real Delete for selected items (with confirm).
- [ ] **[CODE] Batch download** for photos AND videos from the Library page (the photos page has it; Library doesn't / videos may not). Verify and fix.
- [ ] Thumbnails — see Global.
- Open (Nick's call): whether API keys/codes also live inside the Library area.

## 6. CHARACTER → PROFILE CARD → HERO CARD / COMIC

(Nick is redesigning the Character page visually himself. These are the flow/logic fixes.)

- [ ] **[CODE] HARD RULE: the character generation prompt contains NO character name and NO gender.** Audit the full prompt string the backend actually sends (including hidden/injected text) and strip both. Name and gender are profile-card data only.
- [ ] **[CODE] Remove Male/Female/Other from BEFORE the prompt.** (A user chose "Other" and generation broke — check what "Other" was injecting.)
- [ ] Gender is OPTIONAL on the character page if the user wants to fill it early — but it's stored on the character, not sent to the prompt.
- [ ] **[CODE] Profile card** (the character's file: four shots + 360) holds: Name, Male/Female/Other, Description.
- [ ] **[CODE] Bottom of the profile card:** two buttons — **Make Hero Card** and **Use in Comic** (drops that character's sheet into a comic reference slot).
- [ ] **[CODE] Auto-fill the Hero Card from the profile:** name, description, images. Stat set auto-picks from gender: Male → Swag, Female → Seduction, Other → user chooses. Villain = manual choice.

## 7. MODEL / API

- [ ] **[CODE] Migrate image calls to `grok-imagine-image-2.0` now.** The old quality image model retires Nov 2, 2026 (auto-redirects, but switch directly — no redirect hop). Image 2.0 is cheaper.
- Note: Image 2.0 API = **max 3 reference images** per request (Grok app allows 5).
- **Comics impact:** put multiple characters on ONE reference sheet, labelled by slot **A / B / C / D** (or 1–4) — no names in prompts. Same label position on every sheet.

---

## Open questions for Nick
1. Remove the stitcher from the Videos page? (leaning yes)
2. API keys inside the Library page?
3. Card Press left banner / Post / Play contents (still open from site-map.md)
