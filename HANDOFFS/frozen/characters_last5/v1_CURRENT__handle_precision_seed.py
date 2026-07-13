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

