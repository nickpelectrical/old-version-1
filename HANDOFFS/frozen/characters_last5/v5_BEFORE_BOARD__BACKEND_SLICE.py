# ===== app.py character backend =====
CHARACTER_POSES = [
    (
        "front",
        "full front view, body and face square to the camera, looking straight at the viewer",
    ),
    (
        "left",
        "strict LEFT-side orthographic profile: body turned 90 degrees, ONLY the left side "
        "of the head and body visible, face looking toward the LEFT edge of the frame "
        "(nose points left), right side of face completely hidden, pure silhouette profile "
        "not three-quarter, not facing the same way as a right profile",
    ),
    (
        "right",
        "strict RIGHT-side orthographic profile: body turned 90 degrees the OPPOSITE "
        "direction from left, ONLY the right side of the head and body visible, face "
        "looking toward the RIGHT edge of the frame (nose points right), left side of "
        "face completely hidden, pure silhouette profile not three-quarter — mirror "
        "opposite of a left profile so the two side shots face completely opposite ways",
    ),
    (
        "back",
        "full back view, turned 180 degrees facing directly away from the camera, "
        "showing the back of the head and body, face not visible",
    ),
]

# Full character pack (new front + L/R/back + 360° spin) — Motion extract build + Character approve.
CHARACTER_PACK_CREDIT_COST = 50
# New look on the SAME roster entry (Version 2, 3, …) — not a separate product.
# No separate "prop" tier: any Version change is a full look at VERSION_FULL_COST.
VERSION_LIGHT_COST = 10  # legacy alias — treated as full (no prop tier)
VERSION_FULL_COST = 10   # outfit / look → Version 2+ on SAME player card
# Optional: promote active Version look to its own roster card + dedicated 360 spin
VERSION_SPLIT_COST = 30
CHARACTER_REGEN_CREDIT_COST = 1
CHARACTER_SPIN_DURATION_SEC = 6




# =====

CHARACTER_PACK_CREDIT_COST = 50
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


# Super-accuracy redo: 5× image credits (search web for "picture of {prompt}" → use first still).


# =====

def find_picture_of_references(user_prompt: str, max_refs: int = 5) -> list:
    """Search the web for a portrait of the user's prompt; rehost usable stills.

    Think smarter / Super accuracy: named characters fail pure text regen, so we
    search exactly:  a portrait of "{prompt}"
    First usable still becomes the image seed for rebuild.
    """
    text = (user_prompt or "").strip()
    if not text:
        raise ValueError("Think smarter needs a text prompt to search for a portrait.")
    text = text[:200]
    # Exact search string the product uses (quoted name for tighter image results)
    portrait_q = f'a portrait of "{text}"'
    queries = [
        portrait_q,
        f"a portrait of {text}",  # unquoted fallback if quotes hurt some engines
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
    """Step 1: generate a SINGLE shot for the user to approve (1 credit).

    Super accuracy (super_accuracy=1): 5 credits — web-search portrait of prompt.
    Regular: 1 credit text-only, or 1 generate + 1 per reference photo (max 3 photos).
    Photos attach via the 3 boxes; image tags are added server-side only.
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

    ref_images = [] if super_accuracy else _get_form_reference_images(MAX_REFERENCE_PHOTOS)
    # Legacy single-field fallback
    if not ref_images and not super_accuracy:
        one = _get_form_image_url()
        if one:
            ref_images = [one]
    source_image = ref_images[0] if ref_images else None
    n_refs = len(ref_images)
    cost = character_generate_cost(n_refs, super_accuracy=super_accuracy)

    if not current_user.is_admin and bal < cost:
        return jsonify({
            "error": (
                f"{'Think smarter needs' if super_accuracy else 'You need'} {cost} "
                f"credit{'s' if cost != 1 else ''} — you have {bal}. "
                + (
                    f"({n_refs} reference photo{'s' if n_refs != 1 else ''} × "
                    f"{REFERENCE_PHOTO_CREDIT_COST} credits)"
                    if n_refs and not super_accuracy
                    else "Buy credits or redeem a coupon code."
                )
            ),
            "needed": cost,
            "ref_count": n_refs,
            "ref_credit_each": REFERENCE_PHOTO_CREDIT_COST,
        }), 402

    if super_accuracy:
        if not description:
            return jsonify({
                "error": "Super accuracy needs your character prompt text so we can search "
                         "for a picture of it. Type a prompt, then try again.",
            }), 400
    elif not ref_images and not description:
        return jsonify({"error": "Upload photo(s) or describe your character."}), 400

    payload = {
        "source_image": source_image,
        "source_images": ref_images,
        "description": description,
        "gender": gender,
        "is_admin": current_user.is_admin,
        "super_accuracy": super_accuracy,
        "cost": cost,
        "ref_count": n_refs,
    }
    return jsonify(async_payload(enqueue(studio_jobs, current_user.id, "character_one", payload)))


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
            "error": "Describe the Version look (outfit / appearance).",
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
            "error": f"Version change needs {cost} credits — you have {bal}. Buy credits or redeem a coupon code.",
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
        "is_admin": current_user.is_admin,
    }
    return jsonify(async_payload(enqueue(studio_jobs, current_user.id, "character_restyle", payload)))


@app.route("/studios/percfectcharacter/split-version", methods=["POST"])
@login_required
def character_split_version():
    """Promote active (or chosen) Version look → NEW separate player card + 360 spin.

    Costs VERSION_SPLIT_COST (30). Original character and its Version list stay untouched.
    """
    reset_daily_if_needed(current_user.id)
    res = supabase.table("users").select(
        "picture_credits,video_credits,images_today,videos_today"
    ).eq("id", current_user.id).single().execute()
    u = res.data or {}
    bal = _user_credits(u)
    cost = VERSION_SPLIT_COST
    if not current_user.is_admin and bal < cost:
        return jsonify({
            "error": (
                f"Separate player card needs {cost} credits — you have {bal}. "
                "This clones the active Version look and builds its own 360° spin."
            ),
            "needed": cost,
        }), 402

    char_id = request.form.get("character_id", "").strip()
    version_id = (request.form.get("version_id") or "").strip() or None
    try:
        cid = int(char_id) if str(char_id).isdigit() else char_id
    except (TypeError, ValueError):
        cid = char_id

    payload = {
        "char_id": cid,
        "version_id": version_id,
        "cost": cost,
        "is_admin": current_user.is_admin,
        "na

# ===== credit_wallet character costs =====
IMAGE_CREDIT_COST = 1
# Each attached reference photo adds this many credits on top of the base generate
REFERENCE_PHOTO_CREDIT_COST = 1
MAX_REFERENCE_PHOTOS = 3  # 1️⃣📸 2️⃣📸 3️⃣📸 — Characters + Percfect Pictures
# Video animate: one start image only (API limit)


def character_generate_cost(num_reference_photos: int = 0, *, super_accuracy: bool = False) -> int:
    """Character / Photos still cost (simple, fair):

    - Text only (no photos): 1 credit
    - With photos: 1 (generate) + 1 per photo
        1 photo → 2 · 2 photos → 3 · 3 photos → 4
    - Think smarter: 5 credits flat
    """
    if super_accuracy:
        return 5
    n = max(0, min(int(MAX_REFERENCE_PHOTOS), int(num_reference_photos or 0)))
    if n <= 0:
        return IMAGE_CREDIT_COST
    return IMAGE_CREDIT_COST + (REFERENCE_PHOTO_CREDIT_COST * n)



# ===== studio_task_handlers character_* =====
@register("character_one")
def handle_character_one(user_id: int, payload: dict) -> dict:
    """Regular generate-one OR Super accuracy web-seed rebuild (5 credits).

    Regular cost: 1 credit text-only, or 2 credits × each reference photo (max 3).
    Multi-ref uses @Image N addressing (Grok Imagine multi-reference rules).
    """
    from credit_wallet import (
        MAX_REFERENCE_PHOTOS,
        character_generate_cost,
        credit_balance,
    )

    a = _app()
    is_admin = bool(payload.get("is_admin"))
    source_image = payload.get("source_image")
    source_images = payload.get("source_images") or []
    if isinstance(source_images, str):
        source_images = [source_images]
    source_images = [u for u in source_images if u][:MAX_REFERENCE_PHOTOS]
    if not source_images and source_image:
        source_images = [source_image]
    if source_images and not source_image:
        source_image = source_images[0]
    description = payload.get("description") or ""
    gender = payload.get("gender") or ""
    super_accuracy = bool(payload.get("super_accuracy"))
    n_refs = 0 if super_accuracy else len(source_images)
    cost = character_generate_cost(n_refs, super_accuracy=super_accuracy)
    # Prefer client/route cost only if it matches server math (never undercharge)
    try:
        claimed = int(payload.get("cost") or 0)
        if claimed > cost:
            cost = claimed
    except (TypeError, ValueError):
        pass

    res = a.supabase.table("users").select(
        "picture_credits,video_credits,images_today"
    ).eq("id", user_id).single().execute()
    u = res.data or {}
    bal = credit_balance(u)
    if not is_admin and bal < cost:
        raise Exception(
            f"{'Think smarter needs' if super_accuracy else 'You need'} {cost} "
            f"credit{'s' if cost != 1 else ''} — you have {bal}."
        )

    search_meta = None
    if super_accuracy:
        # Isolated branch — regular generate never enters here.
        try:
            web_refs = a.find_picture_of_references(description, max_refs=5)
        except Exception as e:
            raise Exception(
                str(e)
                or 'Think smarter search failed (looks for a portrait of your prompt). '
                   'Regular Generate still works.'
            )
        if not web_refs:
            raise Exception(
                f'Think smarter could not find a portrait of "{description[:80]}". '
                "Try a clearer name, or use regular Generate with your own photo."
            )

        g = ""
        try:
            g = a._gender_word(gender) if hasattr(a, "_gender_word") else ""
        except Exception:
            g = ""
        prompt = a.CHARACTER_SUPER_ACCURACY_PROMPT
        if g:
            prompt = prompt + f" The character is {g}."

        last_err = None
        url = None
        for ref in web_refs:
            try:
                r = a.generate_image_xai(prompt, ref.get("url"))
                data = (r or {}).get("data") or []
                if not data or not data[0].get("url"):
                    raise Exception("xAI returned no image for this reference.")
                url = a._persist_image(data[0]["url"])
                search_meta = ref
                source_image = ref.get("url")
                break
            except Exception as e:
                last_err = e
                a.app.logger.warning(
                    "super_accuracy gen failed on ref %s: %s",
                    (ref.get("source_url") or "")[:80], e,
                )
                continue
        if not url:
            raise Exception(
                "Super accuracy found web photos but could not rebuild from them. "
                + (str(last_err) if last_err else "Try a clearer name or photo.")
                + " Regular Build character still works without Super accuracy."
            )
        source_images = []
    else:
        has_img = bool(source_image or source_images)
        n = len(source_images) if source_images else (1 if source_image else 0)
        prompt = a.build_character_prompt(description, gender, has_img, num_refs=n)
        if source_images and len(source_images) > 1:
            r = a.generate_image_xai(
                prompt, image_urls=source_images, aspect_ratio="1:1"
            )
        else:
            r = a.generate_image_xai(
                prompt, source_image or (source_images[0] if source_images else None)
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

    extras = a.CHARACTER_POSES[1:]

    def _make_shot(desc):
        rr = a.generate_image_xai(a.pose_edit_prompt(desc), primary)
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

    pose_desc = a.CHARACTER_POSES[slot][1] if slot < len(a.CHARACTER_POSES) else "full body view"
    edit_prompt = (
        f"{correction}. Keep the EXACT same character and the same {pose_desc}; apply only "
        "this change, full body, plain white background, consistent face, outfit, colors and "
        "proportions, clean 3D animated style."
    )
    r = a.generate_image_xai(edit_prompt, images[slot])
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
        raise Exception("Describe the Version 2 change (outfit / look).")

    # Always full Version on same card (prop tier removed)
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
        raise Exception(f"Version change needs {cost} credits — you have {bal}.")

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

    # Full outfit / look → Version 2+ on the same player card
    front_prompt = (
        f"Show the EXACT same character — identical face, body shape, and proportions — "
        f"with this new Version look (outfit / appearance / rendering): {change}. "
        f"Full front view, standing, plain white background, clean high-quality 3D animated style, "
        f"consistent lighting, no distortion. Keep identity locked; only the look changes."
    )
    pose_extra = f", same Version look: {change}"

    r0 = a.generate_image_xai(front_prompt, src)
    data0 = (r0 or {}).get("data") or []
    if not data0 or not data0[0].get("url"):
        raise Exception("Version front shot failed. You were NOT charged.")
    new_front = data0[0]["url"]
    extras = a.CHARACTER_POSES[1:]

    def _mk(desc):
        desc_with = f"{desc}{pose_extra}"
        rr = a.generate_image_xai(a.pose_edit_prompt(desc_with), new_front)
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
            "Could not build all 4 angles for this version. You were NOT charged. "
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
    label = (change[:40] + ("…" if len(change) > 40 else "")) or new_vid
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
        raise Exception("Version built but could not save the character. Contact support.")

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
        "message": f"Saved as {new_vid} on this character (same roster entry).",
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
        result = a.generate_video_xai(a.CHARACTER_SPIN_PROMPT, primary, 6)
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
        a.app.logger.warning("split-version spin failed for %s: %s", new_id, e)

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
