# MULTI-AGENT COORDINATION — PercfectAI

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**Nick’s goal:** one lane per agent (often one per day). When more than one agent runs at once, this file is law.

Read order for every agent:
1. `AI_START_HERE.md`
2. **This file** (`HANDOFFS/00_COORDINATION.md`)
3. **`HANDOFFS/CODE_MAP.md`** — absolute paths to every product’s code
4. Your lane handoff only (`01`–`08`)
5. Permanent MAP at top of `AI_LOGBOOK.md` (keys + repos)

### Every lane — FE/BE sheets + full archive (law)

| What | Where |
|------|--------|
| Original code | Top of `NN_LANE_FRONTEND.md` / `NN_LANE_BACKEND.md` |
| **Every change ever (git)** | `HANDOFFS/changes/HISTORY_NN_LANE_*.md` — run `python3 scripts/build_handoff_history.py` to refresh |
| **New agent = new page** | `HANDOFFS/changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` + row in [sessions/INDEX.md](changes/sessions/INDEX.md) |
| Rule doc | [_FE_BE_RULE.md](_FE_BE_RULE.md) · [changes/README.md](changes/README.md) |

**Characters prompts:** **NO ONE TOUCHES THE PROMPTS WITHOUT NICK'S PASSWORD.**

### Characters code (all agents must know this path)

```
/Users/nickperc/percfectstudios/templates/percfect_character.html
/Users/nickperc/percfectstudios/templates/partials/char_profile_modal.html
/Users/nickperc/percfectstudios/static/js/character_profile.js
/Users/nickperc/percfectstudios/studio_task_handlers.py
/Users/nickperc/percfectstudios/app.py
/Users/nickperc/percfectstudios/HANDOFFS/02_CHARACTERS.md
LIVE: https://percfectstudios.onrender.com/studios/percfectcharacter
```

Full dump (optional, not daily): `SESSION_HANDOFF_2026-07-12.md`

---

## 1. Lanes, skills, pages, owners

| Lane | Handoff | Slash skills (load these) | Live page(s) | Primary files |
|------|---------|---------------------------|--------------|---------------|
| **Photos** | `01_PHOTOS.md` | `percfect-studio-photos`, `percfect-xai-key-silos`, `imagine`, `test` | `/percfectstudios/photos` | `percfectstudios.html`, image handlers, `xai_keys.py` |
| **Characters + baseball cards** | `02_CHARACTERS.md` | `percfect-characters`, `percfect-xai-key-silos`, `frontend-design` | `/studios/percfectcharacter` · cards proto | `percfect_character.html`, `proto_trading_cards.html`, character_* handlers |
| **Arena** | `03_ARENA.md` | `percfect-arena`, `percfect-xai-key-silos` | `/studios/percfectcharacter/arena` | `percfect_arena.html`, arena handlers |
| **Motion** | `04_MOTION.md` | `percfect-motion-detect`, `percfect-character-mapping`, `percfect-skeletal-align`, `percfect-3d-stage`, `percfect-stage-overlay` | `/studios/percfectmotion` | `percfectmotion.html`, `motion_analyzer/` |
| **Frontend chrome** | `05_FRONTEND.md` | `percfect-frontend`, `frontend-design`, `percfect-site-integrate` | All studio chrome | `base.html`, CSS, library/Vanessa **position only** |
| **Backend** | `06_BACKEND.md` | `percfect-backend`, `percfect-xai-key-silos`, **`percfect-generation-optimization` (GO scale)**, `supabase`, `test` | APIs/jobs (no UI thrash) | `app.py` routes, `studio_jobs*`, `credit_wallet.py`, `xai_keys.py` |
| **Support agency** | `07_SUPPORT_AGENCY.md` | `percfect-vanessa-support`, `percfect-xai-key-silos` | `/support`, Vanessa FAB | support routes, `vanessa_*.js`, TTS |
| **Homepage** | `08_HOMEPAGE.md` | `percfect-site-integrate`, `deploy`, `frontend-design` | `percfectai.com/` | `~/percfectai-site` only |

