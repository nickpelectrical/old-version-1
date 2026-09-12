/* Percfect Posts — page shell + composer (build-order steps 1–3).
 * Real API posting/scheduling (step 5) and the Chrome extension (step 4)
 * plug into the same /api/percfectposts/mark endpoint used here for manual posts.
 */
(function () {
  "use strict";

  // ── Per-network config (spec section 6) ──────────────────────────
  // composeUrl: where "Post" opens when no API key is on file yet.
  // tier: strong | review | manual — matches the honest API list (spec section 7).
  var NETWORKS = [
    { key: "x", label: "X", chip: "X", composeUrl: "https://x.com/compose/post", tier: "strong" },
    { key: "instagram", label: "Instagram", chip: "IG", composeUrl: "https://www.instagram.com/", tier: "review" },
    { key: "facebook", label: "Facebook Page", chip: "FB", composeUrl: "https://www.facebook.com/", tier: "strong" },
    { key: "tiktok", label: "TikTok", chip: "TT", composeUrl: "https://www.tiktok.com/upload", tier: "review" },
    { key: "linkedin", label: "LinkedIn", chip: "LI", composeUrl: "https://www.linkedin.com/feed/?shareActive=true", tier: "review" },
    { key: "youtube", label: "YouTube", chip: "YT", composeUrl: "https://studio.youtube.com/", tier: "strong" },
    { key: "threads", label: "Threads", chip: "TH", composeUrl: "https://www.threads.net/", tier: "review" },
    { key: "pinterest", label: "Pinterest", chip: "PT", composeUrl: "https://www.pinterest.com/pin-builder/", tier: "review" },
    { key: "deviantart", label: "DeviantArt", chip: "DA", composeUrl: "https://www.deviantart.com/submit", tier: "review" },
    { key: "discord", label: "Discord", chip: "DC", composeUrl: "https://discord.com/channels/@me", tier: "strong" },
    { key: "patreon", label: "Patreon", chip: "PA", composeUrl: "https://www.patreon.com/posts/new", tier: "manual" },
    { key: "telegram", label: "Telegram", chip: "TG", composeUrl: "https://web.telegram.org/", tier: "strong" }
  ];

  var AI_PROVIDERS = [
    { key: "grok", label: "Grok (xAI)", allowPlatform: true },
    { key: "gemini", label: "Gemini", allowPlatform: false },
    { key: "claude", label: "Claude", allowPlatform: false },
    { key: "openai", label: "OpenAI", allowPlatform: false }
  ];

  var state = {
    items: [],          // flattened library: characters + photos + videos + backgrounds
    filter: "all",
    selected: null,      // the chosen item
    history: {},         // file_id -> [{network,status,method,url,posted_at}]
    onNetworks: {},      // network key -> bool
    aiKeys: []           // [{provider, enabled, has_key, use_platform_key, last_test_ok}]
  };

  function el(tag, cls, html) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (html !== undefined) e.innerHTML = html;
    return e;
  }

  // ── Load library (same data as Gallery — no second photo pile) ──
  function loadLibrary() {
    return fetch("/api/my-library", { credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (data) {
        var items = [];
        (data.characters || []).forEach(function (c) {
          items.push({ id: String(c.id), kind: "character", url: c.url || c.primary_image_url, name: c.name, created_at: c.created_at });
        });
        (data.photos || []).forEach(function (p) {
          items.push({ id: String(p.id), kind: "photo", url: p.url, name: p.name, created_at: p.created_at });
        });
        (data.videos || []).forEach(function (v) {
          items.push({ id: String(v.id), kind: "video", url: v.url, thumb: v.thumb, name: v.name, created_at: v.created_at });
        });
        (data.backgrounds || []).forEach(function (b) {
          items.push({ id: String(b.id), kind: "background", url: b.url, name: b.name, created_at: b.created_at });
        });
        state.items = items;
      })
      .catch(function () {
        state.items = [];
      });
  }

  function loadHistory() {
    return fetch("/api/percfectposts/history", { credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (data) { state.history = data || {}; })
      .catch(function () { state.history = {}; });
  }

  function loadAiKeys() {
    return fetch("/api/percfectposts/ai-keys", { credentials: "same-origin" })
      .then(function (r) { return r.json(); })
      .then(function (data) { state.aiKeys = data || []; })
      .catch(function () { state.aiKeys = []; });
  }

  function saveAiKey(provider, patch) {
    return fetch("/api/percfectposts/ai-keys", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ provider: provider }, patch))
    }).then(function (r) { return r.json(); });
  }

  function renderAiRows() {
    var wrap = document.getElementById("posts-ai-rows");
    wrap.innerHTML = "";
    AI_PROVIDERS.forEach(function (p) {
      var status = state.aiKeys.find(function (a) { return a.provider === p.key; }) || {};
      var row = el("div", "posts-ai-row");

      var label = el("label");
      var enableCb = el("input");
      enableCb.type = "checkbox";
      enableCb.checked = !!status.enabled;
      label.appendChild(enableCb);
      label.appendChild(document.createTextNode(p.label));
      row.appendChild(label);

      var keyInput = el("input");
      keyInput.type = "password";
      keyInput.placeholder = status.has_key ? "•••••••• (saved)" : "Paste API key";
      row.appendChild(keyInput);

      var connectBtn = null;
      if (p.allowPlatform) {
        connectBtn = el("button", "btn-outline-accent", "Connect");
        connectBtn.type = "button";
        connectBtn.title = "Use the platform's own xAI key — no key needed from you";
        connectBtn.addEventListener("click", function () {
          saveAiKey(p.key, { enabled: true, use_platform_key: true }).then(function () {
            return loadAiKeys();
          }).then(function () {
            renderAiRows();
            updateWandEnabled();
          });
        });
        row.appendChild(connectBtn);
      }

      var saveBtn = el("button", "btn-outline-accent", "Save");
      saveBtn.type = "button";
      saveBtn.addEventListener("click", function () {
        var patch = { enabled: enableCb.checked };
        if (keyInput.value.trim()) patch.api_key = keyInput.value.trim();
        saveAiKey(p.key, patch).then(function () {
          return loadAiKeys();
        }).then(function () {
          renderAiRows();
          updateWandEnabled();
        });
      });
      row.appendChild(saveBtn);

      var testBtn = el("button", "btn-outline-accent", "Test");
      testBtn.type = "button";
      var statusSpan = el("span", "posts-ai-status", status.last_test_ok === true ? "✓" : status.last_test_ok === false ? "✕" : "");
      statusSpan.classList.toggle("ok", status.last_test_ok === true);
      statusSpan.classList.toggle("bad", status.last_test_ok === false);
      testBtn.addEventListener("click", function () {
        testBtn.disabled = true;
        fetch("/api/percfectposts/ai-keys/test", {
          method: "POST", credentials: "same-origin",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ provider: p.key })
        }).then(function (r) { return r.json(); }).then(function (res) {
          statusSpan.textContent = res.ok ? "✓" : "✕";
          statusSpan.classList.toggle("ok", !!res.ok);
          statusSpan.classList.toggle("bad", !res.ok);
          testBtn.disabled = false;
        }).catch(function () { testBtn.disabled = false; });
      });
      row.appendChild(testBtn);
      row.appendChild(statusSpan);

      wrap.appendChild(row);
    });
  }

  function updateWandEnabled() {
    var anyReady = state.aiKeys.some(function (a) { return a.enabled && a.has_key; });
    var btn = document.getElementById("posts-wand-btn");
    var hint = document.getElementById("posts-wand-hint");
    btn.disabled = !anyReady;
    hint.style.display = anyReady ? "none" : "block";
  }

  // ── Library grid + chips ──────────────────────────────────────────
  function renderGrid() {
    var grid = document.getElementById("posts-lib-grid");
    grid.innerHTML = "";
    var items = state.items.filter(function (it) {
      return state.filter === "all" || it.kind === state.filter;
    });
    if (!items.length) {
      grid.appendChild(el("div", "posts-lib-empty", "Nothing here yet."));
      return;
    }
    items.forEach(function (it) {
      var tile = el("div", "posts-tile");
      tile.dataset.id = it.id;
      if (state.selected && state.selected.id === it.id) tile.classList.add("selected");

      if (it.kind === "video") {
        var v = el("video");
        v.src = it.url; v.muted = true; v.playsInline = true;
        tile.appendChild(v);
      } else {
        var img = el("img");
        img.src = it.thumb || it.url;
        img.alt = it.name || "";
        tile.appendChild(img);
      }

      var chipRow = el("div", "posts-tile-chips");
      (state.history[it.id] || []).forEach(function (h) {
        var net = NETWORKS.find(function (n) { return n.key === h.network; });
        var chip = el("span", "posts-chip status-" + h.status, net ? net.chip : h.network.slice(0, 2).toUpperCase());
        chipRow.appendChild(chip);
      });
      tile.appendChild(chipRow);

      tile.addEventListener("click", function () { selectItem(it); });
      grid.appendChild(tile);
    });
  }

  function selectItem(item) {
    state.selected = item;
    renderGrid();
    renderPreview();
  }

  function renderPreview() {
    var stage = document.getElementById("posts-preview-stage");
    var chipRow = document.getElementById("posts-preview-chips");
    var actions = document.getElementById("posts-preview-actions");
    stage.innerHTML = "";

    if (!state.selected) {
      stage.appendChild(el("p", "posts-preview-ph", "Select something from your library to start a post."));
      chipRow.textContent = "Not posted anywhere yet";
      actions.style.display = "none";
      return;
    }

    var it = state.selected;
    if (it.kind === "video") {
      var v = el("video");
      v.src = it.url; v.controls = true;
      stage.appendChild(v);
    } else {
      var img = el("img");
      img.src = it.url;
      img.alt = it.name || "";
      stage.appendChild(img);
    }

    var posted = (state.history[it.id] || []).filter(function (h) { return h.status === "posted"; });
    if (posted.length) {
      var names = posted.map(function (h) {
        var net = NETWORKS.find(function (n) { return n.key === h.network; });
        return net ? net.label : h.network;
      });
      chipRow.textContent = "Posted: " + names.join(", ");
    } else {
      chipRow.textContent = "Not posted anywhere yet";
    }

    actions.style.display = "flex";
    var genLink = it.kind === "video" ? "/studios/percfectvideos" : "/studios/percfectphotos";
    document.getElementById("posts-generate-link").href = genLink;
    document.getElementById("posts-edit-link").href = genLink;
    document.getElementById("posts-upscale-link").href = genLink;
  }

  // ── Network toggles ──────────────────────────────────────────────
  function renderToggles() {
    var wrap = document.getElementById("posts-network-toggles");
    wrap.innerHTML = "";
    NETWORKS.forEach(function (net) {
      var label = el("label", "posts-net-toggle");
      var cb = el("input");
      cb.type = "checkbox";
      cb.addEventListener("change", function () {
        state.onNetworks[net.key] = cb.checked;
        label.classList.toggle("on", cb.checked);
      });
      label.appendChild(cb);
      label.appendChild(document.createTextNode(net.label));
      wrap.appendChild(label);
    });
  }

  // ── Ready to post → build a per-network card for each toggled site ──
  function buildNetworkCards() {
    var wrap = document.getElementById("posts-network-cards");
    wrap.innerHTML = "";
    var description = document.getElementById("posts-description").value.trim();
    var tags = document.getElementById("posts-tags").value.trim();

    var activeKeys = Object.keys(state.onNetworks).filter(function (k) { return state.onNetworks[k]; });
    if (!activeKeys.length) {
      wrap.appendChild(el("p", "form-hint", "Toggle at least one network above, then hit Ready to post."));
      return;
    }
    if (!state.selected) {
      wrap.appendChild(el("p", "form-hint", "Pick a file from your library first."));
      return;
    }

    activeKeys.forEach(function (key) {
      var net = NETWORKS.find(function (n) { return n.key === key; });
      var card = el("div", "posts-net-card");

      var head = el("div", "posts-net-card-head");
      head.appendChild(el("strong", "", net.label));
      head.appendChild(el("span", "posts-net-card-tier", net.tier === "strong" ? "API ready" : net.tier === "review" ? "API after review" : "Manual"));
      card.appendChild(head);

      var bodyBox = el("textarea", "form-control");
      bodyBox.rows = 3;
      bodyBox.value = description;
      card.appendChild(bodyBox);

      var tagsBox = el("input", "form-control");
      tagsBox.type = "text";
      tagsBox.value = tags;
      card.appendChild(tagsBox);

      var actions = el("div", "posts-net-card-actions");

      var copyBtn = el("button", "btn-outline-accent", "Copy text");
      copyBtn.type = "button";
      copyBtn.addEventListener("click", function () {
        navigator.clipboard.writeText(bodyBox.value + (tagsBox.value ? "\n\n" + tagsBox.value : ""));
      });
      actions.appendChild(copyBtn);

      var postBtn = el("button", "btn-accent", "Post to " + net.label);
      postBtn.type = "button";
      postBtn.addEventListener("click", function () {
        window.open(net.composeUrl, "_blank", "noopener");
        // No official API wired yet (step 5) — open the create page + let
        // them paste, matching "How Post works: no key" from the deck.
      });
      actions.appendChild(postBtn);

      var pastedBtn = el("button", "btn-outline-accent", "Mark as pasted");
      pastedBtn.type = "button";
      pastedBtn.addEventListener("click", function () {
        markPosted(state.selected, net.key, "manual");
        pastedBtn.textContent = "✓ Marked posted";
        pastedBtn.disabled = true;
      });
      actions.appendChild(pastedBtn);

      card.appendChild(actions);
      wrap.appendChild(card);
    });
  }

  function markPosted(item, networkKey, method) {
    fetch("/api/percfectposts/mark", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        file_id: item.id,
        file_kind: item.kind,
        network: networkKey,
        status: "posted",
        method: method
      })
    })
      .then(function (r) { return r.json(); })
      .then(function () {
        if (!state.history[item.id]) state.history[item.id] = [];
        state.history[item.id] = state.history[item.id].filter(function (h) { return h.network !== networkKey; });
        state.history[item.id].push({ network: networkKey, status: "posted", method: method });
        renderGrid();
        renderPreview();
      })
      .catch(function () { /* chip just won't update — page still usable */ });
  }

  // ── Wire up ───────────────────────────────────────────────────────
  function init() {
    document.getElementById("posts-lib-tabs").addEventListener("click", function (e) {
      var btn = e.target.closest(".posts-lib-tab");
      if (!btn) return;
      document.querySelectorAll(".posts-lib-tab").forEach(function (b) { b.classList.remove("active"); });
      btn.classList.add("active");
      state.filter = btn.dataset.kind;
      renderGrid();
    });

    document.getElementById("posts-ready-btn").addEventListener("click", buildNetworkCards);

    document.getElementById("posts-wand-btn").addEventListener("click", function () {
      if (!state.selected) {
        alert("Pick something from your library first.");
        return;
      }
      var btn = document.getElementById("posts-wand-btn");
      btn.disabled = true;
      btn.textContent = "✨ Thinking…";
      fetch("/api/percfectposts/wand", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image_url: state.selected.url, hint: state.selected.name || "" })
      })
        .then(function (r) { return r.json(); })
        .then(function (res) {
          if (res.error) { alert(res.error); return; }
          document.getElementById("posts-description").value = res.description || "";
          document.getElementById("posts-tags").value = (res.tags || []).join(", ");
        })
        .catch(function () { alert("Wand request failed — try again."); })
        .finally(function () {
          btn.disabled = false;
          btn.textContent = "✨ Magic wand";
          updateWandEnabled();
        });
    });

    renderToggles();
    renderPreview();

    Promise.all([loadLibrary(), loadHistory(), loadAiKeys()]).then(function () {
      var loading = document.getElementById("posts-lib-loading");
      if (loading) loading.remove();
      renderGrid();
      renderAiRows();
      updateWandEnabled();
    });
  }

  document.addEventListener("DOMContentLoaded", init);
})();
