"""Stamp stats + crowned-P logo onto Nick's finished card fronts.

Base art lives in static/assets/cards/bases/{id}_base.webp|png|jpg
Stamped output: static/assets/cards/drafts/{id}_draft.png (+ premium copy)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
BASES = ROOT / "static" / "assets" / "cards" / "bases"
DRAFTS = ROOT / "static" / "assets" / "cards" / "drafts"
PREMIUM = ROOT / "static" / "assets" / "cards" / "premium"
LOGO = ROOT / "static" / "assets" / "brand" / "percfect_logo_crowned_p.png"
CATALOG = ROOT / "static" / "assets" / "cards" / "catalog" / "official_catalog.json"
HANDOFF_CATALOG = ROOT / "HANDOFFS" / "cards_official_catalog.json"


def _font(size: int, bold: bool = False):
    cands = []
    if bold:
        cands.append("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    cands += [
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for p in cands:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    return ImageFont.load_default()


def find_base(card_id: str) -> Optional[Path]:
    cid = (card_id or "").strip().lower()
    for ext in (".webp", ".png", ".jpg", ".jpeg"):
        p = BASES / f"{cid}_base{ext}"
        if p.is_file():
            return p
    return None


def stamp_stats_logo(
    base_path: Path,
    stats: Dict[str, int],
    out_path: Path,
) -> Path:
    """Draw bottom-left stat bars + BR logo. Does not touch name/number/art."""
    im = Image.open(base_path).convert("RGBA")
    W, H = im.size
    draw = ImageDraw.Draw(im)

    items = [(str(k), int(v)) for k, v in list(stats.items())[:4]]
    if not items:
        items = [("Attack", 25), ("Defence", 25), ("Speed", 25), ("Swag", 25)]

    bar_w = int(W * 0.42)
    bar_h = int(H * 0.038)
    gap = int(H * 0.008)
    margin = int(W * 0.04)
    stack_h = len(items) * bar_h + (len(items) - 1) * gap
    bx = margin
    by = H - margin - stack_h - int(H * 0.02)
    pad = int(W * 0.015)
    draw.rounded_rectangle(
        [bx - pad, by - pad, bx + bar_w + pad, by + stack_h + pad],
        radius=10,
        fill=(0, 0, 0, 160),
    )
    f_lab = _font(max(14, int(H * 0.018)), True)
    f_val = _font(max(16, int(H * 0.022)), True)
    for i, (lab, val) in enumerate(items):
        val = max(0, min(50, int(val)))
        y = by + i * (bar_h + gap)
        draw.rounded_rectangle(
            [bx, y, bx + bar_w, y + bar_h],
            radius=6,
            fill=(12, 12, 16, 210),
            outline=(200, 200, 210, 180),
            width=2,
        )
        draw.text((bx + 12, y + bar_h // 2), lab, fill=(230, 230, 235, 255), font=f_lab, anchor="lm")
        draw.text((bx + bar_w - 12, y + bar_h // 2), str(val), fill=(255, 255, 255, 255), font=f_val, anchor="rm")

    if LOGO.is_file():
        logo_size = int(W * 0.14)
        logo = Image.open(LOGO).convert("RGBA").resize((logo_size, logo_size), Image.LANCZOS)
        lx = W - margin - logo_size
        ly = H - margin - logo_size
        draw.ellipse(
            [lx - 4, ly - 4, lx + logo_size + 4, ly + logo_size + 4],
            fill=(0, 0, 0, 120),
            outline=(232, 200, 120, 160),
            width=2,
        )
        im.alpha_composite(logo, (lx, ly))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    rgb = im.convert("RGB")
    rgb.save(out_path, "PNG", optimize=True)
    return out_path


def update_catalog_stats(card_id: str, stats: Dict[str, int]) -> bool:
    cid = (card_id or "").strip()
    ok = False
    for path in (CATALOG, HANDOFF_CATALOG):
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for c in data.get("characters") or []:
            if str(c.get("id")) == cid:
                c["stats"] = {str(k): int(v) for k, v in stats.items()}
                c["image_url"] = f"/static/assets/cards/drafts/{cid}_draft.png"
                ok = True
                break
        if ok:
            path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return ok


def restamp_card(card_id: str, stats: Dict[str, int]) -> Tuple[bool, str]:
    """Admin restamp: base art + new stats → drafts + premium."""
    cid = (card_id or "").strip().lower()
    base = find_base(cid)
    if not base:
        return False, f"No base art at bases/{cid}_base.webp (drop Nick front first)."
    clean = {str(k): max(0, min(50, int(v))) for k, v in stats.items()}
    out = DRAFTS / f"{cid}_draft.png"
    stamp_stats_logo(base, clean, out)
    prem = PREMIUM / f"{cid}.png"
    try:
        Image.open(out).save(prem, "PNG", optimize=True)
    except Exception:
        pass
    update_catalog_stats(cid, clean)
    return True, f"/static/assets/cards/drafts/{cid}_draft.png?v={int(out.stat().st_mtime)}"
