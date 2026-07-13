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
    """Step 1: generate a SINGLE shot for the user to approve.

    Percfect Precision (super_accuracy=1): **5 credits flat** — web-search portrait.
    Regular Generate: **1 credit flat** (reference photos free — no +1 per ref).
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
                f"{'Percfect Precision needs' if super_accuracy else 'You need'} {cost} "
                f"credit{'s' if cost != 1 else ''} — you have {bal}. "
                "Buy credits or redeem a coupon code."
            ),
            "needed": cost,
            "ref_count": n_refs,
            "percfect_precision": super_accuracy,
        }), 402

    if super_accuracy:
        if not description:
            return jsonify({
                "error": "Percfect Precision needs your character prompt text so we can search "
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
        "name": (request.form.get("name") or "").strip()[:80],
    }
    return jsonify(async_payload(enqueue(studio_jobs, current_user.id, "character_split_version", payload)))


@app.route("/studios/percfectcharacter/generate-spin", methods=["POST"])
@login_required