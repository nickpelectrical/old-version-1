#!/usr/bin/env python3
"""Ship library 3D GLB tab onto main (HTML partial + user_library_sidebar.js).

Idempotent. Run on GitHub Actions checkout of main, then commit product files.
"""
from __future__ import annotations

from pathlib import Path


def patch_html(path: Path) -> bool:
    t = path.read_text(encoding="utf-8")
    orig = t
    t = t.replace(
        "{# User-only media library — characters, photos, videos, motion backgrounds #}",
        "{# User-only media library — characters, photos, videos, motion backgrounds, 3D GLBs #}",
    )
    if 'data-tab="3d"' not in t:
        needle = (
            '    <button type="button" class="lib-tab" data-tab="backgrounds">Backgrounds</button>\n'
            "  </div>\n"
        )
        insert = (
            '    <button type="button" class="lib-tab" data-tab="backgrounds">Backgrounds</button>\n'
            '    <button type="button" class="lib-tab" data-tab="3d">3D</button>\n'
            "  </div>\n"
            '  <div class="lib-3d-tools" id="lib-3d-tools" hidden style="display:none;padding:.4rem .65rem;border-bottom:1px solid var(--border);gap:.4rem;align-items:center;">\n'
            '    <button type="button" class="lib-icon-btn" id="lib-3d-upload" title="Upload GLB" style="width:auto;padding:0 .65rem;font-size:.72rem;font-weight:700;">↑ Upload GLB</button>\n'
            '    <a class="lib-icon-btn" href="/3d" title="Open 3D stage" style="width:auto;padding:0 .65rem;font-size:.72rem;font-weight:700;text-decoration:none;display:inline-flex;align-items:center;">↗ 3D stage</a>\n'
            '    <input type="file" id="lib-3d-file" accept=".glb,model/gltf-binary" hidden />\n'
            "  </div>\n"
        )
        if needle not in t:
            raise SystemExit("HTML: backgrounds tab block not found")
        t = t.replace(needle, insert, 1)
    if t == orig:
        print("html: already patched")
        return False
    path.write_text(t, encoding="utf-8")
    print("html: patched")
    return True


