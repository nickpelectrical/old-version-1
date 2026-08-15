#!/usr/bin/env python3
"""Key character still → transparent cutout → optional theme composite draft.

Uses border-connected white flood-fill (same idea as app._key_out_white).
If rembg is installed, pass --rembg for complex backgrounds.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[4]  # percfectstudios/
THEMES = ROOT / "static" / "assets" / "cards" / "themes"
CUTOUTS = ROOT / "static" / "assets" / "cards" / "cutouts"
DRAFTS = ROOT / "static" / "assets" / "cards" / "drafts"
PREMIUM = ROOT / "static" / "assets" / "cards" / "premium"
LOGO = ROOT / "static" / "assets" / "brand" / "percfect_logo_crowned_p.png"
CATALOG = ROOT / "static" / "assets" / "cards" / "catalog" / "official_catalog.json"


def key_out_white(im: Image.Image, thresh: int = 42) -> Image.Image:
    im = im.convert("RGBA")
    rgb = im.convert("RGB")
    sent = (0, 255, 1)
    for corner in [(0, 0), (im.width - 1, 0), (0, im.height - 1), (im.width - 1, im.height - 1)]:
        try:
            ImageDraw.floodfill(rgb, corner, sent, thresh=thresh)
        except Exception:
            pass
    pr, px = rgb.load(), im.load()
    for y in range(im.height):
        for x in range(im.width):
            if pr[x, y] == sent:
                r, g, b, _ = px[x, y]
                px[x, y] = (r, g, b, 0)
    return im


def rembg_cut(im: Image.Image) -> Image.Image:
    from rembg import remove

    return remove(im.convert("RGBA"))


def fit_contain(im: Image.Image, box_w: int, box_h: int) -> Image.Image:
    im = im.convert("RGBA")
    scale = min(box_w / im.width, box_h / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    return im.resize((nw, nh), Image.LANCZOS)


def fit_cover(im: Image.Image, w: int, h: int) -> Image.Image:
    im = im.convert("RGBA")
    scale = max(w / im.width, h / im.height)
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    im = im.resize((nw, nh), Image.LANCZOS)
    x = (im.width - w) // 2
    y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def load_stats(card_id: str, name: str) -> dict:
    if not CATALOG.is_file():
        return {"Attack": 30, "Defence": 30, "Beauty": 70, "Seduction": 60}
    data = json.loads(CATALOG.read_text())
    want = (name or "").strip().upper()
    for c in data.get("characters") or []:
        if str(c.get("id")) == card_id or str(c.get("name") or "").upper() == want:
            return c.get("stats") or {}
    return {"Attack": 30, "Defence": 30, "Beauty": 70, "Seduction": 60}


def composite_card(
    cut: Image.Image,
    *,
    theme: str,
    name: str,
    serial: str,
    stats: dict,
    out: Path,
) -> Path:
    W, H = 750, 1050
    scene_path = THEMES / theme / "scene.jpg"
    if scene_path.is_file():
        card = fit_cover(Image.open(scene_path), W, H)
    else:
        card = Image.new("RGBA", (W, H), (12, 14, 20, 255))

    # Character in window
    inset_l, inset_t, inset_r, inset_b = 36, 90, 36, 150
    box_w, box_h = W - inset_l - inset_r, H - inset_t - inset_b
    char = fit_contain(cut, box_w, box_h)
    cx = inset_l + (box_w - char.width) // 2
    cy = inset_t + box_h - char.height  # stand on bottom of window
    card.alpha_composite(char, (cx, cy))

    draw = ImageDraw.Draw(card)
    try:
        font_name = ImageFont.truetype("/System/Library/Fonts/Supplemental/Times New Roman.ttf", 42)
        font_sm = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 18)
        font_stat = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 20)
    except Exception:
        font_name = font_sm = font_stat = ImageFont.load_default()

    # Printed name strip (top)
    draw.rectangle([0, 0, W, 88], fill=(6, 8, 12, 200))
    draw.text((22, 22), name[:22].upper(), fill=(244, 245, 248, 255), font=font_name)
    draw.text((W - 70, 28), serial, fill=(232, 234, 239, 255), font=font_stat)

    # Stats plate (bottom)
    draw.rectangle([0, H - 140, W, H], fill=(6, 8, 12, 230))
    keys = list(stats.items())[:4]
    x0, y0 = 22, H - 120
    for i, (k, v) in enumerate(keys):
        col = i % 2
        row = i // 2
        x = x0 + col * 280
        y = y0 + row * 48
        lab = str(k)[:8].upper()
        short = {
            "ATTACK": "ATK", "DEFENCE": "DEF", "DEFENSE": "DEF",
            "SPEED": "SPD", "SWAG": "SWG", "BEAUTY": "BTY", "SEDUCTION": "SED",
        }.get(lab, lab[:3])
        draw.text((x, y), short, fill=(160, 165, 180, 255), font=font_sm)
        draw.text((x + 180, y), str(v), fill=(244, 245, 248, 255), font=font_stat)
        bar_w = min(160, int(160 * (float(v) / 50.0)))
        draw.rectangle([x, y + 26, x + 160, y + 30], fill=(40, 42, 50, 255))
        draw.rectangle([x, y + 26, x + max(2, bar_w), y + 30], fill=(168, 176, 192, 255))

    if LOGO.is_file():
        logo = Image.open(LOGO).convert("RGBA").resize((64, 64), Image.LANCZOS)
        card.alpha_composite(logo, (W - 78, H - 78))

    out.parent.mkdir(parents=True, exist_ok=True)
    card.convert("RGB").save(out, "PNG", optimize=True)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Card cutout + theme composite")
    ap.add_argument("--src", required=True, help="Source character image")
    ap.add_argument("--id", required=True, help="Catalog id e.g. elsa")
    ap.add_argument("--name", default="", help="Name on card")
    ap.add_argument("--theme", default="princess")
    ap.add_argument("--serial", default="")
    ap.add_argument("--thresh", type=int, default=42)
    ap.add_argument("--rembg", action="store_true", help="Use rembg if installed")
    ap.add_argument("--premium", action="store_true", help="Also copy cutout to premium/")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    src = Path(args.src)
    if not src.is_file():
        print("missing src", src, file=sys.stderr)
        return 1

    im = Image.open(src)
    if args.rembg:
        try:
            cut = rembg_cut(im)
        except Exception as e:
            print("rembg failed, falling back to white-key:", e, file=sys.stderr)
            cut = key_out_white(im, args.thresh)
    else:
        cut = key_out_white(im, args.thresh)

    CUTOUTS.mkdir(parents=True, exist_ok=True)
    cut_path = CUTOUTS / f"{args.id}.png"
    cut.save(cut_path, "PNG")
    print("cutout", cut_path)

    if args.premium:
        PREMIUM.mkdir(parents=True, exist_ok=True)
        prem = PREMIUM / f"{args.id}.png"
        cut.save(prem, "PNG")
        print("premium", prem)

    name = (args.name or args.id.replace("_", " ")).upper()
    stats = load_stats(args.id, name)
    serial = args.serial or "01"
    out = Path(args.out) if args.out else DRAFTS / f"{args.id}_draft.png"
    composite_card(cut, theme=args.theme, name=name, serial=serial, stats=stats, out=out)
    print("draft", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