**Shared always (every lane):**
- Read `AI_LOGBOOK.md` top before editing
- Never mix keys (image ≠ chat ≠ TTS)
- Log at end of session
- Deploy only with Nick + **deploy lock** (below)
- **Gen speed:** any xAI image/video work uses **GO scale** in `HANDOFFS/06_BACKEND.md` + `/percfect-generation-optimization` (Photos/Characters/Arena/Backend; Motion only for `motion_save_background` fill)
- **Admin agent test (all agents):** `/percfect-admin-agent-test` → `python3 scripts/agent_admin_test.py`  
  (site login from `HANDOFFS/keys.txt` `PERCfect_*`; never print secrets; optional `--burn-meshy`)
- **3-user reliability:** `python3 scripts/agent_reliability_3user.py`  
  (3 parallel sessions; optional `PERCfect_USERNAME_1..3` for true multi-user; never print secrets)

### P0 / D-Box — site down, fix as fast as possible

**Under fire:** [OPS_P0_INCIDENT.md](OPS_P0_INCIDENT.md)

1. **`python3 scripts/dbox_p0.py`** — parallel Studio/homepage probes + Render deploys/logs (**seconds**)  
2. **`/d-box`** — spawn **Render** + **Supabase/Vercel** + **Debugger** with that report  
3. One root cause → minimal fix → smoke → **one** push to `main`

| Agent | Handoff |
|-------|---------|
| Render | `OPS_RENDER.md` |
| Supabase/Vercel | `OPS_SUPABASE_VERCEL.md` |
| Debugger | `OPS_DEBUGGER.md` |

**Any agent** may run D-box. Future Ashley. Keys: `HANDOFFS/keys.txt`.

---

## 2. How the product fits together (integration map)

```
                    ┌─────────────────────────┐
                    │  Homepage (Vercel)       │
                    │  percfectai-site         │
                    │  CTAs → Studio routes    │
                    └───────────┬─────────────┘
                                │ links only
                                ▼
┌──────────────┐    ┌───────────────────────────┐    ┌─────────────────┐
│ Support      │◄──►│  Studio hub (Render)       │◄──►│ Credits/wallet  │
│ Vanessa FAB  │    │  Photos / Videos / Chars   │    │ Stripe, coupons │
│ Ashley/Sal   │    │  Arena / Motion            │    └─────────────────┘
└──────────────┘    └───────────┬───────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
   Photos gen              Characters                 Arena scenes
   (Imagine)               roster + cards              (multi char)
        │                       │                       │
        │                       └──────────► Motion stage / retarget
        │
        └── all image/video gen ──► xai_keys (IMAGE pool only)
        └── all chat/TTS ─────────► person keys + XAI_TTS_API_KEY
        └── all async ────────────► studio_jobs + generation-job poll
        └── all media store ──────► Supabase previews + generations
```

### Integration contracts (don’t break these when working in parallel)

| Contract | Owner lane | Other lanes must |
|----------|------------|------------------|
| **Key silos** | Backend | Never put chat/TTS in `XAI_API_KEYS`; never use image keys for Vanessa |
| **Async jobs** | Backend | UI lanes only enqueue + poll via `studio_jobs.js` / existing routes |
| **Credits wallet** | Backend | Frontend shows numbers; don’t invent fake balances |
| **Roster characters** | Characters | Arena/Motion **consume** character IDs/URLs; don’t rewrite character gen |
| **Ref emojis 📸1️⃣** | Photos + Characters | Same tag scheme; backend `_normalize_image_ref_tags` |
| **Library 📚** | Frontend | All pages include sidebar; z-index: library > content; Vanessa left |
| **Vanessa admin-only** | Support | Frontend may position FAB; Support owns voice/chat behavior |
| **Homepage CTAs** | Homepage | Point at real Studio URLs; don’t duplicate Flask app |

---

## 3. How each lane works (one paragraph each)

| Lane | How it works |
|------|----------------|
| **Photos** | User prompt (+ optional refs) → FormData POST → async job → poll → xAI Imagine → persist URL → gallery. Batch = N parallel with multi-key. |
| **Characters** | Build/refine one identity → save roster versions → profile (name, desc, 3 abilities) → **baseball cards** present roster. Spin/restyle = more jobs. |
| **Arena** | Pick roster chars + action chip + stage/street → scene prompt → gen (image/video-ish) → optional extend. Costs include adult surcharge. |
| **Motion** | Upload/analyze motion → pose/segmentation → map characters onto stage → retarget/save BG. Heavy local/analyzer; long jobs. |
| **Frontend** | Templates/CSS/chrome only. Themes per studio. No gen math. |
| **Backend** | Routes, jobs, keys, wallet, Supabase. UI only if needed for API contract. |
| **Support** | Admin Vanessa/Mira + user Ashley + Sal debug; STT browser; TTS dedicated key. |
| **Homepage** | Marketing static; deploy via `deploy.py`; never confuses itself with Flask Studio. |

---

## 4. Parallel work rules (multiple agents at once)

### 4.1 Claim your lane

Before first edit, append a claim to **`HANDOFFS/ACTIVE_AGENTS.md`** (create if missing):

```markdown
## YYYY-MM-DD HH:MM · Agent: <Grok/Claude/name> · Lane: <Photos|Characters|…>
- Branch or: working on `main` local
- Scope: <one sentence>
- Will touch: <file list or globs>
- Deploy: NO until Nick says + lock free
- Status: IN PROGRESS
```

When done:

```markdown
- Status: DONE · logbook entry: <title> · files: …
- Deploy: requested / not requested
```

If another agent already claimed the same lane → **stop and ask Nick** or wait.

### 4.2 Shared file danger zones

| File / area | Who may edit | Rule if two lanes need it |
|-------------|--------------|---------------------------|
| `app.py` | Prefer **Backend**; others only their route section | Split PRs or time-slice; announce in ACTIVE_AGENTS |
| `base.html` | **Frontend** primary | Others: don’t touch unless blocked; ask Frontend day |
| `xai_keys.py` | **Backend only** | Support never “borrows” image keys |
| `studio_jobs.js` | Frontend or Photos/Backend by agreement | One owner at a time |
| `studio_task_handlers.py` | Each lane only its `handle_*` | No drive-by refactors of other kinds |
| `credit_wallet.py` | **Backend** | UI lanes read only |
| `AI_LOGBOOK.md` | Everyone | **Newest entry at top**; don’t rewrite others’ entries |
| Homepage repo | **Homepage only** | Studio agents leave it alone |

### 4.3 Git hygiene when parallel

1. Prefer **short-lived branches** per lane: `lane/photos-…`, `lane/characters-…`
2. Rebase/merge **one lane at a time** with Nick watching
3. Never force-push `main` unless Nick orders it
4. Don’t commit unrelated dirty files (telegram bot, random previews, secrets)
5. If you touch `app.py`, **grep your diff** — only your routes/helpers

### 4.4 Deploy lock (do not ship over each other)

**Only one deploy to Render at a time.**

1. Check `HANDOFFS/ACTIVE_AGENTS.md` for anyone with `Deploy: LOCKED` or `IN PROGRESS ship`
2. Claim deploy:

```markdown
## DEPLOY LOCK · YYYY-MM-DD HH:MM · Agent · Lane
- Scope: <commits/files>
- Nick approved: yes
- Status: LOCKED
```

3. `git push origin main` (Studio) **or** `python3 deploy.py` (homepage) — never both by accident in one thrash
4. Wait for Render/Vercel healthy (~30–90s Studio restart)
5. Smoke **your** URLs only + one shared health check
6. Release lock:

```markdown
- Status: UNLOCKED · smoke: pass/fail · notes
```

**Homepage and Studio deploys:** still one agent “owns the ship moment.” Don’t push Studio while Homepage agent is mid-`deploy.py` without Nick saying both go.

**Batch pushes:** if Nick wants multiple lanes live, **merge all then one push**, not five pushes that each restart Render.

---

## 5. Logging (how agents check each other’s work)

### 5.1 AI_LOGBOOK.md (required)

Every agent, every change, **newest at top**:

```markdown
## YYYY-MM-DD · <Agent> · Lane: <Photos|…> · <short title>
- What / why
- Files: …
- Interacts with other lanes: none | <lane> via <contract>
- Deployed: no | yes (Render/Vercel)
- Smoke: …
```

**If it’s not in the logbook, it didn’t happen.**

### 5.2 ACTIVE_AGENTS.md (live who is working)

Who is in which lane right now + deploy lock. Clear DONE when finished.

### 5.3 Meet-up points (where agents “talk”)

| Meet-up | Purpose |
|---------|---------|
| **`AI_LOGBOOK.md` top** | History of what shipped |
| **`HANDOFFS/ACTIVE_AGENTS.md`** | Live claims + deploy lock |
| **`HANDOFFS/00_COORDINATION.md`** | Rules of engagement (this file) |
| **Nick chat** | Scope, deploy yes/no, conflicts |
| **Optional:** `GROK_AGENT_REPORTS.md` | Vanessa/Sal failures for Grok Build |

Agents do **not** need a Slack. The repo is the meet-up.

### 5.4 How to check another agent’s work

1. Read their latest **logbook** entry for that lane.
2. `git log --oneline -15` and `git show <commit> --stat`.
3. Open **only their** live URL; don’t retest the whole site unless on a **Test day**.
4. If they broke your contract (keys, library z-index, routes): log a short **blocker** entry and ping Nick — don’t silent-rewrite their whole PR.

Quick smoke by lane:

| Lane | Smoke |
|------|--------|
| Photos | Login → `/percfectstudios/photos` → Generate → image appears |
| Characters | `/studios/percfectcharacter` → generate or open roster |
| Arena | `/studios/percfectcharacter/arena` → chip + generate starts/job |
| Motion | `/studios/percfectmotion` loads; analyzer path if testing deep |
| Frontend | Nav + library + no overlapping FABs; mobile glance |
| Backend | `GET /percfectstudios/task-handlers` → key_count > 0, handlers list |
| Support | Admin: Vanessa opens; TTS/mic if claimed; non-admin: no Vanessa |
| Homepage | `curl percfectai.com` 200; CTAs hit Studio |

Full site: skill **`test`** / `.grok/skills/test` — usually **after multi-lane merge**, not every agent.

---

## 6. Do-not-break matrix (parallel)

| If you are… | Don’t break… |
|-------------|--------------|
| Photos | Character routes, arena chips, Vanessa keys |
| Characters | Photo-only generate-image contract; don’t rename IMAGE_N scheme alone |
| Arena | Character roster schema; don’t delete character IDs |
| Motion | Arena UI; don’t change global job runner semantics without Backend |
| Frontend | Gen endpoints; credit charge logic |
| Backend | Unsolicited template redesigns |
| Support | Image pool; Photos page |
| Homepage | Don’t edit `percfectstudios` unless Nick says dual |

---

## 7. Conflict resolution

1. **Same file, two agents:** second agent stops; Nick picks order; or Backend/Frontend owns the shared file.
2. **Deploy race:** whoever has LOCKED deploys; other waits.
3. **Broke production:** reverse your commit or fix **only your lane**; log loudly; don’t pile more features.
4. **Key confusion:** Backend + silos skill wins; Support never “temporarily” uses image keys.

---

## 8. Nick one-liners

- “**Photos day**” → only `01_PHOTOS.md`
- “**Cards / characters**” → only `02_CHARACTERS.md`
- “**Don’t thrash**” → stay in lane; no drive-by
- “**Ship it**” → claim deploy lock → one push → smoke → unlock → logbook

---

## 9. File index

```
HANDOFFS/
  00_COORDINATION.md   ← you are here (multi-agent law)
  00_INDEX.md          ← short lane table
  ACTIVE_AGENTS.md     ← live claims + deploy lock
  01_PHOTOS.md
  02_CHARACTERS.md
  03_ARENA.md
  04_MOTION.md
  05_FRONTEND.md
  06_BACKEND.md
  07_SUPPORT_AGENCY.md
  08_HOMEPAGE.md
```

Skills list: `SKILLS_FOR_THIS_CODEBASE.txt`  
Key MAP: top of `AI_LOGBOOK.md`
