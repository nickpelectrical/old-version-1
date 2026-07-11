"""Premade character shop — list up to ~25 finished characters for sale.

Catalog is stored in Supabase Storage (previews/shop/premade_catalog.json) with a
repo JSON fallback. Buyers spend credits; we clone a snapshot onto their roster.
"""

from __future__ import annotations

import datetime
import json
import uuid
from copy import deepcopy
from typing import Any, Dict, List, Optional

SHOP_STORAGE_BUCKET = "previews"
SHOP_STORAGE_PATH = "shop/premade_catalog.json"
SHOP_MAX_DEFAULT = 25
# Owner-set default price for premade listings (image credits)
SHOP_PRICE_DEFAULT = 30
VERSIONS_META_FLAG = "__percfect_versions__"


def _now_iso() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def empty_catalog(max_listings: int = SHOP_MAX_DEFAULT, default_price: int = SHOP_PRICE_DEFAULT) -> dict:
    return {
        "version": 1,
        "max_listings": max_listings,
        "default_price_credits": default_price,
        "listings": [],
        "updated_at": _now_iso(),
    }


def load_catalog(supabase, app_logger=None, fallback_path: str = None) -> dict:
    """Load catalog from storage; fall back to on-disk JSON or empty."""
    try:
        raw = supabase.storage.from_(SHOP_STORAGE_BUCKET).download(SHOP_STORAGE_PATH)
        if raw:
            data = json.loads(raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else raw)
            if isinstance(data, dict) and isinstance(data.get("listings"), list):
                return data
    except Exception as e:
        if app_logger:
            app_logger.debug("shop catalog storage miss: %s", e)

    if fallback_path:
        try:
            with open(fallback_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and isinstance(data.get("listings"), list):
                return data
        except Exception as e:
            if app_logger:
                app_logger.debug("shop catalog file miss: %s", e)

    return empty_catalog()


def save_catalog(supabase, catalog: dict, app_logger=None) -> None:
    catalog = dict(catalog or empty_catalog())
    catalog["updated_at"] = _now_iso()
    catalog.setdefault("version", 1)
    catalog.setdefault("max_listings", SHOP_MAX_DEFAULT)
    catalog.setdefault("default_price_credits", SHOP_PRICE_DEFAULT)
    if not isinstance(catalog.get("listings"), list):
        catalog["listings"] = []
    body = json.dumps(catalog, ensure_ascii=False, indent=2).encode("utf-8")
    try:
        supabase.storage.from_(SHOP_STORAGE_BUCKET).upload(
            SHOP_STORAGE_PATH,
            body,
            file_options={"content-type": "application/json", "upsert": "true"},
        )
    except Exception as e:
        try:
            supabase.storage.from_(SHOP_STORAGE_BUCKET).update(
                SHOP_STORAGE_PATH,
                body,
                file_options={"content-type": "application/json", "upsert": "true"},
            )
        except Exception as e2:
            if app_logger:
                app_logger.exception("shop catalog save failed: %s / %s", e, e2)
            raise


def active_listings(catalog: dict) -> List[dict]:
    out = []
    for item in (catalog or {}).get("listings") or []:
        if not isinstance(item, dict):
            continue
        if item.get("active") is False:
            continue
        out.append(item)
    out.sort(key=lambda x: x.get("created_at") or "", reverse=True)
    return out


def find_listing(catalog: dict, listing_id: str) -> Optional[dict]:
    lid = str(listing_id or "").strip()
    if not lid:
        return None
    for item in (catalog or {}).get("listings") or []:
        if str(item.get("id")) == lid and item.get("active") is not False:
            return item
    return None


def public_listing_view(item: dict) -> dict:
    imgs = item.get("images") or []
    if isinstance(imgs, list):
        imgs = [u for u in imgs if isinstance(u, str) and u][:8]
    else:
        imgs = []
    return {
        "id": item.get("id"),
        "name": item.get("name") or "Premade character",
        "blurb": item.get("blurb") or "",
        "gender": item.get("gender") or "",
        "price_credits": int(item.get("price_credits") or SHOP_PRICE_DEFAULT),
        "primary_image_url": item.get("primary_image_url") or (imgs[0] if imgs else ""),
        "images": imgs,
        "spin_video_url": item.get("spin_video_url") or "",
        "featured": bool(item.get("featured")),
        "created_at": item.get("created_at"),
    }


def _pack_images(shots: list, versions: list = None, active_version_id: str = "v1") -> list:
    urls = [x for x in (shots or []) if isinstance(x, str) and x]
    if not versions:
        return urls
    clean = []
    for v in versions:
        if not isinstance(v, dict):
            continue
        vimgs = [x for x in (v.get("images") or []) if isinstance(x, str) and x]
        primary = v.get("primary_image_url") or (vimgs[0] if vimgs else "")
        if not primary:
            continue
        clean.append({
            "id": str(v.get("id") or f"v{len(clean)+1}"),
            "label": (v.get("label") or v.get("id") or "Look")[:80],
            "images": vimgs if vimgs else [primary],
            "primary_image_url": primary,
            "spin_video_url": v.get("spin_video_url"),
        })
    meta = {
        VERSIONS_META_FLAG: True,
        "versions": clean,
        "active_version_id": str(active_version_id or "v1"),
    }
    return urls + [meta]


def snapshot_from_serialized(
    ser: dict,
    *,
    source_character_id=None,
    price_credits: int = SHOP_PRICE_DEFAULT,
    blurb: str = "",
    featured: bool = False,
    listed_by: int = None,
) -> dict:
    """Build a durable shop listing from a serialized character dict."""
    ser = ser or {}
    imgs = [u for u in (ser.get("images") or []) if isinstance(u, str) and u]
    primary = ser.get("primary_image_url") or (imgs[0] if imgs else "")
    if not primary:
        raise ValueError("Character needs a primary image before listing.")
    if not imgs:
        imgs = [primary]

    versions = ser.get("versions") or []
    clean_vers = []
    for v in versions:
        if not isinstance(v, dict):
            continue
        vimgs = [x for x in (v.get("images") or []) if isinstance(x, str) and x]
        vp = v.get("primary_image_url") or (vimgs[0] if vimgs else "")
        if not vp:
            continue
        clean_vers.append({
            "id": str(v.get("id") or f"v{len(clean_vers)+1}"),
            "label": (v.get("label") or v.get("id") or "Look")[:80],
            "images": vimgs if vimgs else [vp],
            "primary_image_url": vp,
            "spin_video_url": v.get("spin_video_url"),
        })
    if not clean_vers:
        clean_vers = [{
            "id": "v1",
            "label": "Original",
            "images": imgs,
            "primary_image_url": primary,
            "spin_video_url": ser.get("spin_video_url"),
        }]

    return {
        "id": f"pm_{uuid.uuid4().hex[:12]}",
        "source_character_id": source_character_id if source_character_id is not None else ser.get("id"),
        "listed_by": listed_by,
        "name": (ser.get("name") or "Premade character")[:80],
        "blurb": (blurb or "")[:280],
        "gender": ser.get("gender") or "",
        "price_credits": max(1, min(500, int(price_credits or SHOP_PRICE_DEFAULT))),
        "primary_image_url": primary,
        "images": imgs,
        "spin_video_url": ser.get("spin_video_url") or "",
        "versions": clean_vers,
        "active_version_id": ser.get("active_version_id") or "v1",
        "prompt": (ser.get("prompt") or "")[:2000],
        "featured": bool(featured),
        "active": True,
        "created_at": _now_iso(),
    }


def clone_insert_row(listing: dict, buyer_id: int) -> dict:
    """characters-table insert row for a purchased premade (no versions columns required)."""
    imgs = [u for u in (listing.get("images") or []) if isinstance(u, str) and u]
    primary = listing.get("primary_image_url") or (imgs[0] if imgs else None)
    if not primary:
        raise ValueError("This listing has no images to deliver.")
    if not imgs:
        imgs = [primary]

    versions = listing.get("versions") or [{
        "id": "v1",
        "label": "Original",
        "images": imgs,
        "primary_image_url": primary,
        "spin_video_url": listing.get("spin_video_url"),
    }]
    active = listing.get("active_version_id") or "v1"
    packed = _pack_images(imgs, versions, active)
    prompt = (listing.get("prompt") or "").strip()
    tag = f"[premade_shop:{listing.get('id')}]"
    if tag not in prompt:
        prompt = (prompt + ("\n\n" if prompt else "") + tag).strip()[:2000]

    return {
        "user_id": buyer_id,
        "name": (listing.get("name") or "Premade character")[:80],
        "gender": listing.get("gender") or None,
        "images": packed,
        "primary_image_url": primary,
        "spin_video_url": listing.get("spin_video_url") or None,
        "prompt": prompt,
        "source_mode": "shop",
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    }


def publish_listing(catalog: dict, listing: dict) -> dict:
    cat = deepcopy(catalog) if catalog else empty_catalog()
    listings = list(cat.get("listings") or [])
    max_n = int(cat.get("max_listings") or SHOP_MAX_DEFAULT)
    active_n = sum(1 for x in listings if x.get("active") is not False)
    # Allow replace of same source without counting toward full
    src_id = listing.get("source_character_id")
    if src_id is not None:
        listings = [
            x for x in listings
            if not (x.get("active") is not False and str(x.get("source_character_id")) == str(src_id))
        ]
        active_n = sum(1 for x in listings if x.get("active") is not False)
    if active_n >= max_n:
        raise ValueError(f"Shop is full ({max_n} premade slots). Unlist one first.")
    listings.append(listing)
    cat["listings"] = listings
    return cat


def unlist_listing(catalog: dict, listing_id: str) -> dict:
    cat = deepcopy(catalog) if catalog else empty_catalog()
    lid = str(listing_id)
    changed = False
    for item in cat.get("listings") or []:
        if str(item.get("id")) == lid:
            item["active"] = False
            item["unlisted_at"] = _now_iso()
            changed = True
            break
    if not changed:
        raise ValueError("Listing not found.")
    return cat
