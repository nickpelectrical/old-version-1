// v5-api-fix
/**
 * Vanessa — admin-only floating companion.
 * Chat → briefs Sal (coding agent) via [PASS_TO_SAL] on the server.
 * Only loaded when the server injects #vanessa-root (is_admin).
 */
(function () {
  "use strict";

  const root = document.getElementById("vanessa-root");
  if (!root) return;

  const panel = document.getElementById("vanessa-panel");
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

  const history = [];
  const CHAT_URL = "/studios/support/chat";
  const PAGE_CTX =
    "Current page URL: " +
    (window.location.pathname + window.location.search) +
    "\nPage title: " +
    (document.title || "");

  /** Base text in the box before this listen session (so interim doesn't wipe typed words). */
  let sttBase = "";
  let stt = null;
  /** data:image/jpeg;base64,... attached to next Send */
  let pendingShot = null;

  function appendMsg(role, text) {
    if (!log) return;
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

  function setupSpeech() {
    if (!micBtn || !window.PercfectSTT) {
      if (micBtn) {
        micBtn.disabled = true;
        micBtn.title = "Speech not available — load speech_to_text.js";
      }
      return;
    }
    if (!PercfectSTT.supported) {
      micBtn.disabled = true;
      micBtn.title = "Speech-to-text not supported here — use Chrome/Edge or type";
      return;
    }
    stt = PercfectSTT.create({
      continuous: false, // one utterance per tap — more reliable than continuous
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

  try {
    if (localStorage.getItem("vanessa_open") === "1") setOpen(true);
  } catch (e) {}

  setupSpeech();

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

  /**
   * Snapshot the current page (DOM) via html2canvas — no OS screen picker.
   * Hides Vanessa UI so she doesn't photograph herself.
   */
  async function capturePageSnapshot() {
    if (typeof html2canvas !== "function") {
      throw new Error("Snapshot library failed to load — refresh and try again.");
    }
    setErr("");
    if (shotBtn) {
      shotBtn.disabled = true;
      shotBtn.classList.add("busy");
      shotBtn.title = "Capturing…";
    }
    const wasOpen = root.classList.contains("open");
    // Hide chrome so the shot is the real page
    root.style.visibility = "hidden";
    try {
      // next frame so hide applies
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
      // compress: prefer width ≤ 1280
      let out = canvas;
      if (canvas.width > 1280) {
        const ratio = 1280 / canvas.width;
        const c2 = document.createElement("canvas");
        c2.width = 1280;
        c2.height = Math.max(1, Math.round(canvas.height * ratio));
        const ctx = c2.getContext("2d");
        ctx.drawImage(canvas, 0, 0, c2.width, c2.height);
        out = c2;
      }
      let quality = 0.72;
      let dataUrl = out.toDataURL("image/jpeg", quality);
      // keep under ~700KB data URL for JSON body comfort
      while (dataUrl.length > 700000 && quality > 0.4) {
        quality -= 0.08;
        dataUrl = out.toDataURL("image/jpeg", quality);
      }
      if (dataUrl.length > 900000) {
        throw new Error("Snapshot still too large — scroll to a simpler view and try again.");
      }
      setShot(dataUrl);
      appendMsg("sys", "Page snapshot attached (" + Math.round(dataUrl.length / 1024) + " KB). Add a note and Send.");
    } finally {
      root.style.visibility = "";
      if (shotBtn) {
        shotBtn.disabled = false;
        shotBtn.classList.remove("busy");
        shotBtn.title = "Snapshot this page";
      }
      if (wasOpen) setOpen(true);
    }
  }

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
    history.push({ role: "user", content: displayText });
    if (input) input.value = "";
    sttBase = "";
    if (sendBtn) {
      sendBtn.disabled = true;
      sendBtn.textContent = "…";
    }

    // Always attach page context so Vanessa can brief Sal about THIS screen
    const messageForApi =
      displayText +
      "\n\n---\n[Page context for Vanessa / Sal]\n" +
      PAGE_CTX +
      (shot ? "\n[SNAPSHOT attached — use as ground truth for UI]" : "") +
      "\nIf Nick wants a UI/code change on this page, emit [PASS_TO_SAL] with a precise brief.";

    const payload = {
      agent: "vanessa",
      message: messageForApi,
      history: history.slice(-12),
    };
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
      const data = await res.json().catch(function () { return {}; });
      if (!res.ok) {
        var detail = data.error || data.message || ("HTTP " + res.status);
        if (res.status === 403) {
          detail = "Admin only — log in with your admin account (is_admin), then hard-refresh.";
        } else if (res.status === 503 || /not configured/i.test(String(detail))) {
          detail = "Vanessa's API key/model isn't configured on the server yet.";
        }
        throw new Error(detail);
      }
      const reply = data.reply || "…";
      appendMsg("bot", reply);
      history.push({ role: "assistant", content: reply });
      clearShot();

      if (data.passed_to_sal) {
        if (data.build_queued && data.build_task) {
          appendMsg(
            "sys",
            "Passed to Sal · fixer queued · id " + (data.build_task.id || "?")
          );
        } else if (data.sal_reply) {
          appendMsg("sys", "Passed to Sal — check Support inbox / Sal panel if open.");
        } else {
          appendMsg("sys", "Passed to Sal.");
        }
      }
    } catch (ex) {
      var msg = ex.message || "Network error";
      setErr(msg);
      appendMsg(
        "bot",
        "Couldn't complete that: " + msg + "\n\nTip: type instead of mic if speech fails. Snapshot is optional."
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
