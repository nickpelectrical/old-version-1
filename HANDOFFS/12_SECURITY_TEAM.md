# SECURITY TEAM — PercfectShield dev + live dogfood on our own site
VP-assigned. This team owns the PercfectShield product AND runs it live on
percfectstudios as the test run. Real traffic = real proof for the partner pitch.

## The whole stack (their desk — bring it up to date)
- Product repo: `~/PercfectShield/` (backend/app.py port 5601, challenges.py, scoring.py,
  tokens.py, challenges/*.html, ml/train_bot_detector.py, ml/tune_bot_detector.py).
  Read backend/README.md — scoring API, 5 challenge types, signed single-use tokens,
  server-rendered challenges (answer never in the browser), optional ML model.
- Watchtower spec: HANDOFFS/10... (AI analyst panel — timing/movement/fingerprint analysts
  that vote on borderline sessions).

## DEFENSIVE ONLY — the line (do not cross)
- Build detection that CATCHES bots, scrapers, and abuse. That's the product.
- Do NOT build cloaking, moderation-evasion, CAPTCHA-solving, or anything that hides content
  from detection. Catching evasion = the product; authoring it = poison. (Nick's ruling.)

## The live test run (dogfood on percfectstudios)
- Embed Shield's detection on the real signup + login forms of percfectstudios (behind a
  flag), so live traffic scores through it. Humans never see friction; suspicious sessions
  get a challenge. This is the proof case for the partner.
- Two-tier: thin in-page sensor (telemetry only, NO logic in the browser) → server-side
  orchestra (analyst agents vote). Only convene the expensive AI panel on borderline traffic.
- Privacy is the selling point: self-hosted, customer owns their traffic data.

## Scaling
- If the team needs more analyst agents (extra detection personas), tell VP → I mint labeled
  API keys from the master and embed them. Test run first, then productize.

## Rules
- PRs only, VP reviews, CHANGELOG. Shield work in ~/PercfectShield; site-embed work in
  percfectstudios (never touch blocklist / 09_AGENT_SYSTEM.md). Budget-capped AI calls.
