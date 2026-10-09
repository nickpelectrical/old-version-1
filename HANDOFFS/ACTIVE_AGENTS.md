# ACTIVE AGENTS + DEPLOY LOCK

**Live board.** Every agent updates this when they start/stop or take the deploy lock.

Template claims — copy under “Current claims”.

---

## How to claim a lane

```markdown
### YYYY-MM-DD HH:MM · Agent: <name> · Lane: <Photos|Characters|Arena|Motion|Frontend|Backend|Support|Homepage>
- Scope: <one sentence>
- Will touch: <files/globs>
- Branch: main | lane/...
- Deploy: NO
- Status: DONE · PR opened (lane/posts-opalite)
```

## How to finish

```markdown
- Status: DONE
- Logbook: <entry title>
- Deploy: not requested | requested
```

## Deploy lock (only one at a time)

```markdown
### DEPLOY LOCK · YYYY-MM-DD HH:MM · Agent: <name> · Target: Render|Vercel
- Nick approved: yes
- What shipping: <lanes/commits>
- Status: UNLOCKED · smoke: pass · notes: sub/emb/pack POST 401 (auth), not 404
```

When smoke done:

```markdown
- Status: UNLOCKED · smoke: pass|fail · notes: …
```

---

## Current claims

### 2026-09-21 · Agent: Grok · Lane: Percfect Posts
- Scope: Ship The Percfect Post SPA from Downloads onto percfectai.com/percfectposts
- Will touch: `percfect-posts-app/`, `static/percfectposts/`, `percfect_posts_bp.py`, `percfect_posts_studio.py`, `app.py` (UNDER_CONSTRUCTION only)
- Branch: main
- Deploy: YES (Nick: "Push it to the website")
- Status: IN PROGRESS · pushing origin/main

### DEPLOY LOCK · 2026-09-21 · Agent: Grok · Target: Render (percfectstudios)
- Nick approved: yes ("Push it to the website perfectai.com")
- What shipping: Percfect Posts SPA at /percfectposts
- Status: LOCKED

### DEPLOY LOCK · 2026-09-14 · Agent: Grok · Target: Render (percfectstudios / app.py)
- Nick approved: yes ("deploy")
- What shipping: Percfect Discord `/discord` dashboard + bot APIs + API keys
- Status: UNLOCKED · smoke: pass · /discord 200 on Render + percfectai.com
- Does NOT touch: character prompts, image key pool, Vercel

### 2026-08-28 · Agent: Grok · Lane: Frontend + 3D · THE DOME Homebase hook
- Scope: Add THE DOME as a Homebase studio (`/studios/the-dome`) that embeds the published booth
- Will touch: `templates/hub_live.html`, `templates/the_dome.html`, `templates/base.html`, `app.py` (one route), `.env.example`, `HANDOFFS/3D_PRIVATE.md`
- Branch: `lane/the-dome-homebase` (PR — do not push main)
- Deploy: NO until Nick merges
- Status: DONE · PR opened
- Does NOT touch: prompts, keys, jobs, Arena generate, marketing percfectai-site

### 2026-07-17 · Agent: Grok-1 · Role: COMMANDER · Lane: ORCHESTRATOR + 3D BODIES
- Scope: **WAR PLAN TONIGHT** — 3D character bodies walking the stage + site ship
- Plan: `HANDOFFS/WAR_PLAN_TONIGHT.md` (NOT morning — TONIGHT)
- Bridge: `HANDOFFS/TEAM_BRIDGE_2026-07-17.md`
- Mission: Nick drops bodies → rigged GLB → CharacterController walk/jump → multi-agent on stage
- Branch: main
- Deploy: WHEN Nick says — same night
- Status: **IN COMMAND · TONIGHT** — **AGENT FIELD BUILT** (`/studios/3d/field`); waiting anime body drop + deploy
- Built: 10 agents on Mario grass field (walk/jump/patrol/pilot)
- Rule: CREW-3D primary; one lane; no freelancing

### 2026-07-17 · Agent: Grok · Role: ORCHESTRATOR · Lane: ALL (bridge)
- Scope: Team bridge — verify last 2 days handoffs, keys, live site, Ashley afternoon
- Status: DONE · folded into WAR PLAN
- Findings: Claude “everything reversed” = **FALSE**; live keys=25; Ashley chat **works**

