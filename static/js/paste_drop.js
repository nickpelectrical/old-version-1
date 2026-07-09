/**
 * PercfectPasteDrop — paste image/video files or URLs into drop zones.
 * Click a zone (or its URL field) to focus it, then Ctrl/Cmd+V.
 */
(function (global) {
  const zones = new Map();
  let activeId = null;
  let docBound = false;

  function isUrl(text) {
    const t = (text || '').trim();
    return /^https?:\/\//i.test(t);
  }

  function isTypingTarget(el) {
    if (!el) return false;
    const tag = el.tagName;
    if (tag === 'TEXTAREA' || el.isContentEditable) return true;
    if (tag === 'INPUT') {
      const type = (el.type || 'text').toLowerCase();
      return !['button', 'submit', 'checkbox', 'radio', 'file', 'range', 'color'].includes(type);
    }
    return false;
  }

  function pickClipboardFile(items, accept) {
    if (!items) return null;
    for (let i = 0; i < items.length; i++) {
      const item = items[i];
      if (item.kind !== 'file') continue;
      const file = item.getAsFile();
      if (!file) continue;
      if (accept === 'image' && file.type.startsWith('image/')) return file;
      if (accept === 'video') {
        if (file.type.startsWith('video/') || /\.(mp4|mov|webm|mkv)$/i.test(file.name)) return file;
        continue;
      }
      return file;
    }
    return null;
  }

  function fileOk(file, accept) {
    if (!file) return false;
    if (accept === 'image') return file.type.startsWith('image/');
    if (accept === 'video') return file.type.startsWith('video/') || /\.(mp4|mov|webm|mkv)$/i.test(file.name);
    return true;
  }

  function onPaste(e) {
    const cfg = activeId ? zones.get(activeId) : null;
    if (!cfg) return;

    const target = e.target;
    const urlInput = cfg.urlInputId ? document.getElementById(cfg.urlInputId) : null;
    const onUrlField = urlInput && (target === urlInput || urlInput.contains(target));

    if (isTypingTarget(target) && !onUrlField) return;

    const items = e.clipboardData && e.clipboardData.items;
    const file = pickClipboardFile(items, cfg.accept || 'image');
    if (file && fileOk(file, cfg.accept || 'image')) {
      e.preventDefault();
      if (cfg.onFile) cfg.onFile(file);
      return;
    }

    const text = (e.clipboardData && e.clipboardData.getData('text/plain')) || '';
    if (!isUrl(text)) return;

    if (cfg.accept === 'video' && !/\.(mp4|mov|webm|mkv)(\?|$)/i.test(text) && !text.includes('video')) {
      /* still allow any https URL — caller may fetch it */
    }

    e.preventDefault();
    if (urlInput) urlInput.value = text.trim();
    if (cfg.onUrl) cfg.onUrl(text.trim());
  }

  function ensureDocListener() {
    if (docBound) return;
    document.addEventListener('paste', onPaste);
    docBound = true;
  }

  function bind(opts) {
    const zone = typeof opts.zone === 'string' ? document.getElementById(opts.zone) : opts.zone;
    if (!zone) return { activate() {}, destroy() {} };

    const id = zone.id || ('paste-zone-' + zones.size);
    if (!zone.id) zone.id = id;

    const cfg = {
      accept: opts.accept || 'image',
      onFile: opts.onFile || null,
      onUrl: opts.onUrl || null,
      urlInputId: opts.urlInputId || null,
    };
    zones.set(id, cfg);
    ensureDocListener();

    const activate = () => { activeId = id; };
    zone.addEventListener('mousedown', activate);
    zone.addEventListener('focusin', activate);
    if (!zone.hasAttribute('tabindex')) zone.setAttribute('tabindex', '0');

    if (cfg.urlInputId) {
      const urlEl = document.getElementById(cfg.urlInputId);
      if (urlEl) {
        urlEl.addEventListener('focus', activate);
        urlEl.addEventListener('input', () => {
          const u = urlEl.value.trim();
          if (u && isUrl(u) && cfg.onUrl) cfg.onUrl(u);
        });
      }
    }

    return {
      activate,
      destroy() {
        zones.delete(id);
        if (activeId === id) activeId = null;
      },
    };
  }

  global.PercfectPasteDrop = { bind, isUrl };
})(typeof window !== 'undefined' ? window : globalThis);