"""Percfect Comics — backend comic book generator (percfectai.com/comics).

Implements the Perfect Comics handoff: styled multi-page comics whose faces,
outfits, palette and line weight hold from page one to the last page.

Consistency system (handoff section 4): page one gets style + characters + plot +
opening beat. Every later page gets the same stack plus the rendered previous page
as a visual anchor, and is told to draw ONLY the new beat.

The handoff's maintenance rule ("every four pages discard the oldest page
reference") is expressed here as PAGE_HISTORY: the number of rendered pages
carried as references. At 1 it reduces to "sheets + page N-1", which is what the
rest of the spec describes and what keeps faces sharpest; raising it re-enables
carrying more history, with the oldest dropped first.

Reference budget: generate_image_xai truncates to MAX_REFERENCE_PHOTOS (3), and the
handoff's own prompt text assumes two references — "reference image one is the
character sheet, reference image two is page N-1". So each character's angles are
composited into ONE labelled sheet, and multi-character casts share a single sheet
image. Labels are what stop the model guessing names wrong (section 3).
"""

from __future__ import annotations

import json
import logging
import os
from io import BytesIO
from typing import Any, Dict, List, Optional

import requests
from flask import Blueprint, jsonify, render_template, request
from flask_login import current_user, login_required
from PIL import Image, ImageDraw, ImageFont

log = logging.getLogger(__name__)

bp = Blueprint("percfect_comics", __name__)


# ── Spec constants ───────────────────────────────────────────────────────────

# Handoff section 7. Value is what goes into the prompt, label is what the UI shows.
COMIC_STYLES: List[Dict[str, str]] = [
    {"id": "2d", "label": "2D graphics", "prompt": "clean 2D graphic illustration"},
    {"id": "3d", "label": "3D graphics", "prompt": "polished 3D rendered graphics"},
    {"id": "anime", "label": "Anime", "prompt": "anime illustration"},
    {"id": "adult_anime", "label": "Adult anime", "prompt": "mature adult anime illustration"},
    {"id": "realistic", "label": "Realistic", "prompt": "photorealistic rendering"},
    {"id": "gta5", "label": "GTA 5", "prompt": "GTA 5 cover art style, bold vector-like shading"},
    {"id": "watercolor", "label": "Watercolor", "prompt": "soft watercolor painting"},
    {"id": "noir", "label": "Noir / B&W", "prompt": "high-contrast black and white noir ink"},
    {"id": "pixel", "label": "Pixel art", "prompt": "detailed pixel art"},
    {"id": "classic", "label": "Classic comic book", "prompt": "classic American comic book art, bold inks and halftone"},
    {"id": "cartoon", "label": "Cartoon / cel-shaded", "prompt": "cel-shaded cartoon"},
    {"id": "oil", "label": "Oil painting", "prompt": "rich oil painting"},
    {"id": "cyberpunk", "label": "Cyberpunk neon", "prompt": "cyberpunk neon-lit illustration"},
    {"id": "retro90s", "label": "Retro 90s comic", "prompt": "retro 1990s comic book art"},
    {"id": "sketch", "label": "Sketch / pencil", "prompt": "graphite pencil sketch"},
]
_STYLE_BY_ID = {s["id"]: s for s in COMIC_STYLES}

# Handoff section 3: three to five characters on a page, past that faces blend.
MIN_CHARACTERS = 1
MAX_CHARACTERS = 5
# Section 6: stacked by default up to three, auto-switch to separate at four-plus.
STACKED_CHARACTER_LIMIT = 3

MAX_PAGES = 20
# Section 8: bundle the price, do not meter page-by-page in the UI.
PAGE_BUNDLES = [1, 6, 20]

# How many rendered pages ride along as references. See module docstring.
PAGE_HISTORY = 1

# Section 8 pricing mapped onto the site wallet (1 image credit = 10c).
# Stacked is one output image per page; separate is one per character.
STACKED_PAGE_CREDITS = 1

# A comic page is portrait.
COMIC_ASPECT = "2:3"

# Section 9: no lettering in v1.
NO_LETTERING = (
    "No speech balloons, no captions, no lettering, no text of any kind anywhere in the image."
)


