#!/usr/bin/env python3
"""Sync perchance_princess.py and engine HTML from a Perchance export .txt file."""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPORT = Path("/Users/nickperc/princessdownloads/percfectper-revision-9.txt")
ENGINE_HTML = ROOT / "static/perchance/o3m0yoyo03.html"
PY_OUT = ROOT / "perchance_princess.py"
PERCHANCE_SLUG = "percfectper"


def extract_model_text(export_path: Path) -> str:
    lines = export_path.read_text(encoding="utf-8").splitlines()
    out = []
    for line in lines:
        if line.strip().startswith("<!--"):
            break
        if line.startswith("<<<<<"):
            continue
        out.append(line)
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out).strip() + "\n"


def extract_output_template(export_path: Path) -> str:
    text = export_path.read_text(encoding="utf-8")
    idx = text.find("<!--")
    if idx < 0:
        raise RuntimeError("output template (HTML) not found in export")
    return text[idx:].strip()


def parse_generate_all_js(export_text: str) -> dict | None:
    """Parse the live generateAll() script — this is what actually runs on Generate click."""
    m = re.search(r"let prompt = `([^`]+)`", export_text)
    if not m:
        return None
    py_prompt = m.group(1)
    py_prompt = py_prompt.replace("${pick(locations)}", "{location}")
    py_prompt = py_prompt.replace("${pick(outfits)}", "{outfit}")
    py_prompt = py_prompt.replace("${princess}", "{princess}")
    py_prompt = py_prompt.replace("${pick(positions)}", "{position}")
    py_prompt = py_prompt.replace("${pick(partners)}", "{partner}")

    neg_m = re.search(r'let negPrompt = "([^"]+)"', export_text)
    out: dict = {"prompt_template": py_prompt, "neg_prompt": neg_m.group(1) if neg_m else ""}
    for name, key in (
        ("locations", "locations"),
        ("outfits", "outfits"),
        ("positions", "positions"),
        ("partners", "partners"),
    ):
        arr = re.search(rf"let {name} = \[([\s\S]*?)\];", export_text)
        if arr:
            out[key] = re.findall(r'"([^"]*)"', arr.group(1))
    return out


def parse_lists_and_settings(model_text: str) -> dict:
    data = {
        "page_title": "👑 PERCfect PRINCESS GENERATOR",
        "num_images": 10,
        "resolution": 768,
        "princesses": {},
        "locations": [],
        "outfits": [],
        "positions": [],
        "partners": [],
        "prompt_template": "",
        "neg_prompt": "",
    }
    section = None
    for raw in model_text.splitlines():
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        if line == "settings":
            section = "settings"
            continue
        if line in ("location", "outfit", "position", "partner", "input", "output"):
            section = line
            continue
        if section == "settings":
            if line.startswith("pageTitle"):
                data["page_title"] = line.split("=", 1)[1].strip()
            elif line.startswith("numImages"):
                data["num_images"] = int(line.split("=", 1)[1].strip())
            elif line.startswith("resolution"):
                res = line.split("=", 1)[1].strip().lower().replace(" ", "")
                if "x" in res:
                    data["resolution"] = int(res.split("x", 1)[0])
        elif section == "userInputs" or (section == "settings" and "princess" in line):
            pass
        elif section is None and "=" in line and "Choose" not in line:
            key, _, val = line.partition("=")
            key, val = key.strip(), val.strip()
            if key in {
                "Jasmine", "Ariel", "Belle", "Pocahontas", "Megara", "Esmeralda",
                "Mulan", "Elsa", "Rapunzel", "Tiana", "Aurora",
            }:
                data["princesses"][key] = val
        elif section == "location":
            data["locations"].append(line)
        elif section == "outfit":
            data["outfits"].append(line)
        elif section == "position":
            data["positions"].append(line)
        elif section == "partner":
            data["partners"].append(line)
        elif section == "input":
            if line.startswith("prompt"):
                data["prompt_template"] = line.split("=", 1)[1].strip()
            elif line.startswith("negativePrompt") or line.startswith("negPrompt"):
                data["neg_prompt"] = line.split("=", 1)[1].strip()

    # Princess options live under settings block before random lists
    in_options = False
    for raw in model_text.splitlines():
        line = raw.strip()
        if line == "options":
            in_options = True
            continue
        if in_options:
            if line.startswith("//") or line in ("location", "outfit", "position", "partner", "input", "output"):
                in_options = False
                continue
            if "=" in line:
                key, _, val = line.partition("=")
                data["princesses"][key.strip()] = val.strip()
    return data


def py_repr_str(s: str) -> str:
    return repr(s)


