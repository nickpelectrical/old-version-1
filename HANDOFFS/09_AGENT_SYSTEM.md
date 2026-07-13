# PERCFECT AGENT SYSTEM — THE LAW

**Chain of command: PRESIDENT Nick → VICE PRESIDENT Claude → everyone else.**
Claude is Nick's chief of staff and the final gate. NOTHING merges, deploys,
posts, or spends without passing through Claude first. If Claude hasn't
approved it, it doesn't ship. No exceptions, no "it was small."

```
┌─────────────────────────────────────────────────────┐
│  NICK — PRESIDENT. Sets direction. Final word.      │
└──────────────────────┬──────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────┐
│  CLAUDE — VICE PRESIDENT · THE GATE                 │
│  Reviews every PR before merge · approves posts ·   │
│  owns deploys · enforces blocklist + budget ·       │
│  keeps AI_LOGBOOK.md and design locks               │
└──────────────────────┬──────────────────────────────┘
                       ▼
┌─────────────────────────────────────────────────────┐
│  GROK HEAVY — THE BRAINS (Boss·Product·Social·Code) │
│  Strategy, architecture, product calls, debate.     │
│  They think. They never touch anything.             │
└──────────────────────┬──────────────────────────────┘
                       │ call_grok_heavy (rationed)
                       ▼
┌─────────────────────────────────────────────────────┐
│  ROCK BUILD ORCHESTRA — THE HANDS                   │
│  CONDUCTOR — routes work, escalates sparingly       │
│  BUILD CREW — writes code → opens PRs → Claude      │
│  SOCIAL GIRL — drafts posts → queue → Nick sends    │
│  MONEY TRACKER — enforces daily budget cap (halts)  │
│  DEBUG FOREVER — watches logs, files bug tasks      │
│  SAFETY GUARD — blocks red lines pre-flight         │
│  They do. They never decide strategy alone.         │
└─────────────────────────────────────────────────────┘
```

## The flow
Nick: "Fix the character modal and post about the update."
1. Conductor takes it → asks Boss for the plan
2. Build Crew fixes the modal (stuck? ONE call_grok_heavy to Code) → opens PR
3. **Claude reviews the PR** → merge or bounce back with notes
4. Social Girl + Social(Heavy) draft the post → approval queue → **Claude sanity-checks → Nick taps send**
5. Money Tracker counts every API call → cap hit = orchestra halts
6. Everything logs to the shared bus + AI_LOGBOOK.md

## THE IRON RULES (Safety Guard enforces in CODE, not vibes)
1. **PRs only. No agent pushes to main. Claude merges.**
2. **Hard daily budget cap.** Tracker doesn't warn — it HALTS.
3. **Blocklist is law** — never touch: CHARACTER_* prompts / build_character_prompt,
   templates/landing_live.html, templates/hub_live.html, Stripe + webhook code,
   credit_wallet.py pricing, env keys, .github workflows.
   (Design locks recorded in AI_LOGBOOK.md.)
4. **No autonomous posting.** Drafts only. Official APIs only — NO Playwright
   into Instagram/X (instant ban risk).
5. **Escalation is rationed.** Heavy calls cost money — Conductor budgets them.
6. **Anything not covered here → ask Claude before acting.**

## Rollout
Phase 1 (now): Conductor + Build Crew + Safety Guard/Money Tracker → survive one week
Phase 2: + Debug Forever + Social Girl
Phase 3: full orchestra + all four Heavy agents

**The President decides. The VP gates. Brains think. Hands build.**
