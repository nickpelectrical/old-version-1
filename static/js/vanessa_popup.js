// v6 — Vanessa + Mira; Fast/Smart switch for Vanessa only
/**
 * Admin floating companions.
 * - Vanessa: talk/relay + Fast|Smart model switch
 * - Mira: product/ops co-pilot (strong model)
 * Ashley & Sal remain on /studios/support only.
 */
(function () {
  "use strict";

  const root = document.getElementById("vanessa-root");
  if (!root) return;

  const fab = document.getElementById("vanessa-fab");
  const closeBtn = document.getElementById("vanessa-close");
  const log = document.getElementById("vanessa-log");
  const form = document.getElementById("vanessa-form");
  const input = document.getElementById("vanessa-input");
  const sendBtn = document.getElementById("vanessa-send");
  const micBtn = document.getElementById("vanessa-mic");
  const shotBtn = document.getElementById("vanessa-shot");
  const shotPreview = document.getElementById("vanessa-shot-preview");
  const shotImg = document.getElementById("vanessa-shot-img");
  const shotClear = document.getElementById("vanessa-shot-clear");
  const errEl = document.getElementById("vanessa-err");
  const titleEl = document.getElementById("vanessa-title");
  const subEl = document.getElementById("vanessa-sub");
  const tierRow = document.getElementById("vanessa-tier-row");
  const miraNote = document.getElementById("mira-tier-note");

  const CHAT_URL = "/studios/support/chat";
  const PAGE_CTX =
    "Current page URL: " +
    (window.location.pathname + window.location.search) +
    "\nPage title: " +
    (document.title || "");

  let agent = "vanessa"; // vanessa | mira
  let modelTier = "fast"; // Vanessa only
  const histories = { vanessa: [], mira: [] };
  let sttBase = "";
  let stt = null;
  let pendingShot = null;

  try {
    const savedAgent = localStorage.getItem("admin_companion_agent");
    if (savedAgent === "mira" || savedAgent === "vanessa") agent = savedAgent;
    const savedTier = localStorage.getItem("vanessa_model_tier");
    if (savedTier === "fast" || savedTier === "smart") modelTier = savedTier;
  } catch (e) {}

  function appendMsg(role, text, forAgent) {
    if (!log) return;
    if (forAgent && forAgent !== agent) return;
    const div = document.createElement("div");
    div.className = "v-msg " + (role === "user" ? "user" : role === "sys" ? "sys" : "bot");
    div.textContent = text;
    log.appendChild(div);
    log.scrollTop = log.scrollHeight;
  }

  function setErr(msg) {
    if (!errEl) return;
    if (!msg) {
      errEl.style.display = "none";
      errEl.textContent = "";
      return;
    }
    errEl.textContent = msg;
    errEl.style.display = "block";
  }

  function setMicUi(listening) {
    if (!micBtn) return;
    micBtn.classList.toggle("listening", !!listening);
    micBtn.setAttribute("aria-pressed", listening ? "true" : "false");
    micBtn.title = listening ? "Stop listening" : "Speech to text";
  }

  function updateChrome() {
    document.querySelectorAll(".v-tab").forEach(function (btn) {
      const on = btn.getAttribute("data-agent") === agent;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-selected", on ? "true" : "false");
    });
    document.querySelectorAll(".v-tier").forEach(function (btn) {
      btn.classList.toggle("active", btn.getAttribute("data-tier") === modelTier);
    });
    if (tierRow) tierRow.hidden = agent !== "vanessa";
    if (miraNote) miraNote.hidden = agent !== "mira";

    if (titleEl) {
      titleEl.innerHTML =
        agent === "mira"
          ? 'Mira <span>· you only</span>'
          : 'Vanessa <span>· you only</span>';
    }
    if (subEl) {
      subEl.textContent =
        agent === "mira"
          ? "Product/ops co-pilot · briefs Sal · Ashley & Sal on Support only"
          : "Talk / snapshot · Fast or Smart model · Ashley & Sal on Support only";
    }
    if (input) {
      input.placeholder =
        agent === "mira"
          ? "Describe the product change for Sal…"
          : modelTier === "smart"
            ? "Smart mode — harder asks…"
            : "Fast mode — talk & relay…";
    }
    if (fab) fab.textContent = agent === "mira" ? "M" : "V";

    // seed messages visibility
    log.querySelectorAll("[data-seed]").forEach(function (el) {
      el.hidden = el.getAttribute("data-seed") !== agent;
    });
  }

  function setupSpeech() {
    if (!micBtn || !window.PercfectSTT) {
      if (micBtn) {
        micBtn.disabled = true;
        micBtn.title = "Speech not available";
      }
      return;
    }
    if (!PercfectSTT.supported) {
      micBtn.disabled = true;
      micBtn.title = "Speech-to-text not supported — use Chrome/Edge or type";
      return;
    }
    stt = PercfectSTT.create({
      continuous: false,
      interimResults: true,
      lang: "en-US",
      onStart: function () {
        setMicUi(true);
        setErr("");
        sttBase = (input && input.value) || "";
        if (sttBase && !/\s$/.test(sttBase)) sttBase += " ";
      },
      onEnd: function () {
        setMicUi(false);
      },
      onError: function (msg) {
        setMicUi(false);
        setErr(msg);
      },
      onText: function (parts) {
        if (!input) return;
        const fin = parts.final || "";
        const mid = parts.interim || "";
        if (fin) {
          sttBase = (sttBase + fin).replace(/\s+/g, " ");
          if (sttBase && !/\s$/.test(sttBase)) sttBase += " ";
          input.value = sttBase.trimStart();
        } else if (mid) {
          input.value = (sttBase + mid).trimStart();
        }
      },
    });
    micBtn.addEventListener("click", function (e) {
      e.preventDefault();
      if (!stt) return;
      stt.toggle();
    });
  }

  function setOpen(open) {
    root.classList.toggle("open", !!open);
    try {
      localStorage.setItem("vanessa_open", open ? "1" : "0");
    } catch (e) {}
    if (open && input) setTimeout(function () { input.focus(); }, 50);
    if (!open && stt && stt.listening) stt.stop();
  }

  function clearShot() {
    pendingShot = null;
    if (shotPreview) shotPreview.hidden = true;
    if (shotImg) shotImg.removeAttribute("src");
  }

  function setShot(dataUrl) {
    pendingShot = dataUrl || null;
    if (!pendingShot) {
      clearShot();
      return;
    }
    if (shotImg) shotImg.src = pendingShot;
    if (shotPreview) shotPreview.hidden = false;
  }

  async function capturePageSnapshot() {
    if (typeof html2canvas !== "function") {
      throw new Error("Snapshot library failed to load — refresh and try again.");
    }
    setErr("");
    if (shotBtn) {
      shotBtn.disabled = true;
      shotBtn.classList.add("busy");
    }
    const wasOpen = root.classList.contains("open");
    root.style.visibility = "hidden";
    try {
      await new Promise(function (r) {
        requestAnimationFrame(function () {
          requestAnimationFrame(r);
        });
      });
      const canvas = await html2canvas(document.documentElement, {
        scale: Math.min(1, 1200 / Math.max(document.documentElement.scrollWidth || 1200, 1)),
        useCORS: true,
        allowTaint: true,
        logging: false,
        backgroundColor: "#0a0a12",
        windowWidth: document.documentElement.scrollWidth,
        windowHeight: Math.min(document.documentElement.scrollHeight, 4000),
      });
      let out = canvas;
      if (canvas.width > 1280) {
        const ratio = 1280 / canvas.width;
        const c2 = document.createElement("canvas");
        c2.width = 1280;
        c2.height = Math.max(1, Math.round(canvas.height * ratio));
        c2.getContext("2d").drawImage(canvas, 0, 0, c2.width, c2.height);
        out = c2;
      }
      let quality = 0.72;
      let dataUrl = out.toDataURL("image/jpeg", quality);
      while (dataUrl.length > 700000 && quality > 0.4) {
        quality -= 0.08;
        dataUrl = out.toDataURL("image/jpeg", quality);
      }
      if (dataUrl.length > 900000) {
        throw new Error("Snapshot still too large — try a simpler view.");
      }
      setShot(dataUrl);
      appendMsg("sys", "Page snapshot attached (" + Math.round(dataUrl.length / 1024) + " KB).");
    } finally {
      root.style.visibility = "";
      if (shotBtn) {
        shotBtn.disabled = false;
        shotBtn.classList.remove("busy");
      }
      if (wasOpen) setOpen(true);
    }
  }

  if (fab) {
    fab.addEventListener("click", function () {
      setOpen(!root.classList.contains("open"));
    });
  }
  if (closeBtn) {
    closeBtn.addEventListener("click", function () {
      setOpen(false);
    });
  }

  document.querySelectorAll(".v-tab").forEach(function (btn) {
    btn.addEventListener("click", function () {
      agent = btn.getAttribute("data-agent") || "vanessa";
      try {
        localStorage.setItem("admin_companion_agent", agent);
      } catch (e) {}
      updateChrome();
    });
  });

  document.querySelectorAll(".v-tier").forEach(function (btn) {
    btn.addEventListener("click", function () {
      modelTier = btn.getAttribute("data-tier") || "fast";
      try {
        localStorage.setItem("vanessa_model_tier", modelTier);
      } catch (e) {}
      updateChrome();
      appendMsg(
        "sys",
        modelTier === "smart"
          ? "Vanessa model → Smart (stronger, costs more)"
          : "Vanessa model → Fast (cheaper, talk & relay)"
      );
    });
  });

  try {
    if (localStorage.getItem("vanessa_open") === "1") setOpen(true);
  } catch (e) {}

  setupSpeech();
  updateChrome();

  if (shotBtn) {
    shotBtn.addEventListener("click", function (e) {
      e.preventDefault();
      capturePageSnapshot().catch(function (ex) {
        setErr(ex.message || "Snapshot failed");
      });
    });
  }
  if (shotClear) {
    shotClear.addEventListener("click", function (e) {
      e.preventDefault();
      clearShot();
    });
  }

  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      send();
    });
  }
  if (input) {
    input.addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        send();
      }
    });
  }

  async function send() {
    setErr("");
    if (stt && stt.listening) stt.stop();
    const text = (input && input.value || "").trim();
    const shot = pendingShot;
    if (!text && !shot) return;

    const displayText = text || "(page snapshot — see attached image)";
    appendMsg("user", displayText + (shot ? "  [+snapshot]" : ""));
    histories[agent].push({ role: "user", content: displayText });
    if (input) input.value = "";
    sttBase = "";
    if (sendBtn) {
      sendBtn.disabled = true;
      sendBtn.textContent = "…";
    }

    const who = agent === "mira" ? "Mira" : "Vanessa";
    const messageForApi =
      displayText +
      "\n\n---\n[Page context for " +
      who +
      " / Sal]\n" +
      PAGE_CTX +
      (shot ? "\n[SNAPSHOT attached — use as ground truth for UI]" : "") +
      "\nIf Nick wants a UI/code change on this page, emit [PASS_TO_SAL] with a precise brief." +
      "\nNote: Ashley (customers) and Sal (coding UI) live on the Support page only.";

    const payload = {
      agent: agent,
      message: messageForApi,
      history: histories[agent].slice(-12),
    };
    // Model switch only applies to Vanessa
    if (agent === "vanessa") {
      payload.model_tier = modelTier;
    }
    if (shot) payload.image = shot;

    try {
      const res = await fetch(CHAT_URL, {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify(payload),
      });
      const data = await res.json().catch(function () {
        return {};
      });
      if (!res.ok) {
        var detail = data.error || data.message || "HTTP " + res.status;
        if (res.status === 403) {
          detail = "Admin only — log in with your admin account, then hard-refresh.";
        } else if (res.status === 503 || /not configured/i.test(String(detail))) {
          detail = "Companion API key/model not configured on the server.";
        }
        throw new Error(detail);
      }
      const reply = data.reply || "…";
      appendMsg("bot", reply);
      histories[agent].push({ role: "assistant", content: reply });
      clearShot();

      if (data.model || data.model_tier_label) {
        appendMsg(
          "sys",
          "model: " +
            (data.model || "?") +
            (data.model_tier_label ? " · " + data.model_tier_label : "")
        );
      }

      if (data.passed_to_sal) {
        if (data.build_queued && data.build_task) {
          appendMsg(
            "sys",
            "Passed to Sal · fixer queued · id " + (data.build_task.id || "?")
          );
        } else if (data.sal_reply) {
          appendMsg("sys", "Passed to Sal — open Support page for Sal panel/inbox.");
        } else {
          appendMsg("sys", "Passed to Sal.");
        }
      }
    } catch (ex) {
      var msg = ex.message || "Network error";
      setErr(msg);
      appendMsg(
        "bot",
        "Couldn't complete that: " +
          msg +
          "\n\nTip: type if mic fails. Snapshot optional. Ashley/Sal are on /studios/support."
      );
    } finally {
      if (sendBtn) {
        sendBtn.disabled = false;
        sendBtn.textContent = "Send";
      }
      if (input) input.focus();
    }
  }
})();
