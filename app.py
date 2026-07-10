from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, g, session, Response, send_from_directory
from urllib.parse import urlparse
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.middleware.proxy_fix import ProxyFix
from supabase import create_client, Client
from functools import wraps
from contextlib import contextmanager
import os
import re
import json
import random
import threading
import tempfile
import time
from pathlib import Path
import base64
import urllib.parse
import uuid
import datetime
import requests
import stripe
from io import BytesIO
from PIL import Image, ImageOps
from dotenv import load_dotenv

from credit_wallet import (
    CREDIT_PACKAGES,
    IMAGE_CREDIT_COST,
    SUBSCRIPTION_PLANS,
    VIDEO_CREDITS_PER_SECOND,
    add_credits_update,
    attach_stripe_price_ids,
    credit_balance,
    deduct_update,
    image_cost,
    package_line_item,
    subscription_line_item,
    topup_bonus_credits,
    video_cost,
)

from percfect_spin_renderer import (
    default_spin_template_path,
    render_character_spin,
    render_character_spin_from_images,
)

from perchance_princess import (
    PERCHANCE_URL as PRINCESS_PERCHANCE_URL,
    PRINCESSES,
    DEFAULT_COUNT as PRINCESS_DEFAULT_COUNT,
    DEFAULT_SIZE as PRINCESS_DEFAULT_SIZE,
    NEG_PROMPT as PRINCESS_NEG_PROMPT,
    normalize_princess_key,
    PRINCESS_KEYS,
    build_princess_prompts,
    build_princess_prompt,
)

# Let Pillow decode iPhone HEIC/HEIF photos. Safe no-op if the package
# is unavailable for some reason (we still handle JPEG/PNG/WebP natively).
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except Exception:
    pass

load_dotenv()


def _princess_page_enabled() -> bool:
    return os.getenv("PRINCESS_PAGE_ENABLED", "1").strip().lower() in ("1", "true", "yes")


def _character_spin_enabled() -> bool:
    """360° character spin is local-only until the new pipeline is approved."""
    return os.getenv("PERCFECT_CHARACTER_SPIN_ENABLED", "0").strip().lower() in ("1", "true", "yes")


def _character_spin_disabled_response():
    if _character_spin_enabled():
        return None
    return jsonify({
        "error": "360° character spin is being rebuilt locally — not live yet. Your 4 angle shots are still saved.",
        "spin_disabled": True,
    }), 503


def _princess_disabled_response():
    """503 JSON when princess features are turned off (PRINCESS_PAGE_ENABLED=0)."""
    if _princess_page_enabled():
        return None
    return jsonify({"error": "Princess generator is temporarily unavailable."}), 503


app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "percfect-secret-key")
app.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=datetime.timedelta(days=30),
)

# Serve static files reliably under gunicorn
from whitenoise import WhiteNoise
app.wsgi_app = WhiteNoise(app.wsgi_app, root=os.path.join(os.path.dirname(__file__), 'static'), prefix='static')
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

MOTION_CORS_ORIGINS = {
    "https://percfectai.com",
    "https://www.percfectai.com",
    "https://percfectai-site.vercel.app",
}


@app.after_request
def motion_cors_headers(response):
    origin = request.headers.get("Origin")
    if origin in MOTION_CORS_ORIGINS and (
        request.path in ("/api/analyze-motion", "/api/motion-health")
    ):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


# ── Supabase ──────────────────────────────────────────────
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# ── xAI ───────────────────────────────────────────────────
XAI_BASE_URL = "https://api.x.ai/v1"
# Wall-clock budget for a single video job (poll + composite + rehost). 15s clips can
# take many minutes on xAI; keep gunicorn timeout >= this value on Render.
XAI_VIDEO_POLL_SLEEP_SEC = 5
XAI_VIDEO_MAX_WALL_SEC = int(os.getenv("XAI_VIDEO_MAX_WALL_SEC", "1200"))
MOTION_ANALYZER_PROXY_TIMEOUT_SEC = int(os.getenv("MOTION_ANALYZER_PROXY_TIMEOUT_SEC", "1200"))
_xai_key_lock = threading.Lock()
_xai_key_index = 0
_xai_keys_in_use = set()


def _load_xai_api_keys() -> list:
    """Collect keys from XAI_API_KEYS (comma/newline), XAI_API_KEY_1..N, or XAI_API_KEY."""
    keys = []
    bulk = (os.getenv("XAI_API_KEYS") or "").strip()
    if bulk:
        for part in bulk.replace("\n", ",").split(","):
            k = part.strip()
            if k and k not in keys:
                keys.append(k)
    for i in range(1, 11):
        k = (os.getenv(f"XAI_API_KEY_{i}") or "").strip()
        if k and k not in keys:
            keys.append(k)
    single = (os.getenv("XAI_API_KEY") or "").strip()
    if single and single not in keys:
        keys.insert(0, single)
    return keys


XAI_API_KEYS = _load_xai_api_keys()
if len(XAI_API_KEYS) > 1:
    random.shuffle(XAI_API_KEYS)
# Back-compat for anything still reading a single key.
XAI_API_KEY = XAI_API_KEYS[0] if XAI_API_KEYS else os.getenv("XAI_API_KEY")


def _reserve_xai_api_key() -> str:
    """Pick a free key from the pool; shuffle among idle keys before falling back."""
    global _xai_key_index
    if not XAI_API_KEYS:
        k = (os.getenv("XAI_API_KEY") or "").strip()
        if not k:
            raise Exception("No xAI API keys configured (set XAI_API_KEYS or XAI_API_KEY).")
        return k
    with _xai_key_lock:
        idle = [k for k in XAI_API_KEYS if k not in _xai_keys_in_use]
        if idle:
            random.shuffle(idle)
            key = idle[0]
        else:
            key = XAI_API_KEYS[_xai_key_index % len(XAI_API_KEYS)]
            _xai_key_index += 1
        _xai_keys_in_use.add(key)
        return key


def _release_xai_api_key(key: str) -> None:
    with _xai_key_lock:
        _xai_keys_in_use.discard(key)


@contextmanager
def xai_key_lease():
    """Hold a key for the full xAI job (submit + poll); released when the job ends."""
    key = _reserve_xai_api_key()
    try:
        yield key
    finally:
        _release_xai_api_key(key)


def xai_auth_headers(api_key: str) -> dict:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


FAL_KEY = os.getenv("FAL_KEY")
FAL_MODEL = "fal-ai/flux/schnell"

# ── Stripe ────────────────────────────────────────────────
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "")

GUEST_PRINCESS_DAILY_LIMIT = 5

PRINCESS_CHARACTERS = {
    "ariel": "Ariel-inspired mermaid princess, flowing vibrant red hair, seashell crown, ocean sparkle",
    "belle": "Belle-inspired princess, golden ball gown, warm brown hair, elegant and bookish charm",
    "jasmine": "Jasmine-inspired princess, teal outfit, long black hair, Arabian palace aesthetic",
    "rapunzel": "Rapunzel-inspired princess, impossibly long golden braid, purple dress, lantern glow",
    "elsa": "Elsa-inspired ice queen princess, shimmering blue gown, snowflake magic, platinum braid",
    "aurora": "Aurora-inspired sleeping beauty princess, pink flowing gown, soft rose-gold hair",
    "cinderella": "Cinderella-inspired princess, sparkling blue ball gown, glass slippers, midnight magic",
    "moana": "Moana-inspired island princess, ocean waves, bold spirit, tropical flower accents",
    "tiana": "Tiana-inspired princess, emerald green gown, New Orleans elegance, warm golden lighting",
    "mulan": "Mulan-inspired warrior princess, crimson and gold, fierce grace, cherry blossom petals",
}

PRINCESS_SCENES = {
    "castle": "inside a grand fairy tale castle ballroom with crystal chandeliers",
    "forest": "enchanted forest clearing with glowing fireflies and magical mist",
    "garden": "royal rose garden at golden hour with butterflies and soft petals",
    "ocean": "moonlit ocean shore with bioluminescent waves and starry sky",
    "ballroom": "lavish palace ballroom during a royal celebration",
    "throne": "ornate throne room with stained glass windows and velvet banners",
}

PRINCESS_STYLES = {
    "3d": "highly detailed 3D CGI render, cinematic volumetric lighting, ultra realistic skin texture, 8k masterpiece",
    "anime": "anime illustration style, vibrant colors, clean linework, studio quality shading",
    "fantasy": "epic fantasy art, painterly brushstrokes, dramatic rim lighting, storybook illustration",
    "cinematic": "cinematic portrait photography, shallow depth of field, film grain, golden hour glow",
}

# ── Percfect Characters ───────────────────────────────────
# Suffix appended to a user's text description (text → character image).
CHARACTER_TEXT_SUFFIX = (
    ", full body view, casual standing pose, facing forward, plain white background, "
    "high quality 3D animated Pixar-style character, smooth shading, "
    "professional 3D render, clean character design"
)

# Prompt used when the user uploads a reference photo (image → character image).
CHARACTER_IMAGE_PROMPT = (
    "Transform the character into a clean, high-quality, 3D-style illustration on a "
    "pure white background. Show full body, standing straight in casual pose, facing forward. Keep the "
    "exact face, hairstyle, clothing, colors, and proportions as the original character. "
    "High detail, sharp lines, consistent lighting, no distortion. Full body, professional "
    "character design like a modern animated video game render."
)

# Log label — motion from bundled 3D spinner library clip + 4 ortho pictures.
CHARACTER_SPIN_PROMPT = "percfect_stage_spin: 4-pose pack on green grid, motion from 3D spinner template"
CHARACTER_SPIN_DURATION_DEFAULT = 5
CHARACTER_SPIN_FPS = 24

# Two-character action videos. Each uses both approved character images (composited
# side-by-side into one frame) plus the action prompt below, sent to the video generator.
_ACTION_BASE = (
    "The characters from the image come together in a single shared scene {bg}. "
    "{action} Smooth cinematic animation, fluid natural motion, keep each "
    "character perfectly consistent in face, body, clothing and proportions, high quality "
    "3D animated style."
)

# Arena background presets shown in the dropdown. `scene` is woven into the video
# prompt. Drop a matching image at static/backgrounds/<key>.jpg to turn any preset
# into a real backdrop the characters get composited onto (auto-detected at runtime).
ARENA_BACKGROUNDS = [
    {"key": "studio", "label": "Clean Studio",     "scene": "in a clean, softly lit photo studio"},
    {"key": "arena",  "label": "Battle Arena",      "scene": "in a grand battle arena with a cheering crowd"},
    {"key": "throne", "label": "Throne Room",       "scene": "in an ornate royal throne room with banners and golden pillars"},
    {"key": "neon",   "label": "Neon City",         "scene": "on a futuristic neon-lit city street at night"},
    {"key": "forest", "label": "Enchanted Forest",  "scene": "in a lush enchanted forest with sunbeams through the trees"},
    {"key": "beach",  "label": "Beach Sunset",      "scene": "on a tropical beach at golden-hour sunset"},
    {"key": "space",  "label": "Outer Space",       "scene": "in deep outer space among stars and distant nebulae"},
    {"key": "ring",   "label": "Boxing Ring",       "scene": "in a professional boxing ring under bright spotlights"},
    {"key": "highway","label": "Open Highway",       "scene": "speeding down a wide open desert highway at sunset"},
    {"key": "track",  "label": "Race Track",         "scene": "on a professional race track with grandstands and checkered flags"},
    {"key": "snow",   "label": "Snowy Mountain",     "scene": "on a snowy mountain peak with falling snow and icy wind"},
    {"key": "slope",  "label": "Ski Slope",          "scene": "on a steep snowy ski slope carving through powder"},
    {"key": "desert", "label": "Desert Dunes",       "scene": "across vast desert sand dunes at golden sunset"},
    {"key": "court",  "label": "Basketball Court",   "scene": "on an outdoor basketball court under city lights"},
    {"key": "stadium","label": "Sports Stadium",     "scene": "in a packed sports stadium under bright floodlights"},
    {"key": "field",  "label": "Sports Field",       "scene": "on a lush green sports field"},
    {"key": "tennis", "label": "Tennis Court",       "scene": "on a professional tennis court"},
    {"key": "ballroom","label": "Grand Ballroom",    "scene": "in an elegant grand ballroom with glittering chandeliers"},
    {"key": "club",   "label": "Night Club",         "scene": "in a dark nightclub with colorful lights and a dance floor"},
    {"key": "rooftop","label": "City Rooftop",       "scene": "on a city rooftop at night with the skyline glowing behind"},
]
ARENA_BG_BY_KEY = {b["key"]: b for b in ARENA_BACKGROUNDS}
ARENA_ACTIONS_MAIN = {
    "fight":    {"label": "Fight",      "emoji": "🥊", "action": "They engage in an energetic, dynamic martial-arts fight with dodging, striking and acrobatic action poses."},
    "romance":  {"label": "Romance",    "emoji": "💕", "action": "They share a tender romantic moment, drawing close and gazing at each other with gentle affectionate movement."},
    "dance":    {"label": "Dance",      "emoji": "💃", "action": "They dance together joyfully and in sync, with flowing, graceful, rhythmic movement."},
    "lust":     {"label": "Lust",       "emoji": "🤗", "action": "They walk towards each other and are immeadiatly overcome with aimalistic arousal."},
    "highfive": {"label": "Wednesday is hump day", "emoji": "🙌", "action": "They celebrate together with an enthusiastic intimate affait, bouncy movement."},
    "faceoff":  {"label": "Face-Off",   "emoji": "⚔️", "action": "They face off in a dramatic stare-down before an epic showdown, with intense cinematic tension."},
}

# Innocent chip labels · coded prompts — Arena "Other interactions" dropdown + Lewd random
ARENA_ACTIONS_OTHER = {
    "yoga":     {"label": "Partner yoga", "emoji": "🧘", "action": "They guide each other through deep partner stretches, hips pressed close, breath syncing, slow flexing holds that turn heated and breathless."},
    "netflix":  {"label": "Movie night",  "emoji": "🍿", "action": "They sink into the couch together, blankets tangled, bodies gravitating closer until the screen is forgotten and only close, restless cuddling remains."},
    "sunscreen":{"label": "Beach day",    "emoji": "🏖️", "action": "One offers to help with sunscreen — slow hands tracing shoulders and back, lingering strokes, playful squirming and grateful leaning into the touch."},
    "massage":  {"label": "Shoulder rub", "emoji": "💆", "action": "They trade a shoulder rub that starts professional then drifts lower, firmer pressure, soft sighs, neither asking the other to stop."},
    "rain":     {"label": "Caught in rain", "emoji": "🌧️", "action": "Soaked shirts clinging, they duck under an awning pressed together for warmth, foreheads close, sharing heat until the storm feels like an excuse."},
    "cooking":  {"label": "Kitchen chemistry", "emoji": "👩‍🍳", "action": "They cook side by side — reaching for the same spoon, hips brushing at the counter, tasting from the same spoon, laughter turning slow and hungry."},
    "photoshoot":{"label": "Photoshoot",   "emoji": "📸", "action": "A flirty photoshoot — suggestive poses, come-hither glances, one adjusting the other's outfit with hands that stay too long, chemistry obvious between shutter clicks."},
    "sleepover":{"label": "Sleepover",    "emoji": "🛏️", "action": "Pillow fight escalates to wrestling on the bed, tangled limbs, breathless giggling settling into stillness face-to-face, neither rolling away."},
    "wine":     {"label": "After the wine", "emoji": "🍷", "action": "After the wine, the female attacks the male with animalistic arousal, hypnotized and in an immensely determined state, unable to stop herself."},
    "trampoline":{"label": "Invisible trampoline", "emoji": "🤸", "action": "She bounces on the invisible trampoline on the man's lap, joyously occupied with entertainment the whole time, playful rhythmic motion that never lets up."},
}

LEWD_ACTION_KEY = "lewd"
LEWD_EXTRA_CREDITS = 2
# Any lustful action (Lewd random or Other interactions) + exactly two males → fixed smack scene.
ARENA_TWO_MALE_LEWD_ACTION = (
    "The two men make contact seeming like they're about to get intimate for an ideal, cute moment, "
    "and then suddenly the more dominant character smacks the other, and says, "
    "do I look like I go that way ??"
)
CHARACTER_ACTIONS = {**ARENA_ACTIONS_MAIN, **ARENA_ACTIONS_OTHER}


def is_lewd_random_action(action_key: str) -> bool:
    """Lewd (or legacy brandon) = random pick from lewd/other interactions only."""
    return action_key in (LEWD_ACTION_KEY, "brandon")


def is_lustful_arena_action(action_key: str) -> bool:
    """Lewd random or any Other interactions chip — all use the lustful prompt set."""
    return is_lewd_random_action(action_key) or action_key in ARENA_ACTIONS_OTHER


def resolve_arena_action(action_key: str) -> str:
    """Lewd = random pick from ARENA_ACTIONS_OTHER (server-side at generate time)."""
    if is_lewd_random_action(action_key):
        return random.choice(list(ARENA_ACTIONS_OTHER.keys()))
    return action_key

# Percfect Motion — curated cinematic 2-character motion scenarios. These keys resolve
# through character_action_prompt (below), so they reuse the whole Arena engine. Each has
# a default background key so picking a scene auto-suggests the right backdrop.
MOTION_SCENARIOS = {
    # ── Combat ──
    "fencing":   {"label": "Fencing Duel", "emoji": "🤺", "category": "Combat", "bg": "arena",
                  "action": "The two characters fight an intense fencing duel — advancing and retreating footwork, blades clashing, lunges, parries and quick ripostes, dramatic sword-fighting motion."},
    "boxing":    {"label": "Boxing Match", "emoji": "🥊", "category": "Combat", "bg": "ring",
                  "action": "The two characters box in an intense match — bobbing and weaving, throwing jabs, hooks and uppercuts, dodging and countering with explosive movement."},
    "swordfight":{"label": "Sword Fight",  "emoji": "⚔️", "category": "Combat", "bg": "throne",
                  "action": "The two characters clash in an epic sword fight — swinging heavy blades, blocking, spinning strikes and dramatic slow-motion parries."},
    "kungfu":    {"label": "Kung-Fu",      "emoji": "🥋", "category": "Combat", "bg": "forest",
                  "action": "The two characters spar in a fluid kung-fu battle — spinning kicks, blocks, sweeps and acrobatic martial-arts choreography."},
    "karate":    {"label": "Karate",       "emoji": "🥷", "category": "Combat", "bg": "studio",
                  "action": "The two characters face off in a disciplined karate match — sharp punches, high kicks, blocks and kiai stances with crisp explosive motion."},
    "wrestling": {"label": "Wrestling",    "emoji": "🤼", "category": "Combat", "bg": "ring",
                  "action": "The two characters wrestle — grappling, takedowns, throws and pins with grunting powerful physical motion."},
    "mma":       {"label": "MMA Cage",     "emoji": "🥊", "category": "Combat", "bg": "arena",
                  "action": "The two characters battle in an MMA cage fight — striking, grappling, takedowns and ground-and-pound with brutal athletic movement."},
    "lightsaber":{"label": "Lightsaber",   "emoji": "🔦", "category": "Combat", "bg": "space",
                  "action": "The two characters duel with glowing energy sabers — spinning strikes, blade locks, force-flung motion and cinematic sci-fi choreography."},
    "staff":     {"label": "Staff Fight",  "emoji": "🥢", "category": "Combat", "bg": "forest",
                  "action": "The two characters fight with long staffs — spinning twirls, blocks, sweeps and rapid strikes with martial-arts flair."},
    "standoff":  {"label": "Standoff",     "emoji": "😤", "category": "Combat", "bg": "neon",
                  "action": "The two characters hold a tense cinematic standoff — slow circling, locked eyes, dramatic wind and rising tension before an explosive clash."},
    # ── Sports ──
    "basketball":{"label": "Basketball",   "emoji": "🏀", "category": "Sports", "bg": "court",
                  "action": "The two characters play intense 1-on-1 basketball — dribbling, crossovers, jump shots, dunks and defense with athletic movement."},
    "football":  {"label": "Football",     "emoji": "🏈", "category": "Sports", "bg": "stadium",
                  "action": "The two characters play football — one charging with the ball, the other tackling, with explosive sprints, jukes and a hard hit."},
    "baseball":  {"label": "Baseball",     "emoji": "⚾", "category": "Sports", "bg": "stadium",
                  "action": "The two characters play baseball — one pitching a fast throw, the other swinging the bat and connecting with a powerful home-run hit."},
    "soccer":    {"label": "Soccer",       "emoji": "⚽", "category": "Sports", "bg": "field",
                  "action": "The two characters play soccer — dribbling, fancy footwork, a slide tackle and a powerful bicycle-kick shot on goal."},
    "tennis":    {"label": "Tennis",       "emoji": "🎾", "category": "Sports", "bg": "tennis",
                  "action": "The two characters play a fast tennis rally — sprinting, powerful serves, forehands, backhands and diving returns across the net."},
    "skiing":    {"label": "Skiing",       "emoji": "⛷️", "category": "Sports", "bg": "slope",
                  "action": "The two characters ski down a snowy slope side by side, carving fast turns, spraying powder, catching air off a jump."},
    "snowboard": {"label": "Snowboarding", "emoji": "🏂", "category": "Sports", "bg": "slope",
                  "action": "The two characters snowboard down a mountain, carving, spraying snow and launching off a jump with spinning tricks."},
    "dirtbike":  {"label": "Dirt Bikes",   "emoji": "🏍️", "category": "Sports", "bg": "desert",
                  "action": "The two characters ride dirt bikes across rough terrain, jumping dunes, kicking up dust and pulling airborne tricks."},
    "quad":      {"label": "Quad / ATV",   "emoji": "🛞", "category": "Sports", "bg": "desert",
                  "action": "The two characters race quad ATVs across dunes, drifting, jumping and throwing up sprays of sand."},
    "snowmobile":{"label": "Snowmobile",   "emoji": "🛷", "category": "Sports", "bg": "snow",
                  "action": "The two characters race snowmobiles across a snowy landscape, carving, jumping and blasting up sprays of snow."},
    "surfing":   {"label": "Surfing",      "emoji": "🏄", "category": "Sports", "bg": "beach",
                  "action": "The two characters surf a big ocean wave, carving the face, cutting back and riding through the barrel with fluid motion."},
    "skate":     {"label": "Skateboarding","emoji": "🛹", "category": "Sports", "bg": "rooftop",
                  "action": "The two characters skateboard, ollieing, grinding rails and landing kickflips with dynamic street-style motion."},
    "golf":      {"label": "Golf",         "emoji": "⛳", "category": "Sports", "bg": "field",
                  "action": "The two characters play golf — winding up smooth powerful drives, following through and watching the ball soar."},
    # ── Dance ──
    "danceoff":  {"label": "Dance-Off",    "emoji": "🕺", "category": "Dance", "bg": "neon",
                  "action": "The two characters battle in a high-energy dance-off — synced then competing moves, spins, freezes and rhythmic flowing motion."},
    "tango":     {"label": "Tango",        "emoji": "💃", "category": "Dance", "bg": "ballroom",
                  "action": "The two characters dance a passionate tango — sharp dramatic steps, dips, spins and close intense partner movement."},
    "waltz":     {"label": "Ballroom Waltz","emoji": "🎩", "category": "Dance", "bg": "ballroom",
                  "action": "The two characters dance an elegant ballroom waltz — gliding, twirling and sweeping graceful partner motion."},
    "salsa":     {"label": "Salsa",        "emoji": "🌶️", "category": "Dance", "bg": "club",
                  "action": "The two characters dance energetic salsa — fast footwork, spins, dips and rhythmic hip movement."},
    "ballet":    {"label": "Ballet",       "emoji": "🩰", "category": "Dance", "bg": "studio",
                  "action": "The two characters perform graceful ballet — leaps, pirouettes, lifts and flowing elegant movement."},
    "breakdance":{"label": "Breakdance",   "emoji": "🤸", "category": "Dance", "bg": "neon",
                  "action": "The two characters break-dance battle — spins, windmills, freezes, footwork and acrobatic power moves."},
    "hiphop":    {"label": "Hip-Hop",      "emoji": "🧢", "category": "Dance", "bg": "club",
                  "action": "The two characters dance hip-hop — sharp popping, locking, grooves and synchronized street choreography."},
    "contemporary":{"label": "Contemporary","emoji": "🌀", "category": "Dance", "bg": "studio",
                  "action": "The two characters perform contemporary dance — fluid expressive movement, extensions, lifts and emotional flowing motion."},
    "swing":     {"label": "Swing",        "emoji": "🎷", "category": "Dance", "bg": "ballroom",
                  "action": "The two characters dance lively swing — bouncy footwork, spins, flips and playful energetic partner motion."},
    # ── Racing ──
    "motorace":  {"label": "Motorcycle Race", "emoji": "🏍️", "category": "Racing", "bg": "highway",
                  "action": "The two characters race high-speed motorcycles side by side, leaning hard into the turns, weaving and jockeying for the lead, with motion blur, speed lines and roaring engines."},
    "carrace":   {"label": "Convertible Race", "emoji": "🏎️", "category": "Racing", "bg": "track",
                  "action": "The two characters race sleek open-top convertibles side by side, drifting around corners neck-and-neck, engines roaring, wind whipping, cinematic high-speed car-chase motion."},
}


