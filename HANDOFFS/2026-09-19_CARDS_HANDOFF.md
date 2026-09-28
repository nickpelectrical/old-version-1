# Handoff: Percfect Cards (Claude → next AI), 2026-09-19 (final)

Read `AI_START_HERE.md` first, then this. Source spec: Nick's "sept 18 8pm handoff cards.md" (Card Studio, levels/skills, XP, tickets, rewards).

## Nick's working rules (learned the hard way; follow them)
- **Nick writes every AI prompt. Use his text word for word; don't reword it or add lines.** If a prompt is yours, say so and offer his replacement. Some are still Claude's (see "Prompts" below).
- **Make the change, then push** to `origin/main` (each push restarts Render). No local dev servers or port work. (Local Python 3.15 has broken Pillow; use `/usr/bin/python3` for PIL tests.)
- **Stack = GitHub → Render + Supabase. NO VERCEL.** Cloudflare only shows up because Render uses it.
- **Don't change pages he perfected:** Arena, Characters builder, Videos, Photos. Shared bits (corner library, top menu) only when he asks.
- **No design work unless he specifies it.** He gives exact layouts; build exactly that.
- He dictates. Words get garbled ("Carrington" = character name, "restart" = restyle, "hole frame" = whole frame). CAPS = emphasis or a typo fix, never "make it uppercase".
- Nothing on the site says **"Forge"**.
- After a deploy, **open pages keep old JavaScript** until refreshed (Cmd+Shift+R). That caused "doesn't work" reports (old page sent old fields). Tell him to refresh. A "new version, refresh" banner would help.

## Card Studio today (`/studios/trading-cards`), Nick's layout
- **No page scroll ≥ 800px wide** (checked on live at 1440×900). One giant card in the middle, a column each side.
- **Left:** font drop-down, stat sliders (Swag blue / Seduction pink), special-skills AI box, dice rules.
- **Middle:** the card spins (front/back) until **Stop** or a touch; **Flip** shows the back; **Preview** = exact final front + back (captured).
  - Front: name, alias, **number** typed on the card. Tap the art → corner library opens on Characters.
  - Back: description + **✍ AI description** (hidden in captures), "Crafted by <username>" / "Crafted by Founder" (server-stamped on save), 4 skills: AI/user-written video story + fixed battle effect, lock shows "unlocks at 1,000 / 3,000 / 7,000 XP". Footer: Lv · XP · wins · next unlock.
- **Right:** big **Show 6 poses · 2 credits** + Theme box, Use my background · 3 credits, upload / pick a background from Photos, cut-out toggle, **Border** (Standard / Silver Rare / Super Rare Hologram · 2 credits AI re-render), Save, Download front/back, New plate, upload a still.
- **Download / Save / Preview capture the on-page card** (html-to-image), so the file matches the screen exactly. The server stamp (`card_studio_compose.py`) is only a fallback; it looks different.

## Six poses flow (`card_studio.py`)
1. `POST /pose-sheet` → **Nick's prompt, verbatim** (`POSE_SHEET_PROMPT`: `{x }` theme, `{y}` name, `{z}` description = builder description (`characters.prompt`) + card bio; empty slots dropped). Aspect 1:1. Sent with `exact_prompt` (nothing appended; see below).
2. The sheet opens full-screen. The **tap position** goes to `POST /pose-pick`; the server reads the real grid (3×2 or 2×3) from the panel seams (`_sheet_layout`), crops that panel **only as a reference**, and re-renders it full-res **2:3** (`POSE_PICK_PROMPT`, 2 refs, 3 credits).
3. **🔁 Six more · 3 credits:** **Nick's `SIX_MORE_PROMPT` verbatim**, old sheet as image2, `{x}` = the user's change box ("more epic, more lewd, more seductive, more bright, more dark, more Gothic" as examples). **⚑ Report a problem:** Supabase `card_reports` + support inbox.
- **AI slot fill (`2289b50`):** before the sheet is sent, `_fill_pose_slots` has the AI brain (Gemini if `GEMINI_API_KEY`, else xAI chat key) look at the character photo and fill `{x }` theme + `{z}` description to fit who the character is (villains and heroes alike). The creator's typed theme/description leads. `SLOT_FILL_PROMPT` is Claude's wording. Tested: Tuco → "Breaking Bad" + cartel-enforcer description from his photo alone. Nick's sheet prompt now ends "…overlay it, 2 rows 3 columns." (his words). Six more strips a typed leading "more" (no "more more").
- **Content line:** Nick wanted a Hitler-like character ("Adolfo H") shown with swastikas and Nazi troops. Claude declined to build anything specific for that or to work around xAI's image filter; the general slot fill treats every character the same, and xAI decides what it will draw.
- **Open question for Nick (partly answered):** since switching to his sheet prompt, panels come back with thicker lines between them and sometimes smaller characters (the old prompt said "2 rows × 3 columns", "character filling the frame", "no collage borders thicker than a hairline"). I offered to append *"2 rows, 3 columns. No collage borders thicker than a hairline."* to his prompt. **Waiting on his yes.**
- `exact_prompt`: `_enqueue_card_image(..., exact=True)` → payload `exact_prompt` → `studio_task_handlers._generate_photo_xai(exact=)` → `app.generate_image_xai(exact_prompt=True)` skips the "preserve exact proportions" guard, and `_align_photo_prompt_and_refs` (reference-line injection) is skipped. Photos is unaffected (default False).

