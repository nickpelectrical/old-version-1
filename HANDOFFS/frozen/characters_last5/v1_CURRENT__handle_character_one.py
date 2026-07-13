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

