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

