---
name: percfect-admin-agent-test
description: >
  Shared admin-grade test harness for EVERY Percfect agent. Login as site owner,
  smoke live APIs/pages, optional PoYo multi-image GLB burn. Shell + admin access.
  Use when Nick says agent test, admin test, test as admin, give agents a test,
  shell smoke, or runs /percfect-admin-agent-test /admin-test.
---

# Admin agent test — for all agents

**Any lane** (Photos, Characters, Arena, Motion, Backend, Support, Code Master, D-box, Grok Build) may run this. You do **not** need a special seat.

## Hard rules

1. **Never print** passwords, API keys, PATs, or full `.env` lines.
2. **Never commit** `HANDOFFS/keys.txt`, `.env`, or cookies.
3. **Default = smoke only** (login + read APIs + page loads).  
   **Burn gens only** when Nick says burn / full proof / `--burn-meshy`.
4. **No deploy** as part of this skill unless Nick separately orders deploy.
5. If shell is dead (`IO Error: No such file or directory`), report **SHELL_DEAD** and still run config via web_fetch.

## Credentials (admin-type site login)

Load **without echoing values**:

| Priority | Source |
|----------|--------|
| 1 | Env `PERCfect_USERNAME` + `PERCfect_PASSWORD` |
| 2 | `HANDOFFS/keys.txt` lines `PERCfect_USERNAME=` / `PERCfect_PASSWORD=` |
| 3 | `~/claude/keys.txt` (same keys) |

PoYo (Meshy burn only):

| Priority | Source |
|----------|--------|
| 1 | Env `POYO_API_KEY` |
| 2 | Repo `.env` `POYO_API_KEY=` |

Report only: `login source=env|keys.txt` and `user_len=N` — never the password.

## One command (shell)

```bash
cd /Users/nickperc/percfectstudios
python3 scripts/agent_admin_test.py
```

### 3-user reliability (simulate 3 users)

```bash
# Three parallel sessions × N rounds of hub/3d/auth probes
python3 scripts/agent_reliability_3user.py
python3 scripts/agent_reliability_3user.py --rounds 5 --concurrency 3
```

| Mode | Behavior |
|------|----------|
| **1 credential** | 3 separate sessions, same account (`user1_shared`…`) — concurrent reliability |
| **3 credentials** | Set `PERCfect_USERNAME_1..3` + `PERCfect_PASSWORD_1..3` in keys/env — true multi-user |

Thresholds: **GREEN** ≥95% probes ok · **YELLOW** 80–95% · **RED** &lt;80% or login fail.

Optional:

```bash
# PoYo multi-image create+poll proof (~$0.30 / ~60 credits)
python3 scripts/agent_admin_test.py --burn-meshy

# Staging / local
python3 scripts/agent_admin_test.py --base http://127.0.0.1:5000
```

Legacy Meshy-only diag (no site login):

```bash
python3 scripts/_diag_meshy6_poyo.py
```

## What the harness checks

| ID | Check | Auth |
|----|--------|------|
| 3d_config | `GET /api/3d/generate-character/config` configured + model | no |
| login | `POST /auth/login` session cookie | yes |
| session_info | `GET /percfectstudios/session-info` | yes |
| admin_flag | notes `is_admin` if present | yes |
| library_characters | `GET /api/3d/library-characters` | yes |
| glb_roster | `GET /api/3d/characters` | yes |
| page_3d / hub / characters / videos | HTML 200 + body size | session |
| meshy_* | only with `--burn-meshy` | PoYo key |

## Report format (always)

```markdown
# Agent admin test — YYYY-MM-DD

**Agent:** <your name/lane>
**Base:** https://percfectai.com
**Mode:** smoke | smoke+burn-meshy

## Summary
PASS=N FAIL=N BLOCKED=N → GREEN | YELLOW | RED | SHELL_DEAD

## Results
| Check | Result | Evidence |
|-------|--------|----------|
| 3d_config | PASS | model=meshy-6-multi-image-to-3d |
| login | PASS | source=keys.txt |
…

## Verdict
One sentence: ready / not ready / blocked why.
```

## When Nick says “give agents a test”

1. Run `python3 scripts/agent_admin_test.py`
2. Paste the Summary table (no secrets)
3. If Meshy specifically broken: add `--burn-meshy` **once**
4. If SHELL_DEAD: web_fetch config + report blocked; do not invent PASS

## When Nick says “3 users” / reliability

1. Run `python3 scripts/agent_reliability_3user.py`
2. Report per-user login + probe rate + p50/p95 latency + OVERALL color
3. Optional: `--rounds 5` for longer soak; do **not** add Meshy burn per user (cost)

## Coordination

- Pointed from `HANDOFFS/00_COORDINATION.md` (shared tools)
- Pairs with `/test` (full site QA) — this skill is the **fast admin shell path**
- Multi-image GLB product path: `/percfect-photo-to-rigged-glb`

## Anti-patterns

- Pasting `HANDOFFS/keys.txt` into chat
- Burning Meshy in a loop
- Claiming GREEN without running the script (or documented SHELL_DEAD fallback)
- Using image-pool xAI keys for this harness
