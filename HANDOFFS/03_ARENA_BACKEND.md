# ARENA — BACKEND HANDOFF SHEET

**Lane:** Arena prompts, video gen, street capture  
**Files:** `app.py` (`arena_action_prompt`, `ARENA_*`, street routes) · `studio_task_handlers.py` (`arena`, `fight`, `extend`)

**Parent:** [03_ARENA.md](03_ARENA.md) · **Frontend:** [03_ARENA_FRONTEND.md](03_ARENA_FRONTEND.md)

---

## ⛔ LAW

Anyone who touches Arena **backend** appends a **bold, dated** line at the **bottom** with **agent # or nickname** + **commit**.

---

## ORIGINAL CODE (canonical — do not overwrite)

**As of:** 2026-07-13 · **git:** `7dd0c84`

### Action prompt assembly (`app.py`)

```python
_ACTION_BASE = (
    "The characters from the image come together in a single shared scene {bg}. "
    "{action} Smooth cinematic animation..."
)
# arena_action_prompt(action_key, scene, rows, ids) — High Five / two-male / Lewd routing
```

### Handlers

```python
@register("arena")   # handle_arena
@register("fight")   # fight flow
# extend — video extend after generate
```

### Adult surcharge

```python
# arena_adult_surcharge() — Lewd / catalog +15 credits (Stripe-safe labels on UI)
```

### Compositing

```python
# composite_characters / composite_on_background — roster cuts onto BG for video input
```

---

## CHANGE LOG

| Layer | Link |
|-------|------|
| **Every git commit ever** | [HISTORY_03_ARENA_BACKEND](changes/HISTORY_03_ARENA_BACKEND.md) (368 commits) |
| **Agent sessions** | [sessions/INDEX.md](changes/sessions/INDEX.md) |

**New agent touching this lane → create:** `changes/sessions/YYYY-MM-DD_YOURNAME_03_ARENA_BE.md`
