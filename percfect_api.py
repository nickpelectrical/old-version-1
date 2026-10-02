"""
Percfect API v1: key generator + protected character endpoint.

Endpoints
  Account (logged-in website user):
    POST   /account/api-keys          -> create a key (full key shown ONCE)
    GET    /account/api-keys          -> list keys (prefix only)
    DELETE /account/api-keys/<id>     -> revoke a key
  Public API (Bearer pk_live_... key):
    POST   /api/v1/characters         -> one image in, starts the character job
    GET    /api/v1/characters/<id>    -> status + four shots (+ 360 if asked)
    GET    /api/v1/me                 -> credit balance check

One API job runs the SAME two jobs the Build-a-Character page runs:
  1. character_one  (photo → approved front shot, charges character_generate_cost)
  2. character_pack (front → 360 spin, charges character_pack_credit_cost)
Then four stills are snapped from the spin at 0/90/180/270°. The handlers
charge on success only, so this module never pre-charges; it only checks the
balance up front and refunds the front shot if the pack step fails.
Nothing here touches the character prompt or credit pricing.
"""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from functools import wraps
from io import BytesIO

from flask import Blueprint, g, jsonify, request
from flask_login import current_user

api_bp = Blueprint("percfect_api", __name__)

KEY_PREFIX = "pk_live_"
MAX_KEYS_PER_USER = 5
MAX_ACTIVE_JOBS = 3
MAX_UPLOAD_BYTES = 15 * 1024 * 1024
ALLOWED_TYPES = {"image/png", "image/jpeg", "image/webp"}
STALE_STAGE_SECONDS = 5 * 60

# Frames snapped from the 360 spin, in spin order. Snapping 5 evenly spaced
# frames of one full turn gives 0°, 90°, 180°, 270°, 360°; we keep the first 4.
# Which side shows at 90° depends on the spin direction — if a test shows the
# sides mirrored, swap "left" and "right" here (Tripo needs front, left, back, right).
SPIN_FRAME_VIEWS = ("front", "left", "back", "right")


def _app():
    import app as app_module
    return app_module


def db():
    return _app().supabase


def _user_row(user_id, cols="picture_credits,video_credits,is_admin"):
    res = db().table("users").select(cols).eq("id", user_id).limit(1).execute()
    return (res.data or [None])[0] or {}


def get_balance(user_id) -> int:
    from credit_wallet import credit_balance
    return credit_balance(_user_row(user_id))


def credits_for_character() -> int:
    """Front shot (1 photo) + full pack — both read from the live pricing code."""
    from credit_wallet import character_generate_cost
    return int(character_generate_cost(1)) + int(_app().character_pack_credit_cost())


# ===================== helpers =====================

def _hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def _now():
    return datetime.now(timezone.utc).isoformat()


def _err(msg, code):
    return jsonify({"error": msg}), code


def _site_uid():
    if current_user and current_user.is_authenticated:
        return int(current_user.id)
    return None


# ---------------------------- key generator ----------------------------

@api_bp.post("/account/api-keys")
def create_key():
    uid = _site_uid()
    if not uid:
        return _err("login required", 401)
    if not request.is_json:
        return _err("send JSON", 400)

    active = (db().table("api_keys").select("id")
              .eq("user_id", uid).is_("revoked_at", "null").execute().data)
    if len(active) >= MAX_KEYS_PER_USER:
        return _err(f"max {MAX_KEYS_PER_USER} active keys, revoke one first", 400)

    raw = KEY_PREFIX + secrets.token_urlsafe(32)
    name = str((request.get_json(silent=True) or {}).get("name") or "default").strip()[:40] or "default"
    row = db().table("api_keys").insert({
        "user_id": uid,
        "name": name,
        "key_prefix": raw[:14],
        "key_hash": _hash(raw),
    }).execute().data[0]

    # The only time the full key is ever returned.
    return jsonify({"id": row["id"], "name": name, "key": raw,
                    "key_prefix": raw[:14],
                    "note": "Copy this now. It will not be shown again."}), 201


@api_bp.get("/account/api-keys")
def list_keys():
    uid = _site_uid()
    if not uid:
        return _err("login required", 401)
    rows = (db().table("api_keys")
            .select("id,name,key_prefix,created_at,last_used_at,revoked_at")
            .eq("user_id", uid).order("created_at", desc=True).execute().data)
    return jsonify({"keys": rows, "character_credits": credits_for_character()})


@api_bp.delete("/account/api-keys/<key_id>")
def revoke_key(key_id):
    uid = _site_uid()
    if not uid:
        return _err("login required", 401)
    db().table("api_keys").update({"revoked_at": _now()}) \
        .eq("id", key_id).eq("user_id", uid).is_("revoked_at", "null").execute()
    return jsonify({"revoked": key_id})


