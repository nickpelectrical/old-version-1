"""Percfect Card Studio — /studios/trading-cards forge + stamp.

Writer = chat silo (XAI_CHARACTER_CHAT_API_KEY / XAI_CARD_WRITER_API_KEY).
Portrait = image pool via generate_image_xai. Never mix those keys.
"""
from __future__ import annotations

import io
import json
import logging
import os
import uuid
from typing import Any, Optional

import requests
from flask import Blueprint, Response, jsonify, request
from flask_login import current_user, login_required
from PIL import Image

from card_studio_compose import compose_back, compose_front, serial_of, to_jpeg

log = logging.getLogger("card_studio")
bp = Blueprint("card_studio", __name__)

IMAGINE_TEMPLATE = (
    "Cinematic full-body FRONT VIEW still of a single original character STANDING, "
    "feet visible, looking at the camera, trading-card portrait composition filling a 2:3 frame, "
    "photoreal digital painting, dramatic lighting, rich environment behind them. {art}. "
    "No text, no letters, no watermark, no frame, no logo, no UI, no stats, no title, no card chrome."
)
STAT_KEYS = {
    "men": ["Attack", "Defence", "Speed", "Swag"],
    "women": ["Attack", "Defence", "Beauty", "Seduction"],
    "villains": ["Attack", "Defence", "Deviousness", "Swag"],
}
DEFAULT_ABS = [
    {"name": "First Strike", "description": "Wins the opening beat."},
    {"name": "Iron Guard", "description": "Soaks a killing blow."},
    {"name": "Momentum", "description": "Grows deadlier each round."},
    {"name": "Overdrive Finale", "description": "Burns the last of the plate."},
]


def _writer_key() -> str:
    for env in ("XAI_CARD_WRITER_API_KEY", "XAI_CHARACTER_CHAT_API_KEY"):
        k = (os.getenv(env) or "").strip()
        if k and "," not in k:
            return k
    return ""


def _role_from_gender(gender: str) -> str:
    g = (gender or "").strip().lower()
    if g in ("female", "f", "woman", "girl", "she"):
        return "women"
    if g in ("villain", "dark"):
        return "villains"
    return "men"


def _open_art(src: str) -> Optional[Image.Image]:
    if not src:
        return None
    try:
        if src.startswith("data:"):
            import base64

            raw = base64.b64decode(src.split(",", 1)[1])
            return Image.open(io.BytesIO(raw))
        r = requests.get(src, timeout=30)
        r.raise_for_status()
        return Image.open(io.BytesIO(r.content))
    except Exception:
        log.exception("card art open failed")
        return None


def _write_plate_spec(prompt: str, role: str, theme: str, rarity: str, name: str) -> dict:
    keys = STAT_KEYS.get(role) or STAT_KEYS["men"]
    api_key = _writer_key()
    spec: dict[str, Any] = {}
    if api_key:
        sys = (
            "You are the plate writer for Percfect Cards. Return ONLY JSON with keys: "
            "name, tagline, stats (object with EXACT keys "
            + ", ".join(f'"{k}"' for k in keys)
            + " as integers 0-100), abilities (array of exactly 4 {name, description}), "
            "artPrompt (full-body FRONT VIEW still, no text/logo/frame), atmosphere (rain|snow|embers|mist|none)."
        )
        try:
            r = requests.post(
                "https://api.x.ai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": os.getenv("XAI_CARD_WRITER_MODEL") or "grok-3",
                    "temperature": 0.8,
                    "max_tokens": 900,
                    "response_format": {"type": "json_object"},
                    "messages": [
                        {"role": "system", "content": sys},
                        {
                            "role": "user",
                            "content": f"Prompt: {prompt[:800]}\nRole: {role}\nTheme: {theme}\nRarity: {rarity}\nName: {name or 'invent one'}",
                        },
                    ],
                },
                timeout=60,
            )
            if r.status_code < 400:
                text = (((r.json().get("choices") or [{}])[0].get("message") or {}).get("content")) or "{}"
                start, end = text.find("{"), text.rfind("}")
                if start != -1 and end != -1:
                    spec = json.loads(text[start : end + 1])
        except Exception:
            log.exception("card writer failed")
    spec_name = str(spec.get("name") or name or "UNNAMED")[:28]
    tagline = str(spec.get("tagline") or "Uncatalogued")[:48]
    stats_obj = spec.get("stats") if isinstance(spec.get("stats"), dict) else {}
    if not stats_obj:
        try:
            import app as app_mod

            gmap = {"women": "female", "men": "male", "villains": "villain"}
            stats_obj = app_mod._trading_card_stats_for_gender(gmap.get(role, "male"), spec_name)
        except Exception:
            stats_obj = {k: 28 for k in keys}
    stats = [{"key": k, "value": max(0, min(100, int(stats_obj.get(k) or 28)))} for k in keys]
    raw_abs = spec.get("abilities") if isinstance(spec.get("abilities"), list) else DEFAULT_ABS
    abilities = []
    for i in range(4):
        a = raw_abs[i] if i < len(raw_abs) and isinstance(raw_abs[i], dict) else DEFAULT_ABS[i]
        abilities.append({
            "name": str(a.get("name") or DEFAULT_ABS[i]["name"])[:28],
            "description": str(a.get("description") or "")[:120],
        })
    art_prompt = str(spec.get("artPrompt") or prompt or spec_name)[:900]
    atmosphere = spec.get("atmosphere") if spec.get("atmosphere") in ("rain", "snow", "embers", "mist", "none") else "none"
    return {
        "name": spec_name,
        "tagline": tagline,
        "stats": stats,
        "abilities": abilities,
        "artPrompt": art_prompt,
        "atmosphere": atmosphere,
        "role": role,
        "theme": theme,
        "rarity": rarity,
    }


