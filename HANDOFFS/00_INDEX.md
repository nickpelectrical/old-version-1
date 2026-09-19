# Handoffs index — one agent per lane

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.


**Start here for multi-agent rules:** **[00_COORDINATION.md](00_COORDINATION.md)**  
**Live who is working:** **[ACTIVE_AGENTS.md](ACTIVE_AGENTS.md)**  
**WHERE THE CODE IS (absolute paths):** **[CODE_MAP.md](CODE_MAP.md)** ← every agent

### Characters code (Nick records this — do not lose it)

| File | Absolute path |
|------|----------------|
| Main page | `/Users/nickperc/percfectstudios/templates/percfect_character.html` |
| Profile modal | `/Users/nickperc/percfectstudios/templates/partials/char_profile_modal.html` |
| Profile JS | `/Users/nickperc/percfectstudios/static/js/character_profile.js` |
| Handlers | `/Users/nickperc/percfectstudios/studio_task_handlers.py` |
| Routes | `/Users/nickperc/percfectstudios/app.py` |
| Handoff | `/Users/nickperc/percfectstudios/HANDOFFS/02_CHARACTERS.md` |
| LIVE | https://percfectstudios.onrender.com/studios/percfectcharacter |

| Lane | Handoff | Skills to load |
|------|---------|----------------|
| Photos | [01](01_PHOTOS.md) · [FE](01_PHOTOS_FRONTEND.md) · [BE](01_PHOTOS_BACKEND.md) · [history](changes/README.md) | `percfect-studio-photos`, `percfect-xai-key-silos` |
| Characters | [02](02_CHARACTERS.md) · [FE](02_CHARACTERS_FRONTEND.md) · [BE](02_CHARACTERS_BACKEND.md) | `percfect-characters`, `percfect-xai-key-silos` |
| Arena | [03](03_ARENA.md) · [FE](03_ARENA_FRONTEND.md) · [BE](03_ARENA_BACKEND.md) | `percfect-arena` |
| Motion | [04](04_MOTION.md) · [FE](04_MOTION_FRONTEND.md) · [BE](04_MOTION_BACKEND.md) | motion skills |
| Chrome | [05](05_FRONTEND.md) · [FE](05_FRONTEND_FRONTEND.md) · [BE](05_FRONTEND_BACKEND.md) | `percfect-frontend` |
| Backend | [06](06_BACKEND.md) · [FE](06_BACKEND_FRONTEND.md) · [BE](06_BACKEND_BACKEND.md) | `percfect-backend`, GO scale |
| Support | [07](07_SUPPORT_AGENCY.md) · [FE](07_SUPPORT_FRONTEND.md) · [BE](07_SUPPORT_BACKEND.md) | `percfect-vanessa-support` |
| Homepage | [08](08_HOMEPAGE.md) · [FE](08_HOMEPAGE_FRONTEND.md) · [BE](08_HOMEPAGE_BACKEND.md) | `percfect-site-integrate` |
| **Cards** (Trading + Battle) | **[13_CARDS.md](13_CARDS.md)** · visual: **[13_CARDS_TEMPLATES.md](13_CARDS_TEMPLATES.md)** | coding = APIs/levels/tickets · visual = themes/frames/chrome |

**Archive:** [changes/HISTORY_*.md](changes/README.md) (every git commit) · **Sessions:** [changes/sessions/](changes/sessions/INDEX.md) (one page per agent)

---

## D-Box / P0 (site down — 100 users — fix NOW)

**One page under fire:** [OPS_P0_INCIDENT.md](OPS_P0_INCIDENT.md)

```bash
python3 scripts/dbox_p0.py          # seconds: health + Render snapshot
# then /d-box  → 3 agents with that report
```

| Ops agent | Handoff | Skill |
|-----------|---------|-------|
| **Render guy** | [OPS_RENDER.md](OPS_RENDER.md) | `percfect-error-log-master` |
| **Supabase/Vercel guy** | [OPS_SUPABASE_VERCEL.md](OPS_SUPABASE_VERCEL.md) | `percfect-supabase-vercel-master` |
| **Debugger** | [OPS_DEBUGGER.md](OPS_DEBUGGER.md) | `percfect-code-master` |

| Skill / tool | Slash | Role |
|--------------|-------|------|
| **P0 script** | `scripts/dbox_p0.py` | Fastest truth — run first |
| **D-Box** | `/d-box` · `/p0` | Script + 3 agents + fix + one deploy |
| Stack triage | `/stack-triage` | Older 2-wing; prefer D-box |

**Any agent** can run it. Future: Ashley.

---

## Every agent

1. Coordination law  
2. Claim lane in ACTIVE_AGENTS (D-box: note **Ops/D-box**)  
3. Your day file only (ops agents use OPS_* handoffs)  
4. Logbook when done  
5. Deploy: D-box fix sessions may one-push Studio; otherwise lock + Nick yes  

## Secrets (agents)

- **`HANDOFFS/keys.txt`** — gitignored (Render / site login / ops). Also `~/claude/keys.txt`
- **Never commit or paste key values**

Master skills list: `../SKILLS_FOR_THIS_CODEBASE.txt`