def character_action_prompt(action_key: str, scene: str = None) -> str:
    action_key = resolve_arena_action(action_key)
    act = CHARACTER_ACTIONS.get(action_key) or MOTION_SCENARIOS.get(action_key)
    if not act:
        return ""
    bg = scene.strip() if scene and scene.strip() else "on a clean background"
    return _ACTION_BASE.format(action=act["action"], bg=bg)


def _gender_word(gender: str) -> str:
    g = (gender or "").strip().lower()
    if g in ("male", "m", "man", "boy"):
        return "male"
    if g in ("female", "f", "woman", "girl"):
        return "female"
    return ""


def _is_two_male_arena_pair(rows: dict, ids: list) -> bool:
    if len(ids) != 2:
        return False
    genders = [_gender_word(rows[i].get("gender")) for i in ids if i in rows]
    return len(genders) == 2 and all(g == "male" for g in genders)


def arena_action_prompt(action_key: str, scene: str = None, *, rows: dict = None, ids: list = None) -> tuple:
    """Return (prompt, resolved_action_key). Lustful + two males uses ARENA_TWO_MALE_LEWD_ACTION."""
    if is_lustful_arena_action(action_key) and rows and ids and _is_two_male_arena_pair(rows, ids):
        bg = scene.strip() if scene and scene.strip() else "on a clean background"
        return _ACTION_BASE.format(action=ARENA_TWO_MALE_LEWD_ACTION, bg=bg), "two_male_lewd"
    picked = resolve_arena_action(action_key) if is_lewd_random_action(action_key) else action_key
    return character_action_prompt(picked, scene), picked


# The 4 profile shots, in order. Index 0 (front) is the approved shot; the rest are
# image-edits of it so the character stays identical from every angle.
CHARACTER_POSES = [
    ("front", "full front view, facing the camera, facing forward"),
    ("left",  "full left-side profile view"),
    ("right", "full right-side profile view"),
    ("back",  "full back view, turned around facing directly away from the camera, showing the back of the head and body"),
]


def pose_edit_prompt(pose_desc: str) -> str:
    return (
        "Show the EXACT same character — identical face, hairstyle, outfit, colors and "
        f"proportions — in a {pose_desc}. Full body, standing, plain white background, "
        "clean high-quality 3D animated style, consistent lighting, no distortion."
    )


def _generate_extra_character_shots(primary_url: str) -> tuple[list, list]:
    """Build left / right / back from the approved front. Persist front first so xAI
    edits hit a stable public URL; retry failures sequentially after parallel pass."""
    from concurrent.futures import ThreadPoolExecutor

    edit_source = _persist_image(primary_url)
    extras = CHARACTER_POSES[1:]
    results = [None] * len(extras)
    shot_errors = []

    def _make_shot(desc):
        rr = generate_image_xai(pose_edit_prompt(desc), edit_source)
        return rr["data"][0]["url"]

    with ThreadPoolExecutor(max_workers=len(extras)) as ex:
        futs = {ex.submit(_make_shot, desc): (i, key) for i, (key, desc) in enumerate(extras)}
        for fut in futs:
            i, key = futs[fut]
            try:
                results[i] = fut.result()
            except Exception as e:
                shot_errors.append(f"{key}: {e}")

    for i, (key, desc) in enumerate(extras):
        if results[i]:
            continue
        for attempt in range(2):
            try:
                results[i] = _make_shot(desc)
                shot_errors = [e for e in shot_errors if not e.startswith(f"{key}:")]
                break
            except Exception as e:
                if attempt == 1:
                    shot_errors.append(f"{key}: {e}")

    return results, shot_errors, edit_source


def build_character_prompt(description: str, gender: str, has_image: bool) -> str:
    """Compose the image prompt from gender + (description | uploaded photo)."""
    g = _gender_word(gender)
    if has_image:
        prompt = CHARACTER_IMAGE_PROMPT
        if g:
            prompt += f" The character is {g}."
        return prompt
    base = description.strip()
    if g:
        base = f"{base}, a {g} character"
    return base + CHARACTER_TEXT_SUFFIX


def _load_image_any(url: str) -> Image.Image:
    """Load an image from a data: URI or an http(s) URL into a PIL image."""
    if url.startswith("data:"):
        _, b64 = url.split(",", 1)
        raw = base64.b64decode(b64)
    else:
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        raw = resp.content
    return Image.open(BytesIO(raw)).convert("RGB")


_CHARACTER_POSE_LANDMARKER = None
_POSE_MODEL_PATH = Path("/tmp/pose_landmarker_heavy.task")
_POSE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_heavy/float16/1/pose_landmarker_heavy.task"
)


def _default_motion_profile(width: int, height: int) -> dict:
    return {
        "version": 1,
        "pose_detected": False,
        "source_view": "front",
        "image_size": {"width": width, "height": height},
        "landmarks": [],
        "anchor": {
            "feet_y": 0.92,
            "center_x": 0.5,
            "head_y": 0.12,
            "body_height_norm": 0.8,
        },
        "measurements": {
            "shoulder_width_norm": 0.22,
            "arm_length_norm": 0.35,
            "leg_length_norm": 0.48,
            "torso_length_norm": 0.3,
        },
    }


def _lm_xy(lm: dict) -> tuple:
    return float(lm["x"]), float(lm["y"])


def _lm_dist(a: dict, b: dict) -> float:
    ax, ay = _lm_xy(a)
    bx, by = _lm_xy(b)
    return float(((ax - bx) ** 2 + (ay - by) ** 2) ** 0.5)


def _motion_profile_from_landmarks(landmarks: list, width: int, height: int) -> dict:
    if len(landmarks) < 29:
        return _default_motion_profile(width, height)

    ls, rs = landmarks[11], landmarks[12]
    lw, rw = landmarks[15], landmarks[16]
    lh, rh = landmarks[23], landmarks[24]
    la, ra = landmarks[27], landmarks[28]
    nose = landmarks[0]

    center_x = (lh["x"] + rh["x"]) * 0.5
    feet_y = (la["y"] + ra["y"]) * 0.5
    head_y = float(nose["y"])
    body_h = max(0.05, feet_y - head_y)

    shoulder_mid = {"x": (ls["x"] + rs["x"]) * 0.5, "y": (ls["y"] + rs["y"]) * 0.5}
    hip_mid = {"x": center_x, "y": (lh["y"] + rh["y"]) * 0.5}

    vis = [landmarks[i].get("visibility", 0.0) for i in (0, 11, 12, 15, 16, 23, 24, 27, 28)]
    xs = [lm["x"] for lm in landmarks if lm.get("visibility", 0) > 0.3]
    ys = [lm["y"] for lm in landmarks if lm.get("visibility", 0) > 0.3]
    bbox = {
        "x": min(xs) if xs else 0.25,
        "y": min(ys) if ys else 0.08,
        "w": (max(xs) - min(xs)) if xs else 0.5,
        "h": (max(ys) - min(ys)) if ys else 0.84,
    }

    return {
        "version": 1,
        "pose_detected": True,
        "source_view": "front",
        "image_size": {"width": width, "height": height},
        "landmarks": landmarks,
        "anchor": {
            "feet_y": round(feet_y, 4),
            "center_x": round(center_x, 4),
            "head_y": round(head_y, 4),
            "body_height_norm": round(body_h, 4),
        },
        "measurements": {
            "shoulder_width_norm": round(_lm_dist(ls, rs) / body_h, 4),
            "arm_length_norm": round(
                (_lm_dist(ls, lw) + _lm_dist(rs, rw)) * 0.5 / body_h, 4
            ),
            "leg_length_norm": round(
                (_lm_dist(lh, la) + _lm_dist(rh, ra)) * 0.5 / body_h, 4
            ),
            "torso_length_norm": round(_lm_dist(shoulder_mid, hip_mid) / body_h, 4),
        },
        "bbox_norm": {k: round(float(v), 4) for k, v in bbox.items()},
        "confidence": round(sum(vis) / len(vis), 4),
    }


def _get_character_pose_landmarker():
    global _CHARACTER_POSE_LANDMARKER
    if _CHARACTER_POSE_LANDMARKER is not None:
        return _CHARACTER_POSE_LANDMARKER
    import urllib.request
    import mediapipe as mp
    from mediapipe.tasks import python as mp_tasks
    from mediapipe.tasks.python import vision

    if not _POSE_MODEL_PATH.exists():
        urllib.request.urlretrieve(_POSE_MODEL_URL, _POSE_MODEL_PATH)
    options = vision.PoseLandmarkerOptions(
        base_options=mp_tasks.BaseOptions(
            model_asset_path=str(_POSE_MODEL_PATH),
            delegate=mp_tasks.BaseOptions.Delegate.CPU,
        ),
        running_mode=vision.RunningMode.IMAGE,
        num_poses=1,
    )
    _CHARACTER_POSE_LANDMARKER = vision.PoseLandmarker.create_from_options(options)
    return _CHARACTER_POSE_LANDMARKER


def build_motion_profile(image_urls: list) -> dict:
    """Skeletal layout coords from front shot — saved on roster for motion overlay later."""
    if not image_urls:
        return _default_motion_profile(1024, 1024)
    try:
        import numpy as np
        import cv2
        import mediapipe as mp

        pil = _load_image_any(image_urls[0])
        width, height = pil.size
        rgb = np.array(pil)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = _get_character_pose_landmarker().detect(mp_image)
        if not result.pose_landmarks:
            return _default_motion_profile(width, height)
        landmarks = [
            {
                "x": float(lm.x),
                "y": float(lm.y),
                "z": float(lm.z),
                "visibility": float(getattr(lm, "visibility", 1.0)),
            }
            for lm in result.pose_landmarks[0]
        ]
        return _motion_profile_from_landmarks(landmarks, width, height)
    except Exception:
        try:
            pil = _load_image_any(image_urls[0])
            return _default_motion_profile(pil.size[0], pil.size[1])
        except Exception:
            return _default_motion_profile(1024, 1024)


