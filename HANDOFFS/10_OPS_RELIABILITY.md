# OPS / RELIABILITY LAYER — the agents that keep the lights on
VP-assigned (Claude). These are infrastructure agents, not product. They never
touch UI or prompts — they keep generations fast, keys healthy, handlers alive.

## KEYMASTER (API key pool manager)
- Owns the xAI key pool (the ~15 existing keys — photo/video, chat, voice/no-voice).
  **Never reassign a key that's already assigned to a job type — leave assigned assigned.**
- Health-check every key on a schedule: cheap ping per key; mark FAILING/BROKEN and
  quarantine it out of the rotation so no generation lands on a dead key.
- Shuffle/round-robin healthy keys across generation calls (with per-key cooldown) so
  no single key gets rate-limited. Balance photo/video vs chat vs voice pools separately.
- Mint NEW keys (via XAI_MANAGEMENT_KEY in ~/claude/keys.txt) when the pool runs thin —
  labeled by purpose. Existing keys untouched.
- **ALERT VP → Nick if: healthy keys in any pool drop low, OR concurrent generations
  would exceed the pool's safe capacity, OR we ever cross 10 concurrent at once.**

## HANDLER WATCHDOG (task-handler + worker monitor)
- Make sure the build worker(s) / task handlers stay ALIVE. If a handler dies, restart it.
- Watch queue depth and in-flight tasks.
- **ALERT VP → Nick the moment in-flight handlers/tasks OR concurrent key usage goes
  over 10 at once** — that's the capacity line Nick set.

## SPEED OPTIMIZER (generation latency)
- Profile generation time across ALL pages (Photos, Videos, Characters, Arena, Motion).
- Enforce the fast-path model first (no auto-chaining slow quality models after a timeout).
- Flag any page/endpoint whose generations run slow; open a fix task.

## Alerting
- Ops agents write to `HANDOFFS/OPS_ALERTS.md` (newest first). VP reads it and reports
  to Nick. Hard threshold everywhere: **>10 concurrent = Nick gets told.**

## Rules
- Build as PRs, VP reviews. CHANGELOG entries. Never touch blocklist (09_AGENT_SYSTEM.md).
- Ops agents get their own labeled API keys (not the product's assigned 15).
