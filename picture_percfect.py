"""
picture_percfect.py — Picture Percfect engine (watermark + upscale + split, all in one)

Web adaptation of Nick's battle-tested local pipeline (SPLIT_SMART.py):
- Divider-aware collage splitting: only splits on REAL split-screen gutters
  (thin, flat, uniform lines running edge-to-edge). A pole / doorframe / arm
  has texture along its length and never triggers a split.
- Equal-cut rule: real split-screens are always equal panels; unequal cuts
  mean the "divider" is part of the scene -> no split.
- High-quality LANCZOS upscale toward 8MP, hard cap 6000px a side.
- Watermark with user options: any logo, opacity, corner position, size.
"""

import io
import numpy as np
import cv2
from PIL import Image, ImageEnhance, ImageFilter

# ---------- detection tuning (identical to the proven local pipeline) ----------
CAND_STD        = 10.0
FLAT_STD        = 6.0
RATIO_MAX       = 0.25
NEIGHBOR_STD    = 20.0
MAX_GUTTER_FRAC = 0.04
EDGE_IGNORE     = 0.02
MIN_GAP_FRAC    = 0.08
MAX_LINES       = 7
UNIFORM_PANEL_STD = 8.0
MIN_PANEL_SIDE  = 80
EQUAL_TOL       = 0.15

TARGET_MP = 8_000_000
MAX_SIDE  = 6000
MAX_INPUT_SIDE = 12000          # reject absurd uploads before doing work


class SmartSplitter:
    """Divider-aware collage splitter (see SPLIT_SMART.py for full rationale)."""

    def __init__(self, rgb: np.ndarray):
        self.rgb = rgb
        self.gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)

    @staticmethod
    def _runs(mask):
        idx = np.flatnonzero(mask)
        if idx.size == 0:
            return
        splits = np.where(np.diff(idx) > 1)[0]
        start = 0
        for s in splits:
            yield idx[start], idx[s]
            start = s + 1
        yield idx[start], idx[-1]

    def _detect(self, orientation):
        H, W = self.gray.shape
        if orientation == "vertical":
            line_std = self.gray.std(axis=0)
            dim = W
        else:
            line_std = self.gray.std(axis=1)
            dim = H

        median = float(np.median(line_std)) or 1.0
        min_gap = max(60, int(MIN_GAP_FRAC * dim))
        edge = int(EDGE_IGNORE * dim)
        nwin = max(8, int(0.03 * dim))

        candidates = []
        for a, b in self._runs(line_std < CAND_STD):
            width = b - a + 1
            if width > MAX_GUTTER_FRAC * dim:
                continue
            center = a + int(np.argmin(line_std[a:b + 1]))
            flat = float(line_std[center])
            if center < edge or center > dim - edge:
                continue
            if flat > FLAT_STD or (flat / median) > RATIO_MAX:
                continue
            nbrL = line_std[max(0, a - nwin):a].max(initial=0.0)
            nbrR = line_std[b + 1:b + 1 + nwin].max(initial=0.0)
            if nbrL < NEIGHBOR_STD or nbrR < NEIGHBOR_STD:
                continue
            candidates.append((center, flat))

        candidates.sort(key=lambda t: t[1])
        chosen = []
        for center, flat in candidates:
            if all(abs(center - c) >= min_gap for c in chosen):
                chosen.append(center)
            if len(chosen) >= MAX_LINES:
                break
        return sorted(chosen)

    @staticmethod
    def _segments_equal(lines, dim):
        if not lines:
            return True
        edges = [0] + list(lines) + [dim]
        segs = np.diff(edges).astype(float)
        mean = segs.mean()
        return bool(np.all(np.abs(segs - mean) <= EQUAL_TOL * mean))

    def split(self):
        H, W = self.gray.shape
        v = self._detect("vertical")
        h = self._detect("horizontal")
        if v and not self._segments_equal(v, W):
            v = []
        if h and not self._segments_equal(h, H):
            h = []
        if not v and not h:
            return [self.rgb]

        v_div = [0] + v + [W]
        h_div = [0] + h + [H]
        panels = []
        for r in range(len(h_div) - 1):
            for c in range(len(v_div) - 1):
                x1, x2 = v_div[c], v_div[c + 1]
                y1, y2 = h_div[r], h_div[r + 1]
                if (x2 - x1) < MIN_PANEL_SIDE or (y2 - y1) < MIN_PANEL_SIDE:
                    continue
                panel = self.rgb[y1:y2, x1:x2]
                if panel.size == 0:
                    continue
                if cv2.cvtColor(panel, cv2.COLOR_RGB2GRAY).std() < UNIFORM_PANEL_STD:
                    continue
                panels.append(panel)
        return panels or [self.rgb]


def upscale(img: Image.Image) -> Image.Image:
    """High-quality LANCZOS upscale toward 8MP, capped at 6000px a side."""
    w, h = img.size
    if w * h < TARGET_MP:
        ratio = (TARGET_MP / (w * h)) ** 0.5
        img = img.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)
        img = img.filter(ImageFilter.SHARPEN)
        img = ImageEnhance.Contrast(img).enhance(1.15)
    w, h = img.size
    if max(w, h) > MAX_SIDE:
        ratio = MAX_SIDE / max(w, h)
        img = img.resize((int(w * ratio), int(h * ratio)), Image.LANCZOS)
    return img


def watermark(img: Image.Image, logo: Image.Image,
              opacity: float = 0.75, position: str = "bottom_right",
              size_percent: int = 25, margin: int = 20) -> Image.Image:
    """Stamp `logo` on `img` with the user's options."""
    img = img.convert("RGBA")
    logo = logo.convert("RGBA")
    size_percent = max(5, min(60, int(size_percent)))
    opacity = max(0.05, min(1.0, float(opacity)))

    lw = max(1, int(img.width * size_percent / 100))
    lh = max(1, int(lw * logo.height / logo.width))
    logo = logo.resize((lw, lh), Image.Resampling.LANCZOS)
    alpha = logo.split()[3].point(lambda x: int(x * opacity))
    logo.putalpha(alpha)

    positions = {
        "bottom_right": (img.width - lw - margin, img.height - lh - margin),
        "bottom_left":  (margin, img.height - lh - margin),
        "top_right":    (img.width - lw - margin, margin),
        "top_left":     (margin, margin),
        "center":       ((img.width - lw) // 2, (img.height - lh) // 2),
    }
    pos = positions.get(position, positions["bottom_right"])
    img.paste(logo, pos, logo)
    return img.convert("RGB")


def process_photo(photo_bytes: bytes, logo_bytes: bytes,
                  do_split: bool = True, do_upscale: bool = True,
                  opacity: float = 0.75, position: str = "bottom_right",
                  size_percent: int = 25) -> list[bytes]:
    """Full Picture Percfect chain. Returns a list of finished JPEG bytes
    (one per panel if a real split-screen was detected, else one)."""
    src = Image.open(io.BytesIO(photo_bytes))
    src = src.convert("RGB")
    if max(src.size) > MAX_INPUT_SIDE:
        raise ValueError(f"Image too large (max {MAX_INPUT_SIDE}px a side)")
    logo = Image.open(io.BytesIO(logo_bytes))

    if do_split:
        panels = SmartSplitter(np.array(src)).split()
        images = [Image.fromarray(p) for p in panels]
    else:
        images = [src]

    results = []
    for im in images:
        if do_upscale:
            im = upscale(im)
        im = watermark(im, logo, opacity=opacity, position=position,
                       size_percent=size_percent)
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=95)
        results.append(buf.getvalue())
    return results
