# Handoffs index — one agent per lane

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
| Photos | [01_PHOTOS.md](01_PHOTOS.md) | `percfect-studio-photos`, `percfect-xai-key-silos`, `imagine`, `test` |
| Characters + baseball cards | [02_CHARACTERS.md](02_CHARACTERS.md) · [FE](02_CHARACTERS_FRONTEND.md) · [BE](02_CHARACTERS_BACKEND.md) | `percfect-characters`, `percfect-xai-key-silos` |
| Arena | [03_ARENA.md](03_ARENA.md) | `percfect-arena`, `percfect-xai-key-silos` |
| Motion | [04_MOTION.md](04_MOTION.md) | `percfect-motion-studio`, `percfect-motion-detect`, mapping/skeletal/stage skills |
| Frontend | [05_FRONTEND.md](05_FRONTEND.md) | `percfect-frontend`, `frontend-design` |
| Backend | [06_BACKEND.md](06_BACKEND.md) | `percfect-backend`, `percfect-xai-key-silos`, `supabase`, `test` |
| Support agency | [07_SUPPORT_AGENCY.md](07_SUPPORT_AGENCY.md) | `percfect-vanessa-support`, `percfect-support-agency`, `percfect-xai-key-silos` |
| Homepage | [08_HOMEPAGE.md](08_HOMEPAGE.md) | `percfect-site-integrate`, `deploy` |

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
