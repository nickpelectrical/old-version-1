# Handoff: Percfect Cards (Claude → next AI), 2026-09-19

Read `AI_START_HERE.md` first, then this. Source spec: Nick's "sept 18 8pm handoff cards.md" (Card Studio, levels/skills, XP, tickets, rewards).

## Nick's working rules (learned the hard way this session)
- **Make the change, then push.** Push to `origin/main` in batches of 5–10 changes (each push restarts Render). No local dev servers, no port work. Local Python 3.15 has broken Pillow anyway; use `/usr/bin/python3` for PIL tests.
- **Stack = GitHub → Render + Supabase. NO VERCEL.** Cloudflare only shows up because Render uses it.
- **Don't change pages he perfected:** Arena, Characters builder, Videos, Photos. Shared bits (the corner library, the top menu) are OK when he asks.
- **No design work unless asked.** He said "you suck at designing". Build function; keep visuals minimal.
- He dictates. Words get garbled ("Carrington" = character name, "restart" = restyle, "versatile" = Vercel). CAPS = emphasis or a typo fix, never "make it uppercase".
- Nothing on the site says **"Forge"**.

## Live now (all pushed today, newest last)
| Commit | What |
|---|---|
| `cb115a8` | Card Studio: Swag/Seduction toggle, smooth sliders, name keeps font, roster fixed (it selected missing columns) |
| `52cc43c` | Blue/pink boy-girl toggle, gender from dropped character, back description, full-size character on scenes, numpy/OpenCV cutout |
| `13c5d8a` | Under Construction for THE DOME, Posts, Motion, 3D · age check only at sign-up (the old check crashed non-admins) · AI_START_HERE says NO VERCEL |
| `021eeeb` | Comics under construction (`/studios/comics` + everything under it) |
| `eb78ed0` | Cards save for real; corner library picker gets a **Cards** tab; Card Shop + Battle Cards picker locked to Cards; Library character buttons (Create Percfect Hero Card, Take to Arena, comic sheet/3D coming soon) |
| `1fe2339` | Skills agent, six-pose picker, border fix, real 360 spin, Forge removed |
| `55cb069` | Rarity finishes (Standard / Silver Rare / Super Rare Hologram, AI re-render), theme chips removed, optional Theme box |
| `7f2efc7` + `958972f` | Skills writer actually runs (key + model fixed); two columns: *what the video shows* / *what happens in the battle*; dice rules; card back layout (name + description top, skills bottom half, "Level 2 unlocks at 1,000 XP") |
| `e92197d` | Battle economy: 4 levels (1,000 / 3,000 / 7,000 XP), XP grid, ticket gap payouts, fight-up refund, ticket ledger |
| `446fcca` | Battles decided by dice + the four skills (0 rule violations in 20,000 simulated fights) |

## Supabase (run live through the management API)
- `migrations/20260918_card_fields.sql`: `characters.card_*` + `card_plate`. This also fixed Battle XP and the Library Cards query.
- `migrations/20260918_battle_economy.sql`: `users.tickets`, `tickets_daily_at`, `card_deck`, `battle_seconds` + table `ticket_ledger`. Before this, **every non-admin battle failed**.
- How: the `sbp_…` token in `HANDOFFS/keys.txt` → `POST https://api.supabase.com/v1/projects/biofeygmxomcpaxqkgfe/database/query`. (The Render API key in keys.txt returns 401.)
- Still not created: comics tables (`migrations/20260916_comics.sql`, `20260917_comic_issues.sql` is untracked WIP), `post_history`, `ai_provider_keys`. Those products are Under Construction.

## Keys (names only)
- The skills writer (`card_studio._writer_key`) tries `XAI_CARD_WRITER_API_KEY` → `XAI_CHARACTER_CHAT_API_KEY` → `XAI_BRIDGE_API_KEY` → `XAI_DIRECTOR_API_KEY`, on model `grok-4.20-0309-non-reasoning`. `grok-3` is not allowed on any key.
- `XAI_ALL_MODELS_KEY` and `XAI_FULL_API_KEY` sit on a **blocked xAI team** (403). `XAI_API_KEY` is **image-only**.
- **Nick is getting a dedicated key for the "AI brain"** → set it on Render as `XAI_CARD_WRITER_API_KEY`.
- **Verify on Render** that one of those chat keys exists. If none does, the skills stay blank and the page says "The AI skill writer is offline".

