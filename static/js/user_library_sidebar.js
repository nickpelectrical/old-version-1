/**
 * Percfect User Library Sidebar
 * Your characters · photos · videos · motion backgrounds — drag anywhere.
 * Only loads for the logged-in user.
 */
(function (global) {
  const MIME = 'application/x-percfect-library';
  let open = false;
  let tab = 'characters';
  let cache = null;
  let loading = false;
  /** @type {null | { max: number, selected: string[], title?: string, onChange?: Function, onDone?: Function, onCancel?: Function }} */
  let pickMode = null;

  function $(id) { return document.getElementById(id); }

  function escapeHtml(s) {
    return (s || '').replace(/[&<>"']/g, m => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[m]));
  }

  function toast(msg) {
    let t = $('lib-toast');
    if (!t) {
      t = document.createElement('div');
      t.id = 'lib-toast';
      t.className = 'lib-toast';
      document.body.appendChild(t);
    }
    t.textContent = msg;
    t.classList.add('show');
    clearTimeout(t._timer);
    t._timer = setTimeout(() => t.classList.remove('show'), 2200);
  }

  function setOpen(v) {
    open = !!v;
    const panel = $('user-lib-panel');
    const fab = $('user-lib-fab');
    const scrim = $('user-lib-scrim');
    if (panel) panel.classList.toggle('open', open);
    if (fab) fab.classList.toggle('open', open);
    if (scrim) scrim.classList.toggle('open', open);
    document.body.classList.toggle('lib-sidebar-open', open);
    if (open && !cache && !loading) loadLibrary();
    if (!open && pickMode) {
      // Closing via scrim/X while picking — cancel pick, leave prior selection alone
      const cancel = pickMode.onCancel;
      clearPickUi(false);
      if (typeof cancel === 'function') {
        try { cancel(); } catch (_e) { /* ignore */ }
      }
    }
  }

  function toggle() { setOpen(!open); }

  function setTab(name) {
    if (pickMode && name !== 'characters') {
      toast('Pick characters from this list');
      return;
    }
    tab = name;
    document.querySelectorAll('.lib-tab').forEach(el => {
      el.classList.toggle('active', el.dataset.tab === name);
    });
    render();
  }

  function clearPickUi(keepOpen) {
    pickMode = null;
    document.body.classList.remove('lib-pick-mode');
    const ban = $('lib-pick-banner');
    const acts = $('lib-pick-actions');
    const foot = $('lib-foot');
    if (ban) { ban.classList.remove('show'); ban.innerHTML = ''; }
    if (acts) acts.classList.remove('show');
    if (foot) foot.style.display = '';
    if (!keepOpen) {
      // leave open state to caller
    }
    render();
  }

  function updatePickChrome() {
    if (!pickMode) return;
    const max = Math.max(1, Number(pickMode.max) || 1);
    const n = pickMode.selected.length;
    const ban = $('lib-pick-banner');
    const done = $('lib-pick-done');
    if (ban) {
      const need = max === 1
        ? 'Tap a character for the skeletal overlay.'
        : `Tap <strong>${max}</strong> characters (order = track 1, then track 2).`;
      const title = pickMode.title || 'Use my character';
      const picked = n
        ? ` · <strong>${n}/${max}</strong> selected`
        : ` · select <strong>${max}</strong>`;
      ban.innerHTML = `<strong>${escapeHtml(title)}</strong> — ${need}${picked}`;
      ban.classList.add('show');
    }
    if (done) {
      done.disabled = n < max;
      done.textContent = n >= max
        ? (max === 1 ? '✓ Use this character' : `✓ Use these ${max} characters`)
        : (max === 1 ? 'Select a character' : `Select ${max - n} more`);
    }
    const acts = $('lib-pick-actions');
    if (acts) acts.classList.add('show');
    const foot = $('lib-foot');
    if (foot) foot.style.display = 'none';
    document.body.classList.add('lib-pick-mode');
  }

  function togglePickCharacter(id, name) {
    if (!pickMode || !id) return;
    const max = Math.max(1, Number(pickMode.max) || 1);
    id = String(id);
    const i = pickMode.selected.indexOf(id);
    if (i >= 0) {
      pickMode.selected.splice(i, 1);
    } else if (max === 1) {
      pickMode.selected = [id];
    } else if (pickMode.selected.length >= max) {
      // replace last slot
      pickMode.selected.pop();
      pickMode.selected.push(id);
    } else {
      pickMode.selected.push(id);
    }
    // de-dupe
    pickMode.selected = pickMode.selected.filter((v, idx, a) => a.indexOf(v) === idx);
    updatePickChrome();
    render();
    if (typeof pickMode.onChange === 'function') {
      try {
        pickMode.onChange(pickMode.selected.slice(), { id, name });
      } catch (_e) { /* ignore */ }
    }
  }

  /**
   * Open library on Characters for selection (does not auto-open unless open:true).
   * opts: { max, selected, title, open, onChange, onDone, onCancel }
   */
  function openCharacterPicker(opts) {
    const o = opts || {};
    pickMode = {
      max: Math.max(1, Number(o.max) || 1),
      selected: (o.selected || []).map(String).filter(Boolean),
      title: o.title || 'Use my character',
      onChange: o.onChange || null,
      onDone: o.onDone || null,
      onCancel: o.onCancel || null,
    };
    tab = 'characters';
    document.querySelectorAll('.lib-tab').forEach(el => {
      el.classList.toggle('active', el.dataset.tab === 'characters');
    });
    updatePickChrome();
    if (o.open !== false) setOpen(true);
    else if (cache) render();
    else if (!loading) loadLibrary();
  }

  function finishPick() {
    if (!pickMode) return;
    const max = Math.max(1, Number(pickMode.max) || 1);
    if (pickMode.selected.length < max) {
      toast(max === 1 ? 'Pick a character first' : `Pick ${max} characters`);
      return;
    }
    const ids = pickMode.selected.slice();
    const onDone = pickMode.onDone;
    clearPickUi(true);
    setOpen(false);
    if (typeof onDone === 'function') {
      try { onDone(ids); } catch (_e) { /* ignore */ }
    }
    toast(ids.length === 1 ? 'Character ready for overlay' : 'Characters ready for overlay');
  }

  function cancelPick() {
    const cancel = pickMode && pickMode.onCancel;
    clearPickUi(true);
    setOpen(false);
    if (typeof cancel === 'function') {
      try { cancel(); } catch (_e) { /* ignore */ }
    }
  }

  async function loadLibrary() {
    loading = true;
    const body = $('lib-body');
    if (body) body.innerHTML = '<p class="lib-empty">Loading your library…</p>';
    try {
      const res = await fetch('/api/my-library', {
        credentials: 'same-origin',
        headers: { Accept: 'application/json' },
      });
      if (res.status === 401) {
        if (body) body.innerHTML = '<p class="lib-empty">Log in to see your library.</p>';
        return;
      }
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Could not load library');
      cache = data;
      render();
    } catch (e) {
      if (body) body.innerHTML = `<p class="lib-empty">${escapeHtml(e.message || 'Load failed')}</p>`;
    } finally {
      loading = false;
    }
  }

  function payloadFromEl(el) {
    return {
      kind: el.dataset.kind,
      url: el.dataset.url || '',
      id: el.dataset.id || '',
      name: el.dataset.name || '',
      thumb: el.dataset.thumb || el.dataset.url || '',
      type: el.dataset.type || '',
      spin: el.dataset.spin || '',
      spin_video_url: el.dataset.spin || '',
      primary_image_url: el.dataset.url || '',
    };
  }

  function bindDrag(el) {
    el.draggable = true;
    el.addEventListener('dragstart', (e) => {
      const p = payloadFromEl(el);
      const raw = JSON.stringify(p);
      e.dataTransfer.setData(MIME, raw);
      e.dataTransfer.setData('text/plain', p.url || p.name || '');
      if (p.url) e.dataTransfer.setData('text/uri-list', p.url);
      e.dataTransfer.effectAllowed = 'copy';
      el.classList.add('dragging');
      document.body.classList.add('lib-dragging');
    });
    el.addEventListener('dragend', () => {
      el.classList.remove('dragging');
      document.body.classList.remove('lib-dragging');
    });
  }

  function itemHtml(item) {
    const kind = item.kind;
    const url = item.url || item.primary_image_url || item.output_url || '';
    const thumb = item.thumb || item.primary_image_url || (kind === 'video' ? '' : url);
    const name = item.name || item.label || item.prompt || kind;
    const id = item.id != null ? String(item.id) : '';
    const type = item.type || kind;
    const short = (name || '').slice(0, 48);
    const picking = !!(pickMode && kind === 'character');
    const selected = picking && pickMode.selected.indexOf(id) >= 0;
    const pickIdx = picking ? pickMode.selected.indexOf(id) : -1;
    const orderBadge = pickIdx >= 0
      ? (pickMode.max > 1 ? `T${pickIdx + 1}` : '✓')
      : '';

    let media = '';
    if (kind === 'video' || type === 'video') {
      media = thumb
        ? `<img src="${escapeHtml(thumb)}" alt="" loading="lazy" />`
        : `<div class="lib-vid-ph">▶</div>`;
    } else if (kind === 'character') {
      media = `<img src="${escapeHtml(url)}" alt="" loading="lazy" />`;
      if (item.spin_video_url) media += '<span class="lib-badge">360°</span>';
      if (orderBadge) media += `<span class="lib-badge" style="left:auto;right:3px;background:#00c96b;color:#04140c">${orderBadge}</span>`;
    } else {
      media = url
        ? `<img src="${escapeHtml(url)}" alt="" loading="lazy" />`
        : `<div class="lib-vid-ph">?</div>`;
    }

    const cls = [
      'lib-item',
      picking ? 'pickable' : '',
      selected ? 'pick-selected' : '',
    ].filter(Boolean).join(' ');

    const title = picking
      ? (selected ? 'Click to deselect' : 'Click to select for overlay')
      : 'Drag onto Studio, Arena, or Motion';

    return `<div class="${cls}" draggable="${picking ? 'false' : 'true'}"
      data-kind="${escapeHtml(kind)}"
      data-url="${escapeHtml(url)}"
      data-id="${escapeHtml(id)}"
      data-name="${escapeHtml(name)}"
      data-thumb="${escapeHtml(thumb || url)}"
      data-type="${escapeHtml(type)}"
      data-spin="${escapeHtml(item.spin_video_url || '')}"
      title="${escapeHtml(title)}">
      <div class="lib-thumb">${media}</div>
      <div class="lib-meta">
        <div class="lib-name">${escapeHtml(short)}</div>
        <div class="lib-kind">${picking ? (selected ? 'Selected' : 'Tap to use') : escapeHtml(kind)}</div>
      </div>
    </div>`;
  }

  function render() {
    const body = $('lib-body');
    if (!body || !cache) return;

    let items = [];
    if (tab === 'characters') items = cache.characters || [];
    else if (tab === 'photos') items = cache.photos || [];
    else if (tab === 'videos') items = cache.videos || [];
    else if (tab === 'backgrounds') items = cache.backgrounds || [];

    if (!items.length) {
      const hints = {
        characters: pickMode
          ? 'No characters yet — build one from extract (50-credit pack) or Character studio, then come back.'
          : 'No characters yet — build some in Character studio.',
        photos: 'No photos yet — generate in Studio or save from Motion.',
        videos: 'No videos yet — generate in Studio, Arena, or Motion overlay.',
        backgrounds: 'No backgrounds yet — use “Fill shadows → Arena still” on Motion.',
      };
      body.innerHTML = `<p class="lib-empty">${hints[tab] || 'Nothing here yet.'}</p>`;
      if (pickMode) updatePickChrome();
      return;
    }

    body.innerHTML = items.map(itemHtml).join('');
    if (!pickMode) {
      body.querySelectorAll('.lib-item').forEach(bindDrag);
    }

    body.querySelectorAll('.lib-item[data-kind="character"]').forEach(el => {
      if (pickMode) {
        el.addEventListener('click', (e) => {
          e.preventDefault();
          e.stopPropagation();
          togglePickCharacter(el.dataset.id, el.dataset.name);
        });
      } else {
        el.addEventListener('click', async (e) => {
          // Studio / pages: one click applies character as image reference
          if (typeof global.applyLibraryImage === 'function' || typeof global.applyLibraryCharacter === 'function') {
            e.preventDefault();
            try {
              const p = payloadFromEl(el);
              if (typeof global.applyLibraryImage === 'function') {
                await global.applyLibraryImage(p);
                toast('Character set as photo reference');
              } else if (typeof global.applyLibraryCharacter === 'function') {
                global.applyLibraryCharacter(p);
                toast('Character selected');
              }
              setOpen(false);
            } catch (err) {
              toast(err.message || 'Could not apply character');
            }
            return;
          }
        });
        el.addEventListener('dblclick', () => {
          const id = el.dataset.id;
          if (id && global.CharProfile && typeof CharProfile.open === 'function') {
            if (cache.characters) {
              CharProfile.setChars(cache.characters.map(c => ({
                id: c.id,
                name: c.name,
                primary_image_url: c.url || c.primary_image_url,
                images: c.images || [],
                spin_video_url: c.spin_video_url,
                gender: c.gender,
                prompt: c.prompt,
              })), true);
            }
            CharProfile.open(Number(id) || id);
          }
        });
      }
    });

    // Click photo → Studio image reference (or any applyLibraryImage host)
    body.querySelectorAll('.lib-item[data-kind="photo"]').forEach(el => {
      el.addEventListener('click', async (e) => {
        if (pickMode) return;
        if (typeof global.applyLibraryImage !== 'function') return;
        e.preventDefault();
        try {
          await global.applyLibraryImage(payloadFromEl(el));
          toast('Photo set as reference');
          setOpen(false);
        } catch (err) {
          toast(err.message || 'Could not apply photo');
        }
      });
    });

    // Click video → extend source on Studio / pages with applyLibraryExtend or applyLibraryVideo
    body.querySelectorAll('.lib-item[data-kind="video"]').forEach(el => {
      el.addEventListener('click', async (e) => {
        if (pickMode) return;
        const fn = global.applyLibraryExtend || global.applyLibraryVideo;
        if (typeof fn !== 'function') return;
        e.preventDefault();
        try {
          await fn(payloadFromEl(el));
          toast('Video ready to extend');
          setOpen(false);
        } catch (err) {
          toast(err.message || 'Could not apply video');
        }
      });
    });

    // Click background → Arena upload bg, or Studio photo reference
    body.querySelectorAll('.lib-item[data-kind="background"]').forEach(el => {
      el.addEventListener('click', async (e) => {
        if (pickMode) return;
        e.preventDefault();
        try {
          const p = payloadFromEl(el);
          if (typeof global.applyLibraryBackground === 'function') {
            await global.applyLibraryBackground(p);
            toast('Background applied');
          } else if (typeof global.applyLibraryImage === 'function') {
            await global.applyLibraryImage(p);
            toast('Background set as photo reference');
          } else {
            return;
          }
          setOpen(false);
        } catch (err) {
          toast(err.message || 'Could not apply background');
        }
      });
    });
    if (pickMode) updatePickChrome();
  }

  /** Wire a drop zone to accept library drags. */
  function registerDropZone(el, opts) {
    if (!el) return;
    const cfg = opts || {};
    el.classList.add('lib-drop-zone');

    el.addEventListener('dragover', (e) => {
      if (![...e.dataTransfer.types].includes(MIME) &&
          ![...e.dataTransfer.types].includes('text/uri-list') &&
          ![...e.dataTransfer.types].includes('text/plain')) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = 'copy';
      el.classList.add('lib-drop-hover');
    });
    el.addEventListener('dragleave', () => el.classList.remove('lib-drop-hover'));
    el.addEventListener('drop', async (e) => {
      el.classList.remove('lib-drop-hover');
      let p = null;
      try {
        const raw = e.dataTransfer.getData(MIME);
        if (raw) p = JSON.parse(raw);
      } catch (_e) { /* ignore */ }
      if (!p) {
        const url = e.dataTransfer.getData('text/uri-list') || e.dataTransfer.getData('text/plain');
        if (url && /^https?:\/\//i.test(url.trim())) {
          p = { kind: 'image', url: url.trim(), name: 'Dropped media' };
        }
      }
      if (!p) return;
      e.preventDefault();
      e.stopPropagation();

      // Kind filter
      const accept = cfg.accept; // 'character' | 'image' | 'video' | 'background' | array
      if (accept) {
        const list = Array.isArray(accept) ? accept : [accept];
        const k = p.kind;
        const ok = list.some(a =>
          a === k ||
          (a === 'image' && (k === 'photo' || k === 'background' || k === 'image')) ||
          (a === 'background' && (k === 'background' || k === 'photo' || k === 'image')) ||
          (a === 'video' && k === 'video') ||
          (a === 'character' && k === 'character')
        );
        if (!ok) {
          toast('That item does not drop here');
          return;
        }
      }

      if (typeof cfg.onDrop === 'function') {
        try {
          await cfg.onDrop(p, e);
          toast('Added from your library');
        } catch (err) {
          toast(err.message || 'Drop failed');
        }
      }

      // Global custom event for page-level listeners
      document.dispatchEvent(new CustomEvent('percfect-library-drop', {
        detail: { payload: p, zone: el, originalEvent: e },
      }));
    });
  }

  function init() {
    const fab = $('user-lib-fab');
    const close = $('user-lib-close');
    const scrim = $('user-lib-scrim');
    const refresh = $('user-lib-refresh');
    if (!fab) return; // not logged in / partial missing

    fab.addEventListener('click', () => {
      // FAB opens normal library (exit pick mode if active)
      if (pickMode) clearPickUi(true);
      toggle();
    });
    if (close) close.addEventListener('click', () => setOpen(false));
    if (scrim) scrim.addEventListener('click', () => setOpen(false));
    if (refresh) refresh.addEventListener('click', () => { cache = null; loadLibrary(); });

    const pickDone = $('lib-pick-done');
    const pickCancel = $('lib-pick-cancel');
    if (pickDone) pickDone.addEventListener('click', finishPick);
    if (pickCancel) pickCancel.addEventListener('click', cancelPick);

    document.querySelectorAll('.lib-tab').forEach(el => {
      el.addEventListener('click', () => setTab(el.dataset.tab));
    });

    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && open) setOpen(false);
    });

    // Auto-register common drop zones when present
    autoWirePageZones();
  }

  function autoWirePageZones() {
    // Studio photo reference (character / photo / background)
    registerDropZone($('img-drop-zone'), {
      accept: ['image', 'photo', 'background', 'character'],
      onDrop: async (p) => {
        if (typeof global.applyLibraryImage === 'function') {
          await global.applyLibraryImage(p);
          return;
        }
        const urlField = document.getElementById('img-image-url') || document.getElementById('img-url');
        if (urlField && p.url) {
          urlField.value = p.url;
          urlField.dispatchEvent(new Event('change', { bubbles: true }));
        }
      },
    });

    // Studio video “animate an image” start frame
    registerDropZone($('drop-zone'), {
      accept: ['image', 'photo', 'character', 'background'],
      onDrop: async (p) => {
        if (typeof global.applyLibraryVideoImage === 'function') {
          await global.applyLibraryVideoImage(p);
          return;
        }
        if (typeof global.applyLibraryImage === 'function') {
          await global.applyLibraryImage(p);
          return;
        }
      },
    });

    // Studio / any page: video extend source
    registerDropZone($('extend-drop-zone') || document.querySelector('[data-lib-drop="video"]'), {
      accept: ['video', 'character'],
      onDrop: async (p) => {
        if (typeof global.applyLibraryExtend === 'function') {
          await global.applyLibraryExtend(p);
          return;
        }
        if (typeof global.applyLibraryVideo === 'function') {
          await global.applyLibraryVideo(p);
          return;
        }
        const url = (p.kind === 'character' ? (p.spin || '') : '') || p.url;
        const urlField = document.getElementById('extend-video-url') || document.getElementById('vid-url');
        if (urlField && url) {
          urlField.value = url;
          urlField.dispatchEvent(new Event('change', { bubbles: true }));
        }
      },
    });

    registerDropZone($('vid-upload-zone'), {
      accept: ['video', 'character'],
      onDrop: async (p) => {
        if (typeof global.applyLibraryVideo === 'function') {
          await global.applyLibraryVideo(p);
          return;
        }
        const urlField = document.getElementById('vid-url');
        if (urlField && p.url) {
          urlField.value = p.spin || p.url;
          urlField.dispatchEvent(new Event('change', { bubbles: true }));
        }
      },
    });

    // Arena background
    registerDropZone($('bg-upload-wrap') || document.querySelector('[data-lib-drop="background"]'), {
      accept: ['background', 'image', 'photo'],
      onDrop: async (p) => {
        if (typeof global.applyLibraryBackground === 'function') {
          await global.applyLibraryBackground(p);
          return;
        }
        // Default: fetch as file into #bg-file
        if (!p.url) return;
        const res = await fetch(p.url);
        const blob = await res.blob();
        const file = new File([blob], 'library-bg.jpg', { type: blob.type || 'image/jpeg' });
        if (typeof global.bgFile !== 'undefined') {
          // arena uses let bgFile
        }
        const input = document.getElementById('bg-file');
        if (input) {
          const dt = new DataTransfer();
          dt.items.add(file);
          input.files = dt.files;
          input.dispatchEvent(new Event('change', { bubbles: true }));
        }
        if (typeof global.setBgMode === 'function') global.setBgMode('upload');
        if (typeof global.bgFilePicked === 'function') global.bgFilePicked(input);
        // Arena: set bgFile global if present
        try {
          if (typeof bgFile !== 'undefined') {
            // eslint-disable-next-line no-global-assign
            window.bgFile = file;
          }
        } catch (_e) { /* ignore */ }
        const n = document.getElementById('bg-file-name');
        if (n) { n.textContent = '✓ ' + (p.name || 'Library background'); n.style.display = 'block'; }
      },
    });

    // Motion upload zone
    registerDropZone($('motion-upload-zone') || document.querySelector('[data-lib-drop="motion"]'), {
      accept: ['video', 'character'],
      onDrop: async (p) => {
        if (typeof global.applyLibraryMotion === 'function') {
          await global.applyLibraryMotion(p);
          return;
        }
        // Character spin → use as reference video if available
        const url = p.spin || (p.kind === 'video' ? p.url : '');
        if (!url) {
          toast('Drop a video or a character with 360° spin');
          return;
        }
        const res = await fetch(url);
        const blob = await res.blob();
        const file = new File([blob], 'library-motion.mp4', { type: blob.type || 'video/mp4' });
        const input = document.getElementById('motion-video-input');
        if (input) {
          const dt = new DataTransfer();
          dt.items.add(file);
          input.files = dt.files;
          input.dispatchEvent(new Event('change', { bubbles: true }));
        }
        if (typeof global.analyzeUploadedVideo === 'function') {
          await global.analyzeUploadedVideo(file);
        }
      },
    });

    // Character builder upload
    registerDropZone(document.querySelector('[data-lib-drop="character-ref"]') || $('upload-zone'), {
      accept: ['character', 'image', 'photo'],
      onDrop: async (p) => {
        if (typeof global.applyLibraryCharacterRef === 'function') {
          await global.applyLibraryCharacterRef(p);
          return;
        }
        if (!p.url) return;
        const res = await fetch(p.url);
        const blob = await res.blob();
        const file = new File([blob], 'library-ref.jpg', { type: blob.type || 'image/jpeg' });
        if (typeof global.loadFile === 'function') global.loadFile(file);
      },
    });
  }

  global.PercfectLibrary = {
    open: () => setOpen(true),
    close: () => setOpen(false),
    toggle,
    reload: () => { cache = null; return loadLibrary(); },
    registerDropZone,
    openCharacterPicker,
    isPickMode: () => !!pickMode,
    MIME,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(window);
