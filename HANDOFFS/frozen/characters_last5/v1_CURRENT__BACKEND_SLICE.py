# ===== app.py character backend =====
CHARACTER_POSES = [
    (
        "front",
        "full front view, facing forward, character facing straightforward at the camera, "
        "body and face square to the camera, looking straight at the viewer "
        "(not three-quarter, not side profile, not looking away)",
    ),
    (
        "left",
        "facing left — full left-side profile, nose toward the left edge of the frame",
    ),
    (
        "right",
        "facing right — full right-side profile, nose toward the right edge of the frame",
    ),
    (
        "back",
        "about-face position — full back view, turned completely around, "
        "back of head and body to the camera, face not visible",
    ),
]

# Full character pack (new front + L/R/back + 360° spin) — Motion extract build + Character approve.
CHARACTER_PACK_CREDIT_COST = 40  # Make it a character? (40) — 4 angles + 360°
# New look on the SAME roster entry (Version 2, 3, …) — not a separate product.
# No separate "prop" tier: any Version change is a full look at VERSION_FULL_COST.
VERSION_LIGHT_COST = 10  # legacy alias — treated as full (no prop tier)
VERSION_FULL_COST = 10   # outfit / look → Version 2+ on SAME player card
# Optional: promote active Version look to its own roster card + dedicated 360 spin
VERSION_SPLIT_COST = 30
CHARACTER_REGEN_CREDIT_COST = 1
CHARACTER_SPIN_DURATION_SEC = 6




# =====

CHARACTER_PACK_CREDIT_COST = 40  # Make it a character? (40) — 4 angles + 360°
# New look on the SAME roster entry (Version 2, 3, …) — not a separate product.
# No separate "prop" tier: any Version change is a full look at VERSION_FULL_COST.
VERSION_LIGHT_COST = 10  # legacy alias — treated as full (no prop tier)
VERSION_FULL_COST = 10   # outfit / look → Version 2+ on SAME player card
# Optional: promote active Version look to its own roster card + dedicated 360 spin
VERSION_SPLIT_COST = 30
CHARACTER_REGEN_CREDIT_COST = 1
CHARACTER_SPIN_DURATION_SEC = 6




# =====

def build_character_prompt(
    description: str,
    gender: str,
    has_image: bool,
    num_refs: int = 0,
) -> str:
    """Compose the image prompt from gender + photo(s) and/or text description.

    Users never type tags — they only attach photos in the 3 boxes. We add
    <IMAGE_N> addressing server-side for the model only.
    """
    g = _gender_word(gender)
    # Strip anything techy a power-user might paste; keep plain description
    desc = _normalize_image_ref_tags((description or "").strip())
    # After normalize, strip tags back out of the *user* description so we
    # control image roles ourselves from the ordered photo list.
    import re as _re
    user_desc = _re.sub(r"<IMAGE_\d+>", "", desc).strip()
    user_desc = _re.sub(r"\s{2,}", " ", user_desc).strip()
    n = max(0, int(num_refs or 0))
    if has_image or n > 0:
        n = max(n, 1 if has_image else 0)
        if n > 1:
            tags = " ".join(f"<IMAGE_{i}>" for i in range(1, n + 1))
            roles = []
            for i in range(1, n + 1):
                if i == 1:
                    roles.append(f"<IMAGE_{i}> = primary face and identity")
                elif i == 2:
                    roles.append(f"<IMAGE_{i}> = second angle or full body / outfit")
                else:
                    roles.append(f"<IMAGE_{i}> = additional detail or style reference")
            prompt = CHARACTER_MULTI_REF_PROMPT
            prompt += f" Reference set: {tags}. " + "; ".join(roles) + "."
        else:
            prompt = (
                CHARACTER_IMAGE_PROMPT
                + " Use <IMAGE_1> as the sole identity reference."
            )
        if g:
            prompt += f" The character is {g}."
        if user_desc:
            prompt += (
                f" Also apply these user details (keep identity/face consistent with "
                f"the reference photos): {user_desc}"
            )
        return prompt
    base = user_desc
    if g:
        base = f"{base}, a {g} character" if base else f"a {g} character"
    return (base or "a character") + CHARACTER_TEXT_SUFFIX


# Super-accuracy / Precision: 5 credits — search web for a portrait of "{prompt}" → first still.


# =====

def find_picture_of_references(user_prompt: str, max_refs: int = 5) -> list:
    """Search the web for a portrait of the user's prompt; rehost usable stills.

    Example: user types "super Mario" → Google/Bing gets:
      a portrait of super Mario
    First usable image result is rehosted and used as the reference seed.
    """
    text = (user_prompt or "").strip()
    if not text:
        raise ValueError("Percfect Precision needs a text prompt to search for a portrait.")
    text = text[:200]
    # Primary product query (Nick): a portrait of {exact user text}
    queries = [
        f"a portrait of {text}",           # e.g. a portrait of super Mario
        f'a portrait of "{text}"',         # quoted fallback if engines need it
    ]
    # Dedup URL candidates across queries
    url_query = []  # list of (query, url)
    seen = set()
    for q in queries:
        for u in _web_image_search_candidates(q, limit=8):
            key = u.split("?")[0]
            if key in seen:
                continue
            seen.add(key)
            url_query.append((q, u))
    if not url_query:
        raise ValueError(
            "Could not find a web reference picture for that prompt. "
            "Try the character's real name or a short concrete description."
        )

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        ),
        "Referer": "https://www.bing.com/",
    }
    refs = []
    last_err = None
    for q, src in url_query:
        if len(refs) >= max(1, max_refs):
            break
        try:
            r = requests.get(src, timeout=25, headers=headers, stream=True)
            r.raise_for_status()
            ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            if ctype and not ctype.startswith("image/") and "octet-stream" not in ctype:
                continue
            data = r.content
            if not data or len(data) < 2000 or len(data) > 12 * 1024 * 1024:
                continue
            public = _rehost_web_image_bytes(data, ctype or "image/jpeg")
            refs.append({
                "url": public,
                "source_url": src,
                "search_query": q,
            })
        except Exception as e:
            last_err = e
            continue
    if not refs:
        raise ValueError(
            f"Found search results but could not download a usable picture. "
            f"({last_err or 'try a different prompt'})"
        )
    return refs




# =====

@app.route("/studios/percfectcharacter")
def percfect_character():
    """Character builder — full studio (base + library 📚 bottom-right). Mock shell at /characters-mock."""
    return percfect_character_legacy()


@app.route("/studios/percfectcharacter-mock")
def percfect_character_mock():
    return render_template(
        "characters_live.html",
        user=_studio_user_credits(),
    )


@app.route("/studios/percfectcharacter-legacy")
def percfect_character_legacy():
    user_data = None
    initial_characters = []
    if current_user.is_authenticated:
        reset_daily_if_needed(current_user.id)
        res = supabase.table("users").select(
            "picture_credits,video_credits,images_today,videos_today,has_purchased,is_admin"
        ).eq("id", current_user.id).single().execute()
        user_data = res.data or {}
        # Template badges: show unified wallet (one number for all studio spends)
        bal = _user_credits(user_data)
        user_data = dict(user_data)
        user_data["picture_credits"] = bal
        user_data["video_credits"] = bal
        try:
            cres = supabase.table("characters").select("*").eq(
                "user_id", current_user.id
            ).order("created_at", desc=True).execute()
            initial_characters = []
            for c in (cres.data or []):
                try:
                    initial_characters.append(_serialize_character(c))
                except Exception as e:
                    app.logger.warning("serialize character %s failed: %s", c.get("id"), e)
        except Exception:
            app.logger.exception("character page initial roster load failed")
            initial_characters = []
    return render_template(
        "percfect_character.html",
        user=user_data,
        initial_characters=initial_characters,
        is_admin=bool(current_user.is_authenticated and current_user.is_admin),
        pack_cost=CHARACTER_PACK_CREDIT_COST,
        packages=CREDIT_PACKAGES,
        stripe_pk=os.getenv("STRIPE_PUBLISHABLE_KEY"),
    )


@app.route("/studios/percfectcharacter/generate-one", methods=["POST"])
@login_required
def character_generate_one():
    """Step 1: generate a SINGLE shot for the user to approve.

    Percfect Precision (super_accuracy=1): **5 credits flat** — web-search portrait.
    Regular Generate: **1 credit flat** (one reference photo free).
    Characters allow **one** reference photo only (not multi-ref like Photos).
    """
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", current_user.id).single().execute()
    u = res.data or {}
    bal = _user_credits(u)

    super_accuracy = str(request.form.get("super_accuracy") or "").strip().lower() in (
        "1", "true", "yes", "on",
    )
    description = request.form.get("description", "").strip()
    gender = request.form.get("gender", "").strip()

    # Characters product: max 1 reference photo
    ref_images = [] if super_accuracy else _get_form_reference_images(1)
    # Legacy single-field fallback
    if not ref_images and not super_accuracy:
        one = _get_form_image_url()
        if one:
            ref_images = [one]
    ref_images = [u for u in (ref_images or []) if u][:1]
    source_image = ref_images[0] if ref_images else None
    n_refs = len(ref_images)
    cost = character_generate_cost(n_refs, super_accuracy=super_accuracy)

    if not current_user.is_admin and bal < cost:
        return jsonify({
            "error": (
                f"{'Percfect Precision needs' if super_accuracy else 'You need'} {cost} "
                f"credit{'s' if cost != 1 else ''} — you have {bal}. "
                "Buy credits or redeem a coupon code."
            ),
            "needed": cost,
            "ref_count": n_refs,
            "percfect_precision": super_accuracy,
        }), 402

    # Precision may pass a seed already fetched (client inserted into ref slot)
    seed_image_url = (request.form.get("seed_image_url") or "").strip()
    search_query = (request.form.get("search_query") or "").strip()
    source_page_image = (request.form.get("source_page_image") or "").strip()

    if super_accuracy:
        # Prompt box text is Google-only (used on precision-seed). Generate needs seed photo
        # + gender; do not require description and do not pass it for xAI.
        if not seed_image_url and not description:
            return jsonify({
                "error": "Percfect Precision needs a name to search, or a seed photo already found.",
            }), 400
    elif not ref_images and not description:
        return jsonify({"error": "Upload photo(s) or describe your character."}), 400

    payload = {
        "source_image": source_image,
        "source_images": ref_images,
        # Precision gen: ignore frontend prompt text (empty). Seed step already searched.
        "description": "" if (super_accuracy and seed_image_url) else description,
        "gender": gender,
        "is_admin": current_user.is_admin,
        "super_accuracy": super_accuracy,
        "cost": cost,
        "ref_count": n_refs,
        "seed_image_url": seed_image_url if super_accuracy else "",
        "search_query": search_query if super_accuracy else "",
        "source_page_image": source_page_image if super_accuracy else "",
    }
    return jsonify(async_payload(enqueue(studio_jobs, current_user.id, "character_one", payload)))