def _imagine_portrait(art_prompt: str, reference: Optional[str]) -> Optional[str]:
    import app as app_mod

    prompt = IMAGINE_TEMPLATE.format(art=(art_prompt or "")[:700])
    refs = [reference] if reference else []
    result = app_mod.generate_image_xai(
        prompt,
        image_urls=refs or None,
        aspect_ratio="2:3",
        force_aspect=True,
    )
    url = None
    if isinstance(result, dict):
        url = ((result.get("data") or [{}])[0].get("url") if result.get("data") else None) or result.get("url")
    if url:
        try:
            return app_mod._persist_image(url)
        except Exception:
            return url
    return None


def stamp_jpeg(card: dict, face: str = "front") -> bytes:
    art = None
    src = card.get("artUrl") or card.get("art_url") or card.get("primary_image_url") or ""
    if face != "back":
        art = _open_art(src)
    im = compose_back(card) if face == "back" else compose_front(card, art)
    return to_jpeg(im)


def stamp_hero_card(
    *,
    user_id: int,
    name: str,
    gender: str,
    description: str,
    portrait_url: str,
    is_admin: bool = False,
    theme: str = "H",
    rarity: str = "R",
    number: int = 0,
    backdrop: str = "",
    custom_backdrop: str = "",
    plate_font: str = "hero",
    stats: list | None = None,
    restyle: bool = False,
    tagline: str = "",
) -> dict:
    """Stamp Card Studio chrome. Imagine restyle only if restyle=True (image pool)."""
    import app as app_mod
    from credit_wallet import credit_balance

    app_mod.reset_daily_if_needed(user_id)
    u = (
        app_mod.supabase.table("users")
        .select("picture_credits,video_credits,images_today,is_admin")
        .eq("id", user_id)
        .single()
        .execute()
        .data
        or {}
    )
    cost = int(getattr(app_mod, "CARD_STATIC_CREDITS", 2) or 2)
    bal = credit_balance(u)
    if not is_admin and bal < cost:
        raise RuntimeError(f"Hero card needs {cost} credits — you have {bal}.")
    role = _role_from_gender(gender)
    spec = _write_plate_spec(description or name, role, theme, rarity, name)
    spec["number"] = int(number or 0)
    spec["theme"] = (theme or "H")[:1]
    spec["rarity"] = rarity if rarity in ("R", "S", "G") else "R"
    spec["backdrop"] = (backdrop or "").strip().lower()
    spec["customBackdrop"] = (custom_backdrop or "").strip()
    spec["plateFont"] = plate_font if plate_font in ("hero", "gothic", "script", "serif", "stencil") else "hero"
    if tagline:
        spec["tagline"] = str(tagline)[:48]
    if isinstance(stats, list) and stats:
        keys = STAT_KEYS.get(role) or STAT_KEYS["men"]
        cleaned = []
        for i, k in enumerate(keys):
            item = stats[i] if i < len(stats) else {}
            if isinstance(item, dict):
                val = int(item.get("value") or 0)
            else:
                try:
                    val = int(item)
                except (TypeError, ValueError):
                    val = 0
            cleaned.append({"key": k, "value": max(0, min(100, val))})
        spec["stats"] = cleaned
    art_url = portrait_url
    if restyle:
        try:
            painted = _imagine_portrait(spec.get("artPrompt") or name, portrait_url or None)
            if painted:
                art_url = painted
        except Exception:
            log.exception("hero card imagine failed; stamping source portrait")
    spec["artUrl"] = art_url
    jpeg = stamp_jpeg(spec, "front")
    url = app_mod._persist_image_bytes(jpeg, ext="jpg", content_type="image/jpeg")
    if not is_admin:
        try:
            app_mod._apply_spend(
                user_id,
                u,
                cost,
                {"images_today": int(u.get("images_today") or 0) + 1},
            )
        except Exception:
            log.exception("hero card credit consume")
    spec["serial"] = serial_of(spec)
    spec["url"] = url
    return spec