### 2026-07-14 · Agent: Grok · Role: BUILD CREW · Lane: Motion (Three.js lab)
- Scope: Fix Motion page 3D board iframe 404 — serve prototypes via /motion-lab/*
- Status: DONE (superseded by later /3d + motion-lab work on main)
- Deploy: shipped historically

### 2026-07-12 · Agent: Grok · Lane: Backend · Generation Optimization · SHIPPED
- Scope: GO scale across all xAI surfaces; motion_save_background fill optimized to Photos bar
- Commit: `414bbe8` → origin/main (Render)
- Skill: `percfect-generation-optimization`
- GO level: **GO-5** live
- Smoke: task-handlers key_count=15 key_pool=image_video; studio_jobs.js?v=gen-opt-1 has POLL_MS_IMAGE
- Status: DONE
- Deploy: shipped

### DEPLOY LOCK · 2026-07-12 · Agent: Grok · Target: Render · Gen-opt
- Nick approved: yes ("deploy")
- What shipping: Generation Optimization GO-1…5
- Status: UNLOCKED · smoke: pass · notes: key_pool image_video, 22 handlers, 15 keys

### 2026-07-12 · Agent: Grok · Lane: Photos · SHIPPED
- Scope: Three-column Photos board Nick liked (freeze thrash)
- Deploy: yes `f827f65` → origin/main (Render)
- Status: DONE · wait ~60s Render · hard refresh
- Test: https://percfectai.com/percfectstudios/photos
- Does NOT thrash further unless Nick lists 2–3 exact tweaks

### DEPLOY LOCK · 2026-07-12 · Agent: Grok · Target: Render · Photos ship
- Nick approved: yes ("just launch that for now")
- What shipping: Photos 3-col · split 4/6/8 · batch 5/10
- Status: UNLOCKED · smoke: pending

### 2026-07-12 · Agent: Grok (Photos) · Lane: Photos
- Scope: Fix finished notices + gallery empty after gen/batch (library 404)
- Deploy: shipped `c2410ac` + `ac3b4c8`
- Status: DONE · smoke: library 401 (exists) · photos page has Finished toasts + progress + batch grid
- Test: https://percfectai.com/percfectstudios/photos (hard refresh)

### 2026-07-12 · Agent: Grok · Lane: Characters
- Scope: GTA V–style trading cards · P👑 · guys Power/Swag/Speed · girls Power/Style/Seduction
- Will touch: `templates/proto_trading_cards.html`, `app.py` (trading-card routes), `studio_task_handlers.py` `trading_card`, `studio_jobs.js` deadline only
- Branch: main
- Deploy: NO until Nick says + lock free
- Status: IN PROGRESS · code ready · needs push for live
- Smoke local: handler `trading_card` registered · Photos GTA chip still present live
- Does NOT touch: Photos product UI, Arena, Motion, Vanessa, homepage, chat/TTS keys

### 2026-07-12 · Agent: FrontStreet (Grok) · Lane: Frontend
- Scope: Buy-credits layout + remove public coupon listings from site
- Will touch: `templates/_offers_promo.html`, `buy_credits.html`, `index.html`, `percfect_studio_hub.html`
- Branch: main
- Deploy: UNLOCKED · smoke: pushed `d408a4a` · wait ~60s Render
- Status: IN PROGRESS (more tasks ok)
- Does NOT touch: keys, jobs, gen handlers, credit math

### DEPLOY LOCK · 2026-07-12 · Agent: FrontStreet · Target: Render
- Nick approved: yes (urgent buy-credits / public coupons off)
- What shipping: buy-credits layout + strip public promo codes
- Status: UNLOCKED · smoke: pushed origin main `d408a4a`

### DEPLOY LOCK · 2026-07-12 · Agent: Grok · Target: Render + Vercel
- Nick approved: yes ("just fix it")
- What shipping: buy-credits/Stripe subscribe rewrite + checkout harden + promo ladder sync
- Status: UNLOCKED · superseded by Threedom lock

### DEPLOY LOCK · 2026-07-12 · Agent: Grok · Target: Render + Vercel · Threedom
- Nick approved: yes ("push for Threedom")
- What shipping: GTA trading cards · P👑 logo · stats · trading_card handler · /proto/cards rewrite
- Status: UNLOCKED · smoke: trading_card live · logo 200 · cards 200 · Photos GTA chip ok
- Commits: Studio `cbe42ed` · homepage `06576d5`

### 2026-07-12 · Agent: Grok · Lane: Backend
- Scope: Fix buy-credits — subscribe 404 rewrite, coupons seed, checkout harden, layout
- Branch: main
- Deploy: shipped
- Status: DONE

### 2026-07-12 · Agent: Grok · Lane: Characters · Threedom
- Scope: Ship GTA V + concept + 3D animated trading cards for roster
- Deploy: shipped
- Status: DONE · logbook: Threedom GTA trading cards
- Test: https://percfectai.com/studios/trading-cards

---

---

## Recent (move old claims here when DONE)

_Empty._

###  · Agent: Claude (Opus 4.8) · Lane: Percfect Posts
- Scope: Opalite redesign of /percfectposts — new base.html Jinja template (centered title, left toolbar, center library blow-up, right composer, AI wands, per-network templates w/ post-type dropdowns, API→Playwright fallback). Bluesky/Mastodon/Reddit added.
- Will touch: templates/percfect_posts.html (replace), static/js/percfect_posts.js (rewrite), percfect_posts_bp.py (route → render_template; add /percfectposts/classic legacy). NOT base.html, NOT app.py.
- Branch: lane/posts-opalite (PR — do not push main)
- Deploy: NO until Nick merges
- Status: DONE · PR opened (lane/posts-opalite)
- Does NOT touch: SMM booster, music/sound (deferred); prompts; keys; other lanes
