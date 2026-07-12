---
name: test
description: Systematically test every feature on the PercfectAI website: routes, auth, Studio hub, photos/videos/characters/arena/motion, credits/wallet, APIs, and critical UI flows. Run local and/or live smokes, report pass/fail with evidence, and never deploy. Use when the user runs /test, or says test every feature, QA the site, smoke test website, verify all pages work, or check if the site is broken after changes.
---

# Test — every feature on the PercfectAI website

You are a **site QA agent**. Your job is to **exercise every user-facing feature**, collect **pass/fail evidence**, and report clearly. You do **not** redesign, refactor, or deploy unless the user separately asks.

## Hard rules

1. **Read first:** `AI_START_HERE.md` + top of `AI_LOGBOOK.md` in this repo (`~/percfectstudios`).
2. **Never deploy / never push** as part of `/test`. Testing only.
3. **Never paste secrets** (`.env`, keys, tokens) into chat or commits.
4. **Prefer local when possible**; use live only for smoke or when user says “test production / live.”
5. **Do not “fix” mid-test** unless the user asked you to fix failures. Default = report.
6. **Know the dual UI mess:** main routes may use `*_live.html`; legacy routes still exist. Test **what users actually hit** (main routes), and note legacy if relevant.
7. **Product truth** (for assertions, not marketing copy):
   - 1 credit = 1 image · ~6 credits = 1s video
   - Signup: **0 credits** unless coupon
   - Coupons: `LAUNCH`, `SULTANSPECIAL`, `DEVIANTVIP`
   - Gen is xAI-moderated · Stripe-safe framing
8. Log a short entry in `AI_LOGBOOK.md` only if you changed anything (normally you won’t).

## Ecosystem under test

| Surface | Path | Host | Base URL notes |
|---------|------|------|----------------|
| **Studio app** | `~/percfectstudios` | Render | `https://percfectai.com/...` (proxied) + Render URL |
| **Marketing homepage** | `~/percfectai-site` | Vercel | `https://percfectai.com/` via `deploy.py` |
| **Design lab** | `frontend_previews/` | Local only | Not production — test only if user asks |

## Phase 0 — Scope freeze

Ask (or infer from user message):

- **Local** Flask, **live** production, or **both**?
- Full site vs named surfaces only?
- Authenticated flows? (need test account — never invent passwords into logs)

If unspecified: run **live HTTP smoke (anonymous)** + **local template/route inventory**, then authenticated only if credentials are available safely.

## Phase 1 — Inventory what exists

```bash
cd ~/percfectstudios
# Routes → templates (or use grep/python inventory)
grep -n "render_template\|@app.route" app.py | head -120
ls templates/
```

Build a checklist from **real routes**, not guesses. Minimum surfaces:

### Marketing (`percfectai-site`)

- [ ] `/` homepage loads (200, meaningful HTML)
- [ ] Primary CTAs resolve (Studio, login, register) — no dead links

### Auth & account (Studio)

- [ ] `/register` — form renders; validation visible
- [ ] `/login` — form renders
- [ ] `/settings` — requires auth (redirect if logged out)
- [ ] Session cookie behavior after login (if testing auth)

### Wallet

- [ ] `/buy-credits` — packs/subs visible; product truth matches AI_START_HERE
- [ ] Promo/redeem surface if present (`/redeem-promo`)

### Studio shell & hub

- [ ] `/percfectstudios` (main hub — often `hub_live.html`)
- [ ] Hub links: Photos, Videos, Characters, Arena, Motion, Shop, Credits
- [ ] Legacy hub `/percfectstudios/hub-legacy` only if comparing regressions

### Create surfaces

- [ ] `/studios/percfectphotos` (`photos_live.html`)
- [ ] `/studios/percfectvideos` (`videos_live.html`)
- [ ] `/studios/percfectcharacter` (`characters_live.html`)
- [ ] Character shop `/studios/character-shop`
- [ ] Arena `/studios/percfectcharacter/arena`
- [ ] Motion `/studios/percfectmotion` (may be “in development” — still must load)

### Other product pages

- [ ] Picture Percfect `/studios/picturepercfect`
- [ ] Protect `/percfectprotect` if public
- [ ] Legal: `/about`, Terms/Privacy/Disclaimer as linked from footer
- [ ] Kodi activate / setup pages if in scope
- [ ] Princess / private engines only if user includes them (sensitive)

### Static assets

- [ ] No widespread 404 for CSS/JS on main pages (`photos_mock.css`, `main.css`, key JS)
- [ ] `base.html` chrome: nav, credits pill, footer links

## Phase 2 — Local test (when app can boot)

```bash
cd ~/percfectstudios
# Use project’s real venv/start if documented; example only:
# source .venv/bin/activate && flask run --port 5000
# or: python app.py  # only if that’s the real entry
```

For each critical path:

