# Samantha — Percfect voice agent

**Admin only.** Same gate as Vanessa: not for public users.

**Agent ID:** `agent_YgbN2bA3cLmbqmsA`  
**Role:** Nick’s PA — site ops, orchestra/Grok Build bridge, short spoken answers.

## Admin-only site endpoint

Mints a **short-lived** client secret (never exposes the long-lived key):

```http
POST /studios/support/samantha/session
```

- **Auth:** logged-in **admin** session required  
- **Non-admin:** `404 Not found` (same pattern as Vanessa TTS/STT)  
- **Env on Render:** `XAI_VOICE_API_KEY` (or `XAI_API_KEY` voice-capable), `XAI_VOICE_AGENT_ID=agent_YgbN2bA3cLmbqmsA`

Do **not** put the voice agent key in browser JS. Always mint via this route.

## Secrets (local only)

```bash
# voice_agents/samantha/.env  (gitignored, mode 600)
XAI_API_KEY=xai-…
XAI_VOICE_AGENT_ID=agent_YgbN2bA3cLmbqmsA
SAMANTHA_ADMIN_PHONE=9178432216
```

Also mirrored in `~/MyGrok/data/secrets.json` as `xai_voice_api_key` + `xai_voice_agent_id`.

## Smoke test (text in → transcript out)

```bash
cd /Users/nickperc/percfectstudios/voice_agents/samantha
npm install
node connect.mjs "Hello Samantha, who are you?"

# Temporary: use local SYSTEM_PROMPT.md for this session only
SAMANTHA_OVERRIDE_INSTRUCTIONS=1 node connect.mjs "Who are you?"
```

**Note:** Console agent may still have the default email/calendar prompt until you paste `SYSTEM_PROMPT.md` into Voice Agent Builder.  
`response.done` sometimes reports `cancelled` even when transcript text arrived — check printed text.

## Your agent

| Field | Value |
|-------|--------|
| Agent ID | `agent_YgbN2bA3cLmbqmsA` |
| Key | `voice_agents/samantha/.env` → `XAI_API_KEY` (gitignored) |
| Sample URL | `wss://api.x.ai/v1/realtime?agent_id=agent_YgbN2bA3cLmbqmsA` |

## Wire to the website (pattern 1)

Full guide: **[../percfect-mcp/README.md](../percfect-mcp/README.md)**

1. Deploy remote MCP from `voice_agents/percfect-mcp` (Render).
2. In Voice Agent Builder for this agent, attach:

```json
{
  "type": "mcp",
  "server_url": "https://YOUR-percfect-mcp.onrender.com/mcp",
  "server_label": "percfect",
  "authorization": "Bearer YOUR_MCP_AUTH_TOKEN"
}
```

3. Paste `SYSTEM_PROMPT.md` into agent instructions (Percfect ops, not email/calendar).
4. Call the agent phone number, or: `node connect.mjs "Check site health."`

## System prompt

See [SYSTEM_PROMPT.md](./SYSTEM_PROMPT.md) — short spoken answers, one question max, invisible tools.

## Key silos

- This key is for **Voice Agent only**.
- Do **not** put it in `XAI_API_KEYS` (image pool) or mix with chat/image keys.
