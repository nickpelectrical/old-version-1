# How to get a **remote Percfect MCP**

**Admin / ops only.** Not a public website feature. Not for end users on percfectai.com.

You need a **public HTTPS URL** that speaks MCP (Streamable HTTP).  
xAI Voice Agent / Samantha **cannot** use a process on your laptop — only remote HTTP/SSE.

This folder is that server.

## Who may use it

| Allowed | Not allowed |
|---------|-------------|
| Nick (admin) | Public visitors |
| Samantha Voice Agent (with MCP token) | Ashley / customer support |
| Grok Build / MY GROK Conductor (with token) | Unauthenticated internet |

Production **refuses to start** without `MCP_AUTH_TOKEN` + `GROK_BUILD_BRIDGE_TOKEN`.

---

## What you get

| Tool | Purpose |
|------|---------|
| `site_health` | Hit live Percfect endpoints |
| `list_build_tasks` | Orchestra / Grok Build queue |
| `queue_build_task` | Queue a fix for the build workers |
| `get_generation_job` | Poll a generation job by id |
| `log_incident` | Log ops notes |

Auth: `Authorization: Bearer <MCP_AUTH_TOKEN>`  
Site bridge: `GROK_BUILD_BRIDGE_TOKEN` (same as Render admin bridge)

---

## Option A — Deploy on Render (recommended)

1. Push this repo (or only this service) to GitHub if needed.
2. [Render Dashboard](https://dashboard.render.com) → **New → Web Service**
3. Connect repo → **Root directory:** `voice_agents/percfect-mcp`
4. **Build:** `npm install`  
   **Start:** `npm start`
5. **Environment variables:**

| Key | Value |
|-----|--------|
| `PERCFECT_BASE_URL` | `https://percfectstudios.onrender.com` |
| `GROK_BUILD_BRIDGE_TOKEN` | same token as Studio / `.env` |
| `MCP_AUTH_TOKEN` | long random secret (generate one) |

6. Deploy → copy URL, e.g.  
   `https://percfect-mcp.onrender.com`

7. Smoke:

```bash
curl -s https://percfect-mcp.onrender.com/health
curl -s -X POST https://percfect-mcp.onrender.com/mcp \
  -H "Authorization: Bearer YOUR_MCP_AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{}'
```

MCP URL for clients:

```text
https://percfect-mcp.onrender.com/mcp
```

---

## Option B — Local smoke (laptop only)

```bash
cd voice_agents/percfect-mcp
npm install
export ALLOW_UNAUTH=1
export PERCFECT_BASE_URL=https://percfectstudios.onrender.com
export GROK_BUILD_BRIDGE_TOKEN=...   # from .env
npm start
# http://127.0.0.1:8788/health
```

Local is fine for testing. **Voice Agent needs a public URL** (Option A or a tunnel).

### Temporary tunnel (for a demo)

```bash
# with server running locally on 8788
npx -y cloudflared tunnel --url http://127.0.0.1:8788
# use the https://….trycloudflare.com/mcp URL + MCP_AUTH_TOKEN
```

---

## Attach to **Samantha** (Voice Agent Builder)

1. Open [xAI console](https://console.x.ai) → **Voice Agent Builder**
2. Select agent **`agent_YgbN2bA3cLmbqmsA`**
3. Add tool / MCP connection:

```json
{
  "type": "mcp",
  "server_url": "https://percfect-mcp.onrender.com/mcp",
  "server_label": "percfect",
  "server_description": "Percfect site ops: health, build queue, jobs",
  "authorization": "Bearer YOUR_MCP_AUTH_TOKEN",
  "allowed_tools": [
    "site_health",
    "list_build_tasks",
    "queue_build_task",
    "get_generation_job",
    "log_incident"
  ]
}
```

4. Paste `../samantha/SYSTEM_PROMPT.md` into agent instructions (Percfect ops PA).
5. Call the agent phone number or run:

```bash
cd ../samantha && node connect.mjs "One sec — check site health."
```

---

## Attach to **Grok Build** (local stdio is different)

Grok Build on your Mac can also call this **remote** MCP:

```toml
# ~/.grok/config.toml
[mcp_servers.percfect]
url = "https://percfect-mcp.onrender.com/mcp"
headers = { Authorization = "Bearer ${MCP_AUTH_TOKEN}" }
enabled = true
```

Or:

```bash
grok mcp add --transport http percfect https://percfect-mcp.onrender.com/mcp \
  --header "Authorization: Bearer ${MCP_AUTH_TOKEN}"
```

---

## Security

- **Do not** leave MCP open without `MCP_AUTH_TOKEN`.
- **Do not** expose image keys or user JWT secrets to MCP.
- Bridge token only on the MCP host (Render env), never in the voice client.
- This is **ops-only** — not for public website visitors.

---

## Files

| File | Role |
|------|------|
| `server.mjs` | MCP + tools |
| `render.yaml` | Optional Render blueprint |
| `README.md` | This guide |