def page_cost(n_characters: int, render_mode: str) -> int:
    """Credits for one page. Separate mode renders one image per character."""
    if render_mode == "separate":
        return max(1, int(n_characters))
    return STACKED_PAGE_CREDITS


def resolve_render_mode(n_characters: int, sharp_faces: bool) -> str:
    """Section 6: stacked to three characters, separate at four-plus or on request."""
    if sharp_faces or n_characters > STACKED_CHARACTER_LIMIT:
        return "separate"
    return "stacked"


# ── xAI text model (beat planning, suggestions, prompt-bar assist) ────────────

def _text_key() -> str:
    # Chat silo only. Never fall through to the image pool (XAI_API_KEY / xai_keys).
    for env in (
        "XAI_COMIC_WRITER_API_KEY",
        "XAI_CARD_WRITER_API_KEY",
        "XAI_CHARACTER_CHAT_API_KEY",
        "XAI_BRIDGE_API_KEY",
    ):
        k = (os.getenv(env) or "").strip()
        if k and "," not in k:
            return k
    return ""


def _xai_text(system: str, user: str, *, max_tokens: int = 900, json_mode: bool = True) -> str:
    key = _text_key()
    if not key:
        raise RuntimeError("No xAI API key available for the comic writer.")
    body: Dict[str, Any] = {
        "model": os.getenv("XAI_COMIC_WRITER_MODEL") or "grok-3",
        "temperature": 0.85,
        "max_tokens": max_tokens,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    r = requests.post(
        "https://api.x.ai/v1/chat/completions",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        json=body,
        timeout=60,
    )
    r.raise_for_status()
    return (((r.json().get("choices") or [{}])[0].get("message") or {}).get("content")) or ""


def _coerce_ids(ids: List[str]) -> list:
    """characters.id is numeric; a digit string will not match it in a query."""
    return [int(x) if str(x).isdigit() else x for x in ids]


def _json_block(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return {}
    try:
        return json.loads(text[start : end + 1])
    except Exception:
        return {}


def plan_beats(
    *,
    style_label: str,
    names: List[str],
    plot: str,
    start_beat: str,
    end_beat: str,
    page_count: int,
) -> List[str]:
    """One beat per page. Section 9: if plot is blank, invent the story first."""
    cast = ", ".join(names) or "the cast"
    system = (
        "You are the story planner for a comic book generator. Return ONLY JSON: "
        '{"title": string, "beats": [string, ...]}. '
        f"beats must contain EXACTLY {page_count} entries, one per comic page, in order. "
        "Each beat is a single sentence describing only what is visibly happening on that "
        "page — action, place, who is present, mood. No dialogue, no page numbers, no prose. "
        "The beats must form one continuous story with a clear beginning, middle and end."
    )
    user = (
        f"Art style: {style_label}\n"
        f"Characters: {cast}\n"
        f"Plot: {plot.strip() or '(none given — invent a coherent story for this cast)'}\n"
        f"Opening beat: {start_beat.strip() or '(choose one)'}\n"
        f"Closing beat: {end_beat.strip() or '(choose one)'}\n"
        f"Pages: {page_count}"
    )
    data = _json_block(_xai_text(system, user, max_tokens=1600))
    beats = [str(b).strip() for b in (data.get("beats") or []) if str(b).strip()]
    title = str(data.get("title") or "").strip()[:120]

    # The model occasionally returns the wrong count; pad or trim rather than fail a
    # paid build over it.
    if not beats:
        beats = [plot.strip() or "The story continues."] * page_count
    while len(beats) < page_count:
        beats.append(beats[-1])
    beats = beats[:page_count]
    if start_beat.strip():
        beats[0] = start_beat.strip()
    if end_beat.strip():
        beats[-1] = end_beat.strip()
    return [title] + beats  # caller pops the title off the front


# ── Character sheets (handoff section 3) ─────────────────────────────────────

def _font(size: int) -> Any:
    for path in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()


def _sheet_angles(char: dict) -> List[str]:
    """Three stored angles, front first, back kept.

    Build a Character stores [front, left, right, back]. Section 3 calls out the back
    view as the angle that saves identity when a character turns mid-panel, so the
    three we carry are front, one side, and back.
    """
    import app as app_module

    images, _versions, _active = app_module._split_images_field(char.get("images"))
    primary = char.get("primary_image_url") or ""
    if not images:
        return [primary] if primary else []
    front = images[0] if len(images) > 0 else primary
    side = images[1] if len(images) > 1 else ""
    back = images[3] if len(images) > 3 else (images[2] if len(images) > 2 else "")
    return [u for u in (front, side, back) if u]


def build_character_sheet(chars: List[dict]) -> str:
    """Composite each character's angles into one labelled reference sheet.

    One row per character, name printed beside the row. Returns a persisted absolute
    URL — it is fed back to xAI on every page, so it must be public and permanent.
    """
    import app as app_module

    row_h = 320
    label_w = 150
    gap = 16
    pad = 16

    rows: List[Dict[str, Any]] = []
    for c in chars:
        frames = []
        for url in _sheet_angles(c):
            try:
                im = app_module._load_image_any(url)
            except Exception as e:
                log.warning("comic sheet: angle load failed for %s: %s", c.get("id"), e)
                continue
            w = max(1, int(im.width * row_h / im.height))
            frames.append(im.resize((w, row_h)))
        if frames:
            rows.append({"name": (c.get("name") or "Character")[:24], "frames": frames})

    if not rows:
        raise ValueError("None of the selected characters have usable reference images.")

    body_w = max(sum(f.width for f in r["frames"]) + gap * (len(r["frames"]) - 1) for r in rows)
    total_w = pad * 2 + label_w + body_w
    total_h = pad * 2 + row_h * len(rows) + gap * (len(rows) - 1)

    canvas = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    font = _font(30)

    y = pad
    for r in rows:
        draw.text((pad, y + row_h // 2 - 18), r["name"], fill=(15, 15, 20), font=font)
        x = pad + label_w
        for f in r["frames"]:
            canvas.paste(f, (x, y))
            x += f.width + gap
        y += row_h + gap

    buf = BytesIO()
    canvas.save(buf, format="PNG")
    return app_module._persist_image_bytes(buf.getvalue(), ext="png", content_type="image/png")


# ── Prompts (handoff section 5 — backend only, never shown to users) ──────────

def _phrase(text: str) -> str:
    """Trim trailing punctuation so interpolated fields don't double up periods."""
    return (text or "").strip().rstrip(".").strip()


def page_one_prompt(*, style_prompt: str, names: List[str], plot: str, beat: str) -> str:
    plot, beat = _phrase(plot), _phrase(beat)
    return (
        f"Generate comic page one. Style: {style_prompt}. "
        f"Characters: {', '.join(names)}. Plot: {plot}. "
        f"Show the opening beat — {beat} — establish the world, introduce the characters, "
        "set the tone. Keep character faces, hair, clothing and proportions consistent with "
        "the provided reference images. Clean panel layout, readable composition, high detail. "
        f"{NO_LETTERING}"
    )


def page_n_prompt(*, n: int, style_prompt: str, names: List[str], plot: str, beat: str) -> str:
    plot, beat = _phrase(plot), _phrase(beat)
    return (
        f"Generate comic page {n}. Style: {style_prompt}. "
        f"Characters: {', '.join(names)}. Plot: {plot}. "
        f"Show beat {n} of the story: {beat}. "
        "Reference image one is the character sheet — match faces, hair, outfits and body "
        f"types exactly, no drift. Reference image two is page {n - 1} — match its colour "
        "palette, line weight, lighting and art style so the pages feel continuous. "
        f"Do not redraw page {n - 1}; draw only the new beat. Clean panels, readable flow. "
        f"{NO_LETTERING}"
    )


def solo_panel_prompt(*, n: int, style_prompt: str, name: str, plot: str, beat: str) -> str:
    """Separate mode (section 6): one character's panel, composited afterwards."""
    plot, beat = _phrase(plot), _phrase(beat)
    lead = "Generate comic panel art" if n == 1 else f"Generate comic panel art for page {n}"
    tail = (
        "Reference image one is the character sheet — match the face, hair, outfit and body "
        "type exactly, no drift."
    )
    if n > 1:
        tail += (
            f" Reference image two is page {n - 1} — match its colour palette, line weight, "
            f"lighting and art style. Do not redraw page {n - 1}; draw only the new beat."
        )
    return (
        f"{lead}. Style: {style_prompt}. Character: {name}. Plot: {plot}. "
        f"Show only {name} in this beat: {beat}. Single character, full body, clean composition. "
        f"{tail} {NO_LETTERING}"
    )


# ── Generation engine ────────────────────────────────────────────────────────

def _page_references(sheet_url: str, rendered: List[str]) -> List[str]:
    """Sheet first, then the most recent rendered pages (oldest dropped first)."""
    history = [u for u in rendered[-PAGE_HISTORY:] if u] if PAGE_HISTORY > 0 else []
    return [sheet_url] + history


def _render_stacked(
    *, n: int, style_prompt: str, names: List[str], plot: str, beat: str, refs: List[str]
) -> str:
    import app as app_module

    prompt = (
        page_one_prompt(style_prompt=style_prompt, names=names, plot=plot, beat=beat)
        if n == 1
        else page_n_prompt(n=n, style_prompt=style_prompt, names=names, plot=plot, beat=beat)
    )
    res = app_module.generate_image_xai(
        prompt, image_urls=refs, aspect_ratio=COMIC_ASPECT, force_aspect=True
    )
    data = (res or {}).get("data") or []
    if not data or not data[0].get("url"):
        raise RuntimeError(f"Page {n} generation returned no image.")
    return data[0]["url"]


def _render_separate(
    *, n: int, style_prompt: str, names: List[str], plot: str, beat: str, refs: List[str]
) -> str:
    """One call per character, then composite into a single page."""
    import app as app_module

    panels: List[str] = []
    for name in names:
        prompt = solo_panel_prompt(n=n, style_prompt=style_prompt, name=name, plot=plot, beat=beat)
        res = app_module.generate_image_xai(
            prompt, image_urls=refs, aspect_ratio=COMIC_ASPECT, force_aspect=True
        )
        data = (res or {}).get("data") or []
        if data and data[0].get("url"):
            panels.append(data[0]["url"])
    if not panels:
        raise RuntimeError(f"Page {n} generation returned no panels.")
    if len(panels) == 1:
        return panels[0]
    return app_module.composite_characters(panels)


# Live Supabase table is comic_issues (20260917). The 20260916 `comics` table was dropped.
COMIC_TABLE = "comic_issues"
_STATUS_TO_DB = {
    "pending": "draft",
    "processing": "generating",
    "done": "complete",
    "failed": "error",
}
_STATUS_FROM_DB = {v: k for k, v in _STATUS_TO_DB.items()}
_STATUS_FROM_DB.update({"draft": "pending", "generating": "processing", "complete": "done", "error": "failed"})


def _coerce_issue_row(row: Dict[str, Any]) -> Dict[str, Any]:
    """Map comic_issues columns onto the generator's comic dict."""
    if not row:
        return {}
    chars = row.get("characters") or []
    ids: List[str] = []
    for c in chars:
        if isinstance(c, dict) and c.get("id"):
            ids.append(str(c["id"]))
        elif c:
            ids.append(str(c))
    beats = row.get("beats")
    if not isinstance(beats, list):
        raw = row.get("summary") or ""
        try:
            parsed = json.loads(raw) if isinstance(raw, str) and raw.startswith("[") else []
            beats = parsed if isinstance(parsed, list) else []
        except Exception:
            beats = []
    status = str(row.get("status") or "")
    return {
        "id": row.get("id"),
        "user_id": row.get("user_id"),
        "title": row.get("title"),
        "style": row.get("style_id") or row.get("style"),
        "plot": row.get("synopsis") or row.get("plot") or "",
        "start_beat": row.get("beginning") or row.get("start_beat") or "",
        "end_beat": row.get("ending") or row.get("end_beat") or "",
        "page_count": row.get("page_count"),
        "character_ids": ids or row.get("character_ids") or [],
        "render_mode": row.get("step") or row.get("render_mode") or "stacked",
        "status": _STATUS_FROM_DB.get(status, status),
        "beats": beats,
        "sheets": (
            [{"sheet_url": row["sheet_url"]}]
            if row.get("sheet_url")
            else (row.get("sheets") or [])
        ),
        "pages": row.get("pages") or [],
        "error": row.get("error"),
        "created_at": row.get("created_at"),
    }


def _issue_patch(patch: Dict[str, Any]) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    if "title" in patch:
        out["title"] = patch["title"]
    if "style" in patch:
        out["style_id"] = patch["style"]
    if "plot" in patch:
        out["synopsis"] = patch["plot"]
    if "start_beat" in patch:
        out["beginning"] = patch["start_beat"]
    if "end_beat" in patch:
        out["ending"] = patch["end_beat"]
    if "page_count" in patch:
        out["page_count"] = patch["page_count"]
    if "character_ids" in patch:
        out["characters"] = [{"id": str(cid)} for cid in (patch["character_ids"] or [])]
    if "render_mode" in patch:
        out["step"] = patch["render_mode"]
    if "status" in patch:
        out["status"] = _STATUS_TO_DB.get(str(patch["status"]), patch["status"])
    if "beats" in patch:
        out["summary"] = json.dumps(patch["beats"])
    if "sheets" in patch:
        sheets = patch["sheets"] or []
        url = ""
        if sheets and isinstance(sheets[0], dict):
            url = str(sheets[0].get("sheet_url") or "")
        if url:
            out["sheet_url"] = url
    if "pages" in patch:
        out["pages"] = patch["pages"]
    if "error" in patch:
        out["error"] = patch["error"]
    return out


def _update_comic(comic_id: str, patch: Dict[str, Any]) -> None:
    import app as app_module

    try:
        app_module.supabase.table(COMIC_TABLE).update(_issue_patch(patch)).eq("id", comic_id).execute()
    except Exception:
        log.exception("comic %s: state update failed", comic_id)


def run_comic_build(user_id: int, payload: dict) -> dict:
    """Render every page in order. Pages land in the comics row as they finish."""
    import app as app_module
    from credit_wallet import credit_balance

    comic_id = payload["comic_id"]
    is_admin = bool(payload.get("is_admin"))

    res = app_module.supabase.table(COMIC_TABLE).select("*").eq("id", comic_id).single().execute()
    comic = _coerce_issue_row(res.data or {})
    if not comic:
        raise RuntimeError("Comic not found.")

    style = _STYLE_BY_ID.get(comic.get("style") or "", COMIC_STYLES[0])
    page_count = int(comic.get("page_count") or 1)
    render_mode = comic.get("render_mode") or "stacked"
    plot = (comic.get("plot") or "").strip()

    char_ids = comic.get("character_ids") or []
    cres = (
        app_module.supabase.table("characters")
        .select("*")
        .eq("user_id", user_id)
        .in_("id", _coerce_ids(char_ids))
        .execute()
    )
    # Keep the user's chosen order, not Supabase's.
    by_id = {str(c.get("id")): c for c in (cres.data or [])}
    chars = [by_id[str(cid)] for cid in char_ids if str(cid) in by_id]
    if not chars:
        raise RuntimeError("None of the selected characters could be loaded.")
    names = [(c.get("name") or "Character") for c in chars]

    _update_comic(comic_id, {"status": "processing"})

    sheet_url = build_character_sheet(chars)
    _update_comic(
        comic_id,
        {
            "sheets": [
                {"character_id": str(c.get("id")), "name": n, "sheet_url": sheet_url}
                for c, n in zip(chars, names)
            ]
        },
    )

    beats = [str(b) for b in (comic.get("beats") or [])]
    if len(beats) < page_count:
        planned = plan_beats(
            style_label=style["label"],
            names=names,
            plot=plot,
            start_beat=comic.get("start_beat") or "",
            end_beat=comic.get("end_beat") or "",
            page_count=page_count,
        )
        title = planned[0]
        beats = planned[1:]
        patch: Dict[str, Any] = {"beats": beats}
        if title and not (comic.get("title") or "").strip():
            patch["title"] = title
        _update_comic(comic_id, patch)

    story = plot or " ".join(beats)[:900]
    per_page = page_cost(len(chars), render_mode)

    rendered: List[str] = []
    pages: List[Dict[str, Any]] = []

    for n in range(1, page_count + 1):
        beat = beats[n - 1]
        refs = _page_references(sheet_url, rendered)

        if not is_admin:
            urow = (
                app_module.supabase.table("users")
                .select("picture_credits,video_credits,images_today")
                .eq("id", user_id)
                .single()
                .execute()
            ).data or {}
            if credit_balance(urow) < per_page:
                _update_comic(
                    comic_id,
                    {
                        "status": "failed",
                        "error": f"Ran out of credits after page {n - 1}.",
                        "pages": pages,
                    },
                )
                raise RuntimeError(
                    f"Ran out of credits after page {n - 1} of {page_count}. "
                    f"Pages already rendered are saved."
                )

        renderer = _render_separate if render_mode == "separate" else _render_stacked
        raw_url = renderer(
            n=n, style_prompt=style["prompt"], names=names, plot=story, beat=beat, refs=refs
        )
        # Section 9: store every page — the next call needs the file and the user
        # will want to re-download the book.
        url = app_module._persist_image(raw_url)

        if not is_admin:
            urow = (
                app_module.supabase.table("users")
                .select("picture_credits,video_credits,images_today")
                .eq("id", user_id)
                .single()
                .execute()
            ).data or {}
            app_module._apply_spend(
                user_id,
                urow,
                per_page,
                {"images_today": int(urow.get("images_today") or 0) + per_page},
            )

        rendered.append(url)
        pages.append({"n": n, "url": url, "beat": beat})
        _update_comic(comic_id, {"pages": pages})

    _update_comic(comic_id, {"status": "done", "pages": pages, "error": None})
    return {"ok": True, "comic_id": comic_id, "pages": pages, "type": "comic"}


def _register_task() -> None:
    from studio_task_handlers import register

    register("comic_build")(run_comic_build)


# ── Routes ───────────────────────────────────────────────────────────────────

@bp.route("/comics")
@bp.route("/comics/")
@bp.route("/studios/comics")
def comics_page():
    import app as app_module

    user_data = None
    characters = []
    comics = []
    if current_user.is_authenticated:
        app_module.reset_daily_if_needed(current_user.id)
        res = (
            app_module.supabase.table("users")
            .select("picture_credits,video_credits,images_today,is_admin")
            .eq("id", current_user.id)
            .single()
            .execute()
        )
        user_data = dict(res.data or {})
        bal = app_module._user_credits(user_data)
        user_data["picture_credits"] = bal
        user_data["video_credits"] = bal
        try:
            cres = (
                app_module.supabase.table("characters")
                .select("*")
                .eq("user_id", current_user.id)
                .order("created_at", desc=True)
                .execute()
            )
            for c in cres.data or []:
                try:
                    characters.append(app_module._serialize_character(c))
                except Exception:
                    log.warning("comics: serialize character %s failed", c.get("id"))
        except Exception:
            log.exception("comics: roster load failed")
        try:
            mres = (
                app_module.supabase.table(COMIC_TABLE)
                .select("id,title,style_id,status,page_count,pages,created_at")
                .eq("user_id", current_user.id)
                .order("created_at", desc=True)
                .limit(30)
                .execute()
            )
            comics = [_coerce_issue_row(r) for r in (mres.data or [])]
        except Exception:
            log.exception("comics: shelf load failed")

    return render_template(
        "percfect_comics.html",
        user=user_data,
        characters=characters,
        comics=comics,
        styles=COMIC_STYLES,
        bundles=PAGE_BUNDLES,
        max_pages=MAX_PAGES,
        max_characters=MAX_CHARACTERS,
        stacked_limit=STACKED_CHARACTER_LIMIT,
        is_admin=bool(current_user.is_authenticated and current_user.is_admin),
    )


@bp.route("/comics/create", methods=["POST"])
@bp.route("/studios/comics/create", methods=["POST"])
@login_required
def comics_create():
    import app as app_module
    from credit_wallet import credit_balance
    from studio_enqueue import async_payload, enqueue

    body = request.get_json(silent=True) or request.form or {}

    style_id = str(body.get("style") or "").strip()
    if style_id not in _STYLE_BY_ID:
        return jsonify({"error": "Pick an art style."}), 400

    raw_ids = body.get("character_ids") or []
    if isinstance(raw_ids, str):
        raw_ids = [x for x in raw_ids.split(",") if x.strip()]
    char_ids = [str(x).strip() for x in raw_ids if str(x).strip()]
    if not (MIN_CHARACTERS <= len(char_ids) <= MAX_CHARACTERS):
        return jsonify({
            "error": f"Pick between {MIN_CHARACTERS} and {MAX_CHARACTERS} characters."
        }), 400

    try:
        page_count = int(body.get("page_count") or 1)
    except (TypeError, ValueError):
        return jsonify({"error": "Page count must be a number."}), 400
    if not (1 <= page_count <= MAX_PAGES):
        return jsonify({"error": f"Page count must be between 1 and {MAX_PAGES}."}), 400

    cres = (
        app_module.supabase.table("characters")
        .select("id")
        .eq("user_id", current_user.id)
        .in_("id", _coerce_ids(char_ids))
        .execute()
    )
    found = {str(c.get("id")) for c in (cres.data or [])}
    missing = [cid for cid in char_ids if cid not in found]
    if missing:
        return jsonify({"error": "Some selected characters could not be found."}), 404

    render_mode = resolve_render_mode(len(char_ids), bool(body.get("sharp_faces")))
    per_page = page_cost(len(char_ids), render_mode)
    total = per_page * page_count

    app_module.reset_daily_if_needed(current_user.id)
    urow = (
        app_module.supabase.table("users")
        .select("picture_credits,video_credits,images_today")
        .eq("id", current_user.id)
        .single()
        .execute()
    ).data or {}
    bal = credit_balance(urow)
    if not current_user.is_admin and bal < total:
        return jsonify({
            "error": f"This book costs {total} credits — you have {bal}.",
            "needed": total,
        }), 402

    row = {
        "user_id": current_user.id,
        "title": (str(body.get("title") or "").strip() or None),
        "style_id": style_id,
        "synopsis": str(body.get("plot") or "").strip(),
        "beginning": str(body.get("start_beat") or "").strip(),
        "ending": str(body.get("end_beat") or "").strip(),
        "page_count": page_count,
        "characters": [{"id": cid} for cid in char_ids],
        "status": "draft",
        "step": render_mode,
        "pages": [],
    }
    try:
        ins = app_module.supabase.table(COMIC_TABLE).insert(row).execute()
        comic_id = str((ins.data or [{}])[0].get("id"))
    except Exception:
        log.exception("comics: insert failed")
        return jsonify({"error": "Could not start the comic. Try again."}), 500

    job_id = enqueue(
        app_module.studio_jobs,
        current_user.id,
        "comic_build",
        {"comic_id": comic_id, "is_admin": bool(current_user.is_admin)},
    )
    return jsonify({
        **async_payload(job_id),
        "comic_id": comic_id,
        "page_count": page_count,
        "render_mode": render_mode,
        "cost": total,
    })


@bp.route("/comics/<comic_id>", methods=["GET"])
@bp.route("/studios/comics/<comic_id>", methods=["GET"])
@login_required
def comics_state(comic_id: str):
    """Poll a build. Pages appear here one at a time as they render."""
    import app as app_module

    try:
        res = (
            app_module.supabase.table(COMIC_TABLE)
            .select("*")
            .eq("id", comic_id)
            .eq("user_id", current_user.id)
            .single()
            .execute()
        )
    except Exception:
        return jsonify({"error": "Comic not found."}), 404
    comic = _coerce_issue_row(res.data or {})
    if not comic:
        return jsonify({"error": "Comic not found."}), 404

    pages = comic.get("pages") or []
    page_count = int(comic.get("page_count") or 1)
    return jsonify({
        "id": comic.get("id"),
        "title": comic.get("title"),
        "style": comic.get("style"),
        "status": comic.get("status"),
        "page_count": page_count,
        "render_mode": comic.get("render_mode"),
        "beats": comic.get("beats") or [],
        "pages": pages,
        "done": len(pages),
        "progress": int(len(pages) * 100 / page_count) if page_count else 0,
        "error": comic.get("error"),
    })


@bp.route("/comics/suggest", methods=["POST"])
@bp.route("/studios/comics/suggest", methods=["POST"])
@login_required
def comics_suggest():
    """Five one-line directions the story could take from here. Text model only."""
    body = request.get_json(silent=True) or {}
    plot = str(body.get("plot") or "").strip()
    beats = [str(b).strip() for b in (body.get("beats") or []) if str(b).strip()]
    names = [str(n).strip() for n in (body.get("names") or []) if str(n).strip()]

    system = (
        "You suggest where a comic story could go next. Return ONLY JSON: "
        '{"suggestions": [string, string, string, string, string]}. '
        "Exactly five. Each is ONE short line — a direction the next page could take, "
        "under 12 words, no numbering, no explanation. They must follow from the story so "
        "far and differ meaningfully from each other."
    )
    user = (
        f"Characters: {', '.join(names) or '(unnamed cast)'}\n"
        f"Plot: {plot or '(none yet)'}\n"
        f"Beats so far: {chr(10).join(beats) or '(none yet)'}"
    )
    try:
        data = _json_block(_xai_text(system, user, max_tokens=400))
    except Exception as e:
        log.warning("comics suggest failed: %s", e)
        return jsonify({"error": "Suggestions are unavailable right now."}), 502

    out = [str(s).strip() for s in (data.get("suggestions") or []) if str(s).strip()][:5]
    if not out:
        return jsonify({"error": "Suggestions are unavailable right now."}), 502
    return jsonify({"suggestions": out})


@bp.route("/comics/assist", methods=["POST"])
@bp.route("/studios/comics/assist", methods=["POST"])
@login_required
def comics_assist():
    """Turn shorthand into a page beat, returned as text for the prompt bar.

    The user stays the author — this never writes to the comic. The frontend drops
    the result into the bar for them to edit or fire.
    """
    body = request.get_json(silent=True) or {}
    ask = str(body.get("message") or "").strip()
    if not ask:
        return jsonify({"error": "Type what you want to change."}), 400
    plot = str(body.get("plot") or "").strip()
    beats = [str(b).strip() for b in (body.get("beats") or []) if str(b).strip()]
    names = [str(n).strip() for n in (body.get("names") or []) if str(n).strip()]

    system = (
        "You write comic page beats for a comic generator. The user types shorthand; "
        "you return the properly written beat they meant. Return ONLY JSON: "
        '{"beat": string, "note": string}. '
        "beat is ONE sentence describing only what is visible on the page — action, place, "
        "who is present, mood. No dialogue, no page numbers. note is at most one short "
        "sentence of advice, or an empty string."
    )
    user = (
        f"Characters: {', '.join(names) or '(unnamed cast)'}\n"
        f"Plot: {plot or '(none yet)'}\n"
        f"Beats so far: {chr(10).join(beats) or '(none yet)'}\n"
        f"User asked: {ask}"
    )
    try:
        data = _json_block(_xai_text(system, user, max_tokens=400))
    except Exception as e:
        log.warning("comics assist failed: %s", e)
        return jsonify({"error": "The assistant is unavailable right now."}), 502

    beat = str(data.get("beat") or "").strip()
    if not beat:
        return jsonify({"error": "The assistant is unavailable right now."}), 502
    return jsonify({"beat": beat, "note": str(data.get("note") or "").strip()})


def init_app(flask_app) -> None:
    if bp.name not in getattr(flask_app, "blueprints", {}):
        flask_app.register_blueprint(bp)
    _register_task()