## UNTESTED ON LIVE: test these first (Nick asked for this)
Use a **non-admin** test account for battles (admins skip tickets).
1. **Card Studio** `/studios/trading-cards`, logged in:
   - Tap the card → the corner library opens on Characters → pick one → it lands and **skills auto-write** (column 1 video story, column 2 fixed effect). Needs the writer key on Render.
   - **Show 6 poses · 2 credits** → 3×2 sheet → tap a panel → full-res 2:3 art (3 credits). Check: no border/bars/padding; both images in Library.
   - **Finish**: Silver Rare / Super Rare Hologram (2 credits each, AI re-render of the art). Border shows front + back. Standard restores the original for free.
   - **Save card** → Library → Cards tab shows the stamped card; "Edit in Card Studio" reopens the plate.
   - Auto spin on/off (front + back, 360). "Pick a background from your Photos". "Use my background · 3 credits".
2. **Corner library**: Cards tab on every page; Card Shop + Battle Cards show Cards only; on Battle Cards, tapping a card selects that fighter.
3. **Library character preview**: Create Percfect Hero Card → Card Studio with that character; Take to Arena; the two coming-soon buttons are disabled.
4. **Battle Cards** (non-admin): 2 free tickets a day now exist. Run a 6s vs AI battle → result message shows "Winner: X (🎲 A rolled n · B rolled m)"; tickets per handoff 4.4; half the entry back when you lose to a higher level; XP per the 3.2 grid; rows in `ticket_ledger`.
5. **Under Construction** pages: `/studios/the-dome`, `/percfectposts`, `/studios/percfectmotion`, `/3d`, `/studios/comics` (admins: `?preview=1`).

## Not done yet (priority order)
1. **Battle page UI**: show dice and skills visually; a text box for the L4 + 6 finisher ending (backend already reads form field `finisher`). Increment `users.battle_seconds` per battle (column exists, not wired). Needed for Rewards.
2. **Card Shop redo + admin "Publish to Shop"** from Card Studio. Nick's goal: make cards → fill the shop → sell → battles.
3. Rewards (Part 5): playtime ladder (45s card, 75s 5-pack, 225s 10-pack), first-card XP rewards. Buying cards/packs with tickets (4.6), duplicate burn 250 XP (3.3). Price check vs Stripe (4.7). All need owned-card/pack inventory.
4. **New six-section menu**: Characters · Cards · Comics · Studios ▾ (Photos, Videos, Characters, Card Studio, Battle Cards, Card Shop, Comics) · Library · Credits. Cards/Studios/Comics banner pages (Nick sends photos). No "Homebase" wording for customers; Motion + THE DOME off the Homebase page (`templates/hub_live.html`). Plan is in memory/roadmap.
5. **Earn credits** at the bottom of `/buy-credits`. Approved: referral 50 credits to the referrer + 25 to the friend on the friend's **first purchase**; reposts 10 credits, max 5/week, Nick approves. Needs tables. Never say "free".
6. **Vercel cleanup**: delete `vercel.json`; fix Sal's knowledge (`sal_site_knowledge.py` ~99–146, Sal prompts in `app.py` ~6657–6698); add a NO VERCEL banner to about 16 `HANDOFFS/*.md`.
7. Part 6 (canonization, revenue share) needs Nick's decisions + ToS first.

## Where things are
- Card Studio: `templates/trading_cards.html`, `static/js/trading-cards.js`, `static/css/trading-cards.css`, `card_studio.py` (skills agent, pose sheet/pick, finish, save, roster), `card_studio_compose.py` (JPEG stamp).
- Battle: `app.py` `_battle_resolve`, `battle_cards_generate`, `CARD_LEVEL_XP`, `CARD_BATTLE_XP`; payouts in `credit_wallet.py`; payout on job finish in `studio_task_handlers.py` (`is_battle` block).
- Corner library (SHARED on every page): `static/js/user_library_sidebar.js` + `templates/partials/user_library_sidebar.html`. Pages not on `base.html` include `partials/library_picker_standalone.html` (`{% set library_only = 'cards' %}` locks it).
- Under Construction list: `UNDER_CONSTRUCTION` near the top of `app.py`.
