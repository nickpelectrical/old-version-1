# DAY HANDOFF — HOMEPAGE / MARKETING ONLY

> 🚫 **NO VERCEL (Nick, 2026-09-18).** Vercel is gone: all of percfectai.com, homepage included, is the `percfectstudios` repo on Render behind Cloudflare. Any Vercel / `deploy.py` / `~/percfectai-site` steps below are stale. See `AI_START_HERE.md`.



## ⛔ TWO SHEETS + FULL ARCHIVE

| Sheet | File |
|-------|------|
| **Frontend** | **[08_HOMEPAGE_FRONTEND.md](08_HOMEPAGE_FRONTEND.md)** — original code top · [git history](changes/HISTORY_08_HOMEPAGE_FRONTEND) |
| **Backend** | **[08_HOMEPAGE_BACKEND.md](08_HOMEPAGE_BACKEND.md)** — original code top · [git history](changes/HISTORY_08_HOMEPAGE_BACKEND) |

**Every change ever:** `HANDOFFS/changes/HISTORY_*.md` · **New agent = new page:** `changes/sessions/YYYY-MM-DD_AGENTNAME_LANE.md` · [INDEX](changes/sessions/INDEX.md)

---

**You own:** `~/percfectai-site` marketing homepage on Vercel.  
**You do NOT own:** Flask Studio code (unless Nick explicitly dual-scopes).

---

## Skills

- `/percfect-site-integrate`
- `/deploy` / Vercel-related only as needed
- `/frontend-design`

---

## How it works

- Static (or site-specific) marketing at percfectai.com/
- Studio is **proxied / linked** — generation does not live in this repo
- **Deploy: `python3 deploy.py`** — git push alone does **not** ship

## Files

- `~/percfectai-site/**` only
- CTAs must hit real Studio paths: `/percfectstudios`, `/percfectstudios/photos`, `/studios/percfectcharacter`, login/register

## Integration

| Studio lane | You do |
|-------------|--------|
| All | Link correctly; don’t invent dead URLs |
| Credits/marketing copy | Match product truth (credits, not free unless true) |

## Parallel

- Claim lane Homepage in ACTIVE_AGENTS
- Deploy lock before `deploy.py`
- Don’t push Studio Render while holding homepage deploy without Nick

## Smoke

```bash
curl -s -o /dev/null -w "%{http_code}" https://percfectai.com/
# Click CTAs to Studio login/photos/characters
```