# ---------------------------- key check ----------------------------

def require_api_key(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.headers.get("Authorization", "")
        if not auth.startswith("Bearer " + KEY_PREFIX):
            return _err("missing or malformed API key", 401)
        raw = auth.split(" ", 1)[1].strip()
        rows = (db().table("api_keys").select("id,user_id,revoked_at")
                .eq("key_hash", _hash(raw)).limit(1).execute().data)
        if not rows or rows[0]["revoked_at"]:
            return _err("invalid or revoked API key", 401)
        g.api_key_id = rows[0]["id"]
        g.api_user_id = int(rows[0]["user_id"])
        try:
            db().table("api_keys").update({"last_used_at": _now()}) \
                .eq("id", g.api_key_id).execute()
        except Exception:
            pass
        return fn(*args, **kwargs)
    return wrapper


# ---------------------------- pipeline stages ----------------------------

def _to_jpeg(data: bytes) -> bytes:
    """Validate the upload is a real image and normalize it (WEBP → JPEG for xAI)."""
    from PIL import Image, ImageOps

    im = Image.open(BytesIO(data))
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "L"):
        bg = Image.new("RGB", im.size, (255, 255, 255))
        rgba = im.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        im = bg
    out = BytesIO()
    im.convert("RGB").save(out, format="JPEG", quality=92)
    return out.getvalue()


def _start_front(user_id, is_admin, image_url) -> str:
    """Same payload the Build-a-Character 'Generate' button sends (one ref photo)."""
    from credit_wallet import character_generate_cost
    from studio_enqueue import enqueue

    a = _app()
    payload = {
        "source_image": image_url,
        "source_images": [image_url],
        "description": "",
        "gender": "",
        "is_admin": is_admin,
        "super_accuracy": False,
        "cost": character_generate_cost(1),
        "ref_count": 1,
        "seed_image_url": "",
        "search_query": "",
        "source_page_image": "",
    }
    return enqueue(a.studio_jobs, user_id, "character_one", payload)


def _start_pack(user_id, is_admin, front_url, prompt) -> str:
    """Same payload the character page's pack step sends after approve."""
    from studio_enqueue import enqueue

    a = _app()
    payload = {
        "primary_image_url": front_url,
        "prompt": prompt or "",
        "gender": "",
        "name": "API Character",
        "source_mode": "upload",
        "is_admin": is_admin,
        "pack_cost": a.character_pack_credit_cost(),
    }
    return enqueue(a.studio_jobs, user_id, "character_pack", payload)


def _snap_views(spin_url, front_url, fallback_images):
    """Four stills at 0/90/180/270° from the spin; front = the approved front shot."""
    from studio_task_handlers import _snapshot_angles_from_spin_video

    try:
        frames = _snapshot_angles_from_spin_video(_app(), spin_url, n=5)[:4]
    except Exception as e:
        _app().app.logger.warning("api angle snapshot failed: %s", e)
        frames = list(fallback_images or [])[:4]
    while len(frames) < 4:
        frames.append(front_url)
    views = dict(zip(SPIN_FRAME_VIEWS, frames))
    views["front"] = front_url or views["front"]
    return views


def _claim(job_id, from_stage, update) -> bool:
    """Move a job to its next stage only if no other poll already did (poll-safe)."""
    update = {**update, "updated_at": _now()}
    res = (db().table("api_jobs").update(update)
           .eq("id", job_id).eq("stage", from_stage).execute())
    return bool(res.data)


def _fail(job, msg):
    """Mark failed once; refund the front shot if it was charged."""
    if not _claim(job["id"], job["stage"], {"status": "failed", "stage": "done", "error": msg}):
        return
    if int(job.get("front_charged") or 0) > 0:
        try:
            _app()._grant_credits(job["user_id"], int(job["front_charged"]))
        except Exception as e:
            _app().app.logger.error("api refund failed job=%s: %s", job["id"], e)
    job.update({"status": "failed", "stage": "done", "error": msg})


def _is_stale(job) -> bool:
    try:
        t = datetime.fromisoformat(str(job.get("updated_at")).replace("Z", "+00:00"))
    except Exception:
        return False
    return datetime.now(timezone.utc) - t > timedelta(seconds=STALE_STAGE_SECONDS)