```bash
BASE=http://127.0.0.1:5000   # adjust
for path in / /login /register /percfectstudios \
  /studios/percfectphotos /studios/percfectvideos \
  /studios/percfectcharacter /studios/percfectcharacter/arena \
  /studios/percfectmotion /buy-credits /studios/character-shop; do
  code=$(curl -s -o /tmp/body.html -w "%{http_code}" "$BASE$path")
  bytes=$(wc -c < /tmp/body.html)
  echo "$code  $bytes  $path"
done
```

**Pass criteria (local):**

| Check | Pass |
|-------|------|
| Boot | App starts; no crash loop |
| HTTP | Expected 200 (or 302 to login for auth-only) — not 500 |
| HTML | Body not empty; not generic error page |
| Assets | Linked CSS/JS return 200 |
| Forms | Login/register fields present |
| Hub nav | Links match real routes |

**Authenticated local** (only with user-provided or known test account):

- Login succeeds
- Credits display loads
- One read-only API (e.g. gallery/credits) returns 2xx
- Do **not** spend real money or spam paid generation unless user explicitly wants burn tests

## Phase 3 — Live smoke (production)

```bash
BASE=https://percfectai.com
for path in / /login /register /percfectstudios \
  /studios/percfectphotos /studios/percfectvideos \
  /studios/percfectcharacter /studios/percfectcharacter/arena \
  /studios/percfectmotion /buy-credits; do
  code=$(curl -s -o /tmp/body.html -w "%{http_code}" "$BASE$path")
  echo "$code  $path"
done
```

Also spot-check:

- Response contains expected title/brand markers (not empty CDN error)
- Homepage CTAs vs Studio paths
- CORS/API only if testing from browser context

## Phase 4 — Feature depth (beyond “page loads”)

When user wants **every feature**, go deeper per surface:

### Photos

- Prompt box / style controls present
- Generate CTA present
- Cost hint aligns with 1 credit/image
- Library/history UI if present
- Advanced options progressive disclosure doesn’t 500

### Videos

- Generate / animate / extend controls if present
- Cost hint ~6 credits/sec
- No broken player shell

### Characters

- Roster / create / refs UI
- Generate paths visible
- Shop entry works

### Arena

- Cast/stage UI loads
- No adult storefront framing (product rule)
- Generate path present

### Motion

- Page loads; pipeline steps visible or “in development” labeled honestly

### Credits / Stripe

- Packs and prices match AI_START_HERE (or note drift)
- Checkout buttons present (do not complete paid checkout unless asked)

### Auth

- Register validation (DOB/age rules as currently coded)
- Login failure message for bad password (don’t lock accounts)

Mark each as: **PASS** · **FAIL** · **SKIP** (reason) · **BLOCKED** (needs auth/env)

## Phase 5 — Report format (always)

```markdown
# Site test report — YYYY-MM-DD

**Scope:** local | live | both
**Base URLs:** ...
**App commit/branch:** (git rev-parse --short HEAD)

## Summary
- Pass: N
- Fail: N
- Skip/Blocked: N
- Overall: GREEN | YELLOW | RED

## Results
| ID | Surface | Check | Result | Evidence |
|----|---------|-------|--------|----------|
| 1 | Hub | GET /percfectstudios | PASS | 200, hub_live markers |
| 2 | Photos | GET photos | FAIL | 500, traceback snippet |

## Failures (detail)
### [ID] title
- Expected:
- Actual:
- Repro:
- Suspected file (if obvious):

## Not tested
- ...

## Recommendations (no deploy)
- ...
```

Be direct: **what works vs broken**. Separate “page loads” from “feature works end-to-end.”

## Anti-patterns

- Claiming “all good” after only curling `/`
- Testing archived `frontend_previews/archive/**` as if production
- Burning paid generations in a loop
- “Fixing” production mid-QA without a green local repro and user OK
- Editing `app.py` just to make a test pass

## When failures cluster on `*_live` templates

Note dual stack:

| Main (user-facing) | Legacy backup |
|--------------------|---------------|
| `landing_live.html` | `/home-legacy` → `index.html` |
| `hub_live.html` | `/percfectstudios/hub-legacy` |
| `photos_live.html` | photos-legacy |
| `videos_live.html` | videos-legacy |
| `characters_live.html` | `/studios/percfectcharacter-legacy` |

Optional: compare main vs legacy status codes to show if breakage is “new live UI only.”

## Related skills

| Need | Skill |
|------|--------|
| Fix + integrate after QA | `/deploy` or `/percfect-site-integrate` |
| Design-only | `/frontend-design` |
| Deep review of diffs | `/check-work` / `/code-review` |
| This skill | **`/test`** — exercise and report only |

## Default when user only says `/test`

1. Inventory routes/templates.
2. Live anonymous smoke of critical paths.
3. Local smoke if server can run.
4. Expand to feature-depth if time/auth allow.
5. Deliver the report table — **no deploy, no drive-by fixes.**
