# PercfectShield — AI-Powered Bot Defense

## Quick start
1. `npm install`
2. `cp .env.example .env` and fill in your Twilio keys (Voice Agent)
3. `node src/server.js`
4. Add to any page you want protected:
   `<script src="http://YOUR_SERVER:4000/shield-client.js"></script>`

## Architecture
- **Pipeline Bridge** (`src/bridge/pipeline.js`) — event bus all agents use. Redis-swappable.
- **Build Agent** — detection engine. Sweeps live sessions every 2s, scores 0–100.
- **Sentinel Agent** — watchdog. Restarts any agent that misses heartbeats.
- **Voice Agent** — Twilio call to admin on CRITICAL (5-min cooldown, TTS message).
- **Update Agent** — refreshes detection rules every 15 min (local library + optional remote declarative feed via INTEL_FEED_URL).

## Detection signals
Mouse angle/speed entropy, acceleration stddev, input-timing coefficient of
variation, browser fingerprint flags (webdriver, headless UA, CDP artifacts,
zero plugins/languages, WebGL absence), interaction shape (instant form fills,
typing without focus), plus dynamic rules (ghost-cursor 50ms cadence, paste floods).

## Endpoints
- `GET /api/alerts` — recent alerts
- `GET /api/agents` — agent health
- `WS /shield` — telemetry ingest + dashboard feed (send `{"type":"subscribe-dashboard"}`)

Alerts persist to `alerts.jsonl` (swap `src/store/alerts.js` for Mongo/Postgres).