def composite_characters(urls: list) -> str:
    """Place N approved character images side-by-side on a white frame and return a data URI.

    The video generator only accepts one source image, so multiple characters must share a
    single frame before they can be animated together.
    """
    target_h = 768
    frames = []
    for u in urls:
        if not u:
            continue
        im = _load_image_any(u)
        w = max(1, int(im.width * target_h / im.height))
        frames.append(im.resize((w, target_h)))
    if not frames:
        raise ValueError("No images to composite.")
    gap = 24
    total_w = sum(f.width for f in frames) + gap * (len(frames) - 1)
    canvas = Image.new("RGB", (total_w, target_h), (255, 255, 255))
    x = 0
    for f in frames:
        canvas.paste(f, (x, 0))
        x += f.width + gap
    buf = BytesIO()
    canvas.save(buf, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def composite_two_characters(url_a: str, url_b: str) -> str:
    return composite_characters([url_a, url_b])


def _key_out_white(im: Image.Image, thresh: int = 32) -> Image.Image:
    """Make the border-connected near-white background transparent via flood-fill from
    the four corners. Interior white (e.g. white clothing) is preserved, so a character
    on a white card can be dropped onto a scene without an ugly white box."""
    from PIL import ImageDraw
    im = im.convert("RGBA")
    rgb = im.convert("RGB")
    SENT = (0, 255, 1)  # sentinel colour unlikely to occur in the art
    for corner in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
        try:
            ImageDraw.floodfill(rgb, corner, SENT, thresh=thresh)
        except Exception:
            pass
    pr, px = rgb.load(), im.load()
    for y in range(im.height):
        for x in range(im.width):
            if pr[x, y] == SENT:
                r, g, b, _ = px[x, y]
                px[x, y] = (r, g, b, 0)
    return im


def _fit_cover(im: Image.Image, w: int, h: int) -> Image.Image:
    """Resize + center-crop an image to exactly cover w×h (like CSS background-size:cover)."""
    im = im.convert("RGBA")
    scale = max(w / im.width, h / im.height)
    im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    x = (im.width - w) // 2
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def composite_on_background(char_urls: list, bg_image: Image.Image) -> str:
    """Place the characters (white background keyed out) onto a scene image, standing
    side-by-side along the bottom, and return a data URI for the video generator."""
    W, H = 1024, 576
    canvas = _fit_cover(bg_image, W, H)
    char_h = int(H * 0.86)
    cut = []
    for u in char_urls:
        if not u:
            continue
        keyed = _key_out_white(_load_image_any(u))
        w = max(1, int(keyed.width * char_h / keyed.height))
        cut.append(keyed.resize((w, char_h), Image.LANCZOS))
    if not cut:
        raise ValueError("No images to composite.")
    gap = 24
    total_w = sum(c.width for c in cut) + gap * (len(cut) - 1)
    x = (W - total_w) // 2
    y = H - char_h
    for c in cut:
        canvas.alpha_composite(c, (max(0, x), y))
        x += c.width + gap
    buf = BytesIO()
    canvas.convert("RGB").save(buf, format="JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def generate_character_shots(prompt: str, image_url: str = None, count: int = 4) -> list:
    """Generate `count` character shots. Text mode tries a single n=count call and falls
    back to looping; upload (edit) mode loops since edits don't reliably honor n."""
    urls = []
    if image_url:
        for _ in range(count):
            try:
                r = generate_image_xai(prompt, image_url)
                urls.append(r["data"][0]["url"])
            except Exception:
                break
    else:
        try:
            r = generate_image_xai(prompt, None, n=count)
            urls = [d["url"] for d in (r.get("data") or []) if d.get("url")]
        except Exception:
            urls = []
        while len(urls) < count:
            try:
                r2 = generate_image_xai(prompt, None, n=1)
                urls.append(r2["data"][0]["url"])
            except Exception:
                break
    if not urls:
        raise Exception("Image generation returned no shots.")
    return urls[:count]


attach_stripe_price_ids()


def _user_credits(row) -> int:
    return credit_balance(row)


def _spend_credits(user_id, amount: int, row=None) -> bool:
    """Deduct from unified wallet. Returns False if insufficient."""
    if row is None:
        res = supabase.table("users").select("picture_credits,video_credits").eq("id", user_id).single().execute()
        row = res.data or {}
    new_vals = deduct_update(row, amount)
    if new_vals is None:
        return False
    supabase.table("users").update(new_vals).eq("id", user_id).execute()
    return True


def _grant_credits(user_id, amount: int) -> None:
    res = supabase.table("users").select("picture_credits,video_credits").eq("id", user_id).single().execute()
    row = res.data or {"picture_credits": 0, "video_credits": 0}
    supabase.table("users").update(add_credits_update(row, amount)).eq("id", user_id).execute()


def _apply_spend(user_id, row: dict, amount: int, extra: dict = None) -> bool:
    new_vals = deduct_update(row, amount)
    if new_vals is None:
        return False
    if extra:
        new_vals.update(extra)
    supabase.table("users").update(new_vals).eq("id", user_id).execute()
    return True


def _subscription_bonus_pct(user_id) -> int:
    """Top-up bonus if user has an active subscription (checked via Stripe customer)."""
    try:
        res = supabase.table("users").select("stripe_customer_id,stripe_subscription_plan").eq("id", user_id).single().execute()
        plan_key = (res.data or {}).get("stripe_subscription_plan")
        if plan_key and plan_key in SUBSCRIPTION_PLANS:
            return int(SUBSCRIPTION_PLANS[plan_key].get("topup_bonus_pct") or 0)
    except Exception:
        pass
    return 0

CHARACTER_PACK_CREDIT_COST = 50
CHARACTER_REGEN_CREDIT_COST = 1

# ── Flask-Login ───────────────────────────────────────────
login_manager = LoginManager(app)
login_manager.login_view = "login"


@login_manager.unauthorized_handler
def _unauthorized():
    """Return JSON for studio API calls instead of an HTML login redirect."""
    if request.path.startswith("/percfectstudios/") or request.accept_mimetypes.best_match(
        ["application/json", "text/html"]
    ) == "application/json":
        return jsonify({"error": "Log in to continue."}), 401
    return redirect(url_for("login", next=request.path))


class User(UserMixin):
    def __init__(self, data):
        self.id = data["id"]
        self.username = data["username"]
        self.picture_credits = data.get("picture_credits", 0)
        self.video_credits = data.get("video_credits", 0)
        self.credits = credit_balance(data)
        self.images_today = data.get("images_today", 0)
        self.videos_today = data.get("videos_today", 0)
        self.last_reset = data.get("last_reset")
        self.is_admin = bool(data.get("is_admin", False))

    def get_id(self):
        return str(self.id)


@login_manager.user_loader
def load_user(user_id):
    res = supabase.table("users").select("*").eq("id", user_id).single().execute()
    if res.data:
        return User(res.data)
    return None


# ── Helpers ───────────────────────────────────────────────
def _sb_row(res) -> dict:
    """Supabase maybe_single() returns None when no row — avoid AttributeError."""
    if res is None:
        return {}
    data = getattr(res, "data", None)
    return data if isinstance(data, dict) else {}


def reset_daily_if_needed(user_id):
    res = supabase.table("users").select("last_reset,images_today,videos_today").eq("id", user_id).single().execute()
    data = res.data
    now = datetime.datetime.now(datetime.timezone.utc)
    try:
        last = datetime.datetime.fromisoformat(str(data["last_reset"])) if data["last_reset"] else None
        if last and last.tzinfo is None:
            last = last.replace(tzinfo=datetime.timezone.utc)
    except Exception:
        last = None
    if last is None or (now - last).days >= 1:
        supabase.table("users").update({
            "images_today": 0,
            "videos_today": 0,
            "last_reset": now.isoformat()
        }).eq("id", user_id).execute()



def _file_to_data_uri(file_storage):
    """Normalize any uploaded photo to a JPEG data URI.

    iPhones upload HEIC by default; older code just relabelled the MIME as
    JPEG, so the API received HEIC bytes claiming to be JPEG and rejected
    them. Here we actually decode the image (HEIC/PNG/WebP/etc.), fix EXIF
    rotation, downscale very large photos, and re-encode as JPEG.
    """
    data = file_storage.read()
    try:
        img = Image.open(BytesIO(data))
        # Respect the EXIF orientation iPhones write, then drop alpha.
        img = ImageOps.exif_transpose(img).convert("RGB")
        # Cap the long edge so a 12MP photo doesn't become a huge base64 blob.
        img.thumbnail((1536, 1536), Image.LANCZOS)
        out = BytesIO()
        img.save(out, format="JPEG", quality=88, optimize=True)
        b64 = base64.b64encode(out.getvalue()).decode()
        return f"data:image/jpeg;base64,{b64}"
    except Exception:
        # Fall back to the raw bytes if decoding fails for any reason.
        mime = file_storage.mimetype or "image/jpeg"
        if mime not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
            mime = "image/jpeg"
        b64 = base64.b64encode(data).decode()
        return f"data:{mime};base64,{b64}"


def _get_form_image_url():
    image_url = request.form.get("image_url", "").strip() or None
    file = request.files.get("image_file")
    if file and file.filename:
        return _file_to_data_uri(file)
    return image_url


def _user_facing_gen_error(err: str) -> str:
    """Never leak backend vendor names to the browser."""
    low = (err or "").lower()
    if any(token in low for token in ("xai", "perchance", "pollinations", "grok", "openai", "moderation", "playwright", "cloudflare")):
        return "Generation failed. Try again in a moment."
    return (err or "Generation failed.")[:240]


def _generate_princess_backend(prompt: str) -> bytes:
    """Princess image — Perchance API first, Pollinations fallback so production never 500s empty."""
    from perchance_bot_engine import generate_one_sync

    try:
        return generate_one_sync(prompt, negative_prompt=PRINCESS_NEG_PROMPT)
    except Exception as perchance_err:
        app.logger.warning("Perchance generate failed, using fallback: %s", perchance_err)
        try:
            return _generate_perchance(prompt, 768, 768, PRINCESS_NEG_PROMPT)
        except Exception:
            app.logger.exception("Princess generate failed (primary + fallback)")
            raise


def _generate_perchance(
    prompt: str,
    width: int = 1024,
    height: int = 1024,
    negative_prompt: str = "",
) -> bytes:
    """Legacy Pollinations path — not used for princess batch."""
    import time
    import urllib.parse
    width = max(512, min(1536, int(width)))
    height = max(512, min(1536, int(height)))
    encoded = urllib.parse.quote(prompt, safe='')
    neg = urllib.parse.quote(negative_prompt or "", safe='')
    url = (
        f"https://image.pollinations.ai/prompt/{encoded}"
        f"?width={width}&height={height}&nologo=true&model=flux&seed=-1&safe=false"
    )
    if neg:
        url += f"&negative={neg}"

    last_err = None
    for attempt in range(6):
        try:
            resp = requests.get(url, timeout=90)
            if resp.status_code == 429 and attempt < 5:
                time.sleep(min(8, 2 + attempt * 2))
                continue
            if resp.status_code in (502, 503, 504) and attempt < 4:
                time.sleep(2 ** min(attempt, 3))
                continue
            if not resp.ok:
                raise Exception(f"Image generation error {resp.status_code}")
            ct = (resp.headers.get("content-type") or "").lower()
            if not ct.startswith("image/"):
                raise Exception("Image generation returned non-image response")
            if len(resp.content) < 10_000:
                raise Exception("Image generation returned empty or invalid data")
            return resp.content
        except requests.RequestException as e:
            last_err = e
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
            raise Exception(f"Image generation request failed: {e}") from e
    raise Exception(str(last_err or "Image generation failed"))


def _is_allowed_perchance_image_url(url: str) -> bool:
    """Only accept image URLs produced by Perchance / its free backends."""
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return False
    allowed = (
        "user-uploads.perchance.org",
        "user.uploads.dev",
        "image.pollinations.ai",
        "image-generation.perchance.org",
        "i.pollinations.ai",
        "cdn.pollinations.ai",
    )
    return any(host == h or host.endswith("." + h) for h in allowed)


def _perchance_store_generation_for_user(
    user_id: int,
    prompt: str,
    image_bytes: bytes,
) -> dict:
    """Blur, upload, and record one generation for a specific user."""
    preview_bytes = _create_preview(image_bytes)
    uid = str(uuid.uuid4())
    original_path = f"{user_id}/{uid}_original.jpg"
    preview_path = f"{user_id}/{uid}_preview.jpg"
    preview_url = _upload_storage("previews", preview_path, preview_bytes)
    _upload_storage("originals", original_path, image_bytes)
    row = supabase.table("generations").insert({
        "user_id": user_id,
        "type": "image",
        "prompt": prompt,
        "output_url": original_path,
        "preview_url": preview_url,
        "source": "perchance",
        "unlocked": False,
        "created_at": datetime.datetime.utcnow().isoformat(),
    }).execute()
    inserted = (row.data or [{}])[0]
    gen_id = inserted.get("id")
    if not gen_id:
        raise RuntimeError("Could not save generation to database.")
    return {"preview_url": preview_url, "generation_id": gen_id}


def _perchance_store_generation(prompt: str, image_bytes: bytes, source_url: str = "") -> dict:
    """Blur, upload, and record one Perchance generation for the current user."""
    return _perchance_store_generation_for_user(current_user.id, prompt, image_bytes)


PRINCESS_BOT_SECRET = os.getenv("PRINCESS_BOT_SECRET", "percfect-princess-bot")
PRINCESS_QUEUE_PREFIX = "princess-queue"


def _bot_secret_ok() -> bool:
    got = (
        request.headers.get("X-Princess-Bot-Secret")
        or request.form.get("bot_secret")
        or (request.get_json(silent=True) or {}).get("bot_secret")
        or ""
    )
    return got == PRINCESS_BOT_SECRET


def _queue_storage_path(job_id: str) -> str:
    return f"{PRINCESS_QUEUE_PREFIX}/{job_id}.json"


def _load_princess_job(job_id: str) -> dict | None:
    try:
        raw = supabase.storage.from_("originals").download(_queue_storage_path(job_id))
        if isinstance(raw, memoryview):
            raw = raw.tobytes()
        if isinstance(raw, (bytes, bytearray)):
            text = raw.decode("utf-8")
        else:
            text = str(raw)
        return json.loads(text)
    except Exception:
        return None


def _queue_marker_path(job_id: str, suffix: str) -> str:
    return f"{PRINCESS_QUEUE_PREFIX}/{job_id}.{suffix}.json"


def _storage_upload_new(path: str, payload: bytes) -> None:
    """Insert-only upload — Supabase RLS allows create, not upsert update."""
    supabase.storage.from_("originals").upload(
        path,
        payload,
        file_options={"content-type": "application/json"},
    )


def _save_princess_job(job: dict) -> None:
    job_id = job["id"]
    _storage_upload_new(_queue_storage_path(job_id), json.dumps(job).encode("utf-8"))


def _job_marker_exists(job_id: str, suffix: str) -> bool:
    try:
        supabase.storage.from_("originals").download(_queue_marker_path(job_id, suffix))
        return True
    except Exception:
        return False


def _write_job_marker(job_id: str, suffix: str, data: dict) -> None:
    _storage_upload_new(_queue_marker_path(job_id, suffix), json.dumps(data).encode("utf-8"))


def _discover_queue_job_ids() -> list[str]:
    try:
        entries = supabase.storage.from_("originals").list(PRINCESS_QUEUE_PREFIX) or []
        ids: list[str] = []
        for entry in entries:
            name = entry.get("name") if isinstance(entry, dict) else ""
            if not name or not name.endswith(".json"):
                continue
            if any(name.endswith(f".{s}.json") for s in ("claimed", "done", "failed")):
                continue
            if name.count("-") >= 4 and name.endswith(".json"):
                ids.append(name[:-5])
        return list(dict.fromkeys(ids))
    except Exception:
        return []


def _list_princess_jobs() -> list[dict]:
    jobs: list[dict] = []
    for job_id in _discover_queue_job_ids():
        job = _load_princess_job(job_id)
        if job:
            jobs.append(job)
    jobs.sort(key=lambda j: j.get("created_at", ""))
    return jobs


def _job_results_for_user(user_id: int, since_iso: str) -> list[dict]:
    try:
        res = supabase.table("generations").select("id, preview_url, unlocked, created_at")\
            .eq("user_id", user_id)\
            .eq("source", "perchance")\
            .gte("created_at", since_iso)\
            .order("created_at", desc=False)\
            .execute()
        rows = res.data or []
        return [
            {"preview_url": r["preview_url"], "generation_id": r["id"]}
            for r in rows if r.get("preview_url")
        ]
    except Exception:
        return []


@app.route("/media/previews/<path:storage_path>")
def serve_preview_media(storage_path):
    """Serve blurred previews from percfectai.com (stored in Supabase)."""
    if ".." in storage_path or storage_path.startswith("/"):
        return jsonify({"error": "Invalid path."}), 400
    try:
        data = supabase.storage.from_("previews").download(storage_path)
        return Response(
            data,
            mimetype="image/jpeg",
            headers={"Cache-Control": "public, max-age=31536000"},
        )
    except Exception:
        return jsonify({"error": "Preview not found."}), 404


@app.route("/media/download/<int:gen_id>")
@login_required
def media_download(gen_id):
    """Download full-quality image from percfectai.com after unlock."""
    blocked = _adult_required_response()
    if blocked:
        return blocked
    res = supabase.table("generations").select("*")\
        .eq("id", gen_id).eq("user_id", current_user.id)\
        .eq("source", "perchance").maybe_single().execute()
    gen = res.data
    if not gen:
        return jsonify({"error": "Generation not found."}), 404
    if not gen.get("unlocked") and not current_user.is_admin:
        return jsonify({"error": "Unlock this image first (1 credit)."}), 402
    try:
        data = supabase.storage.from_("originals").download(gen["output_url"])
        return Response(
            data,
            mimetype="image/jpeg",
            headers={
                "Content-Disposition": f'attachment; filename="percfect-{gen_id}.jpg"',
                "Cache-Control": "private, max-age=3600",
            },
        )
    except Exception:
        return jsonify({"error": "File not found."}), 404


_ENCODE_URI_SAFE = (
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    "-_.!~*'();,/?:@&=+$#"
)


def _encode_uri(s: str) -> str:
    out: list[str] = []
    for byte in s.encode("utf-8"):
        ch = chr(byte)
        if ch in _ENCODE_URI_SAFE:
            out.append(ch)
        else:
            out.append(f"%{byte:02X}")
    return "".join(out)


def _patch_engine_generate(html: str) -> str:
    """Fix live-hosted Perchance engine: base target, result URLs, capture postMessage."""
    html = html.replace('target="_parent"', 'target="_self"', 1)
    m = re.search(r'id="preloaded-generator-data"[^>]*>([^<]+)<', html)
    if not m:
        return html
    payload = json.loads(urllib.parse.unquote(m.group(1)))
    ot = payload.get("outputTemplate", "")
    old_then = (
        '.then(url => {\n'
        '        slots[i].innerHTML = `<img src="${url}" alt="generated ${i + 1}">`;\n'
        '        try { window.parent.postMessage({ type: "percfect-studio-image", url: url }, "*"); } catch (e) {}\n'
        '      }).catch(_ => {\n'
        '        slots[i].innerHTML = `<span class="loading" style="color:red;">Error</span>`;\n'
        '      });'
    )
    new_then = (
        '.then(result => {\n'
        '        let url = (typeof result === "string") ? result : (result && (result.dataUrl || result.evaluateItem || String(result))) || "";\n'
        '        if (!url) throw new Error("No image returned");\n'
        '        slots[i].innerHTML = `<img src="${url}" alt="generated ${i + 1}">`;\n'
        '        try {\n'
        '          if (url.startsWith("data:")) window.parent.postMessage({ type: "percfect-studio-blob", data: url }, "*");\n'
        '          else window.parent.postMessage({ type: "percfect-studio-image", url: url }, "*");\n'
        '        } catch (e) {}\n'
        '      }).catch(err => {\n'
        '        slots[i].innerHTML = `<span class="loading" style="color:red;">${(err && err.message) ? err.message : "Error"}</span>`;\n'
        '      });'
    )
    if old_then in ot:
        ot = ot.replace(old_then, new_then)
    if 'typeof generateImage !== "function"' not in ot:
        ot = ot.replace(
            "async function generateAll() {\n    generateBtn.disabled = true;",
            'async function generateAll() {\n'
            '    if (typeof generateImage !== "function") {\n'
            '      alert("Studio still loading — wait a few seconds and click Generate again.");\n'
            '      return;\n'
            '    }\n'
            '    generateBtn.disabled = true;',
            1,
        )
    payload["outputTemplate"] = ot
    encoded = _encode_uri(json.dumps(payload, ensure_ascii=False))
    return html[: m.start(1)] + encoded + html[m.end(1) :]


def _serve_princess_generator():
    """Perchance engine HTML — generates in iframe; capture hooks postMessage to parent."""
    engine_path = os.path.join(app.root_path, "static", "perchance", "o3m0yoyo03.html")
    hooks_path = os.path.join(app.root_path, "static", "perchance", "capture_hooks.js")
    html = Path(engine_path).read_text(encoding="utf-8")
    html = _patch_engine_generate(html)
    hooks_js = Path(hooks_path).read_text(encoding="utf-8")
    hook_inline = "<script>\n" + hooks_js + "\n</script>"
    marker = "capture_hooks.js"
    while marker in html:
        idx = html.find(marker)
        start = html.rfind("<script", 0, idx)
        end = html.find("</script>", idx)
        if start < 0 or end < 0:
            break
        html = html[:start] + html[end + len("</script>") :]
    if "wrapGenerateImage" not in html:
        html = html.replace("</body>", hook_inline + "</body>", 1)
    return Response(html, mimetype="text/html", headers={"Cache-Control": "no-store"})


@app.route("/studios/princess-engine")
def princess_engine():
    """Private studio engine — not linked publicly."""
    if not _princess_page_enabled():
        return redirect("/")
    return _serve_princess_generator()


def _create_preview(image_bytes: bytes) -> bytes:
    """~70% blurred preview JPEG + PERCFECT watermark for paywall."""
    from PIL import ImageDraw, ImageFont, ImageFilter
    base = Image.open(BytesIO(image_bytes)).convert("RGB")
    w, h = base.size
    radius = max(14, int(min(w, h) * 0.05))
    blurred = base.filter(ImageFilter.GaussianBlur(radius=radius))
    base = Image.blend(base, blurred, 0.7).convert("RGBA")
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    label = "PERCFECT™"
    font_size = max(24, int(w * 0.06))
    font = None
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial Bold.ttf",
    ):
        try:
            font = ImageFont.truetype(path, font_size)
            break
        except Exception:
            pass
    if font is None:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx, ty = (w - tw) // 2, (h - th) // 2
    draw.text((tx + 2, ty + 2), label, fill=(0, 0, 0, 120), font=font)
    draw.text((tx, ty), label, fill=(255, 255, 255, 160), font=font)
    out_img = Image.alpha_composite(base, overlay).convert("RGB")
    out = BytesIO()
    out_img.save(out, format="JPEG", quality=85)
    return out.getvalue()


def _site_base_url() -> str:
    env = (os.getenv("SITE_URL") or "").strip().rstrip("/")
    if env:
        return env
    try:
        return request.url_root.rstrip("/")
    except RuntimeError:
        return "https://percfectai.com"


def _rehost_preview_url(storage_path: str) -> str:
    # Relative URL — always loads via the same host the user is on (percfectai.com).
    return f"/media/previews/{storage_path}"


def _rehost_download_url(gen_id: int) -> str:
    return f"/media/download/{gen_id}"


def _upload_storage(bucket: str, path: str, data: bytes, content_type: str = "image/jpeg") -> str:
    """Upload bytes to Supabase Storage; return rehosted URL for previews, path for originals."""
    supabase.storage.from_(bucket).upload(
        path, data,
        file_options={"content-type": content_type, "upsert": "true"}
    )
    if bucket == "previews":
        return _rehost_preview_url(path)
    return path


def _persist_image(src_url: str) -> str:
    """Download a (possibly ephemeral xAI) image and rehost it permanently in the
    public Supabase 'previews' bucket, returning an ABSOLUTE public URL.

    Absolute + public matters: the stored URL must work three ways — as an <img> src
    in the browser, as a source image fed back to xAI (restyle / animate / spin all
    re-send a saved image), and it must never expire. A relative /media/ URL fails the
    xAI leg (xAI can't fetch a relative path), so we build the full public URL here.

    Idempotent for URLs already local/persisted; falls back to the original URL on any
    failure so image generation never breaks because of a storage hiccup."""
    if not src_url:
        return src_url
    if src_url.startswith("data:") or src_url.startswith("/media/"):
        return src_url
    if SUPABASE_URL and src_url.startswith(f"{SUPABASE_URL}/storage/"):
        return src_url  # already in our bucket
    try:
        r = requests.get(src_url, timeout=60)
        r.raise_for_status()
        ctype = r.headers.get("Content-Type", "image/jpeg").split(";")[0].strip()
        ext = "png" if "png" in ctype else ("webp" if "webp" in ctype else "jpg")
        path = f"gen/{uuid.uuid4().hex}.{ext}"
        supabase.storage.from_("previews").upload(
            path, r.content,
            file_options={"content-type": ctype or "image/jpeg", "upsert": "true"},
        )
        return f"{SUPABASE_URL}/storage/v1/object/public/previews/{path}"
    except Exception as e:
        print(f"[persist_image] failed for {src_url[:80]}: {e}", flush=True)
        return src_url


def _file_to_video_data_uri(file_storage):
    """Encode an uploaded MP4 as a data URI for xAI — same pattern as image uploads."""
    data = file_storage.read()
    if not data:
        raise ValueError("Empty video upload")
    if len(data) > 48 * 1024 * 1024:
        raise ValueError("Video must be 48 MB or smaller")
    mime = (file_storage.mimetype or "video/mp4").split(";")[0].strip()
    if mime not in ("video/mp4", "video/quicktime", "video/webm"):
        mime = "video/mp4"
    b64 = base64.b64encode(data).decode()
    return f"data:{mime};base64,{b64}"


def _get_extend_video_input():
    """Resolve extend source: uploaded MP4 (data URI) or fetchable URL — mirrors image flow."""
    video_file = request.files.get("video_file")
    if video_file and video_file.filename:
        return {"url": _file_to_video_data_uri(video_file)}
    video_url = (request.form.get("video_url") or "").strip()
    if not video_url or video_url.startswith("blob:"):
        return None
    video_url = video_url.split("?")[0].split("#")[0]
    return {"url": video_url}


def _persist_video(src_url: str) -> str:
    """Download a (possibly ephemeral xAI) video and rehost it permanently in the
    public Supabase 'previews' bucket, returning an ABSOLUTE public URL — so a
    generated/arena/extended video survives past xAI's ~1-day URL expiry instead of
    silently dying. Falls back to the original URL on any failure so generation never
    breaks on a storage hiccup."""
    if not src_url:
        return src_url
    if src_url.startswith("data:") or src_url.startswith("/media/"):
        return src_url
    if SUPABASE_URL and src_url.startswith(f"{SUPABASE_URL}/storage/"):
        return src_url  # already ours
    try:
        r = requests.get(src_url, timeout=90)
        r.raise_for_status()
        path = f"vid/{uuid.uuid4().hex}.mp4"
        supabase.storage.from_("previews").upload(
            path, r.content,
            file_options={"content-type": "video/mp4", "upsert": "true"},
        )
        return f"{SUPABASE_URL}/storage/v1/object/public/previews/{path}"
    except Exception as e:
        print(f"[persist_video] failed for {src_url[:80]}: {e}", flush=True)
        return src_url


def _persist_video_bytes(data: bytes, suffix: str = ".mp4") -> str:
    """Upload rendered MP4 bytes to Supabase previews bucket."""
    if not data:
        raise ValueError("Empty video payload.")
    if not SUPABASE_URL:
        path = Path(tempfile.gettempdir()) / f"spin_{uuid.uuid4().hex}{suffix}"
        path.write_bytes(data)
        return f"/media/{path.name}"
    path = f"vid/{uuid.uuid4().hex}{suffix}"
    supabase.storage.from_("previews").upload(
        path,
        data,
        file_options={"content-type": "video/mp4", "upsert": "true"},
    )
    return f"{SUPABASE_URL}/storage/v1/object/public/previews/{path}"


# ── Hidden prompt engine ("secret sauce") ─────────────────
# Users only see the short style label; the site invisibly wraps their prompt
# with the rich descriptor below + the base boost. Tweak this wording anytime —
# it's server-side, so customers can never see or copy it.
# Base boost on EVERY image. "mature adult proportions" pushes hard away from the
# bubbly/childlike look — characters read as grown adults, never kids.
STUDIO_BASE_BOOST = "bold clean outlines, vibrant saturated colors, dramatic cinematic lighting, mature adult proportions, highly detailed, masterpiece, best quality, 8k"
STYLE_PRESETS = {
    "GTA V":        "GTA V loading-screen art style, Stephen Bliss, Rockstar Games illustration, bold black outlines, gritty stylized realism",
    "Concept Art":  "professional concept art, painterly detailed rendering, ArtStation trending, cinematic composition, moody",
    "3D Animation": "high-end 3D animation render, realistic mature proportions, cinematic volumetric lighting, detailed textures",
    "Realistic":    "hyper-realistic cinematic photograph, natural lighting, lifelike detailed skin, shallow depth of field",
    "Anime":        "mature anime illustration, clean crisp linework, cel shading, adult character design",
}


def _apply_style(prompt: str, style: str) -> str:
    """Wrap the user's prompt with the hidden style descriptor + base boost.
    'None' (or blank) = leave the prompt exactly as typed — no style, no boost —
    so image-to-image edits respect the source instead of getting repainted."""
    style = (style or "").strip()
    if not style or style.lower() == "none":
        return prompt.strip()
    parts = [prompt.strip()]
    desc = STYLE_PRESETS.get(style)
    if desc:
        parts.append(desc)
    parts.append(STUDIO_BASE_BOOST)
    return ", ".join(p for p in parts if p)


def generate_image_xai(prompt: str, image_url: str = None, n: int = 1) -> dict:
    with xai_key_lease() as api_key:
        headers = xai_auth_headers(api_key)
        if image_url:
            payload = {
                "model": "grok-imagine-image",
                "prompt": prompt,
                "image": {"url": image_url},
            }
            endpoint = f"{XAI_BASE_URL}/images/edits"
        else:
            payload = {
                "model": "grok-imagine-image",
                "prompt": prompt,
                "n": n,
            }
            endpoint = f"{XAI_BASE_URL}/images/generations"
        resp = requests.post(endpoint, json=payload, headers=headers, timeout=90)
        if not resp.ok:
            raise Exception(f"xAI image error {resp.status_code}: {resp.text}")
        return resp.json()


def generate_image_fal(prompt: str, num_images: int = 10) -> list:
    """Generate images via fal.ai FLUX Schnell. Returns list of image URLs."""
    if not FAL_KEY:
        raise Exception("FAL_KEY not configured on server")
    num_images = max(1, min(10, int(num_images)))
    headers = {"Authorization": f"Key {FAL_KEY}", "Content-Type": "application/json"}
    payload = {
        "prompt": prompt,
        "num_images": num_images,
        "image_size": "square",
        "num_inference_steps": 4,
        "enable_safety_checker": False,
        "output_format": "jpeg",
    }

    resp = requests.post(f"https://queue.fal.run/{FAL_MODEL}", json=payload, headers=headers, timeout=30)
    if not resp.ok:
        raise Exception(f"fal submit error {resp.status_code}: {resp.text}")

    job = resp.json()
    if job.get("status") == "COMPLETED" or job.get("images"):
        images = job.get("images") or (job.get("response") or {}).get("images") or []
        return [img["url"] for img in images if img.get("url")]

    status_url = job.get("status_url")
    result_url = job.get("response_url")
    if not status_url or not result_url:
        raise Exception("fal queue did not return status/response URLs")

    import time
    for _ in range(90):
        time.sleep(2)
        st = requests.get(status_url, headers=headers, timeout=30)
        if not st.ok:
            continue
        status = st.json().get("status")
        if status == "COMPLETED":
            result = requests.get(result_url, headers=headers, timeout=60)
            if not result.ok:
                raise Exception(f"fal result error {result.status_code}: {result.text}")
            data = result.json()
            images = data.get("images") or (data.get("response") or {}).get("images") or []
            return [img["url"] for img in images if img.get("url")]
        if status in ("FAILED", "CANCELLED"):
            raise Exception(f"fal generation {status.lower()}")
    raise Exception("fal generation timed out")


def _xai_video_url_from_result(result: dict, *, label: str = "Video") -> str:
    """Pull playable URL from a completed xAI /videos/{id} poll result."""
    video = result.get("video") or {}
    if video.get("respect_moderation") is False:
        raise Exception(f"{label} was blocked by moderation — try a different prompt.")
    url = (
        video.get("url")
        or result.get("url")
        or (result.get("data") or [{}])[0].get("url")
        or ((video.get("file_output") or {}).get("public_url"))
    )
    if not url:
        err = result.get("error") or {}
        detail = err.get("message") if isinstance(err, dict) else (str(err) if err else "")
        raise Exception(
            f"{label} finished but returned no video URL."
            + (f" {detail}" if detail else "")
        )
    return url


def _poll_xai_video_job(job_id: str, headers: dict, *, label: str = "Video generation") -> dict:
    """Poll GET /v1/videos/{request_id} until done/failed/expired (xAI docs)."""
    import time

    max_polls = max(1, XAI_VIDEO_MAX_WALL_SEC // XAI_VIDEO_POLL_SLEEP_SEC)
    for _ in range(max_polls):
        time.sleep(XAI_VIDEO_POLL_SLEEP_SEC)
        poll = requests.get(f"{XAI_BASE_URL}/videos/{job_id}", headers=headers, timeout=30)
        if not poll.ok:
            continue
        result = poll.json()
        status = result.get("status", "")
        if status in ("done", "succeeded"):
            _xai_video_url_from_result(result, label=label)
            return result
        if status in ("failed", "cancelled", "expired"):
            err = result.get("error") or {}
            detail = err.get("message") if isinstance(err, dict) else (str(err) if err else status)
            raise Exception(f"{label} {status}: {detail}")
    raise Exception(f"{label} timed out after {XAI_VIDEO_MAX_WALL_SEC // 60} minutes.")


def generate_video_xai(prompt: str, image_url: str = None, duration: int = 6) -> dict:
    with xai_key_lease() as api_key:
        headers = xai_auth_headers(api_key)
        payload = {
            "model": "grok-imagine-video",
            "prompt": prompt,
            "duration": duration,
            "resolution": "480p",
        }
        if image_url:
            payload["image"] = {"url": image_url}

        resp = requests.post(f"{XAI_BASE_URL}/videos/generations", json=payload, headers=headers, timeout=30)
        if not resp.ok:
            raise Exception(f"xAI video error {resp.status_code}: {resp.text}")

        job = resp.json()
        job_id = job.get("request_id") or job.get("id")
        if not job_id:
            _xai_video_url_from_result(job, label="Video generation")
            return job
        return _poll_xai_video_job(job_id, headers, label="Video generation")


# xAI extension segment is 2–10s (POST /v1/videos/extensions). Billed via video_cost().
EXTEND_SECONDS = 6
EXTEND_MAX_SECONDS = 10


def extend_video_xai(prompt: str, video: dict, duration: int = EXTEND_SECONDS) -> dict:
    """Extend via POST /v1/videos/extensions — video is {url: ...} or {file_id: ...}."""
    with xai_key_lease() as api_key:
        headers = xai_auth_headers(api_key)
        payload = {
            "model": "grok-imagine-video",
            "prompt": prompt,
            "video": video,
            "duration": duration,
        }
        resp = requests.post(f"{XAI_BASE_URL}/videos/extensions", json=payload, headers=headers, timeout=30)
        if not resp.ok:
            raise Exception(f"xAI extend error {resp.status_code}: {resp.text}")

        job = resp.json()
        job_id = job.get("request_id") or job.get("id")
        if not job_id:
            _xai_video_url_from_result(job, label="Video extension")
            return job
        return _poll_xai_video_job(job_id, headers, label="Video extension")


# ── Auth Routes ───────────────────────────────────────────
def _user_is_adult(birthday: str) -> bool:
    if not birthday:
        return False
    try:
        born = datetime.date.fromisoformat(str(birthday)[:10])
        today = datetime.date.today()
        age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        return age >= 18
    except Exception:
        return False


def _current_user_is_adult() -> bool:
    if not current_user.is_authenticated:
        return False
    if current_user.is_admin:
        return True
    res = supabase.table("users").select("birthday,is_adult").eq(
        "id", current_user.id
    ).maybe_single().execute()
    data = _sb_row(res)
    if data.get("is_adult"):
        return True
    return _user_is_adult(data.get("birthday") or "")


def _adult_required_response():
    """Return a 403 JSON response if the logged-in user is not 18+."""
    if current_user.is_admin or _current_user_is_adult():
        return None
    return jsonify({
        "error": "You must be 18 or older. Add your date of birth in Settings.",
        "needs_adult": True,
    }), 403


def _do_register(username, password, birthday="", ip=None, email=None):
    import re
    if not username or not password or not email:
        return None, "All fields are required."
    if not birthday:
        return None, "Date of birth is required."
    if not _user_is_adult(birthday):
        return None, "You must be 18 or older to register."
    if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
        return None, "Enter a valid email address."
    if len(password) < 8 or not re.search(r'[A-Z]', password) \
            or not re.search(r'[0-9]', password) or not re.search(r'[^A-Za-z0-9]', password):
        return None, "Password needs 8+ characters, an uppercase letter, a number, and a symbol."
    exists = supabase.table("users").select("id").eq("username", username).execute()
    if exists.data:
        return None, "Username already taken."
    email_exists = supabase.table("users").select("id").eq("email", email).execute()
    if email_exists.data:
        return None, "An account with that email already exists."
    if ip:
        ip_exists = supabase.table("users").select("id").eq("signup_ip", ip).execute()
        if len(ip_exists.data or []) >= 3:
            return None, "Too many accounts from this network. Please log in to an existing account."
    hashed = generate_password_hash(password)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    row = {
        "username": username,
        "email": email,
        "password": hashed,
        "birthday": birthday or None,
        "picture_credits": 0,
        "video_credits": 0,
        "signup_ip": ip,
        "images_today": 0,
        "videos_today": 0,
        "last_reset": now,
        "api_key1": str(uuid.uuid4()),
        "api_key2": str(uuid.uuid4()),
    }
    try:
        result = supabase.table("users").insert(row).execute()
    except Exception as e:
        return None, f"Registration error: {str(e)}"
    if not result.data:
        return None, "Registration failed. Please try again."
    return User(result.data[0]), None


def _do_login(username, password):
    ident = (username or "").strip()
    if "@" in ident:
        res = supabase.table("users").select("*").eq("email", ident.lower()).maybe_single().execute()
    else:
        res = supabase.table("users").select("*").eq("username", ident).maybe_single().execute()
    data = _sb_row(res)
    if data and check_password_hash(data["password"], password):
        return User(data), None
    return None, "Invalid username or password."


def _get_client_ip():
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    return ip.split(",")[0].strip() if ip else None


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        user, err = _do_register(
            request.form.get("username", "").strip(),
            request.form.get("password", ""),
            request.form.get("birthday", ""),
            ip=_get_client_ip(),
            email=request.form.get("email", "").strip().lower(),
        )
        if err:
            flash(err, "danger")
            return redirect(url_for("register"))
        login_user(user, remember=True)
        return redirect(url_for("percfectstudios"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user, err = _do_login(
            request.form.get("username", "").strip(),
            request.form.get("password", ""),
        )
        if err:
            flash(err, "danger")
        else:
            login_user(user, remember=True)
            return redirect(url_for("percfectstudios"))
    return render_template("login.html")


@app.route("/auth/register", methods=["POST"])
def auth_register_ajax():
    data = request.get_json() or {}
    user, err = _do_register(
        data.get("username", "").strip(),
        data.get("password", ""),
        data.get("birthday", ""),
        ip=_get_client_ip(),
        email=data.get("email", "").strip().lower(),
    )
    if err:
        return jsonify({"error": err}), 400
    login_user(user, remember=True)
    return jsonify({"ok": True, "username": user.username,
                    "picture_credits": user.picture_credits,
                    "video_credits": user.video_credits})


@app.route("/auth/login", methods=["POST"])
def auth_login_ajax():
    data = request.get_json() or {}
    user, err = _do_login(
        data.get("username", "").strip(),
        data.get("password", ""),
    )
    if err:
        return jsonify({"error": err}), 401
    login_user(user, remember=True)
    return jsonify({"ok": True, "username": user.username,
                    "picture_credits": user.picture_credits,
                    "video_credits": user.video_credits})


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


# ── Health ping (UptimeRobot keeps Render awake) ─────────
SHARE_MEDIA_HOST_SUFFIXES = ("x.ai", "supabase.co")


def _twitter_handle(user_data):
    raw = (user_data or {}).get("social_twitter", "")
    if not raw:
        return ""
    raw = raw.strip()
    if raw.startswith("http"):
        part = raw.rstrip("/").split("/")[-1]
        return part.lstrip("@")
    return raw.lstrip("@")


def _is_allowed_share_url(url: str) -> bool:
    try:
        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https"):
            return False
        host = parsed.netloc.lower()
        return any(host == suffix or host.endswith("." + suffix) for suffix in SHARE_MEDIA_HOST_SUFFIXES)
    except Exception:
        return False


@app.route("/share/fetch")
def share_fetch_media():
    """Same-origin proxy so mobile Web Share can attach image/video files."""
    url = request.args.get("url", "").strip()
    if not url or not _is_allowed_share_url(url):
        return jsonify({"error": "Invalid media URL."}), 400
    try:
        upstream = requests.get(url, timeout=60, stream=True)
        if not upstream.ok:
            return jsonify({"error": "Could not fetch media."}), 502
        content_type = upstream.headers.get("Content-Type", "application/octet-stream")
        return Response(upstream.content, mimetype=content_type)
    except Exception:
        return jsonify({"error": "Fetch failed."}), 500


@app.route("/ping")
def ping():
    return "ok", 200


# ── Self keep-alive ───────────────────────────────────────
# Render's free tier sleeps after ~15 min with no inbound traffic, which
# gives the next visitor a 30–50s cold start. A background thread pings our
# own public URL every 10 min so inbound traffic never stops and it stays warm.
def _self_keepalive():
    import time
    base = os.environ.get("RENDER_EXTERNAL_URL", "https://percfectstudios.onrender.com").rstrip("/")
    url = f"{base}/ping"
    while True:
        time.sleep(600)  # 10 min — comfortably beats the ~15 min idle window
        try:
            requests.get(url, timeout=30)
        except Exception:
            pass


if os.environ.get("ENABLE_KEEPALIVE", "1") == "1":
    import threading
    threading.Thread(target=_self_keepalive, daemon=True).start()


# ── Main Pages ────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/percfectprotect")
def percfect_protect():
    return render_template("percfectprotect.html")


@app.route("/dashboard")
@login_required
def dashboard():
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("*").eq("id", current_user.id).single().execute()
    user_data = res.data

    gens = supabase.table("generations")\
        .select("*")\
        .eq("user_id", current_user.id)\
        .order("created_at", desc=True)\
        .limit(12)\
        .execute()

    return render_template("dashboard.html", user=user_data, generations=gens.data)


# ── Account Settings ─────────────────────────────────────
SETTINGS_USER_FIELDS = (
    "username,email,display_name,birthday,picture_credits,video_credits,"
    "images_today,videos_today,created_at,stripe_customer_id,"
    "social_twitter,social_instagram,social_tiktok,social_youtube,social_website"
)


def _safe_user_update(user_id, updates: dict):
    payload = dict(updates)
    while payload:
        try:
            supabase.table("users").update(payload).eq("id", user_id).execute()
            return True, payload
        except Exception:
            optional = (
                "display_name", "stripe_customer_id", "stripe_subscription_plan",
                "social_twitter", "social_instagram", "social_tiktok",
                "social_youtube", "social_website",
            )
            removed = False
            for key in optional:
                if key in payload:
                    payload.pop(key)
                    removed = True
                    break
            if not removed:
                raise
    return False, {}


def _normalize_social(field: str, value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    if field == "social_website" and not value.startswith(("http://", "https://")):
        value = f"https://{value}"
    if field.startswith("social_") and field != "social_website":
        handle = value.lstrip("@").split("/")[-1].split("?")[0]
        prefixes = {
            "social_twitter": "https://x.com/",
            "social_instagram": "https://instagram.com/",
            "social_tiktok": "https://tiktok.com/@",
            "social_youtube": "https://youtube.com/@",
        }
        if value.startswith("http"):
            return value
        return prefixes.get(field, "") + handle
    return value


def _load_settings_user(user_id):
    try:
        res = supabase.table("users").select(SETTINGS_USER_FIELDS).eq("id", user_id).single().execute()
        return res.data or {}
    except Exception:
        res = supabase.table("users").select(
            "username,email,birthday,picture_credits,video_credits,images_today,videos_today,created_at"
        ).eq("id", user_id).single().execute()
        return res.data or {}


@app.context_processor
def inject_share_context():
    handle = ""
    if current_user.is_authenticated:
        try:
            handle = _twitter_handle(_load_settings_user(current_user.id))
        except Exception:
            pass
    return {"twitter_handle": handle}


def _ensure_stripe_customer(user_data: dict):
    if not stripe.api_key:
        return None
    existing = user_data.get("stripe_customer_id")
    if existing:
        return existing
    try:
        customer = stripe.Customer.create(
            email=user_data.get("email") or None,
            name=user_data.get("display_name") or user_data.get("username"),
            metadata={"user_id": str(current_user.id)},
        )
        _safe_user_update(current_user.id, {"stripe_customer_id": customer.id})
        return customer.id
    except Exception:
        return None


def _get_billing_info(stripe_customer_id):
    info = {"cards": [], "payments": [], "portal_available": bool(stripe.api_key)}
    if not stripe_customer_id or not stripe.api_key:
        return info
    try:
        methods = stripe.PaymentMethod.list(customer=stripe_customer_id, type="card", limit=5)
        for pm in methods.data:
            card = pm.card
            info["cards"].append({
                "brand": (card.brand or "card").title(),
                "last4": card.last4,
                "exp": f"{card.exp_month:02d}/{str(card.exp_year)[-2:]}",
            })
    except Exception:
        pass
    try:
        sessions = stripe.checkout.Session.list(customer=stripe_customer_id, limit=8)
        for s in sessions.data:
            if s.payment_status != "paid":
                continue
            pkg = CREDIT_PACKAGES.get((s.metadata or {}).get("package", ""), {})
            info["payments"].append({
                "date": datetime.datetime.fromtimestamp(s.created, datetime.timezone.utc).strftime("%b %d, %Y"),
                "amount": f"${s.amount_total / 100:.2f}",
                "package": pkg.get("name", "Credit purchase"),
            })
    except Exception:
        pass
    return info


@app.route("/settings/billing-portal")
@login_required
def settings_billing_portal():
    user_data = _load_settings_user(current_user.id)
    customer_id = _ensure_stripe_customer(user_data)
    if not customer_id:
        flash("Billing is not available right now. Please try again later.", "danger")
        return redirect(url_for("account_settings") + "#billing")

    base_url = request.host_url.rstrip("/")
    try:
        portal = stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=f"{base_url}/settings#billing",
        )
        return redirect(portal.url, code=303)
    except Exception:
        flash("Could not open billing portal. Enable Stripe Customer Portal in your Stripe dashboard.", "danger")
        return redirect(url_for("account_settings") + "#billing")


@app.route("/settings", methods=["GET", "POST"])
@login_required
def account_settings():
    user_data = _load_settings_user(current_user.id)
    success = None
    error = None
    active_tab = request.args.get("tab", "personal")

    if request.method == "POST":
        action = request.form.get("action")
        active_tab = request.form.get("tab", active_tab)

        if action == "personal":
            display_name = request.form.get("display_name", "").strip()
            birthday = request.form.get("birthday", "").strip()
            updates = {}
            if display_name:
                updates["display_name"] = display_name[:80]
            if birthday:
                updates["birthday"] = birthday
            if updates:
                _safe_user_update(current_user.id, updates)
                user_data.update(updates)
                success = "Personal info saved."
            else:
                error = "Nothing to update."

        elif action == "account":
            import re
            email = request.form.get("email", "").strip().lower()
            username = request.form.get("username", "").strip()
            updates = {}
            if email:
                if not re.match(r'^[^\s@]+@[^\s@]+\.[^\s@]+$', email):
                    error = "Enter a valid email address."
                else:
                    dup = supabase.table("users").select("id").eq("email", email).neq("id", current_user.id).execute()
                    if dup.data:
                        error = "That email is already in use."
                    else:
                        updates["email"] = email
            if not error and username and username != user_data.get("username"):
                if not re.match(r'^[a-zA-Z0-9_]{3,24}$', username):
                    error = "Username must be 3–24 characters (letters, numbers, underscore)."
                else:
                    dup = supabase.table("users").select("id").eq("username", username).execute()
                    if dup.data:
                        error = "That username is already taken."
                    else:
                        updates["username"] = username
            if not error and updates:
                _safe_user_update(current_user.id, updates)
                user_data.update(updates)
                success = "Account details saved."

        elif action == "social":
            updates = {}
            for field in ("social_twitter", "social_instagram", "social_tiktok", "social_youtube", "social_website"):
                updates[field] = _normalize_social(field, request.form.get(field, ""))
            _safe_user_update(current_user.id, updates)
            user_data.update(updates)
            success = "Social profiles saved."

        elif action == "promo":
            active_tab = "offers"
            result, err = _redeem_promo(current_user.id, request.form.get("code", ""))
            if err:
                error = err
            else:
                success = result["message"]
                user_data = _load_settings_user(current_user.id)

        elif action == "password":
            pw_res = supabase.table("users").select("password").eq("id", current_user.id).single().execute()
            stored_hash = (pw_res.data or {}).get("password", "")
            current_pw = request.form.get("current_password", "")
            new_pw = request.form.get("new_password", "")
            confirm_pw = request.form.get("confirm_password", "")
            if not check_password_hash(stored_hash, current_pw):
                error = "Current password is incorrect."
            elif len(new_pw) < 8:
                error = "New password must be at least 8 characters."
            elif new_pw != confirm_pw:
                error = "Passwords don't match."
            else:
                supabase.table("users").update({"password": generate_password_hash(new_pw)}).eq("id", current_user.id).execute()
                success = "Password updated."

    billing = _get_billing_info(user_data.get("stripe_customer_id"))
    checkout_promo = session.get("stripe_promo_code")
    return render_template(
        "settings.html",
        user=user_data,
        billing=billing,
        packages=CREDIT_PACKAGES,
        checkout_promo=checkout_promo,
        success=success,
        error=error,
        active_tab=active_tab,
    )


# ── PercfectStudios ───────────────────────────────────────
@app.route("/percfectstudios")
def percfectstudios():
    user_data = None
    if current_user.is_authenticated:
        reset_daily_if_needed(current_user.id)
        res = supabase.table("users").select("picture_credits,video_credits,images_today,videos_today").eq("id", current_user.id).single().execute()
        user_data = res.data
    return render_template("percfectstudios.html", user=user_data)


def _studio_library_rows(user_id):
    res = supabase.table("generations")\
        .select("id,output_url,prompt,type,created_at")\
        .eq("user_id", user_id)\
        .in_("type", ["image", "video"])\
        .order("created_at", desc=True)\
        .limit(100)\
        .execute()
    return res.data or []


@app.route("/percfectstudios/recent")
def recent_generations():
    """Legacy alias — returns [] when logged out."""
    if not current_user.is_authenticated:
        return jsonify([])
    try:
        return jsonify(_studio_library_rows(current_user.id))
    except Exception:
        return jsonify([])


@app.route("/percfectstudios/library")
@login_required
def studio_library():
    """Images and videos the current user generated in Studios (for the bottom gallery)."""
    try:
        return jsonify(_studio_library_rows(current_user.id))
    except Exception:
        return jsonify([])


@app.route("/percfectstudios/delete-generation", methods=["POST"])
@login_required
def delete_studio_generation():
    """Remove one saved image/video from the user's library."""
    gen_id = (request.form.get("id") or "").strip()
    if not gen_id:
        body = request.get_json(silent=True) or {}
        gen_id = (body.get("id") or "").strip()
    if not gen_id:
        return jsonify({"error": "Missing generation id."}), 400
    try:
        supabase.table("generations").delete()\
            .eq("id", gen_id).eq("user_id", current_user.id).execute()
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def _friendly_image_error(e) -> str:
    """Turn a raw xAI exception into a clear, user-facing reason. Credits are only
    charged on success, so a failure here never costs the user a credit — say so."""
    raw = str(e).lower()
    if any(k in raw for k in ("moderat", "policy", "safety", "flagged", "nsfw", "rejected",
                              "violat", "explicit", "blocked", "content filter", "not allowed")):
        return ("That prompt was rejected by the image provider's content filter, so no image "
                "was created. You were NOT charged a credit. Try rephrasing your prompt.")
    if "timeout" in raw or "timed out" in raw:
        return "The image provider timed out, so nothing was created. You were NOT charged — please try again."
    return "The image couldn't be generated. You were NOT charged a credit. Please try again."


@app.route("/percfectstudios/generate-image", methods=["POST"])
@login_required
def generate_image():
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits,images_today").eq("id", current_user.id).single().execute()
    user_data = res.data

    if not current_user.is_admin and _user_credits(user_data) <= 0:
        return jsonify({"error": "No credits remaining. Buy credits or redeem a coupon."}), 402

    prompt = request.form.get("prompt", "").strip()
    style = request.form.get("style", "")
    if not prompt:
        return jsonify({"error": "Prompt is required."}), 400

    full_prompt = _apply_style(prompt, style)
    source_image = _get_form_image_url()

    try:
        result = generate_image_xai(full_prompt, source_image)
        data = (result or {}).get("data") or []
        image_url = data[0].get("url") if data else None
        if not image_url:
            # Provider returned no image (often a silent content rejection).
            return jsonify({
                "error": "No image was returned — this usually means the prompt was filtered. "
                         "You were NOT charged a credit. Try rephrasing your prompt.",
                "charged": False,
            }), 422

        # Rehost to permanent storage so downloads and history don't 404 after xAI's
        # temp URL expires (~a day).
        image_url = _persist_image(image_url)

        if not current_user.is_admin:
            if not _apply_spend(current_user.id, user_data, 1, {"images_today": user_data["images_today"] + 1}):
                return jsonify({"error": "No credits remaining. Buy credits or redeem a coupon."}), 402

        supabase.table("generations").insert({
            "user_id": current_user.id,
            "type": "image",
            "prompt": full_prompt,
            "output_url": image_url,
            "created_at": datetime.datetime.utcnow().isoformat()
        }).execute()

        return jsonify({"url": image_url, "type": "image"})

    except Exception as e:
        return jsonify({"error": _friendly_image_error(e), "charged": False}), 422


@app.route("/percfectstudios/generate-batch", methods=["POST"])
@login_required
def generate_batch():
    """Generate a batch of images from one prompt. Runs concurrently, charges 1 credit
    per image that actually succeeds (failures are free), and returns all the URLs."""
    BATCH_N = 10
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits,images_today").eq("id", current_user.id).single().execute()
    user_data = res.data

    prompt = request.form.get("prompt", "").strip()
    style = request.form.get("style", "")
    if not prompt:
        return jsonify({"error": "Prompt is required."}), 400
    bal = _user_credits(user_data)
    if not current_user.is_admin and bal < BATCH_N:
        return jsonify({"error": f"A batch of {BATCH_N} needs {BATCH_N} credits — you have "
                                 f"{bal}. Buy credits or redeem a coupon code."}), 402

    full_prompt = _apply_style(prompt, style)
    source_image = _get_form_image_url()

    from concurrent.futures import ThreadPoolExecutor

    def _one(_i):
        try:
            r = generate_image_xai(full_prompt, source_image)
            data = (r or {}).get("data") or []
            u = data[0].get("url") if data else None
            # Rehost each result permanently (runs concurrently with the others).
            return _persist_image(u) if u else None
        except Exception:
            return None

    urls = []
    with ThreadPoolExecutor(max_workers=BATCH_N) as ex:
        for u in ex.map(_one, range(BATCH_N)):
            if u:
                urls.append(u)

    made = len(urls)
    if made and not current_user.is_admin:
        _apply_spend(current_user.id, user_data, made, {"images_today": user_data["images_today"] + made})

    now = datetime.datetime.utcnow().isoformat()
    for u in urls:
        try:
            supabase.table("generations").insert({
                "user_id": current_user.id, "type": "image",
                "prompt": full_prompt, "output_url": u, "created_at": now,
            }).execute()
        except Exception:
            pass

    if not made:
        return jsonify({"error": "None of the batch images generated — the prompt may have been "
                                 "filtered. You were NOT charged.", "charged": 0}), 422
    return jsonify({"urls": urls, "made": made, "failed": BATCH_N - made, "charged": made})


@app.route("/percfectstudios/generate-video", methods=["POST"])
@login_required
def generate_video():
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits,videos_today").eq("id", current_user.id).single().execute()
    user_data = res.data

    prompt = request.form.get("prompt", "").strip()
    image_url = _get_form_image_url()
    duration = int(request.form.get("duration", 6))
    duration = max(5, min(15, duration))  # clamp 5-15 seconds

    cost = video_cost(duration)
    bal = _user_credits(user_data)
    if not current_user.is_admin and bal < cost:
        return jsonify({
            "error": f"Not enough credits. This {duration}s video needs {cost} credits "
                     f"({VIDEO_CREDITS_PER_SECOND}/sec) — you have {bal}.",
        }), 402

    if not prompt:
        return jsonify({"error": "Prompt is required."}), 400

    try:
        result = generate_video_xai(prompt, image_url, duration)
        video_url = (result.get("video") or {}).get("url") \
            or result.get("url") \
            or (result.get("data") or [{}])[0].get("url")
        video_url = _persist_video(video_url)  # rehost so the clip doesn't expire

        if not current_user.is_admin:
            if not _apply_spend(current_user.id, user_data, cost, {"videos_today": user_data["videos_today"] + 1}):
                return jsonify({"error": "Not enough credits for this video length."}), 402

        supabase.table("generations").insert({
            "user_id": current_user.id,
            "type": "video",
            "prompt": prompt,
            "output_url": video_url,
            "created_at": datetime.datetime.utcnow().isoformat()
        }).execute()

        return jsonify({"url": video_url, "type": "video", "charged": cost})

    except Exception as e:
        app.logger.exception("video generation failed")
        return jsonify({"error": str(e)}), 500


@app.route("/percfectstudios/extend-video", methods=["POST"])
@login_required
def extend_video():
    """Add a fixed 6-second continuation to an existing video via xAI's native
    extend. Costs EXTEND_SECONDS credits. Used by both the studio and the
    character page (same cost, same behaviour)."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits,videos_today").eq("id", current_user.id).single().execute()
    user_data = res.data

    prompt = (request.form.get("prompt") or "").strip()
    if not prompt:
        prompt = "extend this video"
    elif not prompt.lower().startswith("extend this video"):
        prompt = f"extend this video {prompt}"

    # User picks how many seconds to add (defaults to 6); clamp to a safe range.
    try:
        secs = int(request.form.get("duration", EXTEND_SECONDS))
    except (TypeError, ValueError):
        secs = EXTEND_SECONDS
    secs = max(2, min(EXTEND_MAX_SECONDS, secs))

    try:
        video_input = _get_extend_video_input()
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    if not video_input:
        return jsonify({"error": "No video to extend — drop an MP4 or paste a public video URL."}), 400

    cost = video_cost(secs)
    bal = _user_credits(user_data)
    if not current_user.is_admin and bal < cost:
        return jsonify({"error": f"Extending by {secs}s costs {cost} credits "
                                 f"({VIDEO_CREDITS_PER_SECOND}/sec) — you have {bal}. "
                                 f"Grab more credits or pick a shorter extend."}), 402

    try:
        result = extend_video_xai(prompt, video_input, secs)
        new_url = _xai_video_url_from_result(result, label="Video extension")
        new_url = _persist_video(new_url)  # rehost so the extended clip doesn't expire
        if not new_url:
            raise Exception("Extended video could not be saved.")

        if not current_user.is_admin:
            if not _apply_spend(current_user.id, user_data, cost, {"videos_today": user_data["videos_today"] + 1}):
                return jsonify({"error": "Not enough credits to extend this video."}), 402

        supabase.table("generations").insert({
            "user_id": current_user.id,
            "type": "video",
            "prompt": f"[+{secs}s extend] {prompt}",
            "output_url": new_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()

        return jsonify({"url": new_url, "type": "video", "extended": True})

    except Exception as e:
        app.logger.exception("video extend failed")
        msg = str(e)
        # Give a human reason for the most likely rejection: source clip too long.
        if any(w in msg.lower() for w in ("duration", "length", "too long", "8.7", "invalid")):
            msg = ("This clip can't be extended — the source is likely too long. "
                   "Extend works best on shorter clips (around 8 seconds or under). "
                   "No credits were charged.")
        else:
            msg = f"Couldn't extend the video: {msg}. No credits were charged."
        return jsonify({"error": msg}), 502


# ── Promo / Offers ────────────────────────────────────────
def _normalize_promo_code(code: str) -> str:
    return "".join((code or "").upper().split())


def _lookup_stripe_promo(code: str):
    if not stripe.api_key:
        return None
    try:
        promos = stripe.PromotionCode.list(code=_normalize_promo_code(code), active=True, limit=1)
        if promos.data:
            return promos.data[0].id
    except Exception:
        pass
    return None


def _redeem_db_promo(user_id, code: str):
    normalized = _normalize_promo_code(code)
    if not normalized:
        return None, "Enter a promo code."

    try:
        res = supabase.table("promo_codes").select("*").eq("code", normalized).eq("active", True).maybe_single().execute()
    except Exception:
        return None, "Promo codes are not set up yet. Run the promo_codes SQL in Supabase."

    promo = res.data
    if not promo:
        return None, None

    if promo.get("expires_at"):
        try:
            expires = datetime.datetime.fromisoformat(str(promo["expires_at"]).replace("Z", "+00:00"))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=datetime.timezone.utc)
            if expires < datetime.datetime.now(datetime.timezone.utc):
                return None, "This promo code has expired."
        except Exception:
            pass

    max_uses = promo.get("max_uses")
    if max_uses is not None and (promo.get("uses_count") or 0) >= max_uses:
        return None, "This promo code has reached its usage limit."

    try:
        prior = supabase.table("promo_redemptions").select("id").eq("user_id", user_id).eq("promo_code_id", promo["id"]).execute()
        if prior.data and len(prior.data) >= (promo.get("max_uses_per_user") or 1):
            return None, "You have already redeemed this code."
    except Exception:
        pass

    img = int(promo.get("image_credits") or 0)
    vid = int(promo.get("video_credits") or 0)
    if img <= 0 and vid <= 0:
        return None, "This promo code has no credits attached."

    user_res = supabase.table("users").select("picture_credits,video_credits").eq("id", user_id).single().execute()
    u = user_res.data or {}
    _grant_credits(user_id, img + vid)

    try:
        supabase.table("promo_redemptions").insert({
            "user_id": user_id,
            "promo_code_id": promo["id"],
        }).execute()
        supabase.table("promo_codes").update({
            "uses_count": (promo.get("uses_count") or 0) + 1,
        }).eq("id", promo["id"]).execute()
    except Exception:
        pass

    parts = []
    if img:
        parts.append(f"{img} credits")
    if vid:
        parts.append(f"{vid} video seconds")
    msg = f"Code redeemed! Added {' and '.join(parts)}."
    if promo.get("description"):
        msg = f"{promo['description']} — {msg}"
    return {"ok": True, "message": msg, "image_credits": img, "video_credits": vid}, None


def _redeem_promo(user_id, code: str):
    result, db_err = _redeem_db_promo(user_id, code)
    if result:
        return result, None
    if db_err and "not set up" not in db_err:
        return None, db_err

    stripe_id = _lookup_stripe_promo(code)
    if stripe_id:
        session["stripe_promo_id"] = stripe_id
        session["stripe_promo_code"] = _normalize_promo_code(code)
        session.modified = True
        return {
            "ok": True,
            "checkout_only": True,
            "message": f"Discount code {_normalize_promo_code(code)} will apply at checkout.",
        }, None

    return None, db_err or "Invalid or expired promo code."


@app.route("/redeem-promo", methods=["POST"])
@login_required
def redeem_promo():
    code = request.form.get("code", "").strip()
    if request.is_json:
        code = (request.get_json() or {}).get("code", code).strip()

    result, err = _redeem_promo(current_user.id, code)
    wants_json = request.is_json or "application/json" in request.headers.get("Accept", "")

    if err:
        if wants_json:
            return jsonify({"error": err}), 400
        flash(err, "danger")
        return redirect(request.referrer or url_for("buy_credits"))

    if wants_json:
        return jsonify(result)

    flash(result["message"], "success")
    dest = request.form.get("redirect") or request.referrer or url_for("buy_credits")
    if "#" in dest:
        return redirect(dest)
    tab = request.form.get("tab", "offers")
    if "settings" in dest:
        return redirect(url_for("account_settings") + f"#{tab}")
    return redirect(dest)


# ── Stripe: Buy Credits ───────────────────────────────────
@app.route("/buy-credits")
@login_required
def buy_credits():
    return render_template(
        "buy_credits.html",
        packages=CREDIT_PACKAGES,
        subscriptions=SUBSCRIPTION_PLANS,
        video_rate=VIDEO_CREDITS_PER_SECOND,
        stripe_pk=os.getenv("STRIPE_PUBLISHABLE_KEY"),
        checkout_promo=session.get("stripe_promo_code"),
    )


@app.route("/create-checkout-session", methods=["POST"])
@login_required
def create_checkout_session():
    package_key = request.form.get("package")
    pkg = CREDIT_PACKAGES.get(package_key)
    if not pkg:
        flash("Invalid package.", "danger")
        return redirect(url_for("buy_credits"))
    if not stripe.api_key:
        flash("Payments are not configured.", "danger")
        return redirect(url_for("buy_credits"))

    user_data = _load_settings_user(current_user.id)
    customer_id = _ensure_stripe_customer(user_data)
    base_url = request.host_url.rstrip("/")
    bonus_pct = _subscription_bonus_pct(current_user.id)
    grant_credits = topup_bonus_credits(pkg["credits"], bonus_pct)
    checkout_kwargs = {
        "payment_method_types": ["card"],
        "line_items": [package_line_item(pkg)],
        "mode": "payment",
        "success_url": f"{base_url}/payment-success?session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base_url}/buy-credits",
        "metadata": {
            "user_id": str(current_user.id),
            "package": package_key,
            "credits": str(grant_credits),
            "bonus_pct": str(bonus_pct),
        },
    }
    if customer_id:
        checkout_kwargs["customer"] = customer_id
    elif user_data.get("email"):
        checkout_kwargs["customer_email"] = user_data["email"]

    promo_id = session.pop("stripe_promo_id", None)
    if promo_id:
        checkout_kwargs["discounts"] = [{"promotion_code": promo_id}]
    elif request.form.get("promo_code"):
        stripe_id = _lookup_stripe_promo(request.form.get("promo_code"))
        if stripe_id:
            checkout_kwargs["discounts"] = [{"promotion_code": stripe_id}]

    session_stripe = stripe.checkout.Session.create(**checkout_kwargs)
    return redirect(session_stripe.url, code=303)


@app.route("/create-subscription-checkout", methods=["POST"])
@login_required
def create_subscription_checkout():
    plan_key = request.form.get("plan")
    plan = SUBSCRIPTION_PLANS.get(plan_key)
    if not plan:
        flash("Invalid subscription plan.", "danger")
        return redirect(url_for("buy_credits"))
    if not stripe.api_key:
        flash("Payments are not configured.", "danger")
        return redirect(url_for("buy_credits"))

    user_data = _load_settings_user(current_user.id)
    customer_id = _ensure_stripe_customer(user_data)
    base_url = request.host_url.rstrip("/")
    checkout_kwargs = {
        "payment_method_types": ["card"],
        "line_items": [subscription_line_item(plan)],
        "mode": "subscription",
        "success_url": f"{base_url}/payment-success?session_id={{CHECKOUT_SESSION_ID}}",
        "cancel_url": f"{base_url}/buy-credits",
        "metadata": {
            "user_id": str(current_user.id),
            "subscription_plan": plan_key,
            "credits": str(plan["credits_per_month"]),
        },
    }
    if customer_id:
        checkout_kwargs["customer"] = customer_id
    elif user_data.get("email"):
        checkout_kwargs["customer_email"] = user_data["email"]

    session_stripe = stripe.checkout.Session.create(**checkout_kwargs)
    return redirect(session_stripe.url, code=303)


@app.route("/create-embedded-checkout-session", methods=["POST"])
@login_required
def create_embedded_checkout_session():
    """Stripe Embedded Checkout — pay in-page without losing builder state."""
    payload = request.get_json(silent=True) or {}
    package_key = request.form.get("package") or payload.get("package")
    pkg = CREDIT_PACKAGES.get(package_key)
    if not pkg:
        return jsonify({"error": "Invalid package."}), 400
    if not stripe.api_key:
        return jsonify({"error": "Payments are not configured."}), 503

    user_data = _load_settings_user(current_user.id)
    customer_id = _ensure_stripe_customer(user_data)
    base_url = request.host_url.rstrip("/")
    return_flow = request.form.get("return_flow") or payload.get("return_flow") or ""
    return_path = "/studios/percfectcharacter" if return_flow == "character_pack" else "/buy-credits"
    bonus_pct = _subscription_bonus_pct(current_user.id)
    grant_credits = topup_bonus_credits(pkg["credits"], bonus_pct)
    checkout_kwargs = {
        "payment_method_types": ["card"],
        "line_items": [package_line_item(pkg)],
        "mode": "payment",
        "ui_mode": "embedded",
        "return_url": f"{base_url}{return_path}?payment=complete&session_id={{CHECKOUT_SESSION_ID}}",
        "metadata": {
            "user_id": str(current_user.id),
            "package": package_key,
            "return_flow": return_flow,
            "credits": str(grant_credits),
            "bonus_pct": str(bonus_pct),
        },
    }
    if customer_id:
        checkout_kwargs["customer"] = customer_id
    elif user_data.get("email"):
        checkout_kwargs["customer_email"] = user_data["email"]

    promo_id = session.get("stripe_promo_id")
    if promo_id:
        checkout_kwargs["discounts"] = [{"promotion_code": promo_id}]
    else:
        code = request.form.get("promo_code") or payload.get("promo_code")
        if code:
            stripe_id = _lookup_stripe_promo(code)
            if stripe_id:
                checkout_kwargs["discounts"] = [{"promotion_code": stripe_id}]

    try:
        session_stripe = stripe.checkout.Session.create(**checkout_kwargs)
        return jsonify({"client_secret": session_stripe.client_secret})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/user-credits")
@login_required
def api_user_credits():
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits").eq(
        "id", current_user.id
    ).single().execute()
    u = res.data or {}
    bal = _user_credits(u)
    return jsonify({
        "credits": bal,
        "picture_credits": bal,
        "video_credits": bal,
    })


def _grant_credits_once(payment_id, user_id, credits: int, *, package_key: str = "", meta: dict = None) -> bool:
    """Idempotent credit grant keyed on Stripe session or invoice id."""
    if not payment_id or user_id is None or credits <= 0:
        return False
    try:
        uid = int(user_id)
    except (TypeError, ValueError):
        return False

    try:
        supabase.table("processed_payments").insert({
            "session_id": payment_id,
            "user_id": uid,
            "package": package_key or (meta or {}).get("subscription_plan") or "credits",
            "image_credits": int(credits),
            "video_credits": 0,
        }).execute()
    except Exception:
        return False

    try:
        _grant_credits(uid, int(credits))
        _safe_user_update(uid, {"has_purchased": True})
        plan = (meta or {}).get("subscription_plan")
        if plan:
            _safe_user_update(uid, {"stripe_subscription_plan": plan})
        return True
    except Exception:
        try:
            supabase.table("processed_payments").delete().eq("session_id", payment_id).execute()
        except Exception:
            pass
        raise


def _grant_purchase(session_id, user_id, package_key, meta=None) -> bool:
    """One-time pack purchase."""
    if not session_id or user_id is None:
        return False
    meta = meta or {}
    credits = int(meta.get("credits") or 0)
    pkg = CREDIT_PACKAGES.get(package_key or "")
    if credits <= 0 and pkg:
        bonus_pct = int(meta.get("bonus_pct") or 0)
        credits = topup_bonus_credits(pkg["credits"], bonus_pct)
    if credits <= 0:
        return False
    return _grant_credits_once(session_id, user_id, credits, package_key=package_key or "", meta=meta)


def _grant_subscription(payment_id, user_id, plan_key, meta=None) -> bool:
    plan = SUBSCRIPTION_PLANS.get(plan_key or "")
    if not plan:
        return False
    credits = int((meta or {}).get("credits") or plan["credits_per_month"])
    return _grant_credits_once(payment_id, user_id, credits, package_key=f"sub:{plan_key}", meta={"subscription_plan": plan_key, **(meta or {})})


@app.route("/payment-success")
@login_required
def payment_success():
    session_id = request.args.get("session_id")
    if not session_id:
        return redirect(url_for("dashboard"))

    session = stripe.checkout.Session.retrieve(session_id)
    meta = session.metadata or {}
    if str(meta.get("user_id")) != str(current_user.id):
        return redirect(url_for("account_settings") + "#billing")

    if session.customer:
        _safe_user_update(current_user.id, {"stripe_customer_id": session.customer})

    granted = False
    credits_added = int(meta.get("credits") or 0)
    if session.mode == "subscription" and session.payment_status in ("paid", "no_payment_required"):
        granted = _grant_subscription(session_id, current_user.id, meta.get("subscription_plan"), meta)
        plan = SUBSCRIPTION_PLANS.get(meta.get("subscription_plan") or "")
        if granted and plan:
            credits_added = plan["credits_per_month"]
    elif session.payment_status == "paid":
        granted = _grant_purchase(session_id, current_user.id, meta.get("package"), meta)
        if credits_added <= 0:
            pkg = CREDIT_PACKAGES.get(meta.get("package") or "")
            if pkg:
                credits_added = topup_bonus_credits(pkg["credits"], int(meta.get("bonus_pct") or 0))

    if granted and credits_added:
        flash(f"Payment successful! Added {credits_added} credits to your wallet.", "success")
    elif credits_added or meta.get("package") or meta.get("subscription_plan"):
        flash("Payment received — your credits are on your account.", "info")

    return redirect(url_for("account_settings") + "#billing")


@app.route("/webhook", methods=["POST"])
def stripe_webhook():
    payload = request.get_data()
    sig_header = request.headers.get("Stripe-Signature", "")

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except (ValueError, stripe.error.SignatureVerificationError):
        return "", 400

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        meta = session.get("metadata", {}) or {}
        sid = session.get("id")
        if session.get("mode") == "subscription":
            if session.get("payment_status") in ("paid", "no_payment_required"):
                _grant_subscription(sid, meta.get("user_id"), meta.get("subscription_plan"), meta)
        elif session.get("payment_status") == "paid":
            _grant_purchase(sid, meta.get("user_id"), meta.get("package"), meta)

    elif event["type"] == "invoice.payment_succeeded":
        inv = event["data"]["object"]
        if inv.get("billing_reason") == "subscription_cycle":
            sub_id = inv.get("subscription")
            meta = inv.get("metadata", {}) or {}
            user_id = meta.get("user_id")
            plan_key = meta.get("subscription_plan")
            if sub_id:
                try:
                    sub = stripe.Subscription.retrieve(sub_id)
                    sm = sub.get("metadata") or {}
                    user_id = user_id or sm.get("user_id")
                    plan_key = plan_key or sm.get("subscription_plan")
                except Exception:
                    pass
            if not user_id and inv.get("customer"):
                try:
                    ures = supabase.table("users").select("id,stripe_subscription_plan")\
                        .eq("stripe_customer_id", inv.get("customer")).limit(1).execute()
                    if ures.data:
                        user_id = ures.data[0]["id"]
                        plan_key = plan_key or ures.data[0].get("stripe_subscription_plan")
                except Exception:
                    pass
            plan = SUBSCRIPTION_PLANS.get(plan_key or "")
            if user_id and plan:
                inv_meta = {"credits": str(plan["credits_per_month"]), "subscription_plan": plan_key}
                _grant_subscription(inv.get("id"), user_id, plan_key, inv_meta)

    return "", 200


# ── Kodi page ─────────────────────────────────────────────
@app.route("/kodi-setup")
@app.route("/kodi-page")
def kodi():
    """Kodi install guide — use /kodi-setup on Vercel; /kodi serves repo zip."""
    api_key = None
    if current_user.is_authenticated:
        res = supabase.table("users").select("api_key1").eq("id", current_user.id).single().execute()
        api_key = res.data.get("api_key1") if res.data else None
    return render_template("kodi.html", api_key=api_key)


# ── API key auth decorator ────────────────────────────────
def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        key = request.headers.get("X-API-Key") or (request.get_json(silent=True) or {}).get("api_key")
        if not key:
            return jsonify({"error": "API key required"}), 401
        res = supabase.table("users").select("*")\
            .or_(f"api_key1.eq.{key},api_key2.eq.{key}")\
            .limit(1).execute()
        if not res.data:
            return jsonify({"error": "Invalid API key"}), 401
        g.api_user = res.data[0]
        return f(*args, **kwargs)
    return decorated


# ── Kodi / external API ───────────────────────────────────
@app.route("/api/generate/image", methods=["POST"])
@require_api_key
def api_generate_image():
    body = request.get_json(silent=True) or {}
    prompt = body.get("prompt", "").strip()
    num_images = int(body.get("num_images", 10))
    if not prompt:
        return jsonify({"error": "prompt is required"}), 400
    try:
        urls = generate_image_fal(prompt, num_images)
        if not urls:
            return jsonify({"error": "No images returned from fal"}), 500
        user = g.api_user
        for url in urls:
            supabase.table("generations").insert({
                "user_id": user["id"], "type": "image",
                "prompt": prompt, "output_url": url,
                "created_at": datetime.datetime.utcnow().isoformat(),
            }).execute()
        return jsonify({"urls": urls, "url": urls[0], "type": "image"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/generate/video", methods=["POST"])
@require_api_key
def api_generate_video():
    user = g.api_user
    bal = _user_credits(user)
    if bal <= 0:
        return jsonify({"error": "No credits remaining. Buy credits or redeem a coupon."}), 402

    body = request.get_json(silent=True) or {}
    prompt = body.get("prompt", "").strip()
    image_url = body.get("image_url", "").strip() or None
    duration = int(body.get("duration", 6))
    duration = max(5, min(15, duration))
    if not prompt:
        return jsonify({"error": "prompt is required"}), 400
    cost = video_cost(duration)
    if bal < cost:
        return jsonify({"error": f"Not enough credits. Need {cost} for {duration}s video — you have {bal}."}), 402

    try:
        result = generate_video_xai(prompt, image_url, duration)
        video_url = (result.get("video") or {}).get("url") \
            or result.get("url") \
            or (result.get("data") or [{}])[0].get("url")

        _apply_spend(user["id"], user, cost, {"videos_today": user.get("videos_today", 0) + 1})

        supabase.table("generations").insert({
            "user_id": user["id"], "type": "video",
            "prompt": prompt, "output_url": video_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()

        return jsonify({"url": video_url, "type": "video"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/gallery", methods=["GET"])
@require_api_key
def api_gallery():
    user = g.api_user
    res = supabase.table("generations")\
        .select("*").eq("user_id", user["id"])\
        .order("created_at", desc=True).limit(50).execute()
    return jsonify(res.data)


# ── Kodi activation flow ─────────────────────────────────

@app.route("/kodi-activate")
def kodi_activate_page():
    device_code = request.args.get("device", "")
    return render_template("kodi_activate.html", device_code=device_code)


@app.route("/api/kodi/activate", methods=["POST"])
def kodi_activate_api():
    import random, string
    data = request.get_json() or {}
    action = data.get("action")
    device_code = data.get("device_code", "")

    if action == "signup":
        user, err = _do_register(
            data.get("username", "").strip(),
            data.get("password", ""),
            data.get("birthday", ""),
            ip=_get_client_ip(),
            email=data.get("email", "").strip().lower(),
        )
        if err:
            return jsonify({"error": err}), 400
    elif action == "login":
        user, err = _do_login(
            data.get("username", "").strip(),
            data.get("password", ""),
        )
        if err:
            return jsonify({"error": err}), 401
    else:
        return jsonify({"error": "Invalid action"}), 400

    try:
        # Generate 6-digit PIN
        pin = ''.join(random.choices(string.digits, k=6))
        expires = (datetime.datetime.now(datetime.timezone.utc)
                   + datetime.timedelta(minutes=10)).isoformat()

        # Store or update kodi session
        dc = device_code or str(uuid.uuid4())
        existing = supabase.table("kodi_sessions").select("id").eq("device_code", dc).execute()
        if existing.data:
            supabase.table("kodi_sessions").update({
                "user_id": user.id, "pin": pin, "activated": True,
                "expires_at": expires,
            }).eq("device_code", dc).execute()
        else:
            supabase.table("kodi_sessions").insert({
                "device_code": dc,
                "user_id": user.id, "pin": pin, "activated": True,
                "expires_at": expires,
            }).execute()

        # Get current credits
        res = supabase.table("users").select("picture_credits,video_credits,api_key1") \
            .eq("id", user.id).single().execute()
        credits = res.data or {}

        return jsonify({
            "pin": pin,
            "username": user.username,
            "image_credits": credits.get("picture_credits", 0),
            "video_credits": credits.get("video_credits", 0),
        })
    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}"}), 500


@app.route("/api/kodi/verify", methods=["POST"])
def kodi_verify():
    """Fire Stick calls this with device_code + PIN to get api_key."""
    data = request.get_json() or {}
    device_code = data.get("device_code", "")
    pin = data.get("pin", "")

    session = supabase.table("kodi_sessions").select("*") \
        .eq("device_code", device_code).eq("pin", pin).execute()
    if not session.data:
        return jsonify({"error": "Invalid code. Try again."}), 401

    row = session.data[0]
    # Check expiry
    expires_str = str(row["expires_at"]).replace('Z', '+00:00')
    expires = datetime.datetime.fromisoformat(expires_str)
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=datetime.timezone.utc)
    if datetime.datetime.now(datetime.timezone.utc) > expires:
        return jsonify({"error": "Code expired. Please re-scan the QR code."}), 401

    # Mark activated
    supabase.table("kodi_sessions").update({"activated": True}) \
        .eq("id", row["id"]).execute()

    # Return api_key + credits
    user_res = supabase.table("users") \
        .select("api_key1,picture_credits,video_credits,username") \
        .eq("id", row["user_id"]).single().execute()
    u = user_res.data or {}

    return jsonify({
        "api_key": u.get("api_key1"),
        "username": u.get("username"),
        "image_credits": u.get("picture_credits", 0),
        "video_credits": u.get("video_credits", 0),
    })


@app.route("/api/kodi/poll/<device_code>")
def kodi_poll(device_code):
    """Fire Stick polls this while waiting for phone activation."""
    session = supabase.table("kodi_sessions").select("*") \
        .eq("device_code", device_code).execute()
    if not session.data:
        return jsonify({"status": "waiting"})

    row = session.data[0]
    expires_str = str(row["expires_at"]).replace('Z', '+00:00')
    expires = datetime.datetime.fromisoformat(expires_str)
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=datetime.timezone.utc)
    if datetime.datetime.now(datetime.timezone.utc) > expires:
        return jsonify({"status": "expired"})

    if not row.get("activated"):
        return jsonify({"status": "waiting"})

    user_res = supabase.table("users") \
        .select("api_key1,picture_credits,video_credits,username") \
        .eq("id", row["user_id"]).single().execute()
    u = user_res.data or {}

    return jsonify({
        "status": "activated",
        "api_key": u.get("api_key1"),
        "username": u.get("username"),
        "image_credits": u.get("picture_credits", 0),
        "video_credits": u.get("video_credits", 0),
    })


# In-memory TV prompt relay (device_code -> prompt text)
_tv_prompts = {}


@app.route("/api/tv/prompt", methods=["POST"])
def tv_send_prompt():
    data = request.get_json(silent=True) or {}
    device_code = (data.get("device_code") or "").strip()
    prompt = (data.get("prompt") or "").strip()
    if not device_code or not prompt:
        return jsonify({"error": "device_code and prompt required"}), 400
    _tv_prompts[device_code] = prompt
    return jsonify({"ok": True})


@app.route("/api/tv/prompt/<device_code>")
def tv_get_prompt(device_code):
    prompt = _tv_prompts.pop(device_code, None)
    if prompt:
        return jsonify({"prompt": prompt})
    return jsonify({"prompt": None})


@app.route("/api/kodi/credits")
@require_api_key
def kodi_credits():
    """Fire Stick polls this for live credit balance."""
    u = g.api_user
    return jsonify({
        "image_credits": u.get("picture_credits", 0),
        "video_credits": u.get("video_credits", 0),
        "username": u.get("username"),
    })


def _build_princess_prompt(character, scene, style, extra=""):
    parts = [
        PRINCESS_STYLES.get(style, PRINCESS_STYLES["3d"]),
        PRINCESS_CHARACTERS.get(character, ""),
        PRINCESS_SCENES.get(scene, ""),
        extra.strip(),
        "masterpiece, best quality, sharp focus, beautiful composition",
    ]
    return ", ".join(p for p in parts if p)


def _princess_guest_remaining():
    today = datetime.date.today().isoformat()
    key = f"princess_uses_{today}"
    used = int(session.get(key, 0))
    return max(0, GUEST_PRINCESS_DAILY_LIMIT - used), used


def _increment_princess_guest_usage():
    today = datetime.date.today().isoformat()
    key = f"princess_uses_{today}"
    session[key] = int(session.get(key, 0)) + 1
    session.modified = True


@app.route("/percfectpictures")
def percfect_pictures():
    if not _princess_page_enabled():
        return redirect("/")
    return render_template("percfect_pictures.html")


def _render_princess_generator_page():
    if not _princess_page_enabled():
        return redirect("/")
    user_data = None
    if current_user.is_authenticated:
        reset_daily_if_needed(current_user.id)
        res = supabase.table("users").select("picture_credits,video_credits").eq(
            "id", current_user.id
        ).single().execute()
        user_data = res.data
    return render_template(
        "percfect_pictures2.html",
        user=user_data,
        princess_keys=PRINCESS_KEYS,
        page_path=request.path,
    )


@app.route("/percfectprincess")
@app.route("/percfectpictures2.0")
@app.route("/percfectpictures2")
@app.route("/percfectprincesses")
@app.route("/percper")
@app.route("/percfectper")
def princess_generator_page():
    # Princess + Pictures 2.0 taken down → coming soon (files kept in repo).
    return render_template("coming_soon.html")


# Unlisted subpage only — not linked from nav/homepage (iwat Perchance UI + paywall).
PP_PRIVATE_SLUG = "percfectslutstudios"


@app.route("/percfectstudios/session-info")
def session_info():
    """Lightweight JSON for generator page (credits, login)."""
    if not current_user.is_authenticated:
        return jsonify({"logged_in": False})
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits").eq(
        "id", current_user.id
    ).single().execute()
    bal = _user_credits(res.data or {})
    return jsonify({
        "logged_in": True,
        "credits": bal,
        "picture_credits": bal,
    })


@app.route(f"/{PP_PRIVATE_SLUG}", strict_slashes=False)
def perfect_princess_private():
    """Unlisted private page — Perchance engine in iframe + paywall on parent."""
    if not _princess_page_enabled():
        return redirect("/")
    return render_template("percfectslutstudios_host.html")


@app.route("/percfectprincesses/generate", methods=["POST"])
def princess_generate():
    if not _princess_page_enabled():
        return jsonify({"error": "The princess generator has been taken down."}), 503
    if not current_user.is_authenticated:
        remaining, used = _princess_guest_remaining()
        if remaining <= 0:
            return jsonify({
                "error": f"Daily free limit reached ({GUEST_PRINCESS_DAILY_LIMIT}/day). Sign up free for unlimited princesses + studio access.",
                "limit_reached": True,
            }), 429

    character = request.form.get("character", "ariel")
    scene = request.form.get("scene", "castle")
    style = request.form.get("style", "3d")
    extra = request.form.get("prompt", "").strip()
    if character not in PRINCESS_CHARACTERS:
        character = "ariel"
    if scene not in PRINCESS_SCENES:
        scene = "castle"
    if style not in PRINCESS_STYLES:
        style = "3d"

    full_prompt = _build_princess_prompt(character, scene, style, extra)

    try:
        result = generate_image_xai(full_prompt)
        image_url = result["data"][0]["url"]

        if not current_user.is_authenticated:
            _increment_princess_guest_usage()
            remaining, _ = _princess_guest_remaining()
        else:
            remaining = None
            try:
                supabase.table("generations").insert({
                    "user_id": current_user.id,
                    "type": "image",
                    "prompt": full_prompt,
                    "output_url": image_url,
                    "created_at": datetime.datetime.utcnow().isoformat(),
                }).execute()
            except Exception:
                pass

        return jsonify({"url": image_url, "prompt": full_prompt, "remaining": remaining})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Percfect Characters ───────────────────────────────────
def _load_bytes(url: str) -> bytes:
    if url.startswith("data:"):
        return base64.b64decode(url.split(",", 1)[1])
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    return r.content


def _user_has_purchased(user_id) -> bool:
    try:
        res = supabase.table("users").select("has_purchased,is_admin").eq("id", user_id).single().execute()
        d = res.data or {}
        return bool(d.get("is_admin")) or bool(d.get("has_purchased"))
    except Exception:
        return False


def _serialize_character(c: dict) -> dict:
    return {
        "id": c.get("id"),
        "name": c.get("name"),
        "gender": c.get("gender"),
        "prompt": c.get("prompt") or "",
        "images": c.get("images") or [],
        "primary_image_url": c.get("primary_image_url"),
        "spin_video_url": c.get("spin_video_url"),
        "motion_profile": c.get("motion_profile") or {},
    }


@app.route("/studios/percfectcharacter")
def percfect_character():
    user_data = None
    if current_user.is_authenticated:
        reset_daily_if_needed(current_user.id)
        res = supabase.table("users").select(
            "picture_credits,video_credits,images_today,videos_today,has_purchased"
        ).eq("id", current_user.id).single().execute()
        user_data = res.data
    return render_template(
        "percfect_character.html",
        user=user_data,
        packages=CREDIT_PACKAGES,
        stripe_pk=os.getenv("STRIPE_PUBLISHABLE_KEY"),
        pack_cost=CHARACTER_PACK_CREDIT_COST,
        character_spin_enabled=_character_spin_enabled(),
    )


@app.route("/studios/percfectcharacter/generate-one", methods=["POST"])
@login_required
def character_generate_one():
    """Step 1: generate a SINGLE shot for the user to approve (1 credit)."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,images_today").eq("id", current_user.id).single().execute()
    u = res.data

    if not current_user.is_admin and u["picture_credits"] < 1:
        return jsonify({"error": "You need 1 credit. Buy credits or redeem a coupon code."}), 402

    source_image = _get_form_image_url()
    description = request.form.get("description", "").strip()
    gender = request.form.get("gender", "").strip()
    if not source_image and not description:
        return jsonify({"error": "Upload a photo or describe your character."}), 400

    prompt = build_character_prompt(description, gender, bool(source_image))
    try:
        r = generate_image_xai(prompt, source_image)
        url = _persist_image(r["data"][0]["url"])
        if not current_user.is_admin:
            supabase.table("users").update({
                "picture_credits": max(0, u["picture_credits"] - 1),
                "images_today": u["images_today"] + 1,
            }).eq("id", current_user.id).execute()
        return jsonify({"url": url, "prompt": prompt})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/percfectcharacter/finalize", methods=["POST"])
@login_required
def character_finalize():
    """Step 2 (after approval): generate the other 3 shots and save the character to the
    roster. Requires CHARACTER_PACK_CREDIT_COST balance; credits are deducted when the
    pack 360° spin completes (generate-spin with pack_included)."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", current_user.id).single().execute()
    u = res.data

    primary = request.form.get("primary_image_url", "").strip()
    prompt = request.form.get("prompt", "").strip()
    gender = request.form.get("gender", "").strip()
    name = (request.form.get("name", "").strip() or "Unnamed Character")[:80]
    source_mode = request.form.get("source_mode", "describe").strip()
    if not primary:
        return jsonify({"error": "Approve a shot first."}), 400

    pack_cost = CHARACTER_PACK_CREDIT_COST
    bal = _user_credits(u)
    if not current_user.is_admin and bal < pack_cost:
        return jsonify({
            "error": (
                f"You need {pack_cost} credits for the complete character profile. "
                "Buy credits or redeem a coupon code."
            ),
            "needed": pack_cost,
            "have": bal,
        }), 402

    try:
        from concurrent.futures import ThreadPoolExecutor

        results, shot_errors, primary = _generate_extra_character_shots(primary)
        if not all(results):
            return jsonify({
                "error": (
                    f"Only {sum(1 for r in results if r)} of 3 extra angles were generated. "
                    "Your front shot is fine — try Approve again in a moment."
                ),
                "shot_errors": shot_errors,
            }), 502

        images = [primary] + results
        with ThreadPoolExecutor(max_workers=len(images)) as ex:
            images = list(ex.map(_persist_image, images))
        primary = images[0]

        row_payload = {
            "user_id": current_user.id, "name": name, "gender": gender,
            "images": images, "primary_image_url": primary,
            "spin_video_url": None, "prompt": prompt, "source_mode": source_mode,
        }
        row = supabase.table("characters").insert(row_payload).execute()

        return jsonify({
            "ok": True,
            "character": _serialize_character(row.data[0]),
            "images": images,
            "charged": 0,
            "pack_cost": pack_cost,
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/percfectcharacter/refine", methods=["POST"])
@login_required
def character_refine():
    """Fix one of the 4 profile shots from a text note (e.g. 'ponytail not hair down').
    Edits just that pose; the frontend re-runs generate-spin afterward. Costs 1 credit."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,images_today").eq("id", current_user.id).single().execute()
    u = res.data

    char_id = request.form.get("character_id", "").strip()
    correction = request.form.get("correction", "").strip()
    try:
        slot = int(request.form.get("slot", "-1"))
    except ValueError:
        slot = -1
    if not correction:
        return jsonify({"error": "Describe what to change."}), 400

    cres = supabase.table("characters").select("*").eq("id", char_id).eq("user_id", current_user.id).maybe_single().execute()
    char = cres.data if cres else None
    if not char:
        return jsonify({"error": "Character not found."}), 404
    images = char.get("images") or []
    if slot < 0 or slot >= len(images):
        return jsonify({"error": "Pick which photo to fix."}), 400

    if not current_user.is_admin and u["picture_credits"] < 1:
        return jsonify({"error": "You need 1 credit. Buy credits or redeem a coupon code."}), 402

    pose_desc = CHARACTER_POSES[slot][1] if slot < len(CHARACTER_POSES) else "full body view"
    edit_prompt = (
        f"{correction}. Keep the EXACT same character and the same {pose_desc}; apply only "
        "this change, full body, plain white background, consistent face, outfit, colors and "
        "proportions, clean 3D animated style."
    )
    try:
        r = generate_image_xai(edit_prompt, images[slot])
        images[slot] = _persist_image(r["data"][0]["url"])
        if slot == 0:
            primary = images[0]
        else:
            primary = char.get("primary_image_url")

        if not current_user.is_admin:
            supabase.table("users").update({
                "picture_credits": max(0, u["picture_credits"] - 1),
                "images_today": u["images_today"] + 1,
            }).eq("id", current_user.id).execute()

        supabase.table("characters").update({
            "images": images, "primary_image_url": primary,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }).eq("id", char_id).execute()

        return jsonify({"ok": True, "images": images, "slot": slot})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/percfectcharacter/restyle", methods=["POST"])
@login_required
def character_restyle():
    """Re-style an existing character into a new outfit: edit the front shot into the
    new outfit, rebuild the 3 poses to match, and save it as a NEW character so the
    original is kept. Costs 1 credit per shot that succeeds (up to 4)."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,images_today").eq("id", current_user.id).single().execute()
    u = res.data

    char_id = request.form.get("character_id", "").strip()
    outfit = request.form.get("outfit", "").strip()
    if not outfit:
        return jsonify({"error": "Describe the new outfit."}), 400

    cres = supabase.table("characters").select("*").eq("id", char_id).eq("user_id", current_user.id).maybe_single().execute()
    char = cres.data if cres else None
    if not char or not char.get("primary_image_url"):
        return jsonify({"error": "Character not found."}), 404

    COST = 4
    if not current_user.is_admin and u["picture_credits"] < COST:
        return jsonify({"error": f"Restyling needs {COST} credits — you have {u['picture_credits']}. Buy credits or redeem a coupon code."}), 402

    src = char["primary_image_url"]
    try:
        front_prompt = (
            f"Show the EXACT same character — identical face, hairstyle, body and proportions — "
            f"but now wearing {outfit}. Full front view, standing, facing forward, plain white background, clean "
            f"high-quality 3D animated style, consistent lighting, no distortion."
        )
        new_front = _persist_image(generate_image_xai(front_prompt, src)["data"][0]["url"])
        results, _, new_front = _generate_extra_character_shots(new_front)
        images = [new_front] + [r for r in results if r]
        # Rehost to permanent storage (persist after the pose edits that use new_front
        # as their source, before saving) so the restyled character never expires.
        # Concurrent so the extra download+upload stays inside the worker timeout.
        with ThreadPoolExecutor(max_workers=len(images)) as ex:
            images = list(ex.map(_persist_image, images))
        new_front = images[0]
        made = len(images)

        if not current_user.is_admin:
            supabase.table("users").update({
                "picture_credits": max(0, u["picture_credits"] - made),
                "images_today": u["images_today"] + made,
            }).eq("id", current_user.id).execute()

        name = ((char.get("name") or "Character") + f" ({outfit[:24]})")[:80]
        row = supabase.table("characters").insert({
            "user_id": current_user.id, "name": name, "gender": char.get("gender"),
            "images": images, "primary_image_url": new_front, "spin_video_url": None,
            "prompt": char.get("prompt"), "source_mode": char.get("source_mode") or "describe",
        }).execute()
        return jsonify({"ok": True, "character": _serialize_character(row.data[0]), "images": images, "charged": made})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/percfectcharacter/generate-spin", methods=["POST"])
@login_required
def character_generate_spin():
    blocked = _character_spin_disabled_response()
    if blocked:
        return blocked
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,videos_today,images_today"
    ).eq("id", current_user.id).single().execute()
    user_data = res.data

    char_id = request.form.get("character_id", "").strip()
    cres = supabase.table("characters").select("*").eq("id", char_id).eq("user_id", current_user.id).maybe_single().execute()
    char = cres.data if cres else None
    if not char:
        return jsonify({"error": "Character not found."}), 404
    images = char.get("images") or []
    if len(images) < 4:
        primary = char.get("primary_image_url")
        if primary:
            return jsonify({
                "error": "Need all 4 ortho shots before the 360° spin. Re-run Approve to finish the pack.",
            }), 400
        return jsonify({"error": "This character has no images."}), 400

    try:
        duration = int(request.form.get("duration", CHARACTER_SPIN_DURATION_DEFAULT))
    except (TypeError, ValueError):
        duration = CHARACTER_SPIN_DURATION_DEFAULT
    duration = max(3, min(6, duration))

    pack_included = request.form.get("pack_included", "").lower() in ("1", "true", "yes")
    regen_cost = CHARACTER_REGEN_CREDIT_COST
    pack_cost = CHARACTER_PACK_CREDIT_COST
    bal = _user_credits(user_data)
    if not current_user.is_admin:
        if pack_included and bal < pack_cost:
            return jsonify({
                "error": (
                    f"You need {pack_cost} credits for the complete character profile. "
                    "Buy credits or redeem a coupon code."
                ),
                "needed": pack_cost,
                "have": bal,
            }), 402
        if not pack_included and bal < regen_cost:
            return jsonify({
                "error": f"You need {regen_cost} credit to re-render the 360° spin.",
                "needed": regen_cost,
                "have": bal,
            }), 402

    try:
        mp4_bytes = render_character_spin(
            images[:4],  # front, left, right, back
            duration_sec=duration,
            fps=CHARACTER_SPIN_FPS,
            load_image=_load_image_any,
            key_out_white=_key_out_white,
        )
        video_url = _persist_video_bytes(mp4_bytes)

        charged = 0
        if not current_user.is_admin:
            charged = pack_cost if pack_included else regen_cost
            extra = {"videos_today": user_data["videos_today"] + 1}
            if pack_included:
                extra["images_today"] = user_data["images_today"] + len(char.get("images") or [1])
            else:
                extra["images_today"] = user_data["images_today"] + regen_cost
            if not _apply_spend(current_user.id, user_data, charged, extra):
                return jsonify({"error": "Not enough credits for this 360° spin."}), 402

        supabase.table("characters").update({
            "spin_video_url": video_url,
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }).eq("id", char_id).execute()

        supabase.table("generations").insert({
            "user_id": current_user.id, "type": "video",
            "prompt": CHARACTER_SPIN_PROMPT, "output_url": video_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()

        images = char.get("images") or []
        return jsonify({
            "url": video_url,
            "images": images,
            "download_url": f"/studios/percfectcharacter/download/{char_id}",
            "charged": charged,
            "duration": duration,
            "engine": "percfect_stage_spin",
            "picture_credits": max(0, user_data["picture_credits"] - charged) if not current_user.is_admin else user_data["picture_credits"],
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/percfectcharacter/spin-from-pictures", methods=["POST"])
@login_required
def character_spin_from_pictures():
    """4 pictures in → 360° spin video out. Order: front, left, right, back."""
    blocked = _character_spin_disabled_response()
    if blocked:
        return blocked
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,videos_today,images_today"
    ).eq("id", current_user.id).single().execute()
    user_data = res.data

    try:
        duration = int(request.form.get("duration", CHARACTER_SPIN_DURATION_DEFAULT))
    except (TypeError, ValueError):
        duration = CHARACTER_SPIN_DURATION_DEFAULT
    duration = max(3, min(6, duration))

    regen_cost = CHARACTER_REGEN_CREDIT_COST
    bal = _user_credits(user_data)
    if not current_user.is_admin and bal < regen_cost:
        return jsonify({
            "error": f"You need {regen_cost} credit to render the 360° spin.",
            "needed": regen_cost,
            "have": bal,
        }), 402

    pil_images = []
    for key in ("image_front", "image_left", "image_right", "image_back"):
        f = request.files.get(key)
        if f and f.filename:
            pil_images.append(Image.open(f.stream).convert("RGB"))
    if len(pil_images) < 4:
        batch = request.files.getlist("images") or request.files.getlist("images[]")
        if len(batch) >= 4:
            pil_images = [Image.open(b.stream).convert("RGB") for b in batch[:4]]
    if len(pil_images) < 1:
        return jsonify({
            "error": "Upload 4 pictures in order: front, left side, right side, back.",
            "order": ["front", "left", "right", "back"],
        }), 400
    if len(pil_images) < 4:
        return jsonify({
            "error": "Need all 4 angles: front, left, right, back.",
            "got": len(pil_images),
            "order": ["front", "left", "right", "back"],
        }), 400

    try:
        mp4_bytes = render_character_spin_from_images(
            pil_images,
            duration_sec=duration,
            fps=CHARACTER_SPIN_FPS,
            key_out_white=_key_out_white,
        )
        video_url = _persist_video_bytes(mp4_bytes)

        charged = 0
        if not current_user.is_admin:
            charged = regen_cost
            if not _apply_spend(current_user.id, user_data, regen_cost, {
                "videos_today": user_data["videos_today"] + 1,
                "images_today": user_data["images_today"] + regen_cost,
            }):
                return jsonify({"error": "Not enough credits for this 360° spin."}), 402

        supabase.table("generations").insert({
            "user_id": current_user.id, "type": "video",
            "prompt": CHARACTER_SPIN_PROMPT, "output_url": video_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()

        return jsonify({
            "url": video_url,
            "charged": charged,
            "duration": duration,
            "engine": "percfect_stage_spin",
            "motion_template": "default_360_spin",
            "poses": ["front", "left", "right", "back"],
            "picture_credits": max(0, user_data["picture_credits"] - charged) if not current_user.is_admin else user_data["picture_credits"],
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/percfectcharacter/edit", methods=["POST"])
@login_required
def character_edit():
    char_id = request.form.get("character_id", "").strip()
    cres = supabase.table("characters").select("*").eq("id", char_id).eq("user_id", current_user.id).maybe_single().execute()
    char = cres.data if cres else None
    if not char:
        return jsonify({"error": "Character not found."}), 404

    updates = {}
    name = request.form.get("name", "").strip()
    gender = request.form.get("gender", "").strip()
    adjust = request.form.get("adjust", "").strip()
    if name:
        updates["name"] = name[:80]
    if gender:
        updates["gender"] = gender
    if "prompt" in request.form:
        updates["prompt"] = request.form.get("prompt", "").strip()

    if adjust:
        # Re-generate the primary image with an edit prompt (costs 1 credit)
        reset_daily_if_needed(current_user.id)
        ures = supabase.table("users").select("picture_credits,images_today").eq("id", current_user.id).single().execute()
        u = ures.data
        if not current_user.is_admin and u["picture_credits"] < 1:
            return jsonify({"error": "You need 1 credit to adjust the picture."}), 402
        try:
            r = generate_image_xai(adjust, char.get("primary_image_url"))
            new_url = _persist_image(r["data"][0]["url"])
            updates["primary_image_url"] = new_url
            imgs = char.get("images") or []
            updates["images"] = [new_url] + [i for i in imgs if i != char.get("primary_image_url")]
            if not current_user.is_admin:
                supabase.table("users").update({
                    "picture_credits": max(0, u["picture_credits"] - 1),
                    "images_today": u["images_today"] + 1,
                }).eq("id", current_user.id).execute()
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    if not updates:
        return jsonify({"error": "Nothing to update."}), 400

    updates["updated_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    row = supabase.table("characters").update(updates).eq("id", char_id).execute()
    return jsonify({"ok": True, "character": _serialize_character(row.data[0])})


@app.route("/studios/percfectcharacter/characters")
@login_required
def character_list():
    res = supabase.table("characters").select("*").eq("user_id", current_user.id).order("created_at", desc=True).execute()
    chars = [_serialize_character(c) for c in (res.data or [])]
    return jsonify({"characters": chars, "can_download": _user_has_purchased(current_user.id)})


@app.route("/studios/percfectcharacter/delete", methods=["POST"])
@login_required
def character_delete():
    char_id = request.form.get("character_id", "").strip()
    supabase.table("characters").delete().eq("id", char_id).eq("user_id", current_user.id).execute()
    return jsonify({"ok": True})


@app.route("/studios/percfectcharacter/download/<int:char_id>")
@login_required
def character_download(char_id):
    import zipfile, re
    cres = supabase.table("characters").select("*").eq("id", char_id).eq("user_id", current_user.id).maybe_single().execute()
    char = cres.data if cres else None
    if not char:
        return jsonify({"error": "Character not found."}), 404
    if not _user_has_purchased(current_user.id):
        return jsonify({"error": "Buy credits to unlock downloading your character pack."}), 402

    name = (char.get("name") or "character").strip() or "character"
    safe = re.sub(r"[^A-Za-z0-9 _-]", "", name).strip().replace(" ", "_") or "character"
    images = char.get("images") or []
    angle_names = ("front", "left", "right", "back")

    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{safe}/info.txt",
                   f"Name: {name}\nGender: {char.get('gender','')}\nPrompt: {char.get('prompt','')}\n")
        for i, url in enumerate(images):
            try:
                label = angle_names[i] if i < len(angle_names) else f"shot{i + 1}"
                z.writestr(f"{safe}/{label}.jpg", _load_bytes(url))
            except Exception:
                pass
        spin = char.get("spin_video_url")
        if spin:
            try:
                z.writestr(f"{safe}/360_spin.mp4", _load_bytes(spin))
            except Exception:
                pass
    buf.seek(0)
    return Response(buf.getvalue(), mimetype="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{safe}.zip"'})


@app.route("/studios/percfectcharacter/arena")
def percfect_arena():
    user_data = None
    if current_user.is_authenticated:
        reset_daily_if_needed(current_user.id)
        res = supabase.table("users").select(
            "picture_credits,video_credits,has_purchased"
        ).eq("id", current_user.id).single().execute()
        user_data = res.data
    return render_template(
        "percfect_arena.html",
        user=user_data,
        actions=ARENA_ACTIONS_MAIN,
        other_actions=ARENA_ACTIONS_OTHER,
        lewd_extra=LEWD_EXTRA_CREDITS,
        backgrounds=ARENA_BACKGROUNDS,
    )


MOTION_ANALYZER_URL = os.getenv(
    "MOTION_ANALYZER_URL", "https://percfect-motion-analyzer.onrender.com"
).rstrip("/")


@app.route("/api/motion-health", methods=["OPTIONS"])
@app.route("/api/analyze-motion", methods=["OPTIONS"])
def motion_api_options():
    return "", 204


_motion_jobs = {}
_motion_jobs_lock = threading.Lock()


def _motion_job_cleanup():
    """Drop finished motion jobs older than 2 hours."""
    cutoff = time.time() - 7200
    with _motion_jobs_lock:
        stale = [k for k, v in _motion_jobs.items() if v.get("created", 0) < cutoff]
        for k in stale:
            _motion_jobs.pop(k, None)


def _run_motion_job(job_id, tmp_path, filename, content_type, character_count, sample_every_n):
    try:
        with open(tmp_path, "rb") as fh:
            files = {
                "video": (filename, fh, content_type or "video/mp4"),
            }
            data = {
                "character_count": character_count,
                "sample_every_n": sample_every_n,
            }
            resp = requests.post(
                f"{MOTION_ANALYZER_URL}/analyze-motion",
                files=files,
                data=data,
                timeout=MOTION_ANALYZER_PROXY_TIMEOUT_SEC,
            )
        try:
            body = resp.json()
        except ValueError:
            body = {
                "detail": (
                    f"Motion analyzer failed (HTTP {resp.status_code}). "
                    "Please wait a minute and retry."
                ),
            }
        with _motion_jobs_lock:
            if resp.ok and body.get("status") == "success":
                _motion_jobs[job_id] = {
                    "status": "success",
                    "result": body,
                    "created": time.time(),
                }
            else:
                detail = body.get("detail") if isinstance(body, dict) else str(body)
                if isinstance(detail, list):
                    detail = " ".join(str(x) for x in detail)
                _motion_jobs[job_id] = {
                    "status": "error",
                    "detail": detail or "Motion analysis failed.",
                    "created": time.time(),
                }
    except requests.exceptions.Timeout:
        with _motion_jobs_lock:
            _motion_jobs[job_id] = {
                "status": "error",
                "detail": (
                    "Motion analysis is still running on the server — "
                    "this can take several minutes for 6s clips. Please retry in a moment."
                ),
                "created": time.time(),
            }
    except requests.exceptions.RequestException:
        with _motion_jobs_lock:
            _motion_jobs[job_id] = {
                "status": "error",
                "detail": "Could not reach the motion analyzer.",
                "created": time.time(),
            }
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


@app.route("/api/motion-health")
def motion_health():
    """Wake / health-check the motion analyzer before a long upload."""
    try:
        resp = requests.get(f"{MOTION_ANALYZER_URL}/health", timeout=90)
        return jsonify(resp.json()), resp.status_code
    except requests.exceptions.Timeout:
        return jsonify({"error": "Motion analyzer is waking up — try again shortly."}), 504
    except requests.exceptions.RequestException:
        return jsonify({"error": "Motion analyzer unreachable."}), 502


@app.route("/api/analyze-motion/status/<job_id>")
def analyze_motion_status(job_id):
    """Poll async motion analysis started by POST /api/analyze-motion."""
    _motion_job_cleanup()
    with _motion_jobs_lock:
        job = _motion_jobs.get(job_id)
    if not job:
        return jsonify({"detail": "Unknown or expired analysis job."}), 404
    if job["status"] == "processing":
        return jsonify({"status": "processing", "job_id": job_id}), 202
    if job["status"] == "success":
        return jsonify(job["result"]), 200
    return jsonify({"detail": job.get("detail", "Motion analysis failed.")}), 500


@app.route("/api/analyze-motion", methods=["POST"])
def analyze_motion_proxy():
    """Same-origin proxy: returns immediately with job_id; client polls /status/<id>.

    Avoids Render/browser HTTP timeouts while a 6s clip is analyzed (often 2–8 min)."""
    video = request.files.get("video")
    if not video:
        return jsonify({"detail": "No video file uploaded."}), 400
    _motion_job_cleanup()
    try:
        video_bytes = video.read()
        suffix = Path(video.filename or "upload.mp4").suffix or ".mp4"
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        tmp.write(video_bytes)
        tmp.close()
        job_id = uuid.uuid4().hex[:12]
        with _motion_jobs_lock:
            _motion_jobs[job_id] = {"status": "processing", "created": time.time()}
        threading.Thread(
            target=_run_motion_job,
            args=(
                job_id,
                tmp.name,
                video.filename or "upload.mp4",
                video.content_type or "video/mp4",
                request.form.get("character_count", "1"),
                request.form.get("sample_every_n", "3"),
            ),
            daemon=True,
        ).start()
        return jsonify({"status": "processing", "job_id": job_id}), 202
    except Exception as e:
        return jsonify({"detail": str(e)}), 500


def _default_stage_json(width: int = 1280, height: int = 720) -> dict:
    """Metric 3D performance stage — world space, not a flat background plate."""
    return {
        "version": 1,
        "type": "3d_stage",
        "world": {
            "up": [0, 1, 0],
            "floor_y": 0,
            "grid": {"spacing": 1.0, "extent_x": 10, "extent_z": 10, "show_axes": True},
        },
        "camera": {
            "fov_deg": 50,
            "position": [0, 1.6, 5],
            "target": [0, 0, 0],
            "near": 0.1,
            "far": 100,
        },
        "floor_plane": {"normal": [0, 1, 0], "point": [0, 0, 0]},
        "projection": {
            "image_width": width,
            "image_height": height,
            "K": [[900, 0, width / 2], [0, 900, height / 2], [0, 0, 1]],
        },
        "calibration_source": "green_grid",
    }


@app.route("/api/calibrate-stage", methods=["POST"])
def calibrate_stage():
    """Return stage.json for the 3D performance volume (green-grid default)."""
    payload = request.get_json(silent=True) or {}
    w = int(payload.get("image_width") or payload.get("width") or 1280)
    h = int(payload.get("image_height") or payload.get("height") or 720)
    return jsonify(_default_stage_json(w, h))


@app.route("/studios/percfectmotion")
def percfect_motion():
    """Percfect Motion — curated cinematic scenes. Same engine as The Arena
    (posts to /arena/generate), but with baked motion scenarios instead of freeform."""
    user_data = None
    if current_user.is_authenticated:
        reset_daily_if_needed(current_user.id)
        res = supabase.table("users").select(
            "picture_credits,video_credits,has_purchased"
        ).eq("id", current_user.id).single().execute()
        user_data = res.data
    return render_template("percfectmotion.html", user=user_data,
                           scenarios=MOTION_SCENARIOS, backgrounds=ARENA_BACKGROUNDS)


@app.route("/studios/percfectcharacter/arena/generate", methods=["POST"])
@login_required
def arena_generate():
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits,videos_today").eq("id", current_user.id).single().execute()
    user_data = res.data

    ids = [i.strip() for i in request.form.get("character_ids", "").split(",") if i.strip()]
    action = request.form.get("action", "")
    if len(ids) != 2:
        return jsonify({"error": "Pick exactly 2 characters."}), 400

    # Background: dropdown preset, free-text scene, or an uploaded image. Image-backed
    # backgrounds (uploads, or presets with a static/backgrounds/<key>.jpg) get the
    # characters composited onto them; text/preset scenes are woven into the prompt.
    bg_mode = request.form.get("bg_mode", "none")
    scene = None
    bg_image = None
    if bg_mode == "preset":
        preset = ARENA_BG_BY_KEY.get(request.form.get("bg_preset", ""))
        if preset:
            scene = preset.get("scene")
            img_path = os.path.join(app.static_folder, "backgrounds", f"{preset['key']}.jpg")
            if os.path.exists(img_path):
                try:
                    bg_image = Image.open(img_path)
                except Exception:
                    bg_image = None
    elif bg_mode == "text":
        scene = request.form.get("bg_text", "").strip() or None
    elif bg_mode == "upload":
        f = request.files.get("bg_file")
        if f and f.filename:
            try:
                bg_image = _load_image_any(_file_to_data_uri(f))
            except Exception:
                return jsonify({"error": "Couldn't read that background image."}), 400

    if not action:
        return jsonify({"error": "Pick an interaction."}), 400

    # User-chosen length (paid per second). xAI caps a single clip at 15s.
    try:
        duration = int(request.form.get("duration", 6))
    except (TypeError, ValueError):
        duration = 6
    duration = max(5, min(15, duration))
    lewd_surcharge = LEWD_EXTRA_CREDITS if is_lewd_random_action(action) else 0
    charge = video_cost(duration) + lewd_surcharge
    bal = _user_credits(user_data)
    if not current_user.is_admin and bal < charge:
        err_extra = f" (+{lewd_surcharge} Lewd)" if lewd_surcharge else ""
        return jsonify({
            "error": f"This needs {charge} credits ({duration}s @ {VIDEO_CREDITS_PER_SECOND}/sec{err_extra}) — "
                     f"you have {bal}. Buy credits or redeem a coupon code.",
        }), 402

    cres = supabase.table("characters").select("*").in_("id", ids).eq("user_id", current_user.id).execute()
    rows = {str(c["id"]): c for c in (cres.data or [])}
    primaries = [rows[i]["primary_image_url"] for i in ids if i in rows and rows[i].get("primary_image_url")]
    if len(primaries) != len(ids):
        return jsonify({"error": "One or more characters could not be loaded."}), 400

    prompt, picked_action = arena_action_prompt(action, scene, rows=rows, ids=ids)
    if not prompt:
        return jsonify({"error": "Pick an interaction."}), 400
    custom_prompt = (request.form.get("custom_prompt") or "").strip()
    if custom_prompt:
        prompt = f"{prompt} Additional direction: {custom_prompt}"

    try:
        composite = composite_on_background(primaries, bg_image) if bg_image is not None \
            else composite_characters(primaries)
        result = generate_video_xai(prompt, composite, duration)
        video_url = (result.get("video") or {}).get("url") \
            or result.get("url") \
            or (result.get("data") or [{}])[0].get("url")
        video_url = _persist_video(video_url)  # rehost so arena clips don't expire

        if not current_user.is_admin:
            if not _apply_spend(current_user.id, user_data, charge, {"videos_today": user_data["videos_today"] + 1}):
                return jsonify({"error": "Not enough credits for this arena clip."}), 402

        supabase.table("generations").insert({
            "user_id": current_user.id, "type": "video",
            "prompt": prompt, "output_url": video_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()

        resp = {"url": video_url, "charged": charge}
        if is_lewd_random_action(action):
            resp["lewd_pick"] = picked_action
        return jsonify(resp)
    except Exception as e:
        return jsonify({"error": str(e)}), 500




@app.route("/percfectstudios/princess-batch", methods=["POST"])
@login_required
def princess_batch():
    """Legacy alias — same as perchance-generate (Playwright removed)."""
    return perchance_generate()


# ── Princess studio APIs ──────────────────────────────────

@app.route("/percfectstudios/princess-queue", methods=["POST"])
@login_required
def princess_queue():
    """Queue a Mac bot job: select princess → 18+ → Generate → blurred upload."""
    blocked = _princess_disabled_response()
    if blocked:
        return blocked
    blocked = _adult_required_response()
    if blocked:
        return blocked
    princess_raw = (request.form.get("princess") or "").strip()
    princess_key = normalize_princess_key(princess_raw) if princess_raw else "Jasmine"
    count = min(10, max(1, int(request.form.get("count") or PRINCESS_DEFAULT_COUNT)))
    job_id = str(uuid.uuid4())
    job = {
        "id": job_id,
        "user_id": current_user.id,
        "princess": princess_key,
        "count": count,
        "status": "pending",
        "results": [],
        "error": None,
        "created_at": datetime.datetime.utcnow().isoformat(),
    }
    try:
        _save_princess_job(job)
    except Exception as e:
        return jsonify({"error": f"Could not queue job: {e}"}), 500
    return jsonify({"job_id": job_id, "status": "pending", "count": count, "princess": princess_key})


@app.route("/percfectstudios/princess-queue/<job_id>", methods=["GET"])
@login_required
def princess_queue_status(job_id: str):
    job = _load_princess_job(job_id)
    if not job or job.get("user_id") != current_user.id:
        return jsonify({"error": "Job not found."}), 404
    results = _job_results_for_user(int(job["user_id"]), job.get("created_at", ""))
    status = "pending"
    if _job_marker_exists(job_id, "done"):
        status = "done"
    elif _job_marker_exists(job_id, "failed"):
        status = "failed"
    elif _job_marker_exists(job_id, "claimed"):
        status = "processing"
    job = {**job, "status": status, "results": results}
    if status == "done" or len(results) >= int(job.get("count") or 1):
        job["status"] = "done"
    return jsonify(job)


@app.route("/percfectstudios/bot/job-next", methods=["GET"])
def bot_job_next():
    if not _bot_secret_ok():
        return jsonify({"error": "Forbidden."}), 403
    try:
        for job in _list_princess_jobs():
            job_id = job.get("id")
            if not job_id or job.get("status") != "pending":
                continue
            results = _job_results_for_user(int(job["user_id"]), job.get("created_at", ""))
            if len(results) >= int(job.get("count") or 1):
                continue
            job["status"] = "processing"
            return jsonify({"job": job})
        return jsonify({"job": None})
    except Exception as e:
        app.logger.exception("bot_job_next failed")
        return jsonify({"job": None})


@app.route("/percfectstudios/bot/job-upload", methods=["POST"])
def bot_job_upload():
    if not _bot_secret_ok():
        return jsonify({"error": "Forbidden."}), 403
    job_id = (request.form.get("job_id") or "").strip()
    job = _load_princess_job(job_id) if job_id else None
    if not job:
        return jsonify({"error": "Job not found."}), 404
    image_data = (request.form.get("image_data") or "").strip()
    if not image_data.startswith("data:"):
        return jsonify({"error": "image_data required."}), 400
    _header, _comma, b64 = image_data.partition(",")
    image_bytes = base64.b64decode(b64)
    princess = job.get("princess") or "Princess"
    stored = _perchance_store_generation_for_user(
        int(job["user_id"]),
        f"Percfect Princess — {princess}",
        image_bytes,
    )
    return jsonify(stored)


@app.route("/percfectstudios/bot/job-done", methods=["POST"])
def bot_job_done():
    if not _bot_secret_ok():
        return jsonify({"error": "Forbidden."}), 403
    data = request.get_json(silent=True) or {}
    job_id = (data.get("job_id") or request.form.get("job_id") or "").strip()
    job = _load_princess_job(job_id) if job_id else None
    if not job:
        return jsonify({"error": "Job not found."}), 404
    status = data.get("status") or request.form.get("status") or "done"
    try:
        marker = "done" if status == "done" else "failed"
        _write_job_marker(job_id, marker, {
            "id": job_id,
            "status": status,
            "error": data.get("error"),
            "finished_at": datetime.datetime.utcnow().isoformat(),
        })
    except Exception:
        pass
    return jsonify({"ok": True, "job_id": job_id, "status": status})


@app.route("/percfectstudios/percper-generate", methods=["POST"])
@login_required
def percper_generate():
    return perchance_generate()


@app.route("/percfectstudios/perchance-generate", methods=["POST"])
@login_required
def perchance_generate():
    """Princess image batch — blurred previews hosted on site; unlock costs credits."""
    blocked = _princess_disabled_response()
    if blocked:
        return blocked
    blocked = _adult_required_response()
    if blocked:
        return blocked
    princess_raw = (request.form.get("princess") or "").strip()
    princess_key = normalize_princess_key(princess_raw) if princess_raw else ""
    prompt = (request.form.get("prompt") or "").strip()

    try:
        if princess_raw:
            count = min(10, max(1, int(request.form.get("count") or PRINCESS_DEFAULT_COUNT)))
            prompts = build_princess_prompts(princess_key, count)
        else:
            if not prompt:
                return jsonify({"error": "Prompt is required."}), 400
            ratio = (request.form.get("ratio") or "1024x1024").lower().replace(" ", "")
            if "x" in ratio:
                w_s, h_s = ratio.split("x", 1)
                width, height = int(w_s), int(h_s)
            else:
                width, height = 1024, 1024
            count = min(4, max(1, int(request.form.get("count") or 1)))
            prompts = [prompt] * count
            neg = ""

        results = []
        errors = []
        downloaded: list[tuple[str, bytes]] = []

        for idx, item_prompt in enumerate(prompts):
            try:
                if princess_raw:
                    image_bytes = _generate_princess_backend(item_prompt)
                else:
                    image_bytes = _generate_perchance(item_prompt, width, height, neg)
                downloaded.append((item_prompt, image_bytes))
            except Exception as item_err:
                errors.append(_user_facing_gen_error(str(item_err)))

        for item_prompt, image_bytes in downloaded:
            try:
                results.append(_perchance_store_generation(item_prompt, image_bytes))
            except Exception as item_err:
                errors.append(_user_facing_gen_error(str(item_err)))

        if not results:
            msg = errors[0] if errors else "Generation failed."
            return jsonify({"error": _user_facing_gen_error(msg)}), 500

        payload = {
            "results": results,
            "source": "princess" if princess_raw else "custom",
        }
        if princess_raw:
            payload["princess"] = princess_key
            if len(results) < count:
                payload["partial"] = True
        if len(results) == 1:
            payload["preview_url"] = results[0]["preview_url"]
            payload["generation_id"] = results[0]["generation_id"]
        if errors:
            payload["partial_errors"] = errors
        return jsonify(payload)

    except Exception as e:
        return jsonify({"error": _user_facing_gen_error(str(e))}), 500


@app.route("/percfectstudios/preview-capture", methods=["POST"])
@login_required
def preview_capture():
    """Download a studio image and store blurred preview for paywall."""
    blocked = _princess_disabled_response()
    if blocked:
        return blocked
    blocked = _adult_required_response()
    if blocked:
        return blocked
    image_url = (request.form.get("image_url") or "").strip()
    image_data = (request.form.get("image_data") or "").strip()

    try:
        if image_data.startswith("data:"):
            _header, _comma, b64 = image_data.partition(",")
            image_bytes = base64.b64decode(b64)
        elif image_url:
            if not _is_allowed_perchance_image_url(image_url):
                return jsonify({"error": "Invalid image source."}), 400
            resp = requests.get(image_url, timeout=120, headers={"User-Agent": "PercfectStudios/1.0"})
            if not resp.ok:
                return jsonify({"error": f"Could not fetch image ({resp.status_code})."}), 502
            content_type = (resp.headers.get("content-type") or "").lower()
            if "image" not in content_type and not image_url.lower().split("?")[0].endswith(
                (".jpg", ".jpeg", ".png", ".webp")
            ):
                return jsonify({"error": "URL did not return an image."}), 400
            image_bytes = resp.content
        else:
            return jsonify({"error": "image_url required."}), 400

        prompt = "Percfect Princess Studio"
        result = _perchance_store_generation(prompt, image_bytes, source_url=image_url)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/percfectstudios/perchance-capture", methods=["POST"])
@login_required
def perchance_capture_alias():
    """Legacy alias — same as preview-capture."""
    return preview_capture()


@app.route("/percfectstudios/my-previews")
@login_required
def my_previews():
    """Recent hosted perchance previews for the logged-in user."""
    blocked = _princess_disabled_response()
    if blocked:
        return blocked
    try:
        res = supabase.table("generations").select("id, preview_url, unlocked, created_at")\
            .eq("user_id", current_user.id)\
            .eq("source", "perchance")\
            .order("created_at", desc=True)\
            .limit(50)\
            .execute()
        return jsonify({"previews": res.data or []})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/percfectstudios/preview-unlock", methods=["POST"])
@login_required
def preview_unlock():
    """Charge 1 picture credit and return a signed download URL for the original."""
    blocked = _princess_disabled_response()
    if blocked:
        return blocked
    blocked = _adult_required_response()
    if blocked:
        return blocked
    gen_id = (request.form.get("generation_id") or "").strip()
    if not gen_id:
        return jsonify({"error": "generation_id required."}), 400

    res = supabase.table("generations").select("*")\
        .eq("id", gen_id).eq("user_id", current_user.id)\
        .eq("source", "perchance").maybe_single().execute()
    gen = res.data
    if not gen:
        return jsonify({"error": "Generation not found."}), 404

    if gen.get("unlocked"):
        return jsonify({"url": _rehost_download_url(int(gen_id))})

    credits_res = supabase.table("users").select("picture_credits,video_credits")\
        .eq("id", current_user.id).single().execute()
    row = credits_res.data or {}
    if not current_user.is_admin and _user_credits(row) < 1:
        return jsonify({"error": "You need 1 credit to unlock this."}), 402

    if not current_user.is_admin:
        _spend_credits(current_user.id, 1, row)

    supabase.table("generations").update({"unlocked": True})\
        .eq("id", gen_id).execute()

    return jsonify({"url": _rehost_download_url(int(gen_id))})


@app.route("/percfectstudios/perchance-unlock", methods=["POST"])
@login_required
def perchance_unlock_alias():
    """Legacy alias — same as preview-unlock."""
    return preview_unlock()


@app.route("/percfectstudios/preview-download-zip", methods=["POST"])
@login_required
def preview_download_zip():
    """Zip unlocked originals for private-page batch download."""
    import zipfile

    blocked = _princess_disabled_response()
    if blocked:
        return blocked
    blocked = _adult_required_response()
    if blocked:
        return blocked

    raw_ids = (request.form.get("generation_ids") or "").strip()
    if not raw_ids:
        return jsonify({"error": "No images selected."}), 400

    id_list = [int(p) for p in raw_ids.replace(" ", "").split(",") if p.isdigit()]
    if not id_list:
        return jsonify({"error": "No valid image IDs."}), 400

    rows = []
    locked = []
    for gen_id in id_list:
        res = supabase.table("generations").select("*")\
            .eq("id", gen_id).eq("user_id", current_user.id)\
            .eq("source", "perchance").maybe_single().execute()
        gen = res.data
        if not gen:
            continue
        if not gen.get("unlocked") and not current_user.is_admin:
            locked.append(gen_id)
            continue
        rows.append(gen)

    if locked:
        return jsonify({"error": f"Unlock {len(locked)} selected image(s) first (1 credit each)."}), 402
    if not rows:
        return jsonify({"error": "No unlocked images to download."}), 404

    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for i, gen in enumerate(rows, 1):
            path = gen.get("output_url") or ""
            if not path:
                continue
            try:
                data = supabase.storage.from_("originals").download(path)
                zf.writestr(f"princess_{i}.jpg", data)
            except Exception:
                pass
    if not buf.tell():
        return jsonify({"error": "Could not build zip."}), 500

    buf.seek(0)
    return Response(
        buf.getvalue(),
        mimetype="application/zip",
        headers={"Content-Disposition": 'attachment; filename="percfect-princess.zip"'},
    )





# ── Community chatroom ────────────────────────────────────
import re as _re

CHAT_RATE_MAX = 5          # max messages per window
CHAT_RATE_WINDOW = 10      # seconds
CHAT_AUTO_HIDE_REPORTS = 3 # hide a message once this many distinct users report it
_CHAT_URL_RE = _re.compile(r"(https?://|www\.)\S+", _re.IGNORECASE)
# Minimal slur/garbage screen — extend as needed.
CHAT_BANNED_WORDS = {"nigger", "faggot", "retard", "kike", "spic", "chink", "tranny"}


def _chat_clean(body: str):
    """Scrub links and screen banned words. Returns (clean_text, error)."""
    text = (body or "").strip()[:500]
    if not text:
        return None, "Empty message."
    low = text.lower()
    if any(w in low for w in CHAT_BANNED_WORDS):
        return None, "Your message was blocked for inappropriate language."
    text = _CHAT_URL_RE.sub("[link removed]", text)
    return text, None


def _chat_rate_limited(user_id) -> bool:
    try:
        cutoff = (datetime.datetime.now(datetime.timezone.utc)
                  - datetime.timedelta(seconds=CHAT_RATE_WINDOW)).isoformat()
        res = supabase.table("chat_messages").select("id", count="exact").eq(
            "user_id", user_id).gte("created_at", cutoff).execute()
        return (res.count or 0) >= CHAT_RATE_MAX
    except Exception:
        return False


@app.route("/studios/chatroom")
def chatroom():
    user_data = None
    if current_user.is_authenticated:
        reset_daily_if_needed(current_user.id)
        res = supabase.table("users").select("picture_credits,video_credits").eq("id", current_user.id).single().execute()
        user_data = res.data
    return render_template("chatroom.html", user=user_data,
                           is_admin=bool(current_user.is_authenticated and current_user.is_admin))


@app.route("/studios/chatroom/messages")
def chatroom_messages():
    """Poll endpoint. ?after=<id> returns only newer messages."""
    try:
        res = supabase.table("chat_messages").select(
            "id,username,body,type,media_url,created_at"
        ).eq("hidden", False).order("id", desc=True).limit(60).execute()
        msgs = list(reversed(res.data or []))
        after = request.args.get("after")
        if after:
            try:
                aid = int(after)
                msgs = [m for m in msgs if m["id"] > aid]
            except ValueError:
                pass
        return jsonify(msgs)
    except Exception:
        return jsonify([])


@app.route("/studios/chatroom/send", methods=["POST"])
@login_required
def chatroom_send():
    body, err = _chat_clean(request.form.get("body", ""))
    if err:
        return jsonify({"error": err}), 400
    if not current_user.is_admin and _chat_rate_limited(current_user.id):
        return jsonify({"error": "You're sending messages too fast — slow down a moment."}), 429
    try:
        row = supabase.table("chat_messages").insert({
            "user_id": current_user.id, "username": current_user.username,
            "body": body, "type": "text",
        }).execute()
        return jsonify(row.data[0])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/chatroom/fight", methods=["POST"])
@login_required
def chatroom_fight():
    """Generate a fight clip between 2 of the user's characters and post it to the room."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,video_credits,videos_today").eq("id", current_user.id).single().execute()
    u = res.data

    ids = [i.strip() for i in request.form.get("character_ids", "").split(",") if i.strip()]
    if len(ids) != 2:
        return jsonify({"error": "Pick exactly 2 characters to fight."}), 400

    duration = 6
    cost = video_cost(duration)
    if not current_user.is_admin and _user_credits(u) < cost:
        return jsonify({"error": f"A fight needs {cost} credits ({duration}s @ {VIDEO_CREDITS_PER_SECOND}/sec) — "
                                 f"you have {_user_credits(u)}. Buy credits or redeem a coupon code."}), 402

    cres = supabase.table("characters").select("*").in_("id", ids).eq("user_id", current_user.id).execute()
    rows = {str(c["id"]): c for c in (cres.data or [])}
    primaries = [rows[i]["primary_image_url"] for i in ids if i in rows and rows[i].get("primary_image_url")]
    names = [(rows[i].get("name") or "Character") for i in ids if i in rows]
    if len(primaries) != 2:
        return jsonify({"error": "Couldn't load both characters."}), 400

    try:
        composite = composite_characters(primaries)
        result = generate_video_xai(character_action_prompt("fight"), composite, duration)
        video_url = (result.get("video") or {}).get("url") or result.get("url") \
            or (result.get("data") or [{}])[0].get("url")
        if not video_url:
            return jsonify({"error": "The fight video didn't generate. You were NOT charged."}), 502

        if not current_user.is_admin:
            _apply_spend(current_user.id, u, cost, {"videos_today": u["videos_today"] + 1})

        row = supabase.table("chat_messages").insert({
            "user_id": current_user.id, "username": current_user.username,
            "body": f"⚔️ {names[0]} vs {names[1]}!", "type": "fight", "media_url": video_url,
        }).execute()
        return jsonify(row.data[0])
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/chatroom/report", methods=["POST"])
@login_required
def chatroom_report():
    try:
        mid = int(request.form.get("message_id", "0"))
    except ValueError:
        return jsonify({"error": "Bad message."}), 400
    if mid <= 0:
        return jsonify({"error": "Bad message."}), 400
    try:
        # One report per user per message (unique constraint).
        try:
            supabase.table("chat_reports").insert(
                {"message_id": mid, "reporter_user_id": current_user.id}).execute()
        except Exception:
            return jsonify({"ok": True, "already": True})  # already reported by this user

        cnt = supabase.table("chat_reports").select("id", count="exact").eq("message_id", mid).execute().count or 0
        update = {"report_count": cnt}
        if cnt >= CHAT_AUTO_HIDE_REPORTS:
            update["hidden"] = True
        supabase.table("chat_messages").update(update).eq("id", mid).execute()
        return jsonify({"ok": True, "hidden": cnt >= CHAT_AUTO_HIDE_REPORTS})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/studios/chatroom/delete", methods=["POST"])
@login_required
def chatroom_delete():
    if not current_user.is_admin:
        return jsonify({"error": "Admins only."}), 403
    try:
        mid = int(request.form.get("message_id", "0"))
    except ValueError:
        return jsonify({"error": "Bad message."}), 400
    supabase.table("chat_messages").update({"hidden": True}).eq("id", mid).execute()
    return jsonify({"ok": True})


# ══════════════════════════════════════════════════════════════════
# PICTURE PERCFECT — watermark + upscale + split, all in one (2026-07-06)
# Engine ported from Nick's proven local pipeline (SPLIT_SMART.py).
# ══════════════════════════════════════════════════════════════════
from picture_percfect import process_photo as _pp_process

PP_MAX_UPLOAD_MB = 25


@app.route("/studios/picturepercfect")
def picture_percfect_page():
    return render_template("picture_percfect.html",
                           user=current_user if current_user.is_authenticated else None)


@app.route("/studios/picturepercfect/process", methods=["POST"])
@login_required
def picture_percfect_process():
    """Process ONE photo (1 credit): optional smart split, upscale, watermark.
    Returns finished JPEGs as data URIs — nothing is stored server-side."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,images_today").eq("id", current_user.id).single().execute()
    user_data = res.data
    if not current_user.is_admin and user_data["picture_credits"] <= 0:
        return jsonify({"error": "No credits remaining. Buy credits or redeem a coupon. Buy credits or redeem a coupon code."}), 402

    photo = request.files.get("photo")
    logo = request.files.get("logo")
    logo_url = request.form.get("logo_url", "").strip()
    if not photo:
        return jsonify({"error": "No photo uploaded."}), 400
    photo_bytes = photo.read()
    if len(photo_bytes) > PP_MAX_UPLOAD_MB * 1024 * 1024:
        return jsonify({"error": f"Photo too large (max {PP_MAX_UPLOAD_MB}MB)."}), 400

    if logo:
        logo_bytes = logo.read()
    elif logo_url:
        # a logo the user just generated with us — only fetch our own rehosted copy
        if not logo_url.startswith(_site_base_url()):
            return jsonify({"error": "Bad logo URL."}), 400
        r = requests.get(logo_url, timeout=30)
        if not r.ok:
            return jsonify({"error": "Could not load the generated logo."}), 400
        logo_bytes = r.content
    else:
        return jsonify({"error": "Upload a logo or generate one first."}), 400

    try:
        results = _pp_process(
            photo_bytes, logo_bytes,
            do_split=request.form.get("split", "1") == "1",
            do_upscale=request.form.get("upscale", "1") == "1",
            opacity=float(request.form.get("opacity", "0.75")),
            position=request.form.get("position", "bottom_right"),
            size_percent=int(request.form.get("size_percent", "25")),
        )
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception:
        return jsonify({"error": "Processing failed — is the photo a valid image?"}), 422

    if not current_user.is_admin:
        supabase.table("users").update({
            "picture_credits": user_data["picture_credits"] - 1,
            "images_today": user_data["images_today"] + 1,
        }).eq("id", current_user.id).execute()

    images = ["data:image/jpeg;base64," + base64.b64encode(b).decode() for b in results]
    return jsonify({"ok": True, "count": len(images), "images": images,
                    "split_detected": len(images) > 1})


@app.route("/studios/picturepercfect/generate-logo", methods=["POST"])
@login_required
def picture_percfect_generate_logo():
    """Generate a watermark logo with AI (1 credit) — same engine as image gen."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select("picture_credits,images_today").eq("id", current_user.id).single().execute()
    user_data = res.data
    if not current_user.is_admin and user_data["picture_credits"] <= 0:
        return jsonify({"error": "No credits remaining. Buy credits or redeem a coupon."}), 402

    brand = request.form.get("brand", "").strip()
    style = request.form.get("logo_style", "clean minimal").strip()
    if not brand:
        return jsonify({"error": "Tell us the brand/name for the logo."}), 400

    prompt = (f"professional watermark logo for '{brand}', {style} style, "
              f"high contrast, legible text, simple shapes, "
              f"designed to overlay on photos, plain solid background")
    try:
        result = generate_image_xai(prompt)
        data = (result or {}).get("data") or []
        image_url = data[0].get("url") if data else None
        if not image_url:
            return jsonify({"error": "No logo was returned — try rewording. You were NOT charged.",
                            "charged": False}), 422
        image_url = _persist_image(image_url)
    except Exception as e:
        return jsonify({"error": _user_facing_gen_error(str(e))}), 502

    if not current_user.is_admin:
        supabase.table("users").update({
            "picture_credits": user_data["picture_credits"] - 1,
            "images_today": user_data["images_today"] + 1,
        }).eq("id", current_user.id).execute()

    return jsonify({"ok": True, "logo_url": image_url})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
