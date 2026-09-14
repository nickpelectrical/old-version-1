# Percfect Discord

Mee6-style app: dashboard on the website, slash commands in Discord, results posted back.

**xAI keys stay on percfectai.com.** Discord only sends a user Percfect API key (`X-API-Key`) or a linked Discord account.

## Commands

| Command | What it does |
|---|---|
| `/link` | Connect Percfect account (or point at Settings → API Keys) |
| `/character` | Build via the website character pipeline |
| `/precision` | Percfect Precision (name only) |
| `/approve` | Pack + 360 |
| `/roster` | Saved characters |
| `/setup` | This channel is the drop |

Next plugins (same API key): **card builder**, **voice chat agent** (xAI chat/TTS silo, never image keys).

## Run

```bash
cd discord_bot
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env   # paste bot token
python bot.py
```

Invite (bot + slash commands):

https://discord.com/oauth2/authorize?client_id=1549023376935489566&permissions=8&scope=bot%20applications.commands

Dashboard: https://percfectai.com/discord  
API keys: https://percfectai.com/settings#apikeys

Stop the old placeholder `~/percfect-3d-bot` if it uses the same token — only one process can log in.