## Prompts in the code
- **Nick's (verbatim, don't touch):** `POSE_SHEET_PROMPT`, `SIX_MORE_PROMPT`.
- **Claude's (ask Nick for his wording):** `POSE_PICK_PROMPT`, `FINISH_PROMPTS` (silver/holo), `SCENE_SHOT_PROMPT` (Use my background), skills-writer system prompt in `write_card_skills`, `DESCRIBE_PROMPT` (AI description).

## AI brain (skills + descriptions): `_brain_json` in `card_studio.py`
- **Gemini first** when `GEMINI_API_KEY` is set (`gemini-flash-latest`, override `GEMINI_MODEL`); sends pictures as inline data. **Nick must add `GEMINI_API_KEY` on Render himself.** He pasted a key into chat on 2026-09-19 → **it should be rotated.**
- Else the xAI chat key: `XAI_CARD_WRITER_API_KEY` → `XAI_CHARACTER_CHAT_API_KEY` → `XAI_BRIDGE_API_KEY` → `XAI_DIRECTOR_API_KEY`, on `grok-4.20-0309-non-reasoning` (grok-3 isn't allowed on any key; `XAI_ALL_MODELS_KEY`/`XAI_FULL_API_KEY` are on a blocked team; `XAI_API_KEY` is image-only).
- Tested locally with the bridge key: Hagrid skills (Beastie Dash / Umbrella Snuff / Giant Awakening / Norbert's Fury), and Tuco's AI description from his picture + build description. **Verify Render has one of these keys.**

## Battle (done, pushed)
- `_battle_resolve` (dice + four skills; 0 rule violations in 20,000 sims), 4 levels (0/1,000/3,000/7,000 XP), `CARD_BATTLE_XP` grid, ticket payouts (base 8/12/24 × gap multiplier), half the entry back for losing upward, `ticket_ledger`. Video prompt gets the dice beats + each character's skill story.

## Battle Cards page (built from Nick's "Build Spec 9-19 11am" PDF)
- **Files:** `templates/battle_cards.html`, `static/js/battle-cards.js`, `static/css/battle-cards.css`; server: `battle_agent.py` (new), `battle_cards_generate` + `_battle_fighter_from_row` + `_battle_ai_fighter` in `app.py`, XP/refund in `studio_task_handlers.handle_arena`; Supabase `battle_log` (migration run).
- **Flow:** pick cards from the corner library (Cards tab) → Battle → server rolls real dice (`secrets`), `_battle_resolve` rules, the AI agent narrates (its story = the video prompt, must agree with the ruling; else templated fallback), tickets spent, job enqueued (`arena`, `source=battle_cards`) → page rolls the dice, waits for the video, shows the result panel. Blue = left/first slot, red = right.
- **Modes:** Human = 2 of your own cards; AI = your card vs a house card at your level with a stat total within ~8% of yours; Teams = 6 of your own cards (3 v 3), each side's order shuffled server-side, three duels, majority wins, one video.
- **Decisions Claude made where the spec disagreed with itself (flag to Nick):** payouts follow the Sept 18 tables (8/12/24 × level gap), not "7/10/15"; own-card fights (Human/Teams) pay **no tickets** (XP only), or self-fights would print tickets and free videos; AI opponent is stat-matched for the same reason; the tested rules engine, not the LLM, decides the winner (the agent narrates); the spec's "first strike / iron guard / momentum" are the old placeholders, so each card's real four AI-written skills are used; ability stats come from Card Studio's saved `card_stats` (fallback: the old seeded stats); one dice roll per side per duel.
- **Refund:** entry tickets go back if the fight video fails.
- **Not seen:** the companion player-facing rulebook (the spec says its numbers are authoritative). If it differs from the Sept 18 tables, the source of truth is `credit_wallet.py` + `CARD_BATTLE_XP` / `CARD_LEVEL_XP` in `app.py`.
- **Untested on live:** a real battle as a NON-admin (ticket spend/payout/refund, XP levels), Teams end to end, the result panel, the library Cards picker on this page. Admin tests skip tickets.
- **Claude's wording (Nick may replace):** `AGENT_PROMPT` in `battle_agent.py`.

## Supabase (run live through the management API: `sbp_…` token in `HANDOFFS/keys.txt` → `POST https://api.supabase.com/v1/projects/biofeygmxomcpaxqkgfe/database/query`)
- `20260918_card_fields.sql` (characters.card_* + card_plate), `20260918_battle_economy.sql` (users.tickets etc. + ticket_ledger), `20260919_card_reports.sql` (card_reports).
- Not created: comics tables, post_history, ai_provider_keys (those products are Under Construction).

## Commits today (newest last)
`cb115a8` `52cc43c` `13c5d8a` `021eeeb` `eb78ed0` `1fe2339` `55cb069` `7f2efc7` `958972f` `e92197d` `446fcca` `a759b58` `c36fcee` `bd2ea1e` `974daef` `6162014` `f92a362` `83cfaf9` `28a72ca` `bfb871c` `0c0e87c` `ca0e269` `b0f64aa` `671d1e0` `2289b50`, then the Vercel cleanup commit. See `AI_LOGBOOK.md`.

## UNTESTED ON LIVE with a signed-in account: test these first
Refresh first (Cmd+Shift+R). Use a **non-admin** account for tickets.
1. Tap the card → library → pick a character → skills + description auto-write; "Crafted by …" appears.
2. Show 6 poses (description in the prompt: check `generations.prompt`) → tap → full-size 2:3 fills the frame → on the card. Six more (with change box), Report.
3. Border: Silver / Holo re-render; Standard restores.
4. Save card → Library → Cards tab shows **the captured card**; Edit in Card Studio reopens it. Download = PNG matches the screen.
5. Battle (non-admin): dice line in the result, tickets/XP per the handoff tables, `ticket_ledger` rows.
6. Corner library Cards tab; Card Shop + Battle Cards pickers locked to Cards; tapping a card on Battle selects the fighter.

## Characters page issues Nick reported (he told Claude NOT to touch this page)
- The builder rendered the wrong person: asked for **Tuco Salamanca**, got his cousin **Lalo** (saved as "Tuco Salamanca").
- The **Precision** button on the Characters page doesn't work.
- Protected page (months of Nick's work): change nothing there unless Nick assigns it, and keep any fix minimal.

## Still to do (Nick's order: make cards → shop → sell → battle)
1. **Card Shop redo + admin "Publish to Shop"** (needs Nick's spec: credits/tickets/both).
2. ~~Battle page UI~~ built (section below). Still open: increment `users.battle_seconds` per battle (Rewards ladder), real player-vs-player (no matchmaking exists).
3. **New six-section menu** (Characters · Cards · Comics · Studios ▾ · Library · Credits) + banner pages (Nick sends photos); no "Homebase" wording for customers; Motion + THE DOME off `templates/hub_live.html`.
4. **Earn credits** on `/buy-credits`: referral 50 + 25 on the friend's first purchase; reposts 10 credits, 5/week, Nick approves. Never say "free".
5. Rewards (Part 5), packs with tickets (4.6), duplicate burn (3.3), Part 6 (needs Nick's decisions + ToS).
6. ~~Vercel cleanup~~ done 2026-09-19: `vercel.json` deleted, Sal + support prompts corrected, NO VERCEL banners added. `HANDOFFS/ACTIVE_AGENTS.md` and `QA_PATROL_LOG.md` were skipped (someone else's uncommitted edits); add the banner there when they're committed.

## 2026-09-27: Battle Cards redone as 5 steps (`46db3d5`), from Nick's design PDFs
- Steps: 01 Pick (deck + Human 1v1 / AI vs Bot / Teams 3v3) · 02 Lobby · 03 Sync · 04 Director · 05 Result. Same files as before (`templates/battle_cards.html`, `static/js/battle-cards.js`, `static/css/battle-cards.css`).
- **Nick's rule: the dice do NOT pick the length. The player picks the length (6/10/15s); the dice pick which skill each fighter lands** (same `_battle_resolve` rules).
- Arenas: `_BATTLE_ARENA_BGS` in `app.py` (Neon Rooftop, Throne Hall, Storm Coast, Ice Citadel, Circuit Void; scene wording is Claude's), kept off the Arena page's list. Upload-your-own sends `bg_file`. The chosen scene goes into Leera's story (`resolve_battle(arena=)`; `AGENT_PROMPT` no longer says "Colosseum").
- **No live matchmaking yet:** the lobby lists the house challenger (AI) or your own cards; lobby chat is a disabled placeholder. Leera's avatar is a placeholder (no animation asset yet). Trophies aren't tracked, so that row isn't shown. Battle videos already save to Library, so "Save to Library" is an "In your Library" link.

## v0.1 (2026-09-28), git tag `cards-v0.1`
- Nick calls this **v0.1**: the `/cards` hub (Card Studio · Battle Cards · Card Shop banners, `d4860f2`) plus the 5-step Battle Cards page (`46db3d5`). Live and working; Nick will redesign later. The Battle banner is a placeholder until he sends photos. Other pages' logo menus still say "Card Press" → Card Studio (not changed; waiting on Nick).