def render_perchance_princess(data: dict) -> str:
    princess_block = ",\n".join(
        f'    {py_repr_str(k)}: {py_repr_str(v)}' for k, v in data["princesses"].items()
    )
    def list_block(items: list[str]) -> str:
        return "\n".join(f"    {py_repr_str(x)}," for x in items)

    prompt_py = data["prompt_template"]
    prompt_py = prompt_py.replace("[location]", "{location}")
    prompt_py = prompt_py.replace("[outfit]", "{outfit}")
    prompt_py = prompt_py.replace("[input.princess]", "{princess}")
    prompt_py = prompt_py.replace("[position]", "{position}")
    prompt_py = prompt_py.replace("[partner]", "{partner}")
    prompt_py = prompt_py.replace("3D disey", "3D Disney")

    return f'''"""Prompt builder for perchance.org/{PERCHANCE_SLUG} (PERCfect Princess Generator).

Synced from export: {EXPORT.name} — do not hand-edit lists; re-run scripts/sync_perchance_export.py
"""
from __future__ import annotations

import random
from typing import Optional

PERCHANCE_URL = "https://perchance.org/{PERCHANCE_SLUG}"
PERCHANCE_SLUG = "{PERCHANCE_SLUG}"
DEFAULT_COUNT = {data["num_images"]}
DEFAULT_SIZE = {data["resolution"]}

NEG_PROMPT = {py_repr_str(data["neg_prompt"])}

PROMPT_TEMPLATE = {py_repr_str(prompt_py)}

PRINCESSES = {{
{princess_block}
}}

LOCATIONS = [
{list_block(data["locations"])}
]

OUTFITS = [
{list_block(data["outfits"])}
]

POSITIONS = [
{list_block(data["positions"])}
]

PARTNERS = [
{list_block(data["partners"])}
]

PRINCESS_KEYS = tuple(PRINCESSES.keys())
PRINCESS_BY_LOWER = {{name.lower(): name for name in PRINCESS_KEYS}}
DEFAULT_PRINCESS = "Jasmine"

_LEGACY_ALIASES = {{
    "meg": "Megara",
    "meg from hercules": "Megara",
    "sleeping beauty": "Aurora",
}}


def normalize_princess_key(raw: str) -> str:
    """Resolve client princess id. Prefer canonical keys: Jasmine, Ariel, …"""
    raw = (raw or "").strip()
    if not raw:
        return DEFAULT_PRINCESS
    if raw in PRINCESSES:
        return raw
    by_lower = PRINCESS_BY_LOWER.get(raw.lower())
    if by_lower:
        return by_lower
    return _normalize_princess_key_legacy(raw)


def _normalize_princess_key_legacy(raw: str) -> str:
    """Fallback when old clients send full Perchance option labels."""
    lower = raw.lower()
    for key, desc in PRINCESSES.items():
        if raw == desc or lower == desc.lower():
            return key
    for key, desc in PRINCESSES.items():
        desc_lower = desc.lower()
        if desc_lower in lower or lower in desc_lower:
            return key
    for alias, key in _LEGACY_ALIASES.items():
        if alias in lower:
            return key
    for key in sorted(PRINCESSES, key=len, reverse=True):
        if key.lower() in lower:
            return key
    return DEFAULT_PRINCESS


def build_princess_prompt(princess_key: str, rng: Optional[random.Random] = None) -> str:
    """Build one random prompt matching the Perchance generator logic."""
    r = rng or random
    key = normalize_princess_key(princess_key)
    return PROMPT_TEMPLATE.format(
        location=r.choice(LOCATIONS),
        outfit=r.choice(OUTFITS),
        princess=PRINCESSES[key],
        position=r.choice(POSITIONS),
        partner=r.choice(PARTNERS),
    )


def build_princess_prompts(princess_key: str, count: int = DEFAULT_COUNT) -> list[str]:
    count = max(1, min(10, int(count)))
    rng = random.Random()
    return [build_princess_prompt(princess_key, rng) for _ in range(count)]
'''


_ENCODE_URI_SAFE = (
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
    "-_.!~*'();,/?:@&=+$#"
)


def sanitize_generator_text(text: str) -> str:
    for token in ("Grok Imagine 3D style, ", "Grok Imagine 3D style", "grok imagine", "xAI "):
        text = text.replace(token, "")
    return text.replace("3D disey", "3D Disney")


def fix_output_template_bugs(ot: str, num_images: int) -> str:
    ot = re.sub(r"for \(let i = 0; i < \d+; i\+\+\)", f"for (let i = 0; i < {num_images}; i++)", ot, count=1)
    ot = re.sub(r"\[\.\.\.Array\(\d+\)\]", f"[...Array({num_images})]", ot, count=1)
    return inject_capture_postmessage(ot)


def inject_capture_postmessage(ot: str) -> str:
    """Notify parent page when each image returns (URL or data URL from hosted engine)."""
    block = (
        '.then(result => {\n'
        '        let url = (typeof result === "string") ? result : (result && (result.dataUrl || result.evaluateItem || String(result))) || "";\n'
        '        if (!url) throw new Error("No image returned");\n'
        '        slots[i].innerHTML = `<img src="${url}" alt="generated ${i + 1}">`;\n'
        '        try {\n'
        '          if (url.startsWith("data:")) window.parent.postMessage({ type: "percfect-studio-blob", data: url }, "*");\n'
        '          else window.parent.postMessage({ type: "percfect-studio-image", url: url }, "*");\n'
        '        } catch (e) {}\n'
        '      }).catch(err => {\n'
        '        slots[i].innerHTML = `<span class="loading" style="color:red;">${(err && err.message) ? err.message : "Error"}</span>`;\n'
        '      });'
    )
    old = (
        '.then(url => {\n'
        '        slots[i].innerHTML = `<img src="${url}" alt="generated ${i + 1}">`;\n'
        '        try { window.parent.postMessage({ type: "percfect-studio-image", url: url }, "*"); } catch (e) {}\n'
        '      }).catch(_ => {\n'
        '        slots[i].innerHTML = `<span class="loading" style="color:red;">Error</span>`;\n'
        '      });'
    )
    if block.split("result.dataUrl")[0] in ot:
        return ot
    if old in ot:
        return ot.replace(old, block)
    hook = 'try { window.parent.postMessage({ type: "percfect-studio-image", url: url }, "*"); } catch (e) {}'
    ot = ot.replace(
        '.then(url => {\n        slots[i].innerHTML = `<img src="${url}" alt="generated ${i + 1}">`;\n      })',
        block,
    )
    if hook in ot:
        ot = ot.replace(hook, "")
    return ot


def encode_uri(s: str) -> str:
    """Match JavaScript encodeURI — required by Perchance engine decodeURI()."""
    out: list[str] = []
    for byte in s.encode("utf-8"):
        ch = chr(byte)
        if ch in _ENCODE_URI_SAFE:
            out.append(ch)
        else:
            out.append(f"%{byte:02X}")
    return "".join(out)


def patch_engine_html(model_text: str, output_template: str, page_title: str, num_images: int) -> None:
    html = ENGINE_HTML.read_text(encoding="utf-8")
    m = re.search(r'id="preloaded-generator-data"[^>]*>([^<]+)<', html)
    if not m:
        raise RuntimeError("preloaded-generator-data not found in engine HTML")
    payload = json.loads(urllib.parse.unquote(m.group(1)))
    payload["name"] = PERCHANCE_SLUG
    payload["modelText"] = sanitize_generator_text(model_text)
    ot = sanitize_generator_text(output_template)
    ot = fix_output_template_bugs(ot, num_images)
    ot = re.sub(r"Generates \d+ AI images", f"Generates {num_images} AI images", ot)
    ot = ot.replace("PERFECT PRINCESS GENERATOR", "PERCfect PRINCESS GENERATOR")
    ot = ot.replace("PERFECT PRINCESS", "PERCfect PRINCESS")
    payload["outputTemplate"] = ot
    encoded = encode_uri(json.dumps(payload, ensure_ascii=False))
    new_html = html[: m.start(1)] + encoded + html[m.end(1) :]
    new_html = new_html.replace("<title>Percfect Princess Studio</title>", f"<title>{page_title}</title>")
    for old_slug in ("percfectprincesses", "o3m0yoyo03"):
        new_html = new_html.replace(f"perchance.org/{old_slug}", f"perchance.org/{PERCHANCE_SLUG}")
        new_html = new_html.replace(f"perchance.com/{old_slug}", f"perchance.org/{PERCHANCE_SLUG}")
    new_html = re.sub(
        r'window\.generatorName="[^"]*"',
        f'window.generatorName="{PERCHANCE_SLUG}"',
        new_html,
        count=1,
    )
    ENGINE_HTML.write_text(new_html, encoding="utf-8")


def main() -> None:
    full_export = EXPORT.read_text(encoding="utf-8")
    model_text = extract_model_text(EXPORT)
    data = parse_lists_and_settings(model_text)
    js = parse_generate_all_js(full_export)
    if js:
        data["prompt_template"] = js["prompt_template"]
        if js.get("neg_prompt"):
            data["neg_prompt"] = js["neg_prompt"]
        for key in ("locations", "outfits", "positions", "partners"):
            if js.get(key):
                data[key] = js[key]
    output_template = extract_output_template(EXPORT)
    PY_OUT.write_text(render_perchance_princess(data), encoding="utf-8")
    patch_engine_html(model_text, output_template, data["page_title"], data["num_images"])
    print(f"Synced {len(data['princesses'])} princesses, numImages={data['num_images']}")
    print(f"Wrote {PY_OUT.name} and patched {ENGINE_HTML.name}")


if __name__ == "__main__":
    main()