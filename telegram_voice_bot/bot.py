#!/usr/bin/env python3
"""
Percfect Admin Telegram voice bot

- Voice note → STT → multi-agent Architect → TTS voice reply
- Text chat with the same Architect
- /queue  — queue last Architect reply for Grok Build worker
- /copy   — send last reply formatted for Grok Build
- /status — show bridge queue
- Admin-only (TELEGRAM_ADMIN_IDS)

Run (Python 3.11–3.13 recommended):
  cd percfectstudios
  python3.13 -m pip install -r telegram_voice_bot/requirements.txt
  export TELEGRAM_BOT_TOKEN=...   # from @BotFather
  export TELEGRAM_ADMIN_IDS=123456789
  export XAI_DEBUG_SUPPORT_API_KEY=...
  export OPENAI_API_KEY=...       # optional, for voice STT
  export GROK_BUILD_BRIDGE_TOKEN=...  # same as Render
  python3.13 -m telegram_voice_bot.bot
"""

from __future__ import annotations

import logging
import traceback
from typing import Dict, List

from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from . import architect, bridge, config, stt, tts

logging.basicConfig(
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("percfect-tg-bot")

# user_id → chat history
_histories: Dict[int, List[dict]] = {}
# user_id → last architect reply
_last_reply: Dict[int, str] = {}


def _is_admin(user_id: int) -> bool:
    admins = config.admin_ids()
    if not admins:
        # If unset, allow first user and log warning once
        log.warning("TELEGRAM_ADMIN_IDS not set — allowing user %s (set this!)", user_id)
        return True
    return user_id in admins


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        await update.message.reply_text("This bot is private (admin only).")
        return
    await update.message.reply_text(
        "Percfect Admin Architect (voice + text)\n\n"
        "• Send a voice note or text — I reply with voice + text\n"
        "• /queue — queue last plan for Grok Build worker\n"
        "• /copy — send Grok Build prompt as a message\n"
        "• /status — build queue\n"
        "• /clear — clear chat memory\n"
        "• /help — this message\n\n"
        f"Your Telegram user id: {uid}\n"
        "(Put that in TELEGRAM_ADMIN_IDS)"
    )


async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await cmd_start(update, context)


async def cmd_clear(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        return
    _histories.pop(uid, None)
    _last_reply.pop(uid, None)
    await update.message.reply_text("Memory cleared.")


async def cmd_copy(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        return
    last = _last_reply.get(uid) or ""
    if not last:
        await update.message.reply_text("No Architect reply yet. Send a message or voice note first.")
        return
    prompt = bridge.wrap_prompt(last)
    # Telegram message limit ~4096
    if len(prompt) > 4000:
        await update.message.reply_document(
            document=prompt.encode("utf-8"),
            filename="grok_build_task.md",
            caption="Grok Build prompt (file)",
        )
    else:
        await update.message.reply_text(prompt)


async def cmd_queue(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        return
    last = _last_reply.get(uid) or ""
    if not last:
        await update.message.reply_text("No Architect reply yet.")
        return
    try:
        data = bridge.queue_task(last)
        task = data.get("task") or {}
        await update.message.reply_text(
            f"Queued for Grok Build worker.\n"
            f"id: {task.get('id')}\n"
            f"status: {task.get('status')}\n\n"
            "On your Mac:\n"
            "python3 scripts/grok_build_bridge_worker.py --write-only\n"
            "Then in Grok Build: implement ADMIN_QUEUE/current_task.md"
        )
    except Exception as e:
        await update.message.reply_text(f"Queue failed: {e}")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        return
    try:
        tasks = bridge.list_tasks(10)
        if not tasks:
            await update.message.reply_text("Queue empty (or bridge token not set).")
            return
        lines = []
        for t in tasks:
            lines.append(f"• [{t.get('status')}] {t.get('title') or t.get('id')}")
        await update.message.reply_text("Build queue:\n" + "\n".join(lines))
    except Exception as e:
        await update.message.reply_text(f"Status failed: {e}")


async def _run_architect(uid: int, text: str) -> str:
    hist = _histories.setdefault(uid, [])
    hist.append({"role": "user", "content": text})
    # keep last 20 turns
    hist[:] = hist[-20:]
    reply, meta = architect.chat(text, hist)
    hist.append({"role": "assistant", "content": reply})
    _last_reply[uid] = reply
    log.info("architect model=%s uid=%s", meta.get("model"), uid)
    return reply


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        await update.message.reply_text("Admin only.")
        return
    text = update.message.text.strip()
    if not text:
        return

    await context.bot.send_chat_action(update.effective_chat.id, ChatAction.TYPING)
    try:
        reply = await _run_architect(uid, text)
    except Exception as e:
        log.exception("architect failed")
        await update.message.reply_text(f"Architect error: {e}")
        return

    # Text reply (full)
    if len(reply) > 4000:
        await update.message.reply_document(
            document=reply.encode("utf-8"),
            filename="architect_reply.md",
            caption="Architect reply (long)",
        )
    else:
        await update.message.reply_text(reply)

    # Voice reply
    try:
        await context.bot.send_chat_action(update.effective_chat.id, ChatAction.RECORD_VOICE)
        audio = tts.synthesize(reply)
        await update.message.reply_voice(voice=audio)
    except Exception as e:
        log.warning("tts failed: %s", e)
        await update.message.reply_text(f"(Voice TTS failed: {e})")


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message:
        return
    uid = update.effective_user.id if update.effective_user else 0
    if not _is_admin(uid):
        await update.message.reply_text("Admin only.")
        return

    voice = update.message.voice or update.message.audio
    if not voice:
        return

    await context.bot.send_chat_action(update.effective_chat.id, ChatAction.TYPING)
    try:
        tg_file = await context.bot.get_file(voice.file_id)
        data = await tg_file.download_as_bytearray()
        text = stt.transcribe(bytes(data), filename="voice.ogg")
    except Exception as e:
        log.exception("stt failed")
        await update.message.reply_text(
            f"Couldn't understand voice: {e}\nSend text instead, or set OPENAI_API_KEY for Whisper."
        )
        return

    await update.message.reply_text(f"Heard: {text}")

    try:
        reply = await _run_architect(uid, text)
    except Exception as e:
        await update.message.reply_text(f"Architect error: {e}")
        return

    if len(reply) > 4000:
        await update.message.reply_document(
            document=reply.encode("utf-8"),
            filename="architect_reply.md",
            caption="Architect reply",
        )
    else:
        await update.message.reply_text(reply)

    try:
        await context.bot.send_chat_action(update.effective_chat.id, ChatAction.RECORD_VOICE)
        audio = tts.synthesize(reply)
        await update.message.reply_voice(voice=audio)
    except Exception as e:
        await update.message.reply_text(f"(Voice TTS failed: {e})")


def main() -> None:
    config.load_dotenv()
    token = config.env("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit(
            "Set TELEGRAM_BOT_TOKEN from @BotFather.\n"
            "Also set TELEGRAM_ADMIN_IDS and XAI_DEBUG_SUPPORT_API_KEY."
        )
    if not config.xai_key():
        log.warning("No XAI key in env yet — chat will fail until set.")

    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("clear", cmd_clear))
    app.add_handler(CommandHandler("copy", cmd_copy))
    app.add_handler(CommandHandler("queue", cmd_queue))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, handle_voice))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    log.info("Starting Percfect Telegram voice bot…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