def _advance(job):
    """Poll the current internal job and move the API job forward one step."""
    a = _app()
    uid = int(job["user_id"])
    stage = job["stage"]

    if stage in ("pack_starting", "angles"):
        if _is_stale(job):  # a poll died mid-step — let the next poll redo it
            back = "front" if stage == "pack_starting" else "pack"
            _claim(job["id"], stage, {"stage": back})
        return

    live = a.studio_jobs.status(job["internal_job_id"], uid) or {}
    st = live.get("status")
    if st == "failed" or live.get("error"):
        _fail(job, live.get("error") or "generation failed")
        return
    if st != "done":
        if job["status"] != "running" and st == "processing":
            _claim(job["id"], stage, {"status": "running"})
            job["status"] = "running"
        return

    if stage == "front":
        front_url = live.get("url")
        if not front_url:
            _fail(job, "no front shot was returned")
            return
        is_admin = bool(_user_row(uid).get("is_admin"))
        # handler reports "charged" even for admins, who are never charged
        charged = 0 if is_admin else int(live.get("charged") or 0)
        if not _claim(job["id"], "front", {"stage": "pack_starting", "status": "running",
                                           "front_url": front_url,
                                           "front_charged": charged}):
            return
        job.update({"front_url": front_url, "front_charged": charged,
                    "stage": "pack_starting"})
        try:
            pack_id = _start_pack(uid, is_admin, front_url, live.get("prompt"))
        except Exception as e:
            _fail(job, f"could not start the 360 step: {e}")
            return
        _claim(job["id"], "pack_starting", {"stage": "pack", "internal_job_id": pack_id})
        job.update({"stage": "pack", "internal_job_id": pack_id})
        return

    if stage == "pack":
        spin = live.get("spin_video_url") or live.get("url")
        if not spin:
            _fail(job, "no 360 spin was returned")
            return
        if not _claim(job["id"], "pack", {"stage": "angles"}):
            return
        views = _snap_views(spin, job.get("front_url"), live.get("images"))
        if job.get("include_360"):
            views["spin_360"] = spin
        _claim(job["id"], "angles", {"stage": "done", "status": "success", "outputs": views})
        job.update({"stage": "done", "status": "success", "outputs": views})


# ---------------------------- public API ----------------------------

@api_bp.get("/api/v1/me")
@require_api_key
def me():
    return jsonify({"credits": get_balance(g.api_user_id),
                    "character_credits": credits_for_character()})


@api_bp.post("/api/v1/characters")
@require_api_key
def create_character():
    f = request.files.get("image")
    if not f:
        return _err("send one image as multipart field 'image'", 400)
    if f.mimetype not in ALLOWED_TYPES:
        return _err("image must be PNG, JPEG, or WEBP", 400)
    data = f.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        return _err("image too large (15 MB max)", 413)
    try:
        data = _to_jpeg(data)
    except Exception:
        return _err("could not read that image", 400)

    include_360 = request.form.get("include_360", "false").lower() == "true"
    uid = g.api_user_id
    row = _user_row(uid)
    is_admin = bool(row.get("is_admin"))
    cost = credits_for_character()

    active = (db().table("api_jobs").select("id").eq("user_id", uid)
              .neq("stage", "done").execute().data)
    if len(active) >= MAX_ACTIVE_JOBS:
        return _err(f"max {MAX_ACTIVE_JOBS} characters building at once, wait for one to finish", 429)
    if not is_admin:
        from credit_wallet import credit_balance
        need = cost * (len(active) + 1)  # cover jobs already building too
        if credit_balance(row) < need:
            return _err(f"not enough credits (needs {need})", 402)

    a = _app()
    try:
        image_url = a._persist_image_bytes(data, ext="jpg", content_type="image/jpeg")
        internal_id = _start_front(uid, is_admin, image_url)
    except Exception as e:
        a.app.logger.error("api character start failed: %s", e)
        return _err("could not start the character, you were not charged", 500)

    job = db().table("api_jobs").insert({
        "user_id": uid,
        "api_key_id": g.api_key_id,
        "status": "queued",
        "stage": "front",
        "include_360": include_360,
        "internal_job_id": internal_id,
        "credits_charged": 0 if is_admin else cost,
    }).execute().data[0]

    return jsonify({"job_id": job["id"], "status": "queued",
                    "credits_charged": job["credits_charged"]}), 202


@api_bp.get("/api/v1/characters/<job_id>")
@require_api_key
def get_character(job_id):
    try:
        rows = (db().table("api_jobs").select("*").eq("id", job_id)
                .eq("user_id", g.api_user_id).limit(1).execute().data)
    except Exception:
        rows = []
    if not rows:
        return _err("job not found", 404)
    job = rows[0]

    if job["stage"] != "done":
        try:
            _advance(job)
        except Exception as e:
            _app().app.logger.error("api advance failed job=%s: %s", job_id, e)

    status = job["status"] if job["status"] in ("success", "failed") else (
        "running" if job["status"] == "running" or job["stage"] != "front" else "queued")
    return jsonify({"job_id": job_id, "status": status,
                    "outputs": job.get("outputs") if status == "success" else None,
                    "error": job.get("error")})
