"""Percfect Discord app — Mee6-style dashboard + bot API.

Webpage (/discord) builds characters through the existing studio jobs.
When a job finishes, results are posted back to the linked Discord channel.
The companion process is discord_bot/bot.py (slash commands).

Does not touch character prompts. Image work stays on the character_* job
handlers (xAI image keys only).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import secrets
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests
from flask import (
    Blueprint,
    Response,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required

log = logging.getLogger("discord_bridge")

bp = Blueprint("discord_bridge", __name__)

DISCORD_API = "https://discord.com/api/v10"
STORE_PATH = Path(__file__).resolve().parent / "data" / "discord_bridge.json"
_STORE_LOCK = threading.Lock()
PINK = 0xEC4899
DEFAULT_GUILD_ID = "1511636369527668786"
DEFAULT_CLIENT_ID = "1549023376935489566"
LINK_TTL_SEC = 15 * 60
CHARACTER_KINDS = {
    "character_one",
    "character_pack",
    "character_finalize",
    "character_refine",
    "character_restyle",
    "character_precision_seed",
}


def site_url() -> str:
    return (os.getenv("SITE_URL") or "https://percfectai.com").rstrip("/")


def discord_client_id() -> str:
    return (os.getenv("DISCORD_CLIENT_ID") or DEFAULT_CLIENT_ID).strip()


def discord_bot_token() -> str:
    return (os.getenv("DISCORD_BOT_TOKEN") or os.getenv("DISCORD_TOKEN") or "").strip()


def bot_shared_secret() -> str:
    """Shared with discord_bot/bot.py. Do not derive from the bot token —
    Render often has no DISCORD_BOT_TOKEN, which made /link return bot auth failed.
    """
    explicit = (os.getenv("DISCORD_BOT_SECRET") or "").strip()
    if explicit:
        return explicit
    return hashlib.sha256(
        f"percfect-discord-bridge:{discord_client_id()}".encode()
    ).hexdigest()


def invite_url() -> str:
    """Add the bot to a server. No OAuth code grant — that is Connect Discord only."""
    cid = discord_client_id()
    params = {
        "client_id": cid,
        "permissions": "8",
        "scope": "bot applications.commands",
    }
    return "https://discord.com/oauth2/authorize?" + urlencode(params)


def oauth_identify_url() -> str:
    cid = discord_client_id()
    redirect_uri = f"{site_url()}/discord/callback"
    params = {
        "client_id": cid,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "identify guilds",
        "prompt": "consent",
    }
    return "https://discord.com/oauth2/authorize?" + urlencode(params)


# ── JSON store ────────────────────────────────────────────

def _empty_store() -> dict:
    return {"users": {}, "guilds": {}, "pending": {}, "link_codes": {}}


def load_store() -> dict:
    with _STORE_LOCK:
        if not STORE_PATH.exists():
            return _empty_store()
        try:
            data = json.loads(STORE_PATH.read_text(encoding="utf-8"))
        except Exception:
            return _empty_store()
        if not isinstance(data, dict):
            return _empty_store()
        for key in ("users", "guilds", "pending", "link_codes"):
            data.setdefault(key, {})
        return data


def save_store(data: dict) -> None:
    with _STORE_LOCK:
        STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = STORE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(STORE_PATH)


def _discord_email(discord_id: str) -> str:
    return f"discord-{discord_id}@discord.percfectai.com"


def _discord_username(discord_id: str) -> str:
    return f"dc{discord_id}"[:32]


def user_by_discord(discord_id: str) -> Optional[dict]:
    did = str(discord_id or "").strip()
    if not did:
        return None
    store = load_store()
    row = store.get("users", {}).get(did)
    if isinstance(row, dict) and row.get("percfect_user_id"):
        return dict(row)
    try:
        import app as app_mod

        res = (
            app_mod.supabase.table("users")
            .select("id,username,picture_credits,video_credits,is_admin")
            .eq("email", _discord_email(did))
            .limit(1)
            .execute()
        )
        u = (res.data or [None])[0]
        if u:
            mapped = {
                "percfect_user_id": int(u["id"]),
                "percfect_username": u.get("username") or _discord_username(did),
                "discord_username": "",
                "auto_post": True,
                "guild_id": DEFAULT_GUILD_ID,
                "native": True,
            }
            store.setdefault("users", {})[did] = mapped
            save_store(store)
            return mapped
    except Exception:
        log.exception("discord user email lookup failed")
    return None


def ensure_discord_user(
    discord_id: str,
    *,
    discord_username: str = "",
    guild_id: str = "",
) -> dict:
    """Discord is the login. Create a Percfect user if this Discord id is new."""
    existing = user_by_discord(discord_id)
    if existing:
        return existing
    import datetime as _dt
    import uuid as _uuid

    import app as app_mod
    from werkzeug.security import generate_password_hash

    did = str(discord_id).strip()
    uname = _discord_username(did)
    email = _discord_email(did)
    try:
        bonus = max(0, int(os.environ.get("SIGNUP_BONUS_CREDITS", "10")))
    except (TypeError, ValueError):
        bonus = 10
    now = _dt.datetime.now(_dt.timezone.utc).isoformat()
    row = {
        "username": uname,
        "email": email,
        "password": generate_password_hash(secrets.token_urlsafe(24)),
        "birthday": None,
        "picture_credits": bonus,
        "video_credits": 0,
        "images_today": 0,
        "videos_today": 0,
        "last_reset": now,
        "api_key1": str(_uuid.uuid4()),
        "api_key2": str(_uuid.uuid4()),
        "signup_ip": "discord",
    }
    try:
        result = app_mod.supabase.table("users").insert(row).execute()
        user = (result.data or [None])[0]
    except Exception:
        log.exception("discord native signup insert")
        user = None
        try:
            found = (
                app_mod.supabase.table("users")
                .select("id,username")
                .eq("email", email)
                .limit(1)
                .execute()
            )
            user = (found.data or [None])[0]
        except Exception:
            user = None
    if not user:
        raise RuntimeError("Could not open a Discord account.")
    mapped = {
        "percfect_user_id": int(user["id"]),
        "percfect_username": user.get("username") or uname,
        "discord_username": (discord_username or "")[:80],
        "auto_post": True,
        "guild_id": str(guild_id or DEFAULT_GUILD_ID),
        "native": True,
        "linked_at": now,
    }
    store = load_store()
    store.setdefault("users", {})[did] = mapped
    save_store(store)
    return mapped


def user_by_percfect(percfect_id: int) -> Optional[dict]:
    store = load_store()
    for did, row in (store.get("users") or {}).items():
        if not isinstance(row, dict):
            continue
        try:
            if int(row.get("percfect_user_id") or 0) == int(percfect_id):
                out = dict(row)
                out["discord_id"] = str(did)
                return out
        except Exception:
            continue
    return None


def guild_config(guild_id: str) -> dict:
    store = load_store()
    row = (store.get("guilds") or {}).get(str(guild_id)) or {}
    return dict(row) if isinstance(row, dict) else {}


def _purge_link_codes(store: dict) -> None:
    now = time.time()
    dead = [
        code
        for code, row in (store.get("link_codes") or {}).items()
        if not isinstance(row, dict) or float(row.get("exp") or 0) < now
    ]
    for code in dead:
        store["link_codes"].pop(code, None)


# ── Discord REST ──────────────────────────────────────────

def _bot_headers() -> dict:
    tok = discord_bot_token()
    if not tok:
        return {}
    return {"Authorization": f"Bot {tok}", "Content-Type": "application/json"}


def discord_get(path: str) -> Optional[dict]:
    headers = _bot_headers()
    if not headers:
        return None
    try:
        r = requests.get(f"{DISCORD_API}{path}", headers=headers, timeout=20)
        if r.status_code >= 400:
            log.warning("discord GET %s -> %s %s", path, r.status_code, r.text[:200])
            return None
        return r.json()
    except Exception:
        log.exception("discord GET %s failed", path)
        return None


def discord_post(path: str, body: dict) -> Optional[dict]:
    headers = _bot_headers()
    if not headers:
        return None
    try:
        r = requests.post(
            f"{DISCORD_API}{path}", headers=headers, json=body, timeout=30
        )
        if r.status_code >= 400:
            log.warning("discord POST %s -> %s %s", path, r.status_code, r.text[:240])
            return None
        if not r.content:
            return {}
        return r.json()
    except Exception:
        log.exception("discord POST %s failed", path)
        return None


def list_text_channels(guild_id: str) -> list:
    data = discord_get(f"/guilds/{guild_id}/channels")
    if not isinstance(data, list):
        return []
    out = []
    for ch in data:
        if not isinstance(ch, dict):
            continue
        # 0 = GUILD_TEXT, 5 = ANNOUNCEMENT
        if int(ch.get("type") or -1) not in (0, 5):
            continue
        out.append(
            {
                "id": str(ch.get("id") or ""),
                "name": ch.get("name") or "channel",
                "nsfw": bool(ch.get("nsfw")),
            }
        )
    out.sort(key=lambda c: c["name"].lower())
    return out


def _embed(title: str, description: str = "", image_url: str = "") -> dict:
    e = {
        "title": title[:256],
        "description": (description or "")[:4000],
        "color": PINK,
        "footer": {"text": "Percfect Characters · percfectai.com/discord"},
    }
    if image_url:
        e["image"] = {"url": image_url}
    return e


def post_character_to_channel(
    channel_id: str,
    *,
    name: str,
    kind: str,
    result: dict,
    mention_id: str = "",
) -> bool:
    if not channel_id:
        return False
    images = []
    if isinstance(result.get("images"), list):
        images = [u for u in result["images"] if u]
    url = result.get("url") or result.get("primary_image_url") or ""
    if url and url not in images:
        images = [url] + images
    char = result.get("character") if isinstance(result.get("character"), dict) else {}
    if char.get("primary_image_url") and char["primary_image_url"] not in images:
        images.insert(0, char["primary_image_url"])
    spin = result.get("spin_video_url") or (char.get("spin_video_url") if char else "") or ""
    if kind == "character_pack" or spin:
        title = f"{name or 'Character'} is ready"
        desc = "4 shots + 360 spin from percfectai.com/studios/percfectcharacter"
    elif kind == "character_one":
        title = f"{name or 'Character'} · front shot"
        desc = "Approve in Discord with `/approve` or on the dashboard to build the pack."
    else:
        title = f"{name or 'Character'} updated"
        desc = kind.replace("_", " ")
    if mention_id:
        desc = f"<@{mention_id}>\n{desc}"
    embeds = []
    for i, img in enumerate(images[:4]):
        if i == 0:
            embeds.append(_embed(title, desc, img))
        else:
            embeds.append(_embed(f"Shot {i + 1}", "", img))
    if not embeds:
        embeds = [_embed(title, desc)]
    body: Dict[str, Any] = {"embeds": embeds}
    if mention_id:
        body["content"] = f"<@{mention_id}> your character is ready."
        body["allowed_mentions"] = {"users": [str(mention_id)]}
    ok = discord_post(f"/channels/{channel_id}/messages", body) is not None
    if spin:
        discord_post(
            f"/channels/{channel_id}/messages",
            {
                "content": f"360 spin: {spin}",
                "embeds": [
                    {
                        "title": f"{name or 'Character'} · 360",
                        "url": spin,
                        "color": PINK,
                        "description": "Open the video to watch the turntable.",
                    }
                ],
            },
        )
    return ok


def on_studio_job_finish(
    job_id: str = "",
    user_id: int = 0,
    kind: str = "",
    payload: Optional[dict] = None,
    result: Optional[dict] = None,
    error: Optional[str] = None,
    **_kwargs,
) -> None:
    """Called from StudioJobRunner when a job finishes. Never raises."""
    try:
        _deliver_job(
            job_id=job_id,
            user_id=user_id,
            kind=kind,
            payload=payload or {},
            result=result or {},
            error=error,
        )
    except Exception:
        log.exception("discord deliver failed for job %s", job_id)


def _deliver_job(
    *,
    job_id: str,
    user_id: int,
    kind: str,
    payload: dict,
    result: dict,
    error: Optional[str],
) -> None:
    if kind not in CHARACTER_KINDS:
        return
    dc = payload.get("discord") if isinstance(payload.get("discord"), dict) else {}
    # Slash-command jobs are posted by the bot itself — skip double delivery.
    if dc.get("from_bot"):
        if kind == "character_one" and result.get("url"):
            _remember_preview(dc.get("user_id"), result, payload, job_id)
        return
    linked = user_by_percfect(user_id)
    discord_user_id = str(dc.get("user_id") or (linked or {}).get("discord_id") or "")
    auto = True if not linked else bool(linked.get("auto_post", True))
    if dc.get("notify") is False:
        auto = False
    if not auto and not dc:
        return
    if kind == "character_one" and result.get("url"):
        _remember_preview(discord_user_id, result, payload, job_id)
    channel_id = str(dc.get("channel_id") or "")
    guild_id = str(dc.get("guild_id") or DEFAULT_GUILD_ID)
    if not channel_id:
        channel_id = str(guild_config(guild_id).get("drop_channel_id") or "")
    name = (
        (payload.get("name") or "")
        or (result.get("character") or {}).get("name")
        or payload.get("description")
        or "Character"
    )
    if error:
        if channel_id:
            discord_post(
                f"/channels/{channel_id}/messages",
                {
                    "embeds": [
                        _embed(
                            "Character build failed",
                            (error or "Generation failed.")[:400],
                        )
                    ]
                },
            )
        return
    if not result:
        return
    if not channel_id and discord_user_id:
        dm = discord_post("/users/@me/channels", {"recipient_id": str(discord_user_id)})
        channel_id = str((dm or {}).get("id") or "")
    if not channel_id:
        log.info("no discord channel for percfect user %s job %s", user_id, job_id)
        return
    post_character_to_channel(
        channel_id,
        name=str(name)[:80],
        kind=kind,
        result=result,
        mention_id=discord_user_id,
    )


def _remember_preview(discord_id: str, result: dict, payload: dict, job_id: str) -> None:
    if not discord_id:
        return
    store = load_store()
    store.setdefault("pending", {})[str(discord_id)] = {
        "url": result.get("url"),
        "name": (payload.get("name") or payload.get("description") or "Character")[:80],
        "gender": payload.get("gender") or "",
        "description": payload.get("description") or "",
        "job_id": job_id,
        "at": datetime.now(timezone.utc).isoformat(),
    }
    save_store(store)


# ── Auth helpers ──────────────────────────────────────────

def _require_bot() -> Optional[tuple]:
    secret = bot_shared_secret()
    got = (request.headers.get("X-Bot-Secret") or "").strip()
    if not secret or not got or not hmac.compare_digest(got, secret):
        return jsonify({"error": "bot auth failed"}), 401
    return None


def _new_user_api_key() -> str:
    """User-facing Percfect key. xAI keys never leave the website."""
    return "pk_live_" + secrets.token_urlsafe(32)


def _mask_key(key: str) -> str:
    key = (key or "").strip()
    if not key:
        return ""
    if len(key) <= 12:
        return "••••••••"
    return f"{key[:8]}{'•' * 16}{key[-4:]}"


def _user_from_api_key(key: str) -> Optional[dict]:
    key = (key or "").strip()
    if not key:
        return None
    try:
        import app as app_mod

        res = (
            app_mod.supabase.table("users")
            .select("*")
            .or_(f"api_key1.eq.{key},api_key2.eq.{key}")
            .limit(1)
            .execute()
        )
        return (res.data or [None])[0]
    except Exception:
        log.exception("api key lookup failed")
        return None


def _request_api_key() -> str:
    return (
        (request.headers.get("X-API-Key") or "").strip()
        or str((request.get_json(silent=True) or {}).get("api_key") or "").strip()
        or (request.args.get("api_key") or "").strip()
    )


def _json_body() -> dict:
    data = request.get_json(silent=True)
    if isinstance(data, dict):
        return data
    return {k: v for k, v in request.form.items()}


def _percfect_user_row(user_id: int) -> dict:
    try:
        import app as app_mod

        res = (
            app_mod.supabase.table("users")
            .select("id,username,picture_credits,video_credits,images_today,is_admin")
            .eq("id", user_id)
            .single()
            .execute()
        )
        return res.data or {}
    except Exception:
        log.exception("load percfect user %s", user_id)
        return {}


def _enqueue_character(user_id: int, kind: str, payload: dict) -> str:
    import app as app_mod
    from studio_enqueue import enqueue

    return enqueue(app_mod.studio_jobs, user_id, kind, payload)


# ── Pages ─────────────────────────────────────────────────

@bp.route("/discord")
def discord_dashboard():
    store = load_store()
    linked = None
    if current_user.is_authenticated:
        linked = user_by_percfect(int(current_user.id))
    guild_id = (
        request.args.get("guild")
        or (linked or {}).get("guild_id")
        or DEFAULT_GUILD_ID
    )
    gcfg = guild_config(str(guild_id))
    pack_cost = 19
    try:
        import app as app_mod

        pack_cost = int(app_mod.character_pack_credit_cost())
    except Exception:
        pass
    credits = 0
    if current_user.is_authenticated:
        credits = int(getattr(current_user, "credits", 0) or 0)
    return render_template(
        "discord_dashboard.html",
        invite_url=invite_url(),
        oauth_url=oauth_identify_url(),
        linked=linked,
        guild_id=str(guild_id),
        guild_config=gcfg,
        pack_cost=pack_cost,
        precision_cost=5,
        generate_cost=1,
        credits=credits,
        bot_ready=bool(discord_bot_token()),
        client_id=discord_client_id(),
        default_guild_id=DEFAULT_GUILD_ID,
        pending=(store.get("pending") or {}).get(str((linked or {}).get("discord_id") or "")),
    )


@bp.route("/discord/invite")
def discord_invite():
    return redirect(invite_url())


@bp.route("/discord/connect")
@login_required
def discord_connect():
    session["discord_oauth_next"] = "/discord"
    session["discord_oauth_state"] = secrets.token_urlsafe(16)
    cid = discord_client_id()
    redirect_uri = f"{site_url()}/discord/callback"
    params = {
        "client_id": cid,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "identify guilds",
        "state": session["discord_oauth_state"],
        "prompt": "consent",
    }
    return redirect("https://discord.com/oauth2/authorize?" + urlencode(params))


@bp.route("/discord/callback")
def discord_callback():
    err = request.args.get("error")
    if err:
        return redirect("/discord?error=" + err)
    code = (request.args.get("code") or "").strip()
    if not code:
        return redirect("/discord?error=missing_code")
    client_id = discord_client_id()
    client_secret = (os.getenv("DISCORD_CLIENT_SECRET") or "").strip()
    if not client_secret:
        return redirect("/discord?error=missing_client_secret")
    redirect_uri = f"{site_url()}/discord/callback"
    try:
        tok = requests.post(
            f"{DISCORD_API}/oauth2/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=20,
        )
        tok.raise_for_status()
        token = tok.json()
    except Exception:
        log.exception("discord oauth token exchange failed")
        return redirect("/discord?error=oauth_token")
    access = token.get("access_token")
    guild = token.get("guild") if isinstance(token.get("guild"), dict) else {}
    me = {}
    try:
        r = requests.get(
            f"{DISCORD_API}/users/@me",
            headers={"Authorization": f"Bearer {access}"},
            timeout=20,
        )
        r.raise_for_status()
        me = r.json()
    except Exception:
        log.exception("discord /users/@me failed")
        return redirect("/discord?error=oauth_user")
    discord_id = str(me.get("id") or "")
    if not discord_id:
        return redirect("/discord?error=oauth_user")
    store = load_store()
    if guild.get("id"):
        gid = str(guild["id"])
        g = store.setdefault("guilds", {}).setdefault(gid, {})
        g["name"] = guild.get("name") or g.get("name") or ""
        g["added_at"] = datetime.now(timezone.utc).isoformat()
    if current_user.is_authenticated:
        store.setdefault("users", {})[discord_id] = {
            "percfect_user_id": int(current_user.id),
            "percfect_username": getattr(current_user, "username", "") or "",
            "discord_username": me.get("global_name") or me.get("username") or "",
            "auto_post": True,
            "guild_id": str(guild.get("id") or DEFAULT_GUILD_ID),
            "linked_at": datetime.now(timezone.utc).isoformat(),
        }
        save_store(store)
        return redirect("/discord?linked=1")
    session["discord_pending_id"] = discord_id
    session["discord_pending_name"] = me.get("global_name") or me.get("username") or ""
    save_store(store)
    return redirect("/discord?need_login=1")


@bp.route("/discord/logout-discord", methods=["POST"])
@login_required
def discord_unlink():
    store = load_store()
    drop = []
    for did, row in (store.get("users") or {}).items():
        if isinstance(row, dict) and int(row.get("percfect_user_id") or 0) == int(current_user.id):
            drop.append(did)
    for did in drop:
        store["users"].pop(did, None)
    save_store(store)
    return redirect("/discord?unlinked=1")


# ── Dashboard JSON API (session cookie) ───────────────────

@bp.route("/discord/api/status")
def discord_api_status():
    linked = None
    if current_user.is_authenticated:
        linked = user_by_percfect(int(current_user.id))
    guild_id = request.args.get("guild") or DEFAULT_GUILD_ID
    return jsonify(
        {
            "logged_in": bool(current_user.is_authenticated),
            "linked": linked,
            "invite_url": invite_url(),
            "bot_ready": bool(discord_bot_token()),
            "guild_id": str(guild_id),
            "guild": guild_config(str(guild_id)),
            "channels": list_text_channels(str(guild_id)) if discord_bot_token() else [],
            "credits": int(getattr(current_user, "credits", 0) or 0)
            if current_user.is_authenticated
            else 0,
        }
    )


@bp.route("/discord/api/config", methods=["POST"])
@login_required
def discord_api_config():
    body = _json_body()
    guild_id = str(body.get("guild_id") or DEFAULT_GUILD_ID)
    store = load_store()
    g = store.setdefault("guilds", {}).setdefault(guild_id, {})
    if "drop_channel_id" in body:
        g["drop_channel_id"] = str(body.get("drop_channel_id") or "")
    if "vip_only" in body:
        g["vip_only"] = bool(body.get("vip_only"))
    if "vip_role_id" in body:
        g["vip_role_id"] = str(body.get("vip_role_id") or "")
    linked = user_by_percfect(int(current_user.id))
    if linked and linked.get("discord_id"):
        u = store.setdefault("users", {}).get(str(linked["discord_id"])) or {}
        if "auto_post" in body:
            u["auto_post"] = bool(body.get("auto_post"))
        u["guild_id"] = guild_id
        store["users"][str(linked["discord_id"])] = u
    save_store(store)
    return jsonify({"ok": True, "guild": g})


@bp.route("/discord/api/link-code", methods=["POST"])
@login_required
def discord_api_link_code():
    """Claim a code shown by /link in Discord."""
    body = _json_body()
    code = str(body.get("code") or "").strip().upper()
    store = load_store()
    _purge_link_codes(store)
    row = (store.get("link_codes") or {}).get(code)
    if not isinstance(row, dict):
        return jsonify({"error": "That code is expired or unknown. Run /link in Discord again."}), 400
    discord_id = str(row.get("discord_id") or "")
    if not discord_id:
        return jsonify({"error": "Bad link code."}), 400
    store.setdefault("users", {})[discord_id] = {
        "percfect_user_id": int(current_user.id),
        "percfect_username": getattr(current_user, "username", "") or "",
        "discord_username": row.get("discord_username") or "",
        "auto_post": True,
        "guild_id": str(row.get("guild_id") or DEFAULT_GUILD_ID),
        "linked_at": datetime.now(timezone.utc).isoformat(),
    }
    store["link_codes"].pop(code, None)
    save_store(store)
    return jsonify({"ok": True, "discord_id": discord_id})


@bp.route("/discord/api/build", methods=["POST"])
@login_required
def discord_api_build():
    """Dashboard → same character_one / precision jobs as the webpage."""
    import app as app_mod
    from credit_wallet import character_generate_cost, credit_balance

    app_mod.reset_daily_if_needed(current_user.id)
    res = (
        app_mod.supabase.table("users")
        .select("picture_credits,video_credits,images_today,is_admin")
        .eq("id", current_user.id)
        .single()
        .execute()
    )
    u = res.data or {}
    bal = credit_balance(u)
    precision = str(request.form.get("precision") or request.form.get("super_accuracy") or "").lower() in (
        "1",
        "true",
        "yes",
        "on",
    )
    name = (request.form.get("name") or "").strip()[:80]
    gender = (request.form.get("gender") or "").strip()
    description = (request.form.get("description") or "").strip()
    image_url = (request.form.get("image_url") or "").strip()
    f = request.files.get("image") or request.files.get("file")
    if f and getattr(f, "filename", None):
        raw = f.read()
        if raw:
            ext = "png"
            ct = f.mimetype or "image/png"
            if "jpeg" in ct or "jpg" in (f.filename or "").lower():
                ext, ct = "jpg", "image/jpeg"
            image_url = app_mod._persist_image_bytes(raw, ext=ext, content_type=ct)
    if precision:
        # Name is for Google portrait search only — emptied before xAI in character_one.
        description = name or description
        image_url = ""
    # Never copy roster name into the image description (HARD RULE: no name in gen prompt).
    cost = character_generate_cost(1 if image_url else 0, super_accuracy=precision)
    if not current_user.is_admin and bal < cost:
        return jsonify({
            "error": f"{'Percfect Precision needs' if precision else 'You need'} {cost} credits — you have {bal}.",
            "needed": cost,
        }), 402
    if precision and not description:
        return jsonify({"error": "Percfect Precision needs the character name."}), 400
    if not precision and not image_url and not description:
        return jsonify({"error": "Describe your character or attach a photo."}), 400
    linked = user_by_percfect(int(current_user.id))
    guild_id = str(request.form.get("guild_id") or (linked or {}).get("guild_id") or DEFAULT_GUILD_ID)
    channel_id = str(
        request.form.get("channel_id")
        or guild_config(guild_id).get("drop_channel_id")
        or ""
    )
    payload = {
        "source_image": None if precision else (image_url or None),
        "source_images": [] if precision else ([image_url] if image_url else []),
        "description": description,
        "name": name or (description[:80] if precision else ""),
        "gender": gender,
        "is_admin": bool(current_user.is_admin),
        "super_accuracy": precision,
        "search_query": f"A portrait of {description}" if precision else "",
        "cost": cost,
        "ref_count": 0 if precision else (1 if image_url else 0),
        "discord": {
            "notify": True,
            "from_bot": False,
            "channel_id": channel_id,
            "guild_id": guild_id,
            "user_id": (linked or {}).get("discord_id") or "",
        },
    }
    kind = "character_one"
    job_id = _enqueue_character(int(current_user.id), kind, payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": kind, "cost": cost})


@bp.route("/discord/api/pack", methods=["POST"])
@login_required
def discord_api_pack():
    import app as app_mod
    from credit_wallet import credit_balance

    app_mod.reset_daily_if_needed(current_user.id)
    res = (
        app_mod.supabase.table("users")
        .select("picture_credits,video_credits,images_today,videos_today,is_admin")
        .eq("id", current_user.id)
        .single()
        .execute()
    )
    u = res.data or {}
    bal = credit_balance(u)
    body = _json_body()
    primary = (body.get("primary_image_url") or "").strip()
    if not primary:
        return jsonify({"error": "Generate a first shot first."}), 400
    pack_cost = int(app_mod.character_pack_credit_cost())
    if not current_user.is_admin and bal < pack_cost:
        return jsonify({
            "error": f"Character pack needs {pack_cost} credits — you have {bal}.",
            "needed": pack_cost,
        }), 402
    linked = user_by_percfect(int(current_user.id))
    guild_id = str(body.get("guild_id") or (linked or {}).get("guild_id") or DEFAULT_GUILD_ID)
    channel_id = str(body.get("channel_id") or guild_config(guild_id).get("drop_channel_id") or "")
    payload = {
        "primary_image_url": primary,
        "prompt": body.get("description") or "",
        "gender": body.get("gender") or "",
        "name": (body.get("name") or "Unnamed Character")[:80],
        "source_mode": "describe",
        "is_admin": bool(current_user.is_admin),
        "pack_cost": pack_cost,
        "discord": {
            "notify": True,
            "from_bot": False,
            "channel_id": channel_id,
            "guild_id": guild_id,
            "user_id": (linked or {}).get("discord_id") or "",
        },
    }
    job_id = _enqueue_character(int(current_user.id), "character_pack", payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": "character_pack", "cost": pack_cost})


@bp.route("/discord/api/edit", methods=["POST"])
@login_required
def discord_api_edit():
    """Don't-like-it edit: same character_one pipeline, last shot as the identity photo."""
    import app as app_mod
    from credit_wallet import character_generate_cost, credit_balance

    app_mod.reset_daily_if_needed(current_user.id)
    res = (
        app_mod.supabase.table("users")
        .select("picture_credits,video_credits,images_today,is_admin")
        .eq("id", current_user.id)
        .single()
        .execute()
    )
    u = res.data or {}
    bal = credit_balance(u)
    body = _json_body()
    image_url = (body.get("image_url") or body.get("primary_image_url") or "").strip()
    correction = (body.get("correction") or body.get("description") or "").strip()
    if not image_url:
        return jsonify({"error": "Generate a shot first, then describe the edit."}), 400
    if not correction:
        return jsonify({"error": "Describe what to change."}), 400
    cost = character_generate_cost(1, super_accuracy=False)
    if not current_user.is_admin and bal < cost:
        return jsonify({"error": f"Edit needs {cost} credit — you have {bal}.", "needed": cost}), 402
    linked = user_by_percfect(int(current_user.id))
    payload = {
        "source_image": image_url,
        "source_images": [image_url],
        "description": correction,
        "name": (body.get("name") or "")[:80],
        "gender": body.get("gender") or "",
        "is_admin": bool(current_user.is_admin),
        "super_accuracy": False,
        "cost": cost,
        "ref_count": 1,
        "discord": {
            "notify": True,
            "from_bot": False,
            "channel_id": str(body.get("channel_id") or ""),
            "guild_id": str(body.get("guild_id") or (linked or {}).get("guild_id") or DEFAULT_GUILD_ID),
            "user_id": (linked or {}).get("discord_id") or "",
        },
    }
    job_id = _enqueue_character(int(current_user.id), "character_one", payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": "character_one", "cost": cost})


@bp.route("/discord/api/awaken", methods=["POST"])
@login_required
def discord_api_awaken():
    """Save the liked shot + backstory to the roster (bring it to life)."""
    import app as app_mod

    body = _json_body()
    url = (body.get("primary_image_url") or "").strip()
    name = (body.get("name") or "Unnamed Character").strip()[:80]
    gender = (body.get("gender") or "").strip()
    description = (body.get("description") or "").strip()[:400]
    backstory = (body.get("backstory") or "").strip()[:2000]
    if not url:
        return jsonify({"error": "Like a generated image first."}), 400
    prompt = description
    if backstory:
        prompt = (description + "\n\n" + backstory).strip()[:2000]
    insert_row = {
        "user_id": int(current_user.id),
        "name": name,
        "gender": gender,
        "images": [url],
        "primary_image_url": url,
        "prompt": prompt,
        "source_mode": "discord",
    }
    saved = None
    try:
        row = app_mod.supabase.table("characters").insert({
            **insert_row,
            "backstory": backstory,
        }).execute()
        saved = (row.data or [None])[0]
    except Exception:
        row = app_mod.supabase.table("characters").insert(insert_row).execute()
        saved = (row.data or [None])[0]
    if not saved:
        return jsonify({"error": "Could not save character."}), 500
    try:
        ser = app_mod._serialize_character(saved)
    except Exception:
        ser = {
            "id": saved.get("id"),
            "name": saved.get("name"),
            "gender": saved.get("gender"),
            "primary_image_url": saved.get("primary_image_url"),
            "images": saved.get("images") or [url],
            "prompt": prompt,
        }
    ser["backstory"] = backstory
    return jsonify({"ok": True, "character": ser})


@bp.route("/discord/api/hero-card", methods=["POST"])
@login_required
def discord_api_hero_card():
    """Same trading-card job as the website Cards studio."""
    import app as app_mod
    from credit_wallet import credit_balance

    app_mod.reset_daily_if_needed(current_user.id)
    res = (
        app_mod.supabase.table("users")
        .select("picture_credits,video_credits,images_today,is_admin")
        .eq("id", current_user.id)
        .single()
        .execute()
    )
    u = res.data or {}
    is_admin = bool(current_user.is_admin or u.get("is_admin"))
    body = _json_body()
    char_id = body.get("character_id") or body.get("char_id")
    if not char_id:
        return jsonify({"error": "Bring the character to life first."}), 400
    try:
        cid = int(char_id)
    except (TypeError, ValueError):
        cid = char_id
    cres = (
        app_mod.supabase.table("characters")
        .select("*")
        .eq("id", cid)
        .eq("user_id", current_user.id)
        .limit(1)
        .execute()
    )
    char = (cres.data or [None])[0]
    if not char:
        return jsonify({"error": "Character not found on your roster."}), 404
    try:
        ser = app_mod._serialize_character(char)
    except Exception:
        ser = char
    src = ser.get("primary_image_url") or (ser.get("images") or [None])[0] or ""
    if not src:
        return jsonify({"error": "Character needs a portrait first."}), 400
    cost = int(getattr(app_mod, "TRADING_CARD_COST", 2) or 2)
    bal = credit_balance(u)
    if not is_admin and bal < cost:
        return jsonify({"error": f"Hero card needs {cost} credits — you have {bal}.", "needed": cost}), 402
    name = (ser.get("name") or "Unknown").strip()
    gender = (ser.get("gender") or "").strip().lower()
    stats = app_mod._trading_card_stats_for_gender(gender, f"{cid}|{name}")
    desc = app_mod.user_facing_character_prompt(ser.get("prompt") or char.get("prompt") or "")
    logo = app_mod._trading_card_logo_url()
    full_prompt = app_mod._trading_card_prompt(name, gender, stats, desc, has_logo_ref=True)
    refs = app_mod._rehost_refs_for_job([src, logo]) or [src, logo]
    payload = {
        "char_id": cid,
        "name": name,
        "gender": gender,
        "source_image": refs[0] if refs else src,
        "source_images": refs[:2],
        "logo_url": logo,
        "full_prompt": full_prompt,
        "stats": stats,
        "cost": cost,
        "is_admin": is_admin,
        "aspect_ratio": "3:4",
    }
    job_id = _enqueue_character(int(current_user.id), "trading_card", payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": "trading_card", "cost": cost})


def _character_chat_key() -> str:
    """Chat silo only — never XAI_API_KEYS / image pool."""
    k = (os.getenv("XAI_CHARACTER_CHAT_API_KEY") or "").strip()
    if k and "," not in k:
        return k
    return ""


@bp.route("/discord/api/voice-chat", methods=["POST"])
@login_required
def discord_api_voice_chat():
    """Talk to the character. xAI chat silo (XAI_CHARACTER_CHAT_API_KEY), not image keys."""
    body = _json_body()
    message = (body.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Type something to say."}), 400
    if len(message) > 2000:
        return jsonify({"error": "Message too long."}), 400
    name = (body.get("name") or "the character").strip()[:80]
    backstory = (body.get("backstory") or body.get("description") or "").strip()[:1500]
    gender = (body.get("gender") or "").strip()
    history = body.get("history") if isinstance(body.get("history"), list) else []
    key = _character_chat_key()
    if not key:
        return jsonify({
            "error": "Character voice chat needs XAI_CHARACTER_CHAT_API_KEY on the website (chat silo — not an image key).",
        }), 503
    system = (
        f"You are {name}, a living character. Stay in first person as this character. "
        f"{'Gender: ' + gender + '. ' if gender else ''}"
        f"Backstory and personality:\n{backstory or 'Use the name and be vivid, in-character, and concise.'}\n"
        "Keep replies under 120 words unless asked for more. You can take actions in *asterisks*. "
        "Never mention being an AI, xAI, or a language model."
    )
    msgs = [{"role": "system", "content": system}]
    for turn in history[-12:]:
        if not isinstance(turn, dict):
            continue
        role = turn.get("role")
        content = (turn.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            msgs.append({"role": role, "content": content[:1500]})
    msgs.append({"role": "user", "content": message})
    model = (os.getenv("XAI_CHARACTER_CHAT_MODEL") or "grok-3").strip()
    try:
        r = requests.post(
            "https://api.x.ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": msgs, "temperature": 0.9},
            timeout=60,
        )
        if r.status_code >= 400:
            log.warning("character chat %s %s", r.status_code, r.text[:240])
            return jsonify({"error": "Character could not reply right now."}), 502
        data = r.json()
        reply = (
            ((data.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
        ).strip()
        if not reply:
            return jsonify({"error": "Empty reply."}), 502
        return jsonify({"ok": True, "reply": reply, "name": name})
    except Exception:
        log.exception("character chat failed")
        return jsonify({"error": "Character chat failed."}), 502


@bp.route("/discord/api/voice-speak", methods=["POST"])
@login_required
def discord_api_voice_speak():
    """Speak a character line. TTS silo only (XAI_TTS_API_KEY)."""
    body = _json_body()
    text = (body.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Nothing to speak."}), 400
    text = text[:800]
    voice_id = (body.get("voice_id") or "ara").strip().lower()
    if voice_id not in ("ara", "eve", "leo", "rex", "sal"):
        voice_id = "ara"
    api_key = (os.getenv("XAI_TTS_API_KEY") or os.getenv("XAI_VANESSA_TTS_API_KEY") or "").strip()
    if not api_key:
        return jsonify({"error": "Voice needs XAI_TTS_API_KEY (speak silo — not chat or image)."}), 503
    try:
        r = requests.post(
            "https://api.x.ai/v1/tts",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "text": text,
                "voice_id": voice_id,
                "language": "en",
                "output_format": {"codec": "mp3", "sample_rate": 24000, "bit_rate": 128000},
            },
            timeout=60,
        )
        if r.status_code != 200:
            return jsonify({"error": f"TTS failed ({r.status_code})."}), 502
        return Response(r.content, mimetype="audio/mpeg", headers={"Cache-Control": "no-store"})
    except Exception:
        log.exception("character TTS failed")
        return jsonify({"error": "Voice failed."}), 502


# ── Bot API (shared secret, no session) ───────────────────

@bp.route("/api/discord/link-code", methods=["POST"])
def api_discord_link_code():
    denied = _require_bot()
    if denied:
        return denied
    body = _json_body()
    discord_id = str(body.get("discord_user_id") or "").strip()
    if not discord_id:
        return jsonify({"error": "discord_user_id required"}), 400
    store = load_store()
    _purge_link_codes(store)
    code = secrets.token_hex(3).upper()
    store.setdefault("link_codes", {})[code] = {
        "discord_id": discord_id,
        "discord_username": body.get("discord_username") or "",
        "guild_id": str(body.get("guild_id") or DEFAULT_GUILD_ID),
        "exp": time.time() + LINK_TTL_SEC,
    }
    save_store(store)
    already = user_by_discord(discord_id)
    return jsonify({
        "code": code,
        "expires_in": LINK_TTL_SEC,
        "dashboard": f"{site_url()}/discord",
        "already_linked": bool(already),
        "percfect_username": (already or {}).get("percfect_username"),
    })


@bp.route("/api/discord/whoami", methods=["POST"])
def api_discord_whoami():
    denied = _require_bot()
    if denied:
        return denied
    body = _json_body()
    discord_id = str(body.get("discord_user_id") or "").strip()
    if not discord_id:
        return jsonify({"linked": False})
    try:
        row = ensure_discord_user(
            discord_id,
            discord_username=str(body.get("discord_username") or ""),
            guild_id=str(body.get("guild_id") or DEFAULT_GUILD_ID),
        )
    except Exception:
        row = user_by_discord(discord_id)
    if not row:
        return jsonify({"linked": False})
    u = _percfect_user_row(int(row["percfect_user_id"]))
    from credit_wallet import credit_balance

    return jsonify({
        "linked": True,
        "percfect_user_id": row["percfect_user_id"],
        "percfect_username": row.get("percfect_username") or u.get("username"),
        "credits": credit_balance(u),
        "is_admin": bool(u.get("is_admin")),
        "auto_post": bool(row.get("auto_post", True)),
        "guild_id": row.get("guild_id") or DEFAULT_GUILD_ID,
        "pending": (load_store().get("pending") or {}).get(discord_id),
    })


@bp.route("/api/discord/config", methods=["POST"])
def api_discord_config():
    denied = _require_bot()
    if denied:
        return denied
    body = _json_body()
    guild_id = str(body.get("guild_id") or DEFAULT_GUILD_ID)
    store = load_store()
    g = store.setdefault("guilds", {}).setdefault(guild_id, {})
    if body.get("drop_channel_id"):
        g["drop_channel_id"] = str(body["drop_channel_id"])
    if body.get("name"):
        g["name"] = str(body["name"])[:80]
    save_store(store)
    return jsonify({"ok": True, "guild": g})


@bp.route("/api/discord/character/generate", methods=["POST"])
def api_discord_character_generate():
    denied = _require_bot()
    if denied:
        return denied
    import app as app_mod
    from credit_wallet import character_generate_cost, credit_balance

    body = _json_body()
    discord_id = str(body.get("discord_user_id") or "").strip()
    if not discord_id:
        return jsonify({"error": "discord_user_id required"}), 400
    try:
        linked = ensure_discord_user(
            discord_id,
            discord_username=str(body.get("discord_username") or ""),
            guild_id=str(body.get("guild_id") or DEFAULT_GUILD_ID),
        )
    except Exception as e:
        log.exception("ensure discord user")
        return jsonify({"error": str(e) or "Could not open a Discord account."}), 500
    user_id = int(linked["percfect_user_id"])
    app_mod.reset_daily_if_needed(user_id)
    u = _percfect_user_row(user_id)
    bal = credit_balance(u)
    is_admin = bool(u.get("is_admin"))
    precision = bool(body.get("precision") or body.get("super_accuracy"))
    name = (body.get("name") or "").strip()[:80]
    gender = (body.get("gender") or "").strip()
    description = (body.get("description") or "").strip()
    image_url = (body.get("image_url") or "").strip()
    if image_url:
        try:
            image_url = app_mod._persist_image(image_url)
        except Exception:
            pass
    if precision:
        # Name → Google search only; character_one never sends it to xAI.
        description = name or description
        image_url = ""
    # Never copy roster name into the image description (HARD RULE: no name in gen prompt).
    cost = character_generate_cost(1 if image_url else 0, super_accuracy=precision)
    if not is_admin and bal < cost:
        return jsonify({
            "error": f"{'Percfect Precision needs' if precision else 'You need'} {cost} credits — you have {bal}.",
            "needed": cost,
            "credits": bal,
        }), 402
    if precision and not (name or description):
        return jsonify({"error": "Percfect Precision needs the character name."}), 400
    if not precision and not image_url and not description:
        return jsonify({"error": "Describe the character or attach a photo."}), 400
    payload = {
        "source_image": None if precision else (image_url or None),
        "source_images": [] if precision else ([image_url] if image_url else []),
        "description": description,
        "name": name or (description[:80] if precision else ""),
        "gender": gender,
        "is_admin": is_admin,
        "super_accuracy": precision,
        "search_query": f"A portrait of {description}" if precision else "",
        "cost": cost,
        "ref_count": 0 if precision else (1 if image_url else 0),
        "discord": {
            "notify": True,
            "from_bot": True,
            "channel_id": str(body.get("channel_id") or ""),
            "guild_id": str(body.get("guild_id") or linked.get("guild_id") or DEFAULT_GUILD_ID),
            "user_id": discord_id,
        },
    }
    job_id = _enqueue_character(user_id, "character_one", payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": "character_one", "cost": cost})


@bp.route("/api/discord/character/pack", methods=["POST"])
def api_discord_character_pack():
    denied = _require_bot()
    if denied:
        return denied
    import app as app_mod
    from credit_wallet import credit_balance

    body = _json_body()
    discord_id = str(body.get("discord_user_id") or "").strip()
    if not discord_id:
        return jsonify({"error": "discord_user_id required"}), 400
    try:
        linked = ensure_discord_user(
            discord_id,
            discord_username=str(body.get("discord_username") or ""),
            guild_id=str(body.get("guild_id") or DEFAULT_GUILD_ID),
        )
    except Exception as e:
        return jsonify({"error": str(e) or "Could not open a Discord account."}), 500
    user_id = int(linked["percfect_user_id"])
    app_mod.reset_daily_if_needed(user_id)
    u = _percfect_user_row(user_id)
    bal = credit_balance(u)
    is_admin = bool(u.get("is_admin"))
    store = load_store()
    pending = (store.get("pending") or {}).get(discord_id) or {}
    primary = (body.get("primary_image_url") or pending.get("url") or "").strip()
    if not primary:
        return jsonify({"error": "No preview to approve. Run /character first."}), 400
    pack_cost = int(app_mod.character_pack_credit_cost())
    if not is_admin and bal < pack_cost:
        return jsonify({
            "error": f"Character pack needs {pack_cost} credits — you have {bal}.",
            "needed": pack_cost,
            "credits": bal,
        }), 402
    payload = {
        "primary_image_url": primary,
        "prompt": body.get("description") or pending.get("description") or "",
        "gender": body.get("gender") or pending.get("gender") or "",
        "name": (body.get("name") or pending.get("name") or "Unnamed Character")[:80],
        "source_mode": "describe",
        "is_admin": is_admin,
        "pack_cost": pack_cost,
        "discord": {
            "notify": True,
            "from_bot": True,
            "channel_id": str(body.get("channel_id") or ""),
            "guild_id": str(body.get("guild_id") or linked.get("guild_id") or DEFAULT_GUILD_ID),
            "user_id": discord_id,
        },
    }
    job_id = _enqueue_character(user_id, "character_pack", payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": "character_pack", "cost": pack_cost})


@bp.route("/api/discord/character/awaken", methods=["POST"])
def api_discord_character_awaken():
    denied = _require_bot()
    if denied:
        return denied
    import app as app_mod

    body = _json_body()
    discord_id = str(body.get("discord_user_id") or "").strip()
    if not discord_id:
        return jsonify({"error": "discord_user_id required"}), 400
    linked = ensure_discord_user(discord_id, guild_id=str(body.get("guild_id") or DEFAULT_GUILD_ID))
    user_id = int(linked["percfect_user_id"])
    url = (body.get("primary_image_url") or "").strip()
    name = (body.get("name") or "Unnamed Character").strip()[:80]
    gender = (body.get("gender") or "").strip()
    description = (body.get("description") or "").strip()[:400]
    backstory = (body.get("backstory") or "").strip()[:2000]
    if not url:
        pending = (load_store().get("pending") or {}).get(discord_id) or {}
        url = (pending.get("url") or "").strip()
        name = name or (pending.get("name") or "Unnamed Character")
        gender = gender or (pending.get("gender") or "")
        description = description or (pending.get("description") or "")
    if not url:
        return jsonify({"error": "Generate a shot first."}), 400
    prompt = description
    if backstory:
        prompt = (description + "\n\n" + backstory).strip()[:2000]
    insert_row = {
        "user_id": user_id,
        "name": name,
        "gender": gender,
        "images": [url],
        "primary_image_url": url,
        "prompt": prompt,
        "source_mode": "discord",
    }
    saved = None
    try:
        row = app_mod.supabase.table("characters").insert({**insert_row, "backstory": backstory}).execute()
        saved = (row.data or [None])[0]
    except Exception:
        row = app_mod.supabase.table("characters").insert(insert_row).execute()
        saved = (row.data or [None])[0]
    if not saved:
        return jsonify({"error": "Could not save character."}), 500
    try:
        ser = app_mod._serialize_character(saved)
    except Exception:
        ser = {
            "id": saved.get("id"),
            "name": saved.get("name"),
            "primary_image_url": saved.get("primary_image_url"),
            "prompt": prompt,
        }
    ser["backstory"] = backstory
    store = load_store()
    store.setdefault("pending", {})[discord_id] = {
        **((store.get("pending") or {}).get(discord_id) or {}),
        "url": url,
        "name": name,
        "gender": gender,
        "description": description,
        "backstory": backstory,
        "character_id": ser.get("id"),
        "alive": True,
    }
    save_store(store)
    return jsonify({"ok": True, "character": ser})


@bp.route("/api/discord/character/card-bg", methods=["POST"])
def api_discord_card_bg():
    """Save a custom card background URL on this Discord user's pending plate."""
    denied = _require_bot()
    if denied:
        return denied
    import app as app_mod

    body = _json_body()
    discord_id = str(body.get("discord_user_id") or "").strip()
    url = (body.get("url") or "").strip()
    if not discord_id or not url:
        return jsonify({"error": "Need an image."}), 400
    try:
        url = app_mod._persist_image(url)
    except Exception:
        pass
    store = load_store()
    row = store.setdefault("pending", {}).setdefault(discord_id, {})
    row["custom_backdrop"] = url
    row["backdrop"] = "custom"
    save_store(store)
    return jsonify({"ok": True, "url": url})


@bp.route("/api/discord/character/hero-card", methods=["POST"])
def api_discord_character_hero_card():
    denied = _require_bot()
    if denied:
        return denied
    import app as app_mod
    from credit_wallet import credit_balance

    body = _json_body()
    discord_id = str(body.get("discord_user_id") or "").strip()
    linked = ensure_discord_user(discord_id)
    user_id = int(linked["percfect_user_id"])
    app_mod.reset_daily_if_needed(user_id)
    u = _percfect_user_row(user_id)
    is_admin = bool(u.get("is_admin"))
    char_id = body.get("character_id") or ((load_store().get("pending") or {}).get(discord_id) or {}).get("character_id")
    if not char_id:
        return jsonify({"error": "Bring them to life first."}), 400
    try:
        cid = int(char_id)
    except (TypeError, ValueError):
        cid = char_id
    cres = (
        app_mod.supabase.table("characters")
        .select("*")
        .eq("id", cid)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    char = (cres.data or [None])[0]
    if not char:
        return jsonify({"error": "Character not found."}), 404
    try:
        ser = app_mod._serialize_character(char)
    except Exception:
        ser = char
    src = ser.get("primary_image_url") or (ser.get("images") or [None])[0] or ""
    if not src:
        return jsonify({"error": "Need a portrait."}), 400
    pending = (load_store().get("pending") or {}).get(discord_id) or {}
    name = (ser.get("name") or pending.get("name") or "Unknown").strip()
    gender = (ser.get("gender") or pending.get("gender") or "").strip().lower()
    desc = (ser.get("prompt") or char.get("prompt") or pending.get("backstory") or pending.get("description") or "")
    try:
        import card_studio

        custom_bg = (body.get("custom_backdrop") or body.get("customBackdrop") or "").strip()
        if custom_bg:
            try:
                custom_bg = app_mod._persist_image(custom_bg)
            except Exception:
                pass
        stats_in = body.get("stats") if isinstance(body.get("stats"), list) else None
        spec = card_studio.stamp_hero_card(
            user_id=user_id,
            name=name,
            gender=gender,
            description=str(desc)[:800],
            portrait_url=src,
            is_admin=is_admin,
            theme=str(body.get("theme") or "H")[:1],
            rarity=str(body.get("rarity") or "R")[:1],
            number=int(body.get("number") or (cid if str(cid).isdigit() else 0) or 0),
            backdrop=str(body.get("backdrop") or ""),
            custom_backdrop=custom_bg,
            plate_font=str(body.get("plate_font") or body.get("plateFont") or "hero"),
            stats=stats_in,
            restyle=bool(body.get("restyle")),
            tagline=str(body.get("tagline") or ser.get("card_tagline") or "")[:48],
        )
    except Exception as e:
        log.exception("card studio hero stamp")
        return jsonify({"error": str(e) or "Card press failed."}), 502
    return jsonify({"ok": True, "url": spec.get("url"), "spec": spec, "kind": "card_studio"})


@bp.route("/api/discord/character/talk", methods=["POST"])
def api_discord_character_talk():
    denied = _require_bot()
    if denied:
        return denied
    body = _json_body()
    message = (body.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Type something."}), 400
    pending = (load_store().get("pending") or {}).get(str(body.get("discord_user_id") or "")) or {}
    name = (body.get("name") or pending.get("name") or "the character").strip()[:80]
    backstory = (body.get("backstory") or pending.get("backstory") or pending.get("description") or "").strip()[:1500]
    gender = (body.get("gender") or pending.get("gender") or "").strip()
    history = body.get("history") if isinstance(body.get("history"), list) else []
    key = _character_chat_key()
    if not key:
        return jsonify({
            "error": "Voice chat needs XAI_CHARACTER_CHAT_API_KEY on Render (chat silo, not an image key).",
        }), 503
    system = (
        f"You are {name}, a living character. Stay in first person. "
        f"{'Gender: ' + gender + '. ' if gender else ''}"
        f"Backstory:\n{backstory or 'Be vivid, in-character, concise.'}\n"
        "Keep replies under 120 words. Actions in *asterisks*. Never mention being an AI."
    )
    msgs = [{"role": "system", "content": system}]
    for turn in history[-12:]:
        if not isinstance(turn, dict):
            continue
        role, content = turn.get("role"), (turn.get("content") or "").strip()
        if role in ("user", "assistant") and content:
            msgs.append({"role": role, "content": content[:1500]})
    msgs.append({"role": "user", "content": message[:2000]})
    model = (os.getenv("XAI_CHARACTER_CHAT_MODEL") or "grok-3").strip()
    try:
        r = requests.post(
            "https://api.x.ai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": model, "messages": msgs, "temperature": 0.9},
            timeout=60,
        )
        if r.status_code >= 400:
            return jsonify({"error": "They couldn't reply right now."}), 502
        reply = (((r.json().get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
        if not reply:
            return jsonify({"error": "Empty reply."}), 502
        return jsonify({"ok": True, "reply": reply, "name": name})
    except Exception:
        log.exception("discord character talk")
        return jsonify({"error": "Talk failed."}), 502


@bp.route("/api/discord/jobs/<job_id>", methods=["GET"])
def api_discord_job(job_id: str):
    denied = _require_bot()
    if denied:
        return denied
    import app as app_mod

    user_id = 0
    try:
        user_id = int(request.args.get("user_id") or 0)
    except Exception:
        user_id = 0
    if not user_id:
        discord_id = str(request.args.get("discord_user_id") or "").strip()
        linked = user_by_discord(discord_id) if discord_id else None
        if linked:
            user_id = int(linked["percfect_user_id"])
    if not user_id:
        return jsonify({"error": "user required"}), 400
    data = app_mod.studio_jobs.status(job_id, user_id)
    result = data.get("result") if isinstance(data.get("result"), dict) else {}
    if result:
        merged = dict(data)
        merged.update(result)
        data = merged
    return jsonify(data)


@bp.route("/api/discord/roster", methods=["GET"])
def api_discord_roster():
    denied = _require_bot()
    if denied:
        return denied
    import app as app_mod

    discord_id = str(request.args.get("discord_user_id") or "").strip()
    if not discord_id:
        return jsonify({"linked": False, "characters": []})
    try:
        linked = ensure_discord_user(discord_id)
    except Exception:
        return jsonify({"linked": False, "characters": []})
    user_id = int(linked["percfect_user_id"])
    try:
        cres = (
            app_mod.supabase.table("characters")
            .select("*")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(12)
            .execute()
        )
        chars = []
        for c in cres.data or []:
            try:
                chars.append(app_mod._serialize_character(c))
            except Exception:
                chars.append({
                    "id": c.get("id"),
                    "name": c.get("name"),
                    "primary_image_url": c.get("primary_image_url"),
                })
    except Exception:
        log.exception("roster load failed")
        chars = []
    return jsonify({"linked": True, "characters": chars})


# ── User API keys (website generator — Discord / Kodi / cards / voice) ──

@bp.route("/discord/api/keys", methods=["GET"])
@login_required
def discord_api_keys_status():
    import app as app_mod

    res = (
        app_mod.supabase.table("users")
        .select("api_key1,api_key2")
        .eq("id", current_user.id)
        .single()
        .execute()
    )
    row = res.data or {}
    k1 = (row.get("api_key1") or "").strip()
    k2 = (row.get("api_key2") or "").strip()
    return jsonify({
        "key1": {"present": bool(k1), "masked": _mask_key(k1)},
        "key2": {"present": bool(k2), "masked": _mask_key(k2)},
        "header": "X-API-Key",
        "usage": {
            "character": "POST /api/generate/character",
            "pack": "POST /api/generate/character/pack",
            "image": "POST /api/generate/image",
            "video": "POST /api/generate/video",
            "poll": "GET /api/generation-job/<job_id>",
        },
    })


@bp.route("/discord/api/keys/generate", methods=["POST"])
@login_required
def discord_api_keys_generate():
    """Create or rotate a Percfect API key. Shown once. Invalidates the old one."""
    import app as app_mod

    body = _json_body()
    slot = str(body.get("slot") or "1").strip()
    col = "api_key2" if slot in ("2", "key2", "secondary") else "api_key1"
    new_key = _new_user_api_key()
    try:
        app_mod.supabase.table("users").update({col: new_key}).eq("id", current_user.id).execute()
    except Exception:
        log.exception("api key generate failed")
        return jsonify({"error": "Could not save API key."}), 500
    return jsonify({
        "ok": True,
        "slot": 2 if col == "api_key2" else 1,
        "key": new_key,
        "masked": _mask_key(new_key),
        "header": "X-API-Key",
        "warning": "Copy it now. Regenerating this slot breaks Discord, Kodi, and any saved key.",
    })


@bp.route("/api/generate/character", methods=["POST"])
def api_generate_character():
    """Public character generate — same pipeline as the webpage. Auth: X-API-Key."""
    import app as app_mod
    from credit_wallet import character_generate_cost, credit_balance

    key = _request_api_key()
    user = _user_from_api_key(key)
    if not user:
        return jsonify({"error": "API key required"}), 401
    user_id = int(user["id"])
    app_mod.reset_daily_if_needed(user_id)
    u = _percfect_user_row(user_id) or user
    bal = credit_balance(u)
    is_admin = bool(u.get("is_admin"))
    body = _json_body()
    precision = bool(body.get("precision") or body.get("super_accuracy"))
    name = (body.get("name") or "").strip()[:80]
    gender = (body.get("gender") or "").strip()
    description = (body.get("description") or "").strip()
    image_url = (body.get("image_url") or "").strip()
    if image_url:
        try:
            image_url = app_mod._persist_image(image_url)
        except Exception:
            pass
    if precision:
        # Name → Google search only; character_one never sends it to xAI.
        description = name or description
        image_url = ""
    # Never copy roster name into the image description (HARD RULE: no name in gen prompt).
    cost = character_generate_cost(1 if image_url else 0, super_accuracy=precision)
    if not is_admin and bal < cost:
        return jsonify({
            "error": f"{'Percfect Precision needs' if precision else 'You need'} {cost} credits — you have {bal}.",
            "needed": cost,
            "credits": bal,
        }), 402
    if precision and not (name or description):
        return jsonify({"error": "Percfect Precision needs the character name."}), 400
    if not precision and not image_url and not description:
        return jsonify({"error": "Describe the character or attach a photo."}), 400
    payload = {
        "source_image": None if precision else (image_url or None),
        "source_images": [] if precision else ([image_url] if image_url else []),
        "description": description,
        "name": name or (description[:80] if precision else ""),
        "gender": gender,
        "is_admin": is_admin,
        "super_accuracy": precision,
        "search_query": f"A portrait of {description}" if precision else "",
        "cost": cost,
        "ref_count": 0 if precision else (1 if image_url else 0),
        "discord": {
            "notify": True,
            "from_bot": True,
            "channel_id": str(body.get("channel_id") or ""),
            "guild_id": str(body.get("guild_id") or DEFAULT_GUILD_ID),
            "user_id": str(body.get("discord_user_id") or ""),
        },
    }
    job_id = _enqueue_character(user_id, "character_one", payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": "character_one", "cost": cost})


@bp.route("/api/generate/character/pack", methods=["POST"])
def api_generate_character_pack():
    import app as app_mod
    from credit_wallet import credit_balance

    key = _request_api_key()
    user = _user_from_api_key(key)
    if not user:
        return jsonify({"error": "API key required"}), 401
    user_id = int(user["id"])
    app_mod.reset_daily_if_needed(user_id)
    u = _percfect_user_row(user_id) or user
    bal = credit_balance(u)
    is_admin = bool(u.get("is_admin"))
    body = _json_body()
    primary = (body.get("primary_image_url") or "").strip()
    if not primary:
        return jsonify({"error": "Generate a first shot first."}), 400
    pack_cost = int(app_mod.character_pack_credit_cost())
    if not is_admin and bal < pack_cost:
        return jsonify({
            "error": f"Character pack needs {pack_cost} credits — you have {bal}.",
            "needed": pack_cost,
            "credits": bal,
        }), 402
    payload = {
        "primary_image_url": primary,
        "prompt": body.get("description") or "",
        "gender": body.get("gender") or "",
        "name": (body.get("name") or "Unnamed Character")[:80],
        "source_mode": "describe",
        "is_admin": is_admin,
        "pack_cost": pack_cost,
        "discord": {
            "notify": True,
            "from_bot": True,
            "channel_id": str(body.get("channel_id") or ""),
            "guild_id": str(body.get("guild_id") or DEFAULT_GUILD_ID),
            "user_id": str(body.get("discord_user_id") or ""),
        },
    }
    job_id = _enqueue_character(user_id, "character_pack", payload)
    return jsonify({"job_id": job_id, "status": "pending", "async": True, "kind": "character_pack", "cost": pack_cost})


def attach_runner(runner) -> None:
    """Hook studio job completion so webpage builds post back to Discord."""
    if runner is None or not hasattr(runner, "on_finish"):
        return
    runner.on_finish(on_studio_job_finish)


def init_app(flask_app) -> None:
    name = bp.name
    if name not in getattr(flask_app, "blueprints", {}):
        flask_app.register_blueprint(bp)
    try:
        import app as app_mod

        runner = getattr(app_mod, "studio_jobs", None)
        attach_runner(runner)
    except Exception:
        log.exception("discord_bridge finish hook not attached")