@app.route("/studios/percfectcharacter/precision-seed", methods=["POST"])
@login_required
def character_precision_seed():
    """Percfect Precision step 1: search a portrait of \"{prompt}\" → seed URL for ref slot.

    No charge. Client inserts seed into the reference box, then auto-calls
    generate-one with super_accuracy=1 (5 credits) using that seed.
    """
    description = request.form.get("description", "").strip()
    if not description:
        return jsonify({
            "error": "Percfect Precision needs your character prompt text so we can search "
                     'for a portrait of it. Type a prompt, then try again.',
        }), 400
    payload = {
        "description": description,
        "is_admin": current_user.is_admin,
    }
    return jsonify(
        async_payload(enqueue(studio_jobs, current_user.id, "character_precision_seed", payload))
    )


@app.route("/studios/percfectcharacter/finalize", methods=["POST"])
@login_required
def character_finalize():
    """Step 2 (after approval): generate the other 3 shots and save the character to the
    roster. Costs 3 image credits. The 360 spin is a separate request (generate-spin) so
    neither call exceeds the proxy timeout."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", current_user.id).single().execute()
    u = res.data or {}

    primary = request.form.get("primary_image_url", "").strip()
    prompt = request.form.get("prompt", "").strip()
    gender = request.form.get("gender", "").strip()
    name = (request.form.get("name", "").strip() or "Unnamed Character")[:80]
    source_mode = request.form.get("source_mode", "describe").strip()
    if not primary:
        return jsonify({"error": "Approve a shot first."}), 400

    extra_n = 3
    bal = _user_credits(u)
    if not current_user.is_admin and bal < extra_n:
        return jsonify({
            "error": f"You need {extra_n} credits to build the full character — you have {bal}. Buy credits or redeem a coupon code.",
            "needed": extra_n,
        }), 402

    payload = {
        "primary_image_url": primary,
        "prompt": prompt,
        "gender": gender,
        "name": name,
        "source_mode": source_mode,
        "is_admin": current_user.is_admin,
    }
    return jsonify(async_payload(enqueue(studio_jobs, current_user.id, "character_finalize", payload)))


@app.route("/studios/percfectcharacter/refine", methods=["POST"])
@login_required
def character_refine():
    """Fix one of the 4 profile shots from a text note (e.g. 'ponytail not hair down').
    Edits just that pose; the frontend re-runs generate-spin afterward. Costs 1 image credit."""
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", current_user.id).single().execute()
    u = res.data or {}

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

    bal = _user_credits(u)
    if not current_user.is_admin and bal < 1:
        return jsonify({"error": f"You need 1 credit — you have {bal}. Buy credits or redeem a coupon code.", "needed": 1}), 402

    payload = {
        "char_id": char_id,
        "correction": correction,
        "slot": slot,
        "is_admin": current_user.is_admin,
    }
    return jsonify(async_payload(enqueue(studio_jobs, current_user.id, "character_refine", payload)))


@app.route("/studios/percfectcharacter/restyle", methods=["POST"])
@login_required
def character_restyle():
    """Version 2+ on the same player card (outfit / look · 10 credits).

    Always full look — no separate prop tier (users just build another Version).
    Use /split-version for a separate card + 360 (30).
    """
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", current_user.id).single().execute()
    u = res.data or {}

    char_id = request.form.get("character_id", "").strip()
    change = (
        request.form.get("change")
        or request.form.get("outfit")
        or request.form.get("adjust")
        or ""
    ).strip()
    if not change:
        return jsonify({
            "error": "Describe the new outfit (e.g. red leather jacket and boots).",
        }), 400

    cres = (
        supabase.table("characters")
        .select("id,primary_image_url")
        .eq("id", char_id if not str(char_id).isdigit() else int(char_id))
        .eq("user_id", current_user.id)
        .limit(1)
        .execute()
    )
    char = (cres.data or [None])[0]
    if not char or not char.get("primary_image_url"):
        # retry raw id if coerce path missed
        try:
            cres2 = (
                supabase.table("characters")
                .select("id,primary_image_url")
                .eq("id", int(char_id) if str(char_id).isdigit() else char_id)
                .eq("user_id", current_user.id)
                .limit(1)
                .execute()
            )
            char = (cres2.data or [None])[0]
        except Exception:
            char = None
    if not char or not char.get("primary_image_url"):
        return jsonify({"error": "Character not found."}), 404

    # Always full Version look (10) — prop/light tier removed
    cost = VERSION_FULL_COST
    bal = _user_credits(u)
    if not current_user.is_admin and bal < cost:
        return jsonify({
            "error": f"New outfit needs {cost} credits — you have {bal}. Buy credits or redeem a coupon code.",
            "needed": cost,
        }), 402

    try:
        cid = int(char_id)
    except (TypeError, ValueError):
        cid = char_id
    payload = {
        "char_id": cid,
        "change": change,
        "outfit": change,
        "tier": "full",
        "cost": cost,

# ===== credit_wallet character costs =====
IMAGE_CREDIT_COST = 1
# Photos still: each attached reference photo adds this on top of the base generate
REFERENCE_PHOTO_CREDIT_COST = 1
MAX_REFERENCE_PHOTOS = 3  # 1️⃣📸 2️⃣📸 3️⃣📸 — Characters + Percfect Pictures
# Percfect Precision (character super-accuracy path) — flat 5, no per-ref surcharge
PERCFECT_PRECISION_COST = 5
# Video animate: one start image only (API limit)


def character_generate_cost(num_reference_photos: int = 0, *, super_accuracy: bool = False) -> int:
    """Character front generate cost.

    - Regular Generate: **1 credit flat** (reference photos do not add credits)
    - Percfect Precision (super_accuracy): **5 credits flat**
    """
    if super_accuracy:
        return int(PERCFECT_PRECISION_COST)
    return int(IMAGE_CREDIT_COST)



# ===== studio_task_handlers character_* =====
def _generate_character_xai(a, prompt: str, image_url=None, image_urls=None, api_key=None):
    """Character gen → square 1:1 output without stretching reference subjects.

    - Text-only: send aspect_ratio=1:1 (no ref to warp).
    - With refs: omit forced aspect on the API; pad to square after (letterbox).
    """
    refs = []
    if image_urls:
        refs = [u for u in image_urls if u]
    elif image_url:
        refs = [image_url]
    has_refs = bool(refs)
    p = (prompt or "").rstrip()
    if _CHAR_SQUARE_GUARD.strip() not in p:
        p = p + _CHAR_SQUARE_GUARD

    if has_refs:
        # Match Photos: never force aspect on edits — that is the stretch bug.
        kw = {"aspect_ratio": "auto", "force_aspect": False, "api_key": api_key}
        if len(refs) > 1:
            r = a.generate_image_xai(p, image_urls=refs, **kw)
        else:
            r = a.generate_image_xai(p, refs[0], **kw)
    else:
        kw = {
            "aspect_ratio": CHARACTER_ASPECT,
            "force_aspect": True,
            "api_key": api_key,
        }
        r = a.generate_image_xai(p, None, **kw)

    # Ensure final asset is square without distorting pixels
    data = (r or {}).get("data") or []
    if data and data[0].get("url"):
        raw_url = data[0]["url"]
        try:
            squared = a._letterbox_url_to_square(raw_url)
            if squared:
                data[0]["url"] = squared
        except Exception:
            pass
    return r


# ── Studio ────────────────────────────────────────────────────

def _photo_source_images(payload: dict) -> list:
    """Normalize 0–N reference images for Percfect Pictures generate/batch."""
    source_image = payload.get("source_image")
    source_images = payload.get("source_images") or []
    if isinstance(source_images, str):
        source_images = [source_images]
    source_images = [u for u in source_images if u]
    if not source_images and source_image:
        source_images = [source_image]
    try:
        from credit_wallet import MAX_REFERENCE_PHOTOS
        max_n = int(MAX_REFERENCE_PHOTOS)
    except Exception:
        max_n = 3
    return source_images[:max_n]


def _generate_photo_xai(a, full_prompt: str, refs: list, aspect_ratio: str = "auto", api_key: str = None):
    # Photos default auto — xAI picks ratio / matches ref (no force-stretch)
    ar = (aspect_ratio or "auto").strip() or "auto"
    kw = {"aspect_ratio": ar, "api_key": api_key}
    if not refs:
        return a.generate_image_xai(full_prompt, None, **kw)
    if len(refs) == 1:
        return a.generate_image_xai(full_prompt, refs[0], **kw)
    return a.generate_image_xai(full_prompt, image_urls=refs, **kw)


@register("image")
def handle_image(user_id: int, payload: dict) -> dict:
    a = _app()
    full_prompt = payload["full_prompt"]
    refs = _photo_source_images(payload)
    is_admin = bool(payload.get("is_admin"))
    aspect_ratio = payload.get("aspect_ratio") or "auto"

    res = a.supabase.table("users").select("picture_credits,video_credits,images_today").eq("id", user_id).single().execute()
    user_data = res.data or {}

    # Explicit key for the HTTP call. Prefer get_api_key() so we reuse the key
    # already bound by studio_jobs (use_key(next_key())) — do NOT call next_key()
    # again here or we double-advance the round-robin and skip a media key.
    import time as _time
    t0 = _time.time()
    result = _generate_photo_xai(
        a, full_prompt, refs, aspect_ratio=aspect_ratio, api_key=_job_media_key()
    )
    t_xai = _time.time() - t0
    data = (result or {}).get("data") or []
    image_url = data[0].get("url") if data else None
    if not image_url:
        raise Exception(
            "No image was returned — this usually means the prompt was filtered. "
            "You were NOT charged a credit. Try rephrasing your prompt."
        )

    t1 = _time.time()
    image_url = a._persist_image(image_url)
    t_persist = _time.time() - t1
    try:
        log = getattr(a, "app", None)
        log = getattr(log, "logger", None) or getattr(a, "logger", None)
        if log:
            log.info(
                "handle_image timing user=%s refs=%s xai=%.1fs persist=%.1fs total=%.1fs",
                user_id, len(refs or []), t_xai, t_persist, _time.time() - t0,
            )
    except Exception:
        pass

    try:
        from credit_wallet import photo_generate_cost
        cost = int(payload.get("cost") or photo_generate_cost(len(refs)))
    except Exception:
        cost = 1
    if not is_admin:
        if not a._apply_spend(user_id, user_data, cost, {"images_today": int(user_data.get("images_today") or 0) + 1}):
            raise Exception("No credits remaining. Buy credits or redeem a coupon.")

    a.supabase.table("generations").insert({
        "user_id": user_id,
        "type": "image",
        "prompt": full_prompt,
        "output_url": image_url,
        "created_at": datetime.datetime.utcnow().isoformat(),
    }).execute()

    return {"url": image_url, "type": "image", "charged": cost}


@register("batch")
def handle_batch(user_id: int, payload: dict) -> dict:
    """Batch of N images — true multi-key parallel (one key per in-flight image).

    ThreadPoolExecutor workers do NOT inherit the job's ContextVar key, so each
    wave image must call next_key() itself. That is intentional (not double-burn
    of the same request) — only the single unused job-bound key is skipped.
    """
    a = _app()
    batch_n = max(1, min(10, int(payload.get("batch_n") or 10)))
    full_prompt = payload["full_prompt"]
    refs = _photo_source_images(payload)
    is_admin = bool(payload.get("is_admin"))
    aspect_ratio = payload.get("aspect_ratio") or "auto"

    res = a.supabase.table("users").select("picture_credits,video_credits,images_today").eq("id", user_id).single().execute()
    user_data = res.data or {}

    from xai_keys import load_xai_keys, next_key

    pool = load_xai_keys()
    # Full parallel: one worker per image, up to key pool size (15 keys → batch 10 in 1 wave)
    workers = max(1, min(batch_n, len(pool) if pool else 1))

    urls = []

    def _one(_i):
        try:
            key = next_key()
            r = _generate_photo_xai(
                a, full_prompt, refs, aspect_ratio=aspect_ratio, api_key=key
            )
            data = (r or {}).get("data") or []
            u = data[0].get("url") if data else None
            return a._persist_image(u) if u else None
        except Exception as exc:
            try:
                log = getattr(getattr(a, "app", None), "logger", None) or getattr(a, "logger", None)
                if log:
                    log.warning("batch image %s failed: %s", _i, exc)
            except Exception:
                pass
            return None

    # Wave-based fill. Allow a couple empty waves — transient key/filter flops
    # should not kill ×5 after one bad concurrent wave.
    remaining = batch_n
    attempts = 0
    max_attempts = batch_n * 4
    empty_waves = 0
    while remaining > 0 and attempts < max_attempts:
        wave = min(workers, remaining, max_attempts - attempts)
        if wave <= 0:
            break
        attempts += wave
        got = 0
        with ThreadPoolExecutor(max_workers=wave) as ex:
            for u in ex.map(_one, range(wave)):
                if u:
                    urls.append(u)
                    got += 1
                    remaining = batch_n - len(urls)
                    if remaining <= 0:
                        break
        if len(urls) >= batch_n:
            break
        if got == 0:
            empty_waves += 1
            if empty_waves >= 2 and not urls:
                break
            if empty_waves >= 3:
                break
        else:
            empty_waves = 0

    urls = urls[:batch_n]
    made = len(urls)
    if made and not is_admin:
        a._apply_spend(user_id, user_data, made, {"images_today": int(user_data.get("images_today") or 0) + made})

    now = datetime.datetime.utcnow().isoformat()
    for u in urls:
        try:
            a.supabase.table("generations").insert({
                "user_id": user_id, "type": "image",
                "prompt": full_prompt, "output_url": u, "created_at": now,
            }).execute()
        except Exception:
            pass

    if not made:
        raise Exception("None of the batch images generated — the prompt may have been filtered. You were NOT charged.")
    return {"urls": urls, "made": made, "failed": batch_n - made, "charged": made, "type": "batch"}


@register("video")
def handle_video(user_id: int, payload: dict) -> dict:
    a = _app()
    prompt = payload["prompt"]
    image_url = payload.get("image_url")
    duration = int(payload.get("duration") or 6)
    cost = int(payload.get("cost") or a.video_cost(duration))
    is_admin = bool(payload.get("is_admin"))

    res = a.supabase.table("users").select("picture_credits,video_credits,videos_today").eq("id", user_id).single().execute()
    user_data = res.data or {}

    # Reuse job-bound media key (no double next_key)
    result = a.generate_video_xai(prompt, image_url, duration, api_key=_job_media_key())
    video_url = (result.get("video") or {}).get("url") \
        or result.get("url") \
        or (result.get("data") or [{}])[0].get("url")
    video_url = a._persist_video(video_url)

    if not is_admin:
        if not a._apply_spend(user_id, user_data, cost, {"videos_today": int(user_data.get("videos_today") or 0) + 1}):
            raise Exception("Not enough credits for this video length.")

    a.supabase.table("generations").insert({
        "user_id": user_id,
        "type": "video",
        "prompt": prompt,
        "output_url": video_url,
        "created_at": datetime.datetime.utcnow().isoformat(),
    }).execute()

    return {"url": video_url, "type": "video", "charged": cost}


@register("extend")
def handle_extend(user_id: int, payload: dict) -> dict:
    a = _app()
    prompt = payload["prompt"]
    video_url = payload["video_url"]
    secs = int(payload.get("secs") or a.EXTEND_SECONDS)
    cost = int(payload.get("cost") or a.video_cost(secs))
    is_admin = bool(payload.get("is_admin"))

    res = a.supabase.table("users").select("picture_credits,video_credits,videos_today").eq("id", user_id).single().execute()
    user_data = res.data or {}

    result = a.extend_video_xai(prompt, video_url, secs, api_key=_job_media_key())
    new_url = (result.get("video") or {}).get("url") \
        or result.get("url") \
        or (result.get("data") or [{}])[0].get("url")
    if not new_url:
        raise Exception("no video url returned")
    new_url = a._persist_video(new_url)

    if not is_admin:
        if not a._apply_spend(user_id, user_data, cost, {"videos_today": int(user_data.get("videos_today") or 0) + 1}):
            raise Exception("Not enough credits to extend this video.")

    a.supabase.table("generations").insert({
        "user_id": user_id,
        "type": "video",
        "prompt": f"[+{secs}s extend] {prompt}",
        "output_url": new_url,
        "created_at": datetime.datetime.utcnow().isoformat(),
    }).execute()

    return {"url": new_url, "type": "video", "extended": True, "charged": cost}


@register("arena")
def handle_arena(user_id: int, payload: dict) -> dict:
    a = _app()
    prompt = payload["prompt"]
    composite = payload["composite"]
    duration = int(payload.get("duration") or 6)
    cost = int(payload.get("cost") or a.video_cost(duration))
    is_admin = bool(payload.get("is_admin"))

    res = a.supabase.table("users").select("picture_credits,video_credits,videos_today").eq("id", user_id).single().execute()
    user_data = res.data or {}

    result = a.generate_video_xai(prompt, composite, duration, api_key=_job_media_key())
    video_url = (result.get("video") or {}).get("url") \
        or result.get("url") \
        or (result.get("data") or [{}])[0].get("url")
    video_url = a._persist_video(video_url)

    if not is_admin:
        if not a._apply_spend(user_id, user_data, cost, {"videos_today": int(user_data.get("videos_today") or 0) + 1}):
            raise Exception(f"This needs {cost} credits — you don't have enough.")

    a.supabase.table("generations").insert({
        "user_id": user_id, "type": "video",
        "prompt": prompt, "output_url": video_url,
        "created_at": datetime.datetime.utcnow().isoformat(),
    }).execute()

    out = {"url": video_url, "charged": cost}
    if payload.get("lewd_pick"):
        out["lewd_pick"] = payload["lewd_pick"]
    return out


def _motion_extract_seed_urls(a, user_id: int, char_video_url: str) -> list:
    """Download extract plate → up to 3 face-first white-card seed URLs."""
    import tempfile
    import uuid
    from pathlib import Path

    import requests

    import motion_extract_assets as mea

    tmp = Path(tempfile.mkdtemp(prefix="motion_char_seed_"))
    vid_path = tmp / "character.mp4"
    r = requests.get(char_video_url, timeout=180)
    r.raise_for_status()
    vid_path.write_bytes(r.content)

    try:
        if hasattr(mea, "character_seed_triple_pngs"):
            seed_blobs = mea.character_seed_triple_pngs(str(vid_path))
        else:
            seed_blobs = [mea.character_seed_jpeg(str(vid_path))]
    except Exception as e:
        raise Exception(f"Could not pull seed frames from character extract: {e}") from e

    seed_urls = []
    for i, seed_bytes in enumerate(seed_blobs):
        is_png = seed_bytes[:8] == b"\x89PNG\r\n\x1a\n"
        ext = "png" if is_png else "jpg"
        ctype = "image/png" if is_png else "image/jpeg"
        seed_path = f"motion_seed/{user_id}_{uuid.uuid4().hex}_{i}.{ext}"
        a.supabase.storage.from_("previews").upload(
            seed_path, seed_bytes,
            file_options={"content-type": ctype, "upsert": "true"},
        )
        seed_urls.append(f"{a.SUPABASE_URL}/storage/v1/object/public/previews/{seed_path}")
    if not seed_urls:
        raise Exception("No seed frames produced from extract.")
    return seed_urls


@register("motion_build_character_preview")
def handle_motion_build_character_preview(user_id: int, payload: dict) -> dict:
    """Step 1 only: extract seeds → front photo (Character generate-one).

    Costs 1 credit (same as Character page first shot). Does NOT build sides/back/360
    and does NOT save to roster — user must approve before the 50-credit pack.
    """
    from credit_wallet import credit_balance

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    char_video_url = payload.get("character_video")
    name = (payload.get("name") or "Motion Character")[:80]
    gender = payload.get("gender") or ""
    preview_cost = 1

    if not char_video_url:
        raise Exception("Missing character extract video.")

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < preview_cost:
        raise Exception(f"First photo needs {preview_cost} credit — you have {bal}.")

    # Rehost extract if still on ephemeral analyzer disk
    try:
        if hasattr(a, "_rehost_motion_asset") and "/outputs/" in str(char_video_url):
            char_video_url = a._rehost_motion_asset(char_video_url, kind="video")
    except Exception:
        pass

    seed_urls = _motion_extract_seed_urls(a, user_id, char_video_url)

    # Charge 1 credit like Character generate-one (is_admin=False)
    try:
        one = handle_character_one(user_id, {
            "source_image": seed_urls[0],
            "source_images": seed_urls,
            "description": "",
            "gender": gender,
            "is_admin": is_admin,
        })
    except Exception as e:
        raise Exception(
            f"First photo failed: {e}. You were NOT charged."
        ) from e

    return {
        "ok": True,
        "step": "preview",
        "url": one["url"],
        "prompt": one.get("prompt") or "",
        "seed_url": seed_urls[0],
        "seed_urls": seed_urls,
        "name": name,
        "gender": gender,
        "source": "motion_extract",
        "source_mode": "upload",
        "type": "image",
        "charged": 0 if is_admin else preview_cost,
        "preview_cost": preview_cost,
        "pack_cost": int(getattr(a, "CHARACTER_PACK_CREDIT_COST", 50) or 50),
        "complete": False,
        "needs_approval": True,
        "message": "Review this front photo. Approve only if you like it — pack (sides + back + 360) is 50 credits.",
    }


@register("motion_build_character")
def handle_motion_build_character(user_id: int, payload: dict) -> dict:
    """Step 2: approved front → finalize (L/R/back) + 360 spin · 50 credits.

    Same Character finalize + spin handlers. Only runs after user liked the first photo.
    """
    from credit_wallet import credit_balance

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    primary = (payload.get("primary_image_url") or payload.get("url") or "").strip()
    front_prompt = payload.get("prompt") or ""
    name = (payload.get("name") or "Motion Character")[:80]
    gender = payload.get("gender") or ""
    pack_cost = int(getattr(a, "CHARACTER_PACK_CREDIT_COST", 50) or 50)
    seed_urls = payload.get("seed_urls") or []
    seed_url = payload.get("seed_url") or (seed_urls[0] if seed_urls else "")

    if not primary:
        raise Exception("Approve a front photo first (missing primary_image_url).")

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today,videos_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < pack_cost:
        raise Exception(
            f"Full pack (sides + back + 360) needs {pack_cost} credits — you have {bal}."
        )

    # ── Finalize angles ──
    try:
        fin = handle_character_finalize(user_id, {
            "primary_image_url": primary,
            "prompt": front_prompt,
            "gender": gender,
            "name": name,
            "source_mode": "upload",
            "is_admin": True,  # pack billed once after spin
        })
    except Exception as e:
        raise Exception(
            f"Sides/back failed: {e}. You were NOT charged the pack."
        ) from e

    images = fin.get("images") or []
    char = fin.get("character") or {}
    char_id = char.get("id")
    if not char_id:
        raise Exception("Could not save character. You were NOT charged the pack.")
    if len(images) < 4:
        raise Exception(
            "Not all 4 angles generated. You were NOT charged the pack — try Approve again."
            + (f" {fin.get('warning')}" if fin.get("warning") else "")
        )

    # ── 360 spin ──
    video_url = None
    spin_error = None
    try:
        spin = handle_spin(user_id, {"char_id": char_id, "is_admin": True})
        video_url = spin.get("url")
        if not video_url:
            raise Exception("No spin video URL returned.")
    except Exception as e:
        spin_error = str(e)

    charged = 0
    if video_url and not is_admin:
        res2 = a.supabase.table("users").select(
            "picture_credits,video_credits,images_today,videos_today"
        ).eq("id", user_id).single().execute()
        u2 = res2.data or u
        if a._apply_spend(user_id, u2, pack_cost, {
            "images_today": int(u2.get("images_today") or 0) + 4,
            "videos_today": int(u2.get("videos_today") or 0) + 1,
        }):
            charged = pack_cost
        else:
            spin_error = (
                (spin_error + " · " if spin_error else "")
                + f"Wallet short of {pack_cost} credits at charge time."
            )

    cres = a.supabase.table("characters").select("*").eq("id", char_id).maybe_single().execute()
    final_char = (cres.data if cres else None) or char
    if video_url and isinstance(final_char, dict):
        final_char = {**final_char, "spin_video_url": video_url, "images": images}

    out = {
        "ok": True,
        "step": "pack",
        "character": a._serialize_character(final_char) if final_char else char,
        "images": images,
        "url": (final_char or {}).get("primary_image_url") or primary,
        "spin_video_url": video_url,
        "seed_url": seed_url,
        "seed_urls": seed_urls or ([seed_url] if seed_url else []),
        "prompt": front_prompt,
        "source": "motion_extract",
        "source_mode": "upload",
        "type": "character",
        "charged": charged,
        "pack_cost": pack_cost,
        "download_url": f"/studios/percfectcharacter/download/{char_id}",
        "complete": bool(video_url) and (is_admin or charged == pack_cost),
        "needs_approval": False,
        "engine": {
            "front": "approved_preview",
            "angles": "character_finalize",
            "spin": "spin",
        },
    }
    if spin_error or not video_url:
        out["warning"] = (
            f"Angles saved, but 360° spin failed"
            + (f" ({spin_error})" if spin_error else "")
            + ". Pack not fully charged — finish 360 from Characters."
        )
        out["complete"] = False
    return out


@register("motion_save_background")
def handle_motion_save_background(user_id: int, payload: dict) -> dict:
    """BG extract plate → photo-system fill-in-the-blanks → library Backgrounds + Arena.

    Same image pipeline as Studio (generate_image_xai edit). Saves a generation row
    tagged \"Motion filled background: …\" so /api/my-library lists it under Backgrounds
    and Arena can drag it in from the sidebar.
    """
    import datetime
    import tempfile
    import uuid
    from pathlib import Path

    import requests

    import motion_extract_assets as mea
    from credit_wallet import credit_balance

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    bg_url = payload.get("background_video")
    label = (payload.get("label") or "Motion scene")[:80]

    if not bg_url:
        raise Exception("Missing background extract video.")

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < 1:
        raise Exception("Filling a background needs 1 credit.")

    import time as _time

    t0 = _time.time()
    tmp = Path(tempfile.mkdtemp(prefix="motion_bg_still_"))
    vid_path = tmp / "background.mp4"
    # Same speed bar as Photos: don't hang 180s downloading plate video
    r = requests.get(bg_url, timeout=45, stream=True)
    r.raise_for_status()
    with open(vid_path, "wb") as vf:
        for chunk in r.iter_content(chunk_size=256 * 1024):
            if chunk:
                vf.write(chunk)
    t_dl = _time.time() - t0

    # 3 stills from start / mid / end (best scene in each third; best-first order)
    t1 = _time.time()
    try:
        if hasattr(mea, "background_seed_triple_jpegs"):
            seed_blobs = mea.background_seed_triple_jpegs(str(vid_path))
        elif hasattr(mea, "background_seed_jpeg"):
            seed_blobs = [mea.background_seed_jpeg(str(vid_path))]
        else:
            seed_blobs = [mea.background_still_jpeg(str(vid_path))]
    except Exception as e:
        raise Exception(f"Could not pull background stills from the extract: {e}") from e
    t_still = _time.time() - t1

    seed_urls = []
    for i, jpeg in enumerate(seed_blobs):
        seed_path = f"motion_bg_seed/{user_id}_{uuid.uuid4().hex}_{i}.jpg"
        a.supabase.storage.from_("previews").upload(
            seed_path, jpeg,
            file_options={"content-type": "image/jpeg", "upsert": "true"},
        )
        seed_urls.append(f"{a.SUPABASE_URL}/storage/v1/object/public/previews/{seed_path}")

    seed_url = seed_urls[0]
    fill_prompt = getattr(a, "MOTION_BG_FILL_PROMPT", None) or (
        "Fill in the blanks: reconstruct missing areas, black holes, and cutouts where "
        "people were removed. Complete empty background, no people, match original scene."
    )
    try:
        # GO image path: same as Photos — job media key + fail-fast generate_image_xai
        mk = _job_media_key()
        t2 = _time.time()
        if len(seed_urls) > 1:
            filled_raw = a.generate_image_xai(
                fill_prompt, image_urls=seed_urls, aspect_ratio="1:1", api_key=mk,
            )["data"][0]["url"]
        else:
            filled_raw = a.generate_image_xai(
                fill_prompt, seed_url, api_key=mk,
            )["data"][0]["url"]
        t_xai = _time.time() - t2
        t3 = _time.time()
        image_url = a._persist_image(filled_raw)
        t_persist = _time.time() - t3
        try:
            log = getattr(getattr(a, "app", None), "logger", None) or getattr(a, "logger", None)
            if log:
                log.info(
                    "motion_save_background timing user=%s seeds=%s dl=%.1fs still=%.1fs xai=%.1fs persist=%.1fs total=%.1fs",
                    user_id, len(seed_urls), t_dl, t_still, t_xai, t_persist, _time.time() - t0,
                )
        except Exception:
            pass
    except Exception as e:
        raise Exception(
            f"Background fill failed: {e}. You were NOT charged."
        ) from e

    if not is_admin:
        if not a._apply_spend(user_id, u, 1, {
            "images_today": int(u.get("images_today") or 0) + 1,
        }):
            raise Exception("No credits remaining. Buy credits or redeem a coupon.")

    # Library tag — must start with this so Backgrounds tab + Arena pick it up
    lib_prompt = f"Motion filled background: {label}"
    try:
        a.supabase.table("generations").insert({
            "user_id": user_id, "type": "image",
            "prompt": lib_prompt,
            "output_url": image_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()
    except Exception:
        pass

    return {
        "url": image_url,
        "type": "image",
        "kind": "background",
        "charged": 0 if is_admin else 1,
        "arena_ready": True,
        "label": label,
        "library": "backgrounds",
        "seed_url": seed_url,
        "seed_urls": seed_urls,
        "refs": len(seed_urls),
        "message": "Background filled and saved to your library · drag onto Arena as backdrop.",
    }


@register("motion_retarget")
def handle_motion_retarget(user_id: int, payload: dict) -> dict:
    """Roster characters mimic an uploaded performance (CPU skeletal retarget).

    Hardened: rehosts analyzer assets if still on ephemeral /outputs, never dies
    on missing character motion_profile, clear errors for every failure stage.
    """
    import tempfile
    from pathlib import Path

    import requests

    import motion_retarget as mr

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    cost = int(payload.get("cost") or 6)
    characters = payload.get("characters") or []
    bg_url = payload.get("background_video")
    md1_url = payload.get("motion_data")
    md2_url = payload.get("motion_data_2")
    duration_sec = float(payload.get("duration_sec") or 6)

    if not characters or not bg_url or not md1_url:
        raise Exception("Missing character or analysis outputs for retarget. Run Analyze first.")

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,videos_today"
    ).eq("id", user_id).single().execute()
    user_data = res.data or {}
    if not is_admin and a._user_credits(user_data) < cost:
        raise Exception(f"Retarget needs {cost} credits — you have {a._user_credits(user_data)}.")

    # Rehost still-ephemeral analyzer URLs before download (belt + suspenders)
    try:
        if hasattr(a, "_rehost_motion_asset"):
            if bg_url and "/outputs/" in str(bg_url):
                bg_url = a._rehost_motion_asset(bg_url, kind="video")
            if md1_url and "/outputs/" in str(md1_url):
                md1_url = a._rehost_motion_asset(md1_url, kind="json")
            if md2_url and "/outputs/" in str(md2_url):
                md2_url = a._rehost_motion_asset(md2_url, kind="json")
    except Exception:
        pass

    tmp = Path(tempfile.mkdtemp(prefix="motion_retarget_job_"))

    def _dl(url: str, name: str) -> Path:
        if not url:
            raise Exception(f"Missing URL for {name}. Re-run extract.")
        try:
            r = requests.get(url, timeout=180)
        except Exception as e:
            raise Exception(
                f"Could not download {name} ({e}). Re-run Analyze, then overlay."
            ) from e
        if r.status_code == 404:
            raise Exception(
                f"{name} expired (404). Re-run Analyze on Motion, then overlay again."
            )
        if not r.ok:
            raise Exception(f"Could not download {name} (HTTP {r.status_code}). Re-run extract.")
        p = tmp / name
        p.write_bytes(r.content)
        if p.stat().st_size < 64:
            raise Exception(f"{name} download was empty. Re-run extract.")
        return p

    bg_path = _dl(bg_url, "background.mp4")
    try:
        md1_raw = requests.get(md1_url, timeout=120)
    except Exception as e:
        raise Exception(f"Could not download motion track ({e}). Re-run extract.") from e
    if md1_raw.status_code == 404:
        raise Exception("Motion JSON expired (404). Re-run Analyze, then overlay.")
    if not md1_raw.ok:
        raise Exception(f"Motion JSON download failed (HTTP {md1_raw.status_code}).")
    try:
        track1 = md1_raw.json()
    except Exception as e:
        raise Exception(f"Motion JSON invalid: {e}") from e
    if not isinstance(track1, list):
        track1 = (track1 or {}).get("frames") or (track1 or {}).get("motion") or []
    if not track1:
        raise Exception("Motion track is empty — re-run extract.")
    tracks = [track1]

    want_dual = len(characters) >= 2 and bool(md2_url)
    if want_dual:
        try:
            md2_raw = requests.get(md2_url, timeout=120)
            if md2_raw.ok:
                track2 = md2_raw.json()
                if not isinstance(track2, list):
                    track2 = (track2 or {}).get("frames") or (track2 or {}).get("motion") or []
                if track2:
                    tracks.append(track2)
                else:
                    want_dual = False
            else:
                want_dual = False
        except Exception:
            want_dual = False
        if want_dual:
            ids = [str(c.get("id")) for c in characters[:2]]
            if len(ids) < 2 or ids[0] == ids[1]:
                # Soft fall back to first character only
                characters = characters[:1]
                tracks = tracks[:1]
                want_dual = False

    n_tracks = len(tracks)
    char_slice = characters[:n_tracks]
    cutouts = []
    profiles = []
    char_images = []
    for ch in char_slice:
        imgs = ch.get("images") or []
        url = None
        for candidate in list(imgs) + [ch.get("primary_image_url")]:
            if candidate:
                url = candidate
                break
        if not url:
            raise Exception(f"Character {ch.get('name') or ch.get('id')} has no image on file.")
        try:
            im = a._load_image_any(url)
        except Exception as e:
            # Try primary if images[0] was broken
            alt = ch.get("primary_image_url")
            if alt and alt != url:
                try:
                    im = a._load_image_any(alt)
                except Exception:
                    raise Exception(
                        f"Could not load character image for {ch.get('name') or ch.get('id')}: {e}"
                    ) from e
            else:
                raise Exception(
                    f"Could not load character image for {ch.get('name') or ch.get('id')}: {e}"
                ) from e
        char_images.append(im.convert("RGB"))
        # Pose optional — defaults always work (not why overlay failed before)
        profile = None
        try:
            profile = mr.analyze_character_image(im)
        except Exception:
            profile = None
        if not profile or not isinstance(profile, dict):
            profile = ch.get("motion_profile") if isinstance(ch.get("motion_profile"), dict) else None
        if not profile or not profile.get("anchor"):
            profile = mr.default_profile()
        profiles.append(profile)
        cutouts.append(im)
    if not cutouts:
        raise Exception("No character shots to analyze for overlay.")

    fps = payload.get("fps")
    try:
        fps_f = float(fps) if fps not in (None, "", "null") else None
    except (TypeError, ValueError):
        fps_f = None

    try:
        video_bytes = mr.retarget_video(
            str(bg_path),
            tracks[: len(cutouts)],
            cutouts,
            profiles,
            fps_override=fps_f,
            max_frames=900,
            key_out_white=getattr(a, "_key_out_white", None),
            character_images=char_images,
        )
    except Exception as e:
        raise Exception(f"Skeletal overlay failed: {e}") from e
    if not video_bytes or len(video_bytes) < 500:
        raise Exception("Overlay produced an empty video — re-run Analyze with a clearer clip.")
    video_url = a._persist_video_bytes(video_bytes)

    charged = 0
    if not is_admin:
        if not a._apply_spend(
            user_id, user_data, cost,
            {"videos_today": int(user_data.get("videos_today") or 0) + 1},
        ):
            raise Exception(f"Retarget needs {cost} credits — you don't have enough.")
        charged = cost

    names = ", ".join((c.get("name") or "character") for c in char_slice)
    pose_src = ", ".join((p.get("source") or "?") for p in profiles) if profiles else "?"
    prompt = (
        f"Skeletal overlay: {names} on plate"
        + (f" (job {payload.get('analysis_job_id')})" if payload.get("analysis_job_id") else "")
        + f" · char pose={pose_src} · tracks={len(tracks)} · {duration_sec:.1f}s"
    )
    try:
        a.supabase.table("generations").insert({
            "user_id": user_id, "type": "video",
            "prompt": prompt, "output_url": video_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()
    except Exception:
        pass

    return {
        "url": video_url,
        "charged": charged,
        "mode": "retarget",
        "type": "video",
        "tracks": len(tracks),
        "characters": len(char_slice),
        "pose_sources": [p.get("source") for p in profiles],
        "overlay_engine": "percfect_overlay_v2",
    }


@register("spin")
def handle_spin(user_id: int, payload: dict) -> dict:
    import os

    from credit_wallet import credit_balance

    a = _app()
    char_id = payload["char_id"]
    is_admin = bool(payload.get("is_admin"))
    pack_included = bool(payload.get("pack_included"))
    # Pack path already gated credits on the frontend (4+360) — skip second debit
    free_spin = is_admin or pack_included
    duration = int(payload.get("duration") or getattr(a, "CHARACTER_SPIN_DURATION_SEC", 6) or 6)
    cost = 0 if free_spin else int(payload.get("cost") or a.video_cost(duration))

    cres = (
        a.supabase.table("characters")
        .select("*")
        .eq("id", char_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    char = (cres.data or [None])[0]
    if not char:
        raise Exception("Character not found.")
    image_url = char.get("primary_image_url")
    if not image_url:
        raise Exception("This character has no image.")
    # Critical for pack flow: angles may leave relative /media or temp URLs
    if hasattr(a, "_public_image_url_for_xai"):
        image_url = a._public_image_url_for_xai(image_url)
    elif hasattr(a, "_persist_image"):
        image_url = a._persist_image(image_url)

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,videos_today"
    ).eq("id", user_id).single().execute()
    user_data = res.data or {}
    bal = credit_balance(user_data)
    if not free_spin and bal < cost:
        raise Exception(f"360 spin needs {cost} credits — you have {bal}.")

    def _diy_spin_from_angles() -> str:
        """Local turntable from 4 ortho shots — works when xAI video is moderated."""
        imgs = char.get("images") or []
        if not isinstance(imgs, list):
            imgs = []
        urls = [u for u in imgs if isinstance(u, str) and u][:4]
        if len(urls) < 4 and image_url:
            # single primary only — still try 4 copies (flat spin) is worse; need 4
            pass
        if len(urls) < 4:
            raise Exception("Need 4 angle shots for local 360 fallback.")
        from percfect_spin_renderer import render_character_spin
        mp4 = render_character_spin(urls, duration_sec=min(6.0, float(duration or 6)))
        if not mp4:
            raise Exception("Local spin renderer returned empty video.")
        return a._persist_video_bytes(mp4, content_type="video/mp4")

    video_url = None
    xai_err = None
    prefer_diy = (os.environ.get("CHARACTER_SPIN_DIY") or "").strip().lower() in (
        "1", "true", "yes", "on",
    )
    if prefer_diy:
        try:
            video_url = _diy_spin_from_angles()
        except Exception as e:
            xai_err = f"DIY spin failed: {e}"

    if not video_url:
        key = _job_media_key()
        result = None
        try:
            result = a.generate_video_xai(
                a.CHARACTER_SPIN_PROMPT, image_url, duration, api_key=key
            )
        except Exception as e1:
            # Soft re-prompt ONLY on moderation — other errors skip a full 2nd video wait
            msg1 = str(e1).lower()
            if any(k in msg1 for k in ("moderat", "rejected", "safety", "policy", "blocked")):
                soft = (
                    "Slow product turntable of the same stylized game character figure, "
                    "white studio backdrop, smooth 360 degree spin, character select UI style, "
                    "keep outfit and face identical to reference, no text."
                )
                try:
                    result = a.generate_video_xai(soft, image_url, duration, api_key=key)
                except Exception as e2:
                    xai_err = str(e2) or str(e1)
                    result = None
            else:
                xai_err = str(e1)
                result = None

        if result:
            video_url = (result.get("video") or {}).get("url") \
                or result.get("url") \
                or (result.get("data") or [{}])[0].get("url")
            if not video_url:
                out = result.get("output") or result.get("result") or {}
                if isinstance(out, dict):
                    video_url = (out.get("video") or {}).get("url") or out.get("url")
                if isinstance(out, list) and out:
                    video_url = (out[0] or {}).get("url") if isinstance(out[0], dict) else None
            if video_url:
                video_url = a._persist_video(video_url)

    # After xAI moderation / failure, fall back to local 4-angle turntable
    if not video_url:
        try:
            video_url = _diy_spin_from_angles()
        except Exception as e:
            msg = xai_err or str(e)
            if msg and ("moderation" in msg.lower() or "rejected" in msg.lower()):
                raise Exception(
                    "360° was blocked by the video filter and local fallback also failed "
                    f"({e}). Your 4 angles are saved — Retry 360 from the roster. "
                    "You were NOT charged for the spin."
                ) from e
            raise Exception(
                f"360° spin failed: {msg}. Angles are saved — retry from roster. "
                "You were NOT charged for the spin."
            ) from e

    if not free_spin and cost > 0:
        if not a._apply_spend(
            user_id, user_data, cost,
            {"videos_today": int(user_data.get("videos_today") or 0) + 1},
        ):
            raise Exception("No credits remaining.")

    try:
        a.supabase.table("characters").update({
            "spin_video_url": video_url,
            "primary_image_url": image_url or char.get("primary_image_url"),
            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }).eq("id", char_id).execute()
    except Exception:
        a.supabase.table("characters").update({
            "spin_video_url": video_url,
        }).eq("id", char_id).execute()

    try:
        a.supabase.table("generations").insert({
            "user_id": user_id, "type": "video",
            "prompt": a.CHARACTER_SPIN_PROMPT, "output_url": video_url,
            "created_at": datetime.datetime.utcnow().isoformat(),
        }).execute()
    except Exception:
        pass

    return {
        "url": video_url,
        "spin_video_url": video_url,
        "type": "video",
        "charged": cost,
        "download_url": f"/studios/percfectcharacter/download/{char_id}",
    }

@register("fight")
def handle_fight(user_id: int, payload: dict) -> dict:
    from credit_wallet import credit_balance

    a = _app()
    ids = payload.get("character_ids") or []
    is_admin = bool(payload.get("is_admin"))
    duration = 6
    cost = int(payload.get("cost") or a.video_cost(duration))

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,videos_today,username"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < cost:
        raise Exception(f"A fight needs {cost} credits — you have {bal}.")

    cres = a.supabase.table("characters").select("*").in_("id", ids).eq("user_id", user_id).execute()
    rows = {str(c["id"]): c for c in (cres.data or [])}
    primaries = [rows[i]["primary_image_url"] for i in ids if i in rows and rows[i].get("primary_image_url")]
    names = [(rows[i].get("name") or "Character") for i in ids if i in rows]
    if len(primaries) != 2:
        raise Exception("Couldn't load both characters.")

    composite = a.composite_characters(primaries)
    result = a.generate_video_xai(
        a.character_action_prompt("fight"), composite, duration, api_key=_job_media_key()
    )
    video_url = (result.get("video") or {}).get("url") or result.get("url") \
        or (result.get("data") or [{}])[0].get("url")
    if not video_url:
        raise Exception("The fight video didn't generate. You were NOT charged.")
    video_url = a._persist_video(video_url)

    if not is_admin:
        if not a._apply_spend(
            user_id, u, cost,
            {"videos_today": int(u.get("videos_today") or 0) + 1},
        ):
            raise Exception("No credits remaining.")

    row = a.supabase.table("chat_messages").insert({
        "user_id": user_id, "username": u.get("username") or "",
        "body": f"⚔️ {names[0]} vs {names[1]}!", "type": "fight", "media_url": video_url,
    }).execute()
    msg = (row.data or [{}])[0]
    return {"message": msg, "url": video_url, "type": "video", "charged": cost}

@register("api_video")
def handle_api_video(user_id: int, payload: dict) -> dict:
    from credit_wallet import credit_balance

    a = _app()
    prompt = payload["prompt"]
    image_url = payload.get("image_url")
    duration = int(payload.get("duration") or 6)
    cost = int(payload.get("cost") or a.video_cost(duration))

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,videos_today"
    ).eq("id", user_id).single().execute()
    user = res.data or {}
    bal = credit_balance(user)
    if bal < cost:
        raise Exception(f"Not enough credits. You have {bal}, need {cost}.")

    result = a.generate_video_xai(prompt, image_url, duration, api_key=_job_media_key())
    video_url = (result.get("video") or {}).get("url") \
        or result.get("url") \
        or (result.get("data") or [{}])[0].get("url")
    video_url = a._persist_video(video_url)

    if not a._apply_spend(
        user_id, user, cost,
        {"videos_today": int(user.get("videos_today") or 0) + 1},
    ):
        raise Exception("No credits remaining.")

    a.supabase.table("generations").insert({
        "user_id": user_id, "type": "video",
        "prompt": prompt, "output_url": video_url,
        "created_at": datetime.datetime.utcnow().isoformat(),
    }).execute()

    return {"url": video_url, "type": "video", "charged": cost}

@register("api_image")
def handle_api_image(user_id: int, payload: dict) -> dict:
    a = _app()
    prompt = payload["prompt"]
    num_images = int(payload.get("num_images") or 10)

    urls = a.generate_image_fal(prompt, num_images)
    if not urls:
        raise Exception("No images returned from fal")

    now = datetime.datetime.utcnow().isoformat()
    for url in urls:
        a.supabase.table("generations").insert({
            "user_id": user_id, "type": "image",
            "prompt": prompt, "output_url": url, "created_at": now,
        }).execute()

    return {"urls": urls, "url": urls[0], "type": "image"}


# ── Characters ────────────────────────────────────────────────

@register("character_precision_seed")
def handle_character_precision_seed(user_id: int, payload: dict) -> dict:
    """Percfect Precision step 1: Google/Bing a portrait of \"{prompt}\" → rehost seed.

    No credits charged here — step 2 (character_one super_accuracy) charges 5
    after the client inserts the seed into the ref slot and auto-generates.
    """
    a = _app()
    description = (payload.get("description") or "").strip()
    if not description:
        raise Exception(
            "Percfect Precision needs your character prompt so we can search "
            'for a portrait of it.'
        )
    try:
        web_refs = a.find_picture_of_references(description, max_refs=5)
    except Exception as e:
        raise Exception(
            str(e)
            or 'Percfect Precision search failed (looks for a portrait of your prompt).'
        )
    if not web_refs:
        raise Exception(
            f'Percfect Precision could not find a portrait of "{description[:80]}". '
            "Try a clearer name."
        )
    # Prefer first successfully rehosted still
    seed = web_refs[0]
    return {
        "ok": True,
        "seed_image_url": seed.get("url"),
        "reference_image_url": seed.get("url"),
        "source_page_image": seed.get("source_url"),
        "search_query": seed.get("search_query") or f"a portrait of {description}",
        "type": "precision_seed",
        "charged": 0,
    }


@register("character_one")
def handle_character_one(user_id: int, payload: dict) -> dict:
    """Regular generate-one OR Percfect Precision web-seed rebuild.

    Regular: 1 credit flat (one ref free). Percfect Precision: 5 credits flat.
    Characters allow **one** reference photo only.
    """
    from credit_wallet import (
        PERCFECT_PRECISION_COST,
        character_generate_cost,
        credit_balance,
    )

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    source_image = payload.get("source_image")
    source_images = payload.get("source_images") or []
    if isinstance(source_images, str):
        source_images = [source_images]
    # Characters product: hard cap 1 reference
    source_images = [u for u in source_images if u][:1]
    if not source_images and source_image:
        source_images = [source_image]
    source_images = source_images[:1]
    if source_images and not source_image:
        source_image = source_images[0]
    elif source_images:
        source_image = source_images[0]
    description = payload.get("description") or ""
    gender = payload.get("gender") or ""
    super_accuracy = bool(payload.get("super_accuracy"))
    n_refs = 0 if super_accuracy else len(source_images)
    # Server is source of truth — never trust client undercharge
    cost = character_generate_cost(n_refs, super_accuracy=super_accuracy)
    if super_accuracy:
        cost = int(PERCFECT_PRECISION_COST)

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < cost:
        raise Exception(
            f"{'Percfect Precision needs' if super_accuracy else 'You need'} {cost} "
            f"credit{'s' if cost != 1 else ''} — you have {bal}."
        )

    search_meta = None
    if super_accuracy:
        # Percfect Precision — prompt box is GOOGLE ONLY (a portrait of {name}).
        # xAI generate: DEFAULT one-ref character prompt + Google seed photo.
        # Backend ignores frontend prompt text for gen (empty desc to build_character_prompt).
        # Cost = 5 flat. No user upload.
        preseed = (payload.get("seed_image_url") or "").strip()
        # description may arrive empty on gen step (client should not send it); only
        # needed if we must re-search without a preseed.
        search_text = (description or "").strip()
        if preseed:
            web_refs = [{
                "url": preseed,
                "source_url": (payload.get("source_page_image") or "").strip() or preseed,
                "search_query": (payload.get("search_query") or "").strip()
                    or (f"a portrait of {search_text}" if search_text else "a portrait of"),
            }]
        else:
            if not search_text:
                raise Exception(
                    "Percfect Precision needs a name to search, or a seed photo already found."
                )
            try:
                web_refs = a.find_picture_of_references(search_text, max_refs=5)
            except Exception as e:
                raise Exception(
                    str(e)
                    or 'Percfect Precision search failed (looks for a portrait of your prompt). '
                       'Regular Generate still works.'
                )
            if not web_refs:
                raise Exception(
                    f'Percfect Precision could not find a portrait of "{search_text[:80]}". '
                    "Try a clearer name, or use regular Generate with your own photo."
                )

        # Default character prompt + reference only — NEVER inject prompt-box text
        prompt = a.build_character_prompt("", gender, has_image=True, num_refs=1)

        last_err = None
        url = None
        mk = _job_media_key()
        for ref in web_refs:
            try:
                r = _generate_character_xai(a, prompt, image_url=ref.get("url"), api_key=mk)
                data = (r or {}).get("data") or []
                if not data or not data[0].get("url"):
                    raise Exception("xAI returned no image for this reference.")
                url = a._persist_image(data[0]["url"])
                search_meta = ref
                source_image = ref.get("url")
                break
            except Exception as e:
                last_err = e
                try:
                    a.app.logger.warning(
                        "super_accuracy gen failed on ref %s: %s",
                        (ref.get("source_url") or "")[:80], e,
                    )
                except Exception:
                    pass
                continue
        if not url:
            raise Exception(
                "Percfect Precision found web photos but could not rebuild from them. "
                + (str(last_err) if last_err else "Try a clearer name or photo.")
                + " Regular Generate still works without Percfect Precision."
            )
        source_images = []
        # Do not treat prompt-box text as character description for Precision
        description = ""
    else:
        has_img = bool(source_image or source_images)
        n = len(source_images) if source_images else (1 if source_image else 0)
        prompt = a.build_character_prompt(description, gender, has_img, num_refs=n)
        mk = _job_media_key()
        # Characters: one ref max; square via letterbox (no forced API stretch)
        r = _generate_character_xai(
            a,
            prompt,
            image_url=source_image or (source_images[0] if source_images else None),
            api_key=mk,
        )
        data = (r or {}).get("data") or []
        if not data or not data[0].get("url"):
            raise Exception(
                "No image was returned — the prompt may have been filtered. "
                "You were NOT charged. Try rephrasing or attach a photo."
            )
        url = a._persist_image(data[0]["url"])

    if not is_admin:
        if not a._apply_spend(
            user_id, u, cost,
            {"images_today": int(u.get("images_today") or 0) + cost},
        ):
            raise Exception("No credits remaining. Buy credits or redeem a coupon.")

    # Front-end keeps user_description for roster/profile; full prompt is for xAI only
    user_desc = (description or "").strip()[:280]
    out = {
        "url": url,
        "prompt": prompt,
        "user_description": user_desc,
        "display_prompt": (
            a.user_facing_character_prompt(prompt)
            if hasattr(a, "user_facing_character_prompt")
            else user_desc
        ) or user_desc,
        "type": "image",
        "charged": cost,
        "super_accuracy": super_accuracy,
        "ref_count": n_refs,
    }
    if source_images:
        out["source_images"] = source_images
    if search_meta:
        out["reference_image_url"] = search_meta.get("url")
        out["search_query"] = search_meta.get("search_query")
        out["source_page_image"] = search_meta.get("source_url")
    if super_accuracy and source_image:
        out["seed_image_url"] = source_image
    return out


@register("character_finalize")
def handle_character_finalize(user_id: int, payload: dict) -> dict:
    from credit_wallet import credit_balance

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    primary = payload["primary_image_url"]
    prompt = payload.get("prompt") or ""
    gender = payload.get("gender") or ""
    name = (payload.get("name") or "Unnamed Character")[:80]
    source_mode = payload.get("source_mode") or "describe"

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    extra_n = 3
    bal = credit_balance(u)
    if not is_admin and bal < extra_n:
        raise Exception(f"You need {extra_n} credits to build the full character — you have {bal}.")

    # L / R / back only — reference is the APPROVED front shot (primary), not the
    # user's original upload photo.
    extras = a.CHARACTER_POSES[1:]

    def _make_shot(desc):
        # Parallel workers: fresh media key each (no ContextVar across threads)
        # image_url=primary → approved front still the user just approved
        rr = _generate_character_xai(
            a, a.pose_edit_prompt(desc), image_url=primary, api_key=_fresh_media_key()
        )
        data = (rr or {}).get("data") or []
        if not data or not data[0].get("url"):
            raise Exception("pose gen returned no image")
        return data[0]["url"]

    results = [None] * len(extras)
    shot_errors = []
    with ThreadPoolExecutor(max_workers=len(extras)) as ex:
        futs = {ex.submit(_make_shot, desc): (i, key) for i, (key, desc) in enumerate(extras)}
        for fut in futs:
            i, key = futs[fut]
            try:
                results[i] = fut.result()
            except Exception as e:
                shot_errors.append(f"{key}: {e}")

    images = [primary] + [r for r in results if r]
    with ThreadPoolExecutor(max_workers=len(images)) as ex:
        images = list(ex.map(a._persist_image, images))
    primary = images[0]

    if not is_admin:
        spent_img = max(0, len(images) - 1)
        if spent_img and not a._apply_spend(
            user_id, u, spent_img,
            {"images_today": int(u.get("images_today") or 0) + spent_img},
        ):
            raise Exception("No credits remaining after build. Contact support if charged incorrectly.")

    motion_profile = a.build_motion_profile(primary)
    # Store only user-facing description — never the full secret-sauce engine prompt
    save_prompt = ""
    if hasattr(a, "user_facing_character_prompt"):
        save_prompt = a.user_facing_character_prompt(prompt) or ""
    if not save_prompt:
        # Client may send the raw user box separately
        save_prompt = (payload.get("user_description") or payload.get("description") or "").strip()[:280]
    insert_row = {
        "user_id": user_id, "name": name, "gender": gender,
        "images": images, "primary_image_url": primary,
        "spin_video_url": None, "prompt": save_prompt, "source_mode": source_mode,
    }
    try:
        row = a.supabase.table("characters").insert({
            **insert_row, "motion_profile": motion_profile,
        }).execute()
    except Exception:
        # Column may not exist until migration 20260708_characters_motion_profile.sql
        row = a.supabase.table("characters").insert(insert_row).execute()

    out = {
        "ok": True,
        "character": a._serialize_character(row.data[0]),
        "images": images,
        "type": "character",
    }
    if shot_errors:
        out["warning"] = f"{len(shot_errors)} of {len(extras)} extra shots failed."
        out["shot_errors"] = shot_errors
    return out


@register("character_refine")
def handle_character_refine(user_id: int, payload: dict) -> dict:
    a = _app()
    is_admin = bool(payload.get("is_admin"))
    char_id = payload["char_id"]
    correction = payload["correction"]
    slot = int(payload["slot"])

    from credit_wallet import credit_balance

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    if not is_admin and credit_balance(u) < 1:
        raise Exception(f"You need 1 credit — you have {credit_balance(u)}.")

    cres = a.supabase.table("characters").select("*").eq("id", char_id).eq("user_id", user_id).maybe_single().execute()
    char = cres.data if cres else None
    if not char:
        raise Exception("Character not found.")
    char = a._hydrate_character_row(char)
    images = list(char.get("images") or [])
    if slot < 0 or slot >= len(images):
        raise Exception("Pick which photo to fix.")

    pose_desc = a.CHARACTER_POSES[slot][1] if slot < len(a.CHARACTER_POSES) else (
        "full front view, facing forward, character facing straightforward at the camera"
    )
    # Optional refine only — user typed a fix for a bad shot (not required for normal gen).
    edit_prompt = (
        f"Optional fix request (apply only this): {correction}. "
        f"Keep the EXACT same character identity and the same camera angle: {pose_desc}. "
        "Apply only the requested fix — do not invent a different person. Full body, "
        "plain white background, consistent face, outfit (except what the fix asks for), "
        "colors and proportions, clean 3D animated style, square 1:1 frame."
    )
    r = _generate_character_xai(
        a, edit_prompt, image_url=images[slot], api_key=_job_media_key()
    )
    data = (r or {}).get("data") or []
    if not data or not data[0].get("url"):
        raise Exception("Refine returned no image. You were NOT charged.")
    images[slot] = a._persist_image(data[0]["url"])
    primary = images[0] if slot == 0 else char.get("primary_image_url")

    if not is_admin:
        if not a._apply_spend(
            user_id, u, 1,
            {"images_today": int(u.get("images_today") or 0) + 1},
        ):
            raise Exception("No credits remaining.")

    # Keep version pack in sync (active look's shots)
    versions = a._character_versions(char)
    active_id = char.get("active_version_id") or "v1"
    for v in versions:
        if str(v.get("id")) == str(active_id):
            v["images"] = list(images)
            if slot == 0:
                v["primary_image_url"] = images[0]
            elif not v.get("primary_image_url"):
                v["primary_image_url"] = images[0] if images else v.get("primary_image_url")
            break
    with_cols, fallback = a._character_save_payload(
        images, versions, active_id, primary=primary or (images[0] if images else None)
    )
    a._update_character_row(char_id, user_id, with_cols, fallback)

    return {"ok": True, "images": images, "slot": slot, "type": "image", "charged": 1}


@register("character_restyle")
def handle_character_restyle(user_id: int, payload: dict) -> dict:
    """Create Version 2+ on the SAME player card (not a new roster entry).

    Always full look at VERSION_FULL_COST (10) — no separate prop tier.
    For a separate roster card + own 360, use character_split_version (30).
    """
    a = _app()
    is_admin = bool(payload.get("is_admin"))
    char_id = payload["char_id"]
    try:
        char_id = int(char_id)
    except (TypeError, ValueError):
        pass
    change = (
        payload.get("change")
        or payload.get("outfit")
        or payload.get("adjust")
        or ""
    ).strip()
    if not change:
        raise Exception("Describe the new outfit (e.g. red leather jacket and boots).")

    # Always full outfit rebuild on same card
    tier = "full"
    cost = int(getattr(a, "VERSION_FULL_COST", 10))
    try:
        asked = int(payload.get("cost") or 0)
        if asked >= cost:
            cost = asked
    except (TypeError, ValueError):
        pass

    from credit_wallet import credit_balance

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < cost:
        raise Exception(f"New outfit needs {cost} credits — you have {bal}.")

    cres = (
        a.supabase.table("characters")
        .select("*")
        .eq("id", char_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    char = (cres.data or [None])[0]
    if not char or not char.get("primary_image_url"):
        raise Exception("Character not found.")
    char = a._hydrate_character_row(char)

    versions = list(a._character_versions(char))
    base = a._resolve_character_version(char, char.get("active_version_id") or "v1")
    src = base.get("primary_image_url") or char["primary_image_url"]

    # New outfit only — same character identity; front facing like character page.
    front_prompt = (
        f"Show the EXACT same character — identical face, body shape, and proportions — "
        f"wearing this new outfit only: {change}. "
        f"Full front view, facing forward, character facing straightforward at the camera, "
        f"full body, standing in a casual pose, plain white background, clean high-quality "
        f"3D animated style, consistent lighting, no distortion. Keep identity locked; "
        f"only the outfit / clothing / look described changes — nothing else."
    )
    pose_extra = f", wearing the same new outfit: {change}"

    r0 = _generate_character_xai(
        a, front_prompt, image_url=src, api_key=_job_media_key()
    )
    data0 = (r0 or {}).get("data") or []
    if not data0 or not data0[0].get("url"):
        raise Exception("Outfit front shot failed. You were NOT charged.")
    new_front = data0[0]["url"]
    extras = a.CHARACTER_POSES[1:]

    def _mk(desc):
        desc_with = f"{desc}{pose_extra}"
        rr = _generate_character_xai(
            a,
            a.pose_edit_prompt(desc_with),
            image_url=new_front,
            api_key=_fresh_media_key(),
        )
        d = (rr or {}).get("data") or []
        if not d or not d[0].get("url"):
            raise Exception("pose gen returned no image")
        return d[0]["url"]

    results = [None] * len(extras)
    shot_errors = []
    with ThreadPoolExecutor(max_workers=len(extras)) as ex:
        futs = {ex.submit(_mk, desc): (i, key) for i, (key, desc) in enumerate(extras)}
        for f in futs:
            i, key = futs[f]
            try:
                results[i] = f.result()
            except Exception as e:
                shot_errors.append(f"{key}: {e}")

    if any(r is None for r in results):
        raise Exception(
            "Could not build all 4 angles for this outfit. You were NOT charged. "
            + ("; ".join(shot_errors[:3]) if shot_errors else "Try again.")
        )

    images = [new_front] + list(results)
    with ThreadPoolExecutor(max_workers=len(images)) as ex:
        images = list(ex.map(a._persist_image, images))
    new_front = images[0]

    nums = []
    for v in versions:
        vid = str(v.get("id") or "")
        if vid.startswith("v") and vid[1:].isdigit():
            nums.append(int(vid[1:]))
    next_n = max(nums) + 1 if nums else 2
    new_vid = f"v{next_n}"
    # User-facing label = outfit text (not "Version 2")
    label = (change[:40] + ("…" if len(change) > 40 else "")) or f"Outfit {next_n}"
    new_version = {
        "id": new_vid,
        "label": label,
        "images": images,
        "primary_image_url": new_front,
        "spin_video_url": None,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "tier": tier,
    }
    versions = list(versions) + [new_version]

    if not is_admin:
        if not a._apply_spend(
            user_id, u, cost,
            {"images_today": int(u.get("images_today") or 0) + cost},
        ):
            raise Exception("No credits remaining.")

    with_cols, fallback = a._character_save_payload(
        images, versions, new_vid, primary=new_front
    )
    saved = a._update_character_row(char_id, user_id, with_cols, fallback)

    if not saved:
        raise Exception("Outfit built but could not save the character. Contact support.")

    # Include url (primary) so job poll flatten works even if only .url is checked
    return {
        "ok": True,
        "url": new_front,
        "character": a._serialize_character(saved),
        "images": images,
        "charged": cost,
        "version_id": new_vid,
        "tier": tier,
        "type": "character",
        "message": f"Saved new outfit on this character (same roster entry).",
        "versions": a._character_versions(saved),
    }


@register("character_adjust")
def handle_character_adjust(user_id: int, payload: dict) -> dict:
    """Alias: Version 2+ appearance change on the same character."""
    change = (payload.get("adjust") or payload.get("outfit") or payload.get("change") or "").strip()
    payload = dict(payload)
    payload["change"] = change
    payload["outfit"] = change
    return handle_character_restyle(user_id, payload)


@register("character_split_version")
def handle_character_split_version(user_id: int, payload: dict) -> dict:
    """Promote a Version look → NEW separate player card + dedicated 360° spin.

    Cost VERSION_SPLIT_COST (30). Source character keeps all Versions.
    """
    import datetime
    from credit_wallet import credit_balance

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    char_id = payload.get("char_id")
    version_id = (payload.get("version_id") or "").strip() or None
    cost = int(payload.get("cost") or getattr(a, "VERSION_SPLIT_COST", 30))
    try:
        asked = int(payload.get("cost") or 0)
        if asked >= cost:
            cost = asked
    except (TypeError, ValueError):
        pass

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today,videos_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < cost:
        raise Exception(
            f"Separate player card needs {cost} credits — you have {bal}."
        )

    cres = (
        a.supabase.table("characters")
        .select("*")
        .eq("id", char_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    char = (cres.data or [None])[0]
    if not char:
        raise Exception("Character not found.")
    char = a._hydrate_character_row(char)

    look_id = version_id or char.get("active_version_id") or "v1"
    look = a._resolve_character_version(char, look_id)
    images = [x for x in (look.get("images") or []) if isinstance(x, str) and x]
    primary = look.get("primary_image_url") or (images[0] if images else None)
    if not primary:
        raise Exception("This Version has no front image to clone.")
    if not images:
        images = [primary]

    base_name = (payload.get("name") or "").strip()
    if not base_name:
        base_name = (char.get("name") or "Character").strip()
        label = (look.get("label") or look_id or "").strip()
        if label and label.lower() not in ("original", "v1"):
            base_name = f"{base_name} · {label[:32]}"
    base_name = base_name[:80]

    # New card starts as Original (v1) with this look's shots — clean separate player
    insert_row = {
        "user_id": user_id,
        "name": base_name,
        "prompt": char.get("prompt") or "",
        "gender": char.get("gender") or "",
        "primary_image_url": primary,
        "images": images[:4],
        "source_mode": char.get("source_mode") or "upload",
    }
    # Optional columns when present
    try:
        insert_row["active_version_id"] = "v1"
    except Exception:
        pass

    try:
        ins = a.supabase.table("characters").insert(insert_row).execute()
        new_char = (ins.data or [None])[0]
    except Exception as e:
        # Retry without optional columns
        insert_row.pop("active_version_id", None)
        try:
            ins = a.supabase.table("characters").insert(insert_row).execute()
            new_char = (ins.data or [None])[0]
        except Exception as e2:
            raise Exception(f"Could not create separate player card: {e2}") from e2

    if not new_char or not new_char.get("id"):
        raise Exception("Separate player card insert failed.")

    new_id = new_char["id"]
    spin_url = None
    spin_err = None
    try:
        result = a.generate_video_xai(
            a.CHARACTER_SPIN_PROMPT, primary, 6, api_key=_job_media_key()
        )
        spin_url = (
            (result.get("video") or {}).get("url")
            or result.get("url")
            or (result.get("data") or [{}])[0].get("url")
        )
        if spin_url:
            spin_url = a._persist_video(spin_url)
            a.supabase.table("characters").update(
                {"spin_video_url": spin_url}
            ).eq("id", new_id).eq("user_id", user_id).execute()
    except Exception as e:
        spin_err = str(e)[:200]
        try:
            a.app.logger.warning("split-version spin failed for %s: %s", new_id, e)
        except Exception:
            pass

    if not is_admin:
        if not a._apply_spend(
            user_id, u, cost,
            {
                "images_today": int(u.get("images_today") or 0) + 1,
                "videos_today": int(u.get("videos_today") or 0) + (1 if spin_url else 0),
            },
        ):
            raise Exception("No credits remaining.")

    # Reload full row
    fres = (
        a.supabase.table("characters")
        .select("*")
        .eq("id", new_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    saved = (fres.data or [None])[0] or new_char
    msg = f"New player card “{base_name}” created"
    if spin_url:
        msg += " with its own 360° spin."
    else:
        msg += " (360° spin pending — use roster 🎥 if needed)."
        if spin_err:
            msg += f" Spin note: {spin_err}"

    return {
        "ok": True,
        "character": a._serialize_character(saved),
        "source_character_id": char_id,
        "source_version_id": look_id,
        "charged": cost,
        "spin_video_url": spin_url,
        "type": "character",
        "message": msg,
    }


# ── Other generators ──────────────────────────────────────────