def patch_js(path: Path) -> bool:
    t = path.read_text(encoding="utf-8")
    orig = t

    t = t.replace(
        " * Your characters · photos · videos · motion backgrounds — drag anywhere.",
        " * Your characters · photos · videos · motion backgrounds · 3D GLBs — drag anywhere.",
    )

    # finishPick: 3d list branch
    if "kind === '3d' || kind === 'glb'" not in t:
        old = (
            "      } else if (kind === 'extend' || kind === 'videos_or_spins') {\n"
            "        list = []\n"
            "          .concat(cache.videos || [])\n"
            "          .concat(cache.characters || []);\n"
            "      } else {\n"
            "        list = cache.characters || [];\n"
            "      }"
        )
        new = (
            "      } else if (kind === 'extend' || kind === 'videos_or_spins') {\n"
            "        list = []\n"
            "          .concat(cache.videos || [])\n"
            "          .concat(cache.characters || []);\n"
            "      } else if (kind === '3d' || kind === 'glb') {\n"
            "        list = cache.characters3d || [];\n"
            "      } else {\n"
            "        list = cache.characters || [];\n"
            "      }"
        )
        if old not in t:
            raise SystemExit("JS: finishPick branch not found")
        t = t.replace(old, new, 1)

    # finishPick map: glb fields
    if "glb_url: x.glb_url || (x.kind === '3d'" not in t:
        old = (
            "          url: x.url || x.primary_image_url || x.output_url || '',\n"
            "          thumb: x.thumb || x.primary_image_url || x.url || '',"
        )
        new = (
            "          url: x.url || x.primary_image_url || x.output_url || x.glb_url || '',\n"
            "          glb_url: x.glb_url || (x.kind === '3d' ? (x.url || '') : ''),\n"
            "          glb: x.glb_url || (x.kind === '3d' ? (x.url || '') : ''),\n"
            "          thumb: x.thumb || x.primary_image_url || x.url || '',"
        )
        if old not in t:
            raise SystemExit("JS: finishPick map url not found")
        t = t.replace(old, new, 1)

    # loadLibrary: fetch 3d roster
    if "characters3d" not in t or "/api/3d/characters" not in t:
        old = (
            "      const data = await res.json();\n"
            "      if (!res.ok) throw new Error(data.error || 'Could not load library');\n"
            "      cache = data;\n"
            "      render();"
        )
        if old not in t:
            old = (
                "      const data = await res.json();\n"
                "      if (!res.ok) throw new Error(data.error || 'Could not load library');\n"
                "      cache = data;\n"
            )
            if old not in t:
                raise SystemExit("JS: loadLibrary cache assign not found")
            new = (
                "      const data = await res.json();\n"
                "      if (!res.ok) throw new Error(data.error || 'Could not load library');\n"
                "      // 3D GLB roster (Meshy / uploads) — separate from 2D Characters tab\n"
                "      let chars3d = [];\n"
                "      try {\n"
                "        const r3 = await fetch('/api/3d/characters', {\n"
                "          credentials: 'same-origin',\n"
                "          headers: { Accept: 'application/json' },\n"
                "        });\n"
                "        if (r3.ok) {\n"
                "          const j3 = await r3.json();\n"
                "          const raw = j3.characters || j3.roster || [];\n"
                "          chars3d = raw.map((c) => ({\n"
                "            kind: '3d',\n"
                "            id: c.id,\n"
                "            name: c.name || '3D body',\n"
                "            url: c.glb_url || c.url || '',\n"
                "            glb_url: c.glb_url || c.url || '',\n"
                "            thumb: c.thumb || c.preview_url || '',\n"
                "            source: c.source || '',\n"
                "            type: '3d',\n"
                "          }));\n"
                "        }\n"
                "      } catch (_e3) { /* ignore — tab still works empty */ }\n"
                "      cache = Object.assign({}, data, { characters3d: chars3d });\n"
            )
            t = t.replace(old, new, 1)
        else:
            new = (
                "      const data = await res.json();\n"
                "      if (!res.ok) throw new Error(data.error || 'Could not load library');\n"
                "      // 3D GLB roster (Meshy / uploads) — separate from 2D Characters tab\n"
                "      let chars3d = [];\n"
                "      try {\n"
                "        const r3 = await fetch('/api/3d/characters', {\n"
                "          credentials: 'same-origin',\n"
                "          headers: { Accept: 'application/json' },\n"
                "        });\n"
                "        if (r3.ok) {\n"
                "          const j3 = await r3.json();\n"
                "          const raw = j3.characters || j3.roster || [];\n"
                "          chars3d = raw.map((c) => ({\n"
                "            kind: '3d',\n"
                "            id: c.id,\n"
                "            name: c.name || '3D body',\n"
                "            url: c.glb_url || c.url || '',\n"
                "            glb_url: c.glb_url || c.url || '',\n"
                "            thumb: c.thumb || c.preview_url || '',\n"
                "            source: c.source || '',\n"
                "            type: '3d',\n"
                "          }));\n"
                "        }\n"
                "      } catch (_e3) { /* ignore — tab still works empty */ }\n"
                "      cache = Object.assign({}, data, { characters3d: chars3d });\n"
                "      render();"
            )
            t = t.replace(old, new, 1)

    # payloadFromEl glb
    if "glb_url: glb" not in t and "const glb = el.dataset.glb" not in t:
        old = (
            "  function payloadFromEl(el) {\n"
            "    const kind = el.dataset.kind;\n"
            "    const url = el.dataset.url || '';\n"
            "    return {\n"
            "      kind: kind,\n"
            "      url: url,\n"
        )
        new = (
            "  function payloadFromEl(el) {\n"
            "    const kind = el.dataset.kind;\n"
            "    const url = el.dataset.url || '';\n"
            "    const glb = el.dataset.glb || (kind === '3d' ? url : '');\n"
            "    return {\n"
            "      kind: kind,\n"
            "      url: url,\n"
            "      glb_url: glb,\n"
            "      glb: glb,\n"
        )
        if old not in t:
            raise SystemExit("JS: payloadFromEl not found")
        t = t.replace(old, new, 1)

    # pickKindMatches 3d
    if "pk === '3d' || pk === 'glb'" not in t:
        old = (
            "    if (pk === 'videos' || pk === 'video') return itemKind === 'video';\n"
            "    if (pk === 'extend' || pk === 'videos_or_spins') {\n"
        )
        new = (
            "    if (pk === 'videos' || pk === 'video') return itemKind === 'video';\n"
            "    if (pk === '3d' || pk === 'glb' || pk === 'mesh') return itemKind === '3d';\n"
            "    if (pk === 'extend' || pk === 'videos_or_spins') {\n"
        )
        if old not in t:
            raise SystemExit("JS: pickKindMatches not found")
        t = t.replace(old, new, 1)

    # itemHtml media branch for 3d
    if "kind === '3d'" not in t or 'lib-badge">GLB' not in t:
        old = (
            "    if (kind === 'video' || type === 'video') {\n"
            "      media = thumb\n"
            "        ? `<img src=\"${escapeHtml(thumb)}\" alt=\"\" loading=\"lazy\" />`\n"
            "        : `<div class=\"lib-vid-ph\">▶</div>`;\n"
            "    } else if (kind === 'character') {\n"
        )
        new = (
            "    if (kind === 'video' || type === 'video') {\n"
            "      media = thumb\n"
            "        ? `<img src=\"${escapeHtml(thumb)}\" alt=\"\" loading=\"lazy\" />`\n"
            "        : `<div class=\"lib-vid-ph\">▶</div>`;\n"
            "    } else if (kind === '3d') {\n"
            "      media = thumb\n"
            "        ? `<img src=\"${escapeHtml(thumb)}\" alt=\"\" loading=\"lazy\" />`\n"
            "        : `<div class=\"lib-vid-ph\">3D</div>`;\n"
            "      media += '<span class=\"lib-badge\">GLB</span>';\n"
            "    } else if (kind === 'character') {\n"
        )
        if old not in t:
            raise SystemExit("JS: itemHtml video branch not found")
        t = t.replace(old, new, 1)

    # itemHtml data-glb + kindLabel
    if 'data-glb="' not in t:
        old = (
            "    return `<div class=\"${cls}\" draggable=\"${picking ? 'false' : 'true'}\"\n"
            "      data-kind=\"${escapeHtml(kind)}\"\n"
            "      data-url=\"${escapeHtml(url)}\"\n"
        )
        new = (
            "    const glbUrl = item.glb_url || (kind === '3d' ? url : '');\n"
            "    const kindLabel = kind === '3d'\n"
            "      ? (picking ? (selected ? 'Selected' : 'Tap to select') : 'Click · open on stage')\n"
            "      : (picking ? (selected ? 'Selected · ⛶ to zoom' : 'Tap to select · ⛶ zoom') : 'Click full-screen');\n"
            "\n"
            "    return `<div class=\"${cls}\" draggable=\"${picking ? 'false' : 'true'}\"\n"
            "      data-kind=\"${escapeHtml(kind)}\"\n"
            "      data-url=\"${escapeHtml(url)}\"\n"
            "      data-glb=\"${escapeHtml(glbUrl)}\"\n"
        )
        if old not in t:
            raise SystemExit("JS: itemHtml return not found")
        t = t.replace(old, new, 1)
        t = t.replace(
            "        <div class=\"lib-kind\">${picking ? (selected ? 'Selected · ⛶ to zoom' : 'Tap to select · ⛶ zoom') : 'Click full-screen'}</div>",
            "        <div class=\"lib-kind\">${kindLabel || (picking ? (selected ? 'Selected · ⛶ to zoom' : 'Tap to select · ⛶ zoom') : 'Click full-screen')}</div>",
            1,
        )

    # render: sync3dTools + 3d tab list
    if "function sync3dTools" not in t:
        old = (
            "  function render() {\n"
            "    const body = $('lib-body');\n"
            "    if (!body || !cache) return;\n"
            "\n"
            "    let items = [];\n"
            "    if (tab === 'characters') items = cache.characters || [];\n"
            "    else if (tab === 'photos') items = cache.photos || [];\n"
            "    else if (tab === 'videos') items = cache.videos || [];\n"
            "    else if (tab === 'backgrounds') items = cache.backgrounds || [];\n"
        )
        new = (
            "  function sync3dTools() {\n"
            "    const tools = $('lib-3d-tools');\n"
            "    if (!tools) return;\n"
            "    const show = tab === '3d' && !pickMode;\n"
            "    tools.hidden = !show;\n"
            "    tools.style.display = show ? 'flex' : 'none';\n"
            "  }\n"
            "\n"
            "  function render() {\n"
            "    const body = $('lib-body');\n"
            "    if (!body || !cache) return;\n"
            "    sync3dTools();\n"
            "\n"
            "    let items = [];\n"
            "    if (tab === 'characters') items = cache.characters || [];\n"
            "    else if (tab === 'photos') items = cache.photos || [];\n"
            "    else if (tab === 'videos') items = cache.videos || [];\n"
            "    else if (tab === 'backgrounds') items = cache.backgrounds || [];\n"
            "    else if (tab === '3d') items = cache.characters3d || [];\n"
        )
        if old not in t:
            raise SystemExit("JS: render start not found")
        t = t.replace(old, new, 1)

    if "'3d': 'No 3D bodies yet" not in t:
        marker = "        backgrounds:"
        idx = t.find(marker)
        if idx < 0:
            raise SystemExit("JS: empty hints backgrounds not found")
        end = t.find("\n", idx)
        if "'3d':" not in t[idx : idx + 400]:
            t = t[:end] + "\n        '3d': 'No 3D bodies yet — generate on /3d (Meshy) or upload a .glb here.'," + t[end:]

    # click handlers for 3d items
    if 'data-kind="3d"' not in t or "colosseum-stage.html?glb=" not in t:
        anchor = (
            "    body.querySelectorAll('.lib-item[data-kind=\"background\"]').forEach(el => {\n"
        )
        if anchor not in t:
            raise SystemExit("JS: background click handler anchor not found")
        marker = "    if (pickMode) updatePickChrome();\n  }"
        block = (
            "\n    body.querySelectorAll('.lib-item[data-kind=\"3d\"]').forEach(el => {\n"
            "      el.addEventListener('click', (e) => {\n"
            "        if (e.target.closest('[data-lib-zoom]')) return;\n"
            "        e.preventDefault();\n"
            "        e.stopPropagation();\n"
            "        if (pickMode && (pickMode.kind === '3d' || pickMode.tab === '3d')) {\n"
            "          togglePickItem(el.dataset.id, el.dataset.name);\n"
            "          return;\n"
            "        }\n"
            "        if (pickMode) return;\n"
            "        const glb = el.dataset.glb || el.dataset.url || '';\n"
            "        if (glb) {\n"
            "          const u = '/motion-lab/colosseum-stage.html?glb=' + encodeURIComponent(glb);\n"
            "          window.open(u, '_blank', 'noopener');\n"
            "          toast('Opening on 3D stage…');\n"
            "        } else {\n"
            "          toast('No GLB URL');\n"
            "        }\n"
            "      });\n"
            "    });\n"
            "    if (pickMode) updatePickChrome();\n"
            "  }"
        )
        if marker not in t:
            raise SystemExit("JS: updatePickChrome end of render not found")
        idx = t.rfind(marker)
        t = t[:idx] + block + t[idx + len(marker) :]

    # drop accept 3d
    if "(a === '3d' && (k === '3d' || k === 'glb'))" not in t:
        old = (
            "          (a === 'character' && k === 'character')\n"
            "        );"
        )
        new = (
            "          (a === 'character' && k === 'character') ||\n"
            "          (a === '3d' && (k === '3d' || k === 'glb')) ||\n"
            "          (a === 'glb' && (k === '3d' || k === 'glb'))\n"
            "        );"
        )
        if old not in t:
            raise SystemExit("JS: drop accept filter not found")
        t = t.replace(old, new, 1)

    # init: 3d upload
    if "lib-3d-upload" not in t:
        old = (
            "    document.querySelectorAll('.lib-tab').forEach(el => {\n"
            "      el.addEventListener('click', () => setTab(el.dataset.tab));\n"
            "    });\n"
            "\n"
            "    document.addEventListener('keydown', (e) => {\n"
        )
        new = (
            "    document.querySelectorAll('.lib-tab').forEach(el => {\n"
            "      el.addEventListener('click', () => setTab(el.dataset.tab));\n"
            "    });\n"
            "\n"
            "    // 3D tab: upload GLB into online roster → can open on stage\n"
            "    const uploadBtn = $('lib-3d-upload');\n"
            "    const fileInput = $('lib-3d-file');\n"
            "    if (uploadBtn && fileInput) {\n"
            "      uploadBtn.addEventListener('click', () => fileInput.click());\n"
            "      fileInput.addEventListener('change', async () => {\n"
            "        const f = fileInput.files && fileInput.files[0];\n"
            "        fileInput.value = '';\n"
            "        if (!f) return;\n"
            "        if (!/\\.glb$/i.test(f.name || '') && f.type !== 'model/gltf-binary') {\n"
            "          toast('Upload a .glb file');\n"
            "          return;\n"
            "        }\n"
            "        toast('Uploading GLB…');\n"
            "        try {\n"
            "          const fd = new FormData();\n"
            "          fd.append('glb', f);\n"
            "          fd.append('name', (f.name || 'Body').replace(/\\.glb$/i, ''));\n"
            "          const res = await fetch('/api/3d/upload-character', {\n"
            "            method: 'POST',\n"
            "            body: fd,\n"
            "            credentials: 'same-origin',\n"
            "          });\n"
            "          const data = await res.json().catch(() => ({}));\n"
            "          if (!res.ok) throw new Error(data.error || 'Upload failed');\n"
            "          toast('3D body saved to library');\n"
            "          cache = null;\n"
            "          await loadLibrary();\n"
            "          setTab('3d');\n"
            "        } catch (err) {\n"
            "          toast(err.message || 'Upload failed');\n"
            "        }\n"
            "      });\n"
            "    }\n"
            "\n"
            "    document.addEventListener('keydown', (e) => {\n"
        )
        if old not in t:
            raise SystemExit("JS: init tab click / keydown not found")
        t = t.replace(old, new, 1)

    # stage wrap drop zone
    if 'data-lib-drop="3d"' not in t and "p3d-stage-wrap" not in t:
        old = "    // Arena background\n"
        if old not in t:
            print("JS: warn — arena background drop zone not found; skip stage drop")
        else:
            insert = (
                "    // 3D stage wrap / iframe host — drop GLB from library 3D tab onto world\n"
                "    const stageWrap = $('p3d-stage-wrap') || document.querySelector('[data-lib-drop=\"3d\"]');\n"
                "    registerDropZone(stageWrap, {\n"
                "      accept: ['3d', 'glb'],\n"
                "      onDrop: async (p) => {\n"
                "        const glb = p.glb_url || p.glb || p.url || '';\n"
                "        if (!glb) throw new Error('No GLB on this library item');\n"
                "        if (typeof global.loadGlb === 'function') {\n"
                "          global.loadGlb(glb, { forceReload: true });\n"
                "          return;\n"
                "        }\n"
                "        if (typeof global.dockGlbToStage === 'function') {\n"
                "          global.dockGlbToStage(glb);\n"
                "          return;\n"
                "        }\n"
                "        window.location.href = '/motion-lab/colosseum-stage.html?glb=' + encodeURIComponent(glb);\n"
                "      },\n"
                "    });\n"
                "\n"
                "    // Arena background\n"
            )
            t = t.replace(old, insert, 1)

    if "open3dPicker" not in t:
        old = (
            "  global.PercfectLibrary = {\n"
            "    open: () => setOpen(true),\n"
            "    close: () => setOpen(false),\n"
            "    toggle,\n"
            "    reload: () => { cache = null; return loadLibrary(); },\n"
            "    registerDropZone,\n"
            "    openPicker,\n"
            "    openCharacterPicker,\n"
            "    openBackgroundPicker,\n"
            "    openPhotoPicker,\n"
        )
        new = (
            "  function open3dPicker(opts) {\n"
            "    const o = opts || {};\n"
            "    openPicker(Object.assign({}, o, {\n"
            "      tab: '3d',\n"
            "      kind: '3d',\n"
            "      max: Math.max(1, Number(o.max) || 1),\n"
            "      title: o.title || 'Pick 3D body',\n"
            "    }));\n"
            "  }\n"
            "\n"
            "  global.PercfectLibrary = {\n"
            "    open: () => setOpen(true),\n"
            "    close: () => setOpen(false),\n"
            "    toggle,\n"
            "    reload: () => { cache = null; return loadLibrary(); },\n"
            "    registerDropZone,\n"
            "    openPicker,\n"
            "    openCharacterPicker,\n"
            "    openBackgroundPicker,\n"
            "    openPhotoPicker,\n"
            "    open3dPicker,\n"
        )
        if old not in t:
            raise SystemExit("JS: PercfectLibrary export not found")
        t = t.replace(old, new, 1)

    if t == orig:
        print("js: already patched (no text change)")
        return False
    path.write_text(t, encoding="utf-8")
    print("js: patched")
    return True


def patch_three_d(path: Path) -> bool:
    if not path.is_file():
        print("three_d: missing, skip")
        return False
    t = path.read_text(encoding="utf-8")
    orig = t
    t = t.replace(
        'bool(options.get("enable_animation", options.get("animation", False)))',
        'bool(options.get("animation", options.get("enable_animation", True)))',
    )
    t = t.replace(
        'bool(options.get("animation", options.get("enable_animation", False)))',
        'bool(options.get("animation", options.get("enable_animation", True)))',
    )
    if t == orig:
        print("three_d: already True default or different shape")
        return False
    path.write_text(t, encoding="utf-8")
    print("three_d: enable_animation default True")
    return True


def main() -> None:
    changed = False
    if patch_html(Path("templates/partials/user_library_sidebar.html")):
        changed = True
    if patch_js(Path("static/js/user_library_sidebar.js")):
        changed = True
    if patch_three_d(Path("three_d_character_gen.py")):
        changed = True
    print("DONE changed=", changed)


if __name__ == "__main__":
    main()
