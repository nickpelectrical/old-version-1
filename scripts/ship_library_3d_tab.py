#!/usr/bin/env python3
"""Ship library 3D GLB tab — fail-soft, always commits HTML if possible."""
from __future__ import annotations

import re
from pathlib import Path


def main() -> None:
    html_p = Path("templates/partials/user_library_sidebar.html")
    js_p = Path("static/js/user_library_sidebar.js")
    py_p = Path("three_d_character_gen.py")

    # --- HTML ---
    h = html_p.read_text(encoding="utf-8")
    h2 = h.replace(
        "{# User-only media library — characters, photos, videos, motion backgrounds #}",
        "{# User-only media library — characters, photos, videos, motion backgrounds, 3D GLBs #}",
    )
    if 'data-tab="3d"' not in h2:
        h2 = h2.replace(
            '<button type="button" class="lib-tab" data-tab="backgrounds">Backgrounds</button>\n  </div>',
            '<button type="button" class="lib-tab" data-tab="backgrounds">Backgrounds</button>\n'
            '    <button type="button" class="lib-tab" data-tab="3d">3D</button>\n'
            "  </div>\n"
            '  <div class="lib-3d-tools" id="lib-3d-tools" hidden style="display:none;padding:.4rem .65rem;border-bottom:1px solid var(--border);gap:.4rem;align-items:center;">\n'
            '    <button type="button" class="lib-icon-btn" id="lib-3d-upload" title="Upload GLB" style="width:auto;padding:0 .65rem;font-size:.72rem;font-weight:700;">↑ Upload GLB</button>\n'
            '    <a class="lib-icon-btn" href="/3d" title="Open 3D stage" style="width:auto;padding:0 .65rem;font-size:.72rem;font-weight:700;text-decoration:none;display:inline-flex;align-items:center;">↗ 3D stage</a>\n'
            '    <input type="file" id="lib-3d-file" accept=".glb,model/gltf-binary" hidden />\n'
            "  </div>",
            1,
        )
    if 'data-tab="3d"' not in h2:
        raise SystemExit("HTML 3d tab insert failed")
    html_p.write_text(h2, encoding="utf-8")
    print("html ok")

    # --- JS (best-effort) ---
    j = js_p.read_text(encoding="utf-8")
    j = j.replace(
        " * Your characters · photos · videos · motion backgrounds — drag anywhere.",
        " * Your characters · photos · videos · motion backgrounds · 3D GLBs — drag anywhere.",
    )

    if "/api/3d/characters" not in j:
        inject = (
            "      // 3D GLB roster\n"
            "      let chars3d = [];\n"
            "      try {\n"
            "        const r3 = await fetch('/api/3d/characters', { credentials: 'same-origin', headers: { Accept: 'application/json' } });\n"
            "        if (r3.ok) {\n"
            "          const j3 = await r3.json();\n"
            "          const raw = j3.characters || j3.roster || [];\n"
            "          chars3d = raw.map((c) => ({ kind: '3d', id: c.id, name: c.name || '3D body', url: c.glb_url || c.url || '', glb_url: c.glb_url || c.url || '', thumb: c.thumb || c.preview_url || '', type: '3d' }));\n"
            "        }\n"
            "      } catch (_e3) {}\n"
            "      cache = Object.assign({}, data, { characters3d: chars3d });\n"
        )
        if "cache = data;" in j:
            j = j.replace("cache = data;", inject, 1)
            print("js loadLibrary ok")
        else:
            print("js loadLibrary skip")

    if "else if (tab === '3d')" not in j:
        j2, n = re.subn(
            r"(else if \(tab === 'backgrounds'\) items = cache\.backgrounds \|\| \[\];)",
            r"\1\n    else if (tab === '3d') items = cache.characters3d || [];",
            j,
            count=1,
        )
        if n:
            j = j2
            print("js render tab ok")
        else:
            print("js render tab skip")

    if "function sync3dTools" not in j and "function render()" in j:
        j = j.replace(
            "  function render() {",
            "  function sync3dTools() {\n"
            "    const tools = $('lib-3d-tools');\n"
            "    if (!tools) return;\n"
            "    const show = tab === '3d' && !pickMode;\n"
            "    tools.hidden = !show;\n"
            "    tools.style.display = show ? 'flex' : 'none';\n"
            "  }\n"
            "  function render() {",
            1,
        )
        if "sync3dTools();" not in j:
            j = j.replace(
                "    if (!body || !cache) return;\n",
                "    if (!body || !cache) return;\n    sync3dTools();\n",
                1,
            )
        print("js sync3dTools ok")

    if "lib-3d-upload" not in j:
        wire = (
            "\n    const uploadBtn = $('lib-3d-upload');\n"
            "    const fileInput = $('lib-3d-file');\n"
            "    if (uploadBtn && fileInput) {\n"
            "      uploadBtn.addEventListener('click', () => fileInput.click());\n"
            "      fileInput.addEventListener('change', async () => {\n"
            "        const f = fileInput.files && fileInput.files[0];\n"
            "        fileInput.value = '';\n"
            "        if (!f) return;\n"
            "        if (!/\\.glb$/i.test(f.name || '') && f.type !== 'model/gltf-binary') { toast('Upload a .glb file'); return; }\n"
            "        toast('Uploading GLB…');\n"
            "        try {\n"
            "          const fd = new FormData();\n"
            "          fd.append('glb', f);\n"
            "          fd.append('name', (f.name || 'Body').replace(/\\.glb$/i, ''));\n"
            "          const res = await fetch('/api/3d/upload-character', { method: 'POST', body: fd, credentials: 'same-origin' });\n"
            "          const data = await res.json().catch(() => ({}));\n"
            "          if (!res.ok) throw new Error(data.error || 'Upload failed');\n"
            "          toast('3D body saved to library'); cache = null; await loadLibrary(); setTab('3d');\n"
            "        } catch (err) { toast(err.message || 'Upload failed'); }\n"
            "      });\n"
            "    }\n"
        )
        needle = "document.querySelectorAll('.lib-tab').forEach(el => {\n      el.addEventListener('click', () => setTab(el.dataset.tab));\n    });"
        if needle in j:
            j = j.replace(needle, needle + wire, 1)
            print("js upload wire ok")
        else:
            print("js upload wire skip")

    if "open3dPicker" not in j and "openPhotoPicker," in j:
        j = j.replace(
            "openPhotoPicker,",
            "openPhotoPicker,\n    open3dPicker: (opts) => openPicker(Object.assign({}, opts || {}, { tab: '3d', kind: '3d', max: 1, title: (opts && opts.title) || 'Pick 3D body' })),",
            1,
        )
        print("js open3dPicker ok")

    if "colosseum-stage.html?glb=" not in j and "if (pickMode) updatePickChrome();" in j:
        handler = (
            "\n    body.querySelectorAll('.lib-item[data-kind=\"3d\"]').forEach(el => {\n"
            "      el.addEventListener('click', (e) => {\n"
            "        if (e.target.closest('[data-lib-zoom]')) return;\n"
            "        e.preventDefault(); e.stopPropagation();\n"
            "        if (pickMode && (pickMode.kind === '3d' || pickMode.tab === '3d')) { togglePickItem(el.dataset.id, el.dataset.name); return; }\n"
            "        if (pickMode) return;\n"
            "        const glb = el.dataset.glb || el.dataset.url || '';\n"
            "        if (glb) { window.open('/motion-lab/colosseum-stage.html?glb=' + encodeURIComponent(glb), '_blank', 'noopener'); toast('Opening on 3D stage…'); }\n"
            "        else toast('No GLB URL');\n"
            "      });\n"
            "    });\n"
        )
        idx = j.rfind("    if (pickMode) updatePickChrome();")
        if idx >= 0:
            j = j[:idx] + handler + j[idx:]
            print("js click 3d ok")

    # empty hint
    if "'3d':" not in j and "backgrounds:" in j:
        j2, n = re.subn(
            r"(backgrounds:\s*'[^']*',)",
            r"\1\n        '3d': 'No 3D bodies yet — generate on /3d (Meshy) or upload a .glb here.',",
            j,
            count=1,
        )
        if n:
            j = j2
            print("js empty hint ok")

    # 3d item media badge (best effort)
    if 'lib-badge">GLB' not in j:
        j2, n = re.subn(
            r"(\} else if \(kind === 'character'\) \{)",
            r"} else if (kind === '3d') {\n"
            r"      media = thumb ? `<img src=\"${escapeHtml(thumb)}\" alt=\"\" loading=\"lazy\" />` : `<div class=\"lib-vid-ph\">3D</div>`;\n"
            r"      media += '<span class=\"lib-badge\">GLB</span>';\n"
            r"    \1",
            j,
            count=1,
        )
        if n:
            j = j2
            print("js media 3d ok")

    js_p.write_text(j, encoding="utf-8")
    print("js written")

    # --- three_d animation default ---
    if py_p.is_file():
        p = py_p.read_text(encoding="utf-8")
        p2 = p.replace(
            'bool(options.get("enable_animation", options.get("animation", False)))',
            'bool(options.get("animation", options.get("enable_animation", True)))',
        ).replace(
            'bool(options.get("animation", options.get("enable_animation", False)))',
            'bool(options.get("animation", options.get("enable_animation", True)))',
        )
        if p2 != p:
            py_p.write_text(p2, encoding="utf-8")
            print("three_d animation True")
        else:
            print("three_d unchanged")

    assert 'data-tab="3d"' in html_p.read_text(encoding="utf-8")
    print("DONE")


if __name__ == "__main__":
    main()