def export_plate_http():
    data = request.get_json(silent=True) or {}
    card = data.get("card") or {}
    face = "back" if data.get("face") == "back" else "front"
    if data.get("artBytes") and not card.get("artUrl"):
        card = dict(card)
        card["artUrl"] = data.get("artBytes")
    payload = stamp_jpeg(card, face)
    filename = f"{serial_of(card)}-{face}.jpg"
    return Response(
        payload,
        mimetype="image/jpeg",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _cutout_rgba(im: Image.Image) -> Image.Image:
    """Key white / rembg, then erode+feather so no halo on the plate."""
    import app as app_mod
    from PIL import ImageFilter

    keyed = app_mod._key_out_white(im.convert("RGBA"), thresh=42)
    alpha = keyed.getchannel("A")
    opaque = sum(1 for p in alpha.getdata() if p > 32)
    if opaque > 0.92 * alpha.size[0] * alpha.size[1]:
        try:
            from rembg import remove

            keyed = remove(im.convert("RGBA"))
            if not isinstance(keyed, Image.Image):
                keyed = Image.open(io.BytesIO(keyed)).convert("RGBA")
        except Exception:
            log.exception("rembg unavailable — using white-key only")
    a = keyed.getchannel("A").filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.15))
    keyed.putalpha(a)
    return keyed


@bp.route("/studios/trading-cards/cutout", methods=["POST"])
@login_required
def cutout():
    import app as app_mod
    import base64

    data = request.get_json(silent=True) or {}
    src = (data.get("image") or data.get("url") or "").strip()
    f = request.files.get("file")
    im = None
    if f and getattr(f, "filename", None):
        im = Image.open(io.BytesIO(f.read()))
    elif src.startswith("data:"):
        raw = base64.b64decode(src.split(",", 1)[1])
        im = Image.open(io.BytesIO(raw))
    elif src:
        r = requests.get(src, timeout=30)
        r.raise_for_status()
        im = Image.open(io.BytesIO(r.content))
    if im is None:
        return jsonify({"ok": False, "error": "Need a character still."}), 400
    cut = _cutout_rgba(im)
    buf = io.BytesIO()
    cut.save(buf, "PNG")
    png = buf.getvalue()
    try:
        url = app_mod._persist_image_bytes(png, ext="png", content_type="image/png")
    except Exception:
        url = "data:image/png;base64," + base64.b64encode(png).decode("ascii")
    return jsonify({"ok": True, "url": url})


@bp.route("/studios/trading-cards/from-upload", methods=["POST"])
@login_required
def from_upload():
    """Run an upload through Characters (3D animated, white studio) then return the job."""
    import app as app_mod
    from credit_wallet import character_generate_cost, credit_balance
    from studio_enqueue import enqueue

    app_mod.reset_daily_if_needed(current_user.id)
    res = (
        app_mod.supabase.table("users")
        .select("picture_credits,video_credits,images_today,is_admin")
        .eq("id", current_user.id)
        .single()
        .execute()
    )
    u = res.data or {}
    f = request.files.get("file") or request.files.get("image")
    src = (request.form.get("image_url") or "").strip()
    if f and getattr(f, "filename", None):
        raw = f.read()
        ext, ct = "png", f.mimetype or "image/png"
        if "jpeg" in ct or (f.filename or "").lower().endswith((".jpg", ".jpeg")):
            ext, ct = "jpg", "image/jpeg"
        src = app_mod._persist_image_bytes(raw, ext=ext, content_type=ct)
    if not src:
        return jsonify({"ok": False, "error": "Upload a photo first."}), 400
    cost = character_generate_cost(1, super_accuracy=False)
    bal = credit_balance(u)
    if not current_user.is_admin and bal < cost:
        return jsonify({"ok": False, "error": f"Needs {cost} credits — you have {bal}.", "needed": cost}), 402
    payload = {
        "source_image": src,
        "source_images": [src],
        "description": (
            "full-body standing front view, 3D animated character, "
            "solid pure white studio background, mature adult, same identity as the reference"
        ),
        "name": (request.form.get("name") or "")[:80],
        "gender": (request.form.get("gender") or "").strip(),
        "is_admin": bool(current_user.is_admin),
        "super_accuracy": False,
        "cost": cost,
        "ref_count": 1,
    }
    job_id = enqueue(app_mod.studio_jobs, int(current_user.id), "character_one", payload)
    return jsonify({"ok": True, "job_id": job_id, "async": True, "kind": "character_one", "cost": cost})


@bp.route("/studios/trading-cards/forge", methods=["POST"])
@login_required
def forge():
    data = request.get_json(silent=True) or {}
    prompt = (data.get("prompt") or "").strip()
    role = data.get("role") if data.get("role") in STAT_KEYS else "men"
    theme = (data.get("theme") or "H")[:1]
    rarity = data.get("rarity") if data.get("rarity") in ("R", "S", "G") else "R"
    name = (data.get("name") or "").strip()[:28]
    number = int(data.get("number") or 0)
    ref = data.get("referenceImage")
    restyle = bool(data.get("restyle")) and bool(ref)
    if len(prompt) < 3 and not ref:
        return jsonify({"ok": False, "error": "Give the press a prompt or a portrait."}), 400
    spec = _write_plate_spec(prompt, role, theme, rarity, name)
    spec["number"] = number
    art_data_url = None
    art_error = None
    try:
        art_data_url = _imagine_portrait(spec.get("artPrompt") or prompt, ref if restyle else None)
    except Exception as exc:
        art_error = f"Portrait press failed ({exc}). Plate still stamped."
    return jsonify({"ok": True, "spec": spec, "artDataUrl": art_data_url, "artError": art_error})


@bp.route("/studios/trading-cards/save", methods=["POST"])
@login_required
def save():
    import app as app_mod

    data = request.get_json(silent=True) or {}
    card = data.get("card") or {}
    if not card.get("name") or not (card.get("artUrl") or card.get("art_url")):
        return jsonify({"ok": False, "error": "Name it and drop a character first."}), 400
    card["id"] = card.get("id") or str(uuid.uuid4())
    card["serial"] = serial_of(card)
    try:
        app_mod.supabase.table("characters").update({
            "card_serial": card["serial"],
            "card_rarity": card.get("rarity") or "R",
            "card_theme": card.get("theme") or "H",
            "card_number": int(card.get("number") or 0),
            "card_stats": card.get("stats"),
            "card_abilities": card.get("abilities"),
            "card_art_url": card.get("artUrl"),
            "card_tagline": card.get("tagline") or "",
        }).eq("id", card.get("character_id") or card.get("char_id") or 0).eq(
            "user_id", current_user.id
        ).execute()
    except Exception:
        log.exception("card save columns missing — plate still returned")
    return jsonify({"ok": True, "card": card})


@bp.route("/studios/trading-cards/roster", methods=["GET"])
@login_required
def roster():
    """Characters from the builder: the same Supabase rows the Library lists.

    Only select columns that exist on `characters` (no card_* columns yet),
    or the whole query fails and the roster comes back empty.
    """
    import app as app_mod

    try:
        cres = (
            app_mod.supabase.table("characters")
            .select("id,name,gender,images,primary_image_url")
            .eq("user_id", current_user.id)
            .order("created_at", desc=True)
            .limit(40)
            .execute()
        )
        rows = cres.data or []
    except Exception:
        log.exception("card studio roster query failed")
        rows = []
    cards = []
    for c in rows:
        primary = (c.get("primary_image_url") or "").strip()
        if not primary:
            shots, _versions, _active = app_mod._split_images_field(c.get("images"))
            primary = shots[0] if shots else ""
        if not primary:
            continue
        cards.append({
            "id": c.get("id"),
            "name": c.get("name") or "Unnamed",
            "gender": c.get("gender"),
            "primary_image_url": primary,
        })
    return jsonify({"ok": True, "cards": cards})


def init_app(flask_app) -> None:
    if bp.name not in getattr(flask_app, "blueprints", {}):
        flask_app.register_blueprint(bp)
