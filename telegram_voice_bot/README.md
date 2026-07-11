# Percfect Admin Telegram voice bot

Talk to **Admin Architect** (Grok multi-agent) from your phone with **voice in / voice out**, and queue work for **Grok Build**.

## Features

| You send | Bot does |
|----------|----------|
| Voice note | STT → multi-agent → text + **edge-tts** voice reply |
| Text | multi-agent → text + voice reply |
| `/queue` | Queue last plan to site Grok Build bridge |
| `/copy` | Send Grok Build prompt text/file |
| `/status` | Show build queue |
| `/clear` | Clear conversation memory |

Admin-only via `TELEGRAM_ADMIN_IDS`.

## Setup (5 minutes)

### 1. Create the bot
1. Open Telegram → **@BotFather**
2. `/newbot` → name it (e.g. Percfect Admin)
3. Copy the **token**

### 2. Get your user id
1. Message **@userinfobot** or start this bot once
2. Copy your numeric id

### 3. Env vars
In `percfectstudios/.env` (or export):

```bash
TELEGRAM_BOT_TOKEN=123456:ABC...
TELEGRAM_ADMIN_IDS=your_numeric_id

# Multi-agent (must have chat access + credits)
XAI_DEBUG_SUPPORT_API_KEY=xai-...
XAI_ADMIN_MULTIAGENT_MODEL=grok-4.20-multi-agent-0309

# Voice → text (pick one)
OPENAI_API_KEY=sk-...          # Whisper API (easiest)
# or GROQ_API_KEY=...
# or: pip install openai-whisper  (local, needs ffmpeg)

# Grok Build bridge (same as Render)
GROK_BUILD_BRIDGE_TOKEN=same-as-render
BRIDGE_BASE_URL=https://percfectai.com

# Optional TTS voice
EDGE_TTS_VOICE=en-US-JennyNeural
```

Also need **ffmpeg** on the machine (for voice conversion):

```bash
brew install ffmpeg   # macOS
```

### 4. Install & run

```bash
cd /Users/nickperc/percfectstudios
# Prefer Python 3.13 — default python3 may be 3.15 alpha with broken Pillow
/usr/local/Caskroom/miniconda/base/bin/python3.13 -m pip install -r telegram_voice_bot/requirements.txt

/usr/local/Caskroom/miniconda/base/bin/python3.13 -m telegram_voice_bot.bot
```

Leave that terminal open. Message the bot on your phone.

## Grok Build flow

1. Voice/text plan with the bot  
2. `/queue` on Telegram  
3. On Mac:

```bash
export GROK_BUILD_BRIDGE_TOKEN=...
export BRIDGE_BASE_URL=https://percfectai.com
python3 scripts/grok_build_bridge_worker.py --write-only
```

4. In Grok Build: *Implement ADMIN_QUEUE/current_task.md*

Or use `/copy` and paste into Grok Build directly (Level 1).

## Commands

| Command | Action |
|---------|--------|
| `/start` `/help` | Help + your user id |
| `/queue` | Queue last Architect reply for worker |
| `/copy` | Grok Build prompt |
| `/status` | Queue list |
| `/clear` | Reset memory |

## Security

- Only IDs in `TELEGRAM_ADMIN_IDS` can use the bot  
- Keep the bot token and xAI keys private  
- Don’t commit `.env`  

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Voice fails | Set `OPENAI_API_KEY` or install whisper; install `ffmpeg` |
| Architect 403 | Fund xAI team credits; use debug/support key with multi-agent access |
| Queue fails | Set `GROK_BUILD_BRIDGE_TOKEN` on bot machine **and** Render |
| Bot ignores you | Add your id to `TELEGRAM_ADMIN_IDS` |
