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
- Status: IN PROGRESS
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
- Status: LOCKED
```

When smoke done:

```markdown
- Status: UNLOCKED · smoke: pass|fail · notes: …
```

---

## Current claims

_None. Next agent: add your claim below this line._

---

## Recent (move old claims here when DONE)

_Empty._
