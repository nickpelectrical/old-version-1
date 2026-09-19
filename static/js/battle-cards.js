/* Battle Cards page (Build Spec 2026-09-19). Picks come from the corner library (Cards tab);
   the server rolls the dice, rules, writes the story and pays out. This file only shows it. */
(function () {
  const CFG = window.BATTLE_CFG || {};
  const NEED = { human: 2, ai: 1, teams: 6 };
  const DURATIONS = [6, 10, 15];
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  const state = {
    mode: "human",
    slots: new Array(NEED.human).fill(null),
    duration: 6,
    tickets: CFG.tickets | 0,
    cards: [],
    busy: false,
    verdict: {}, // slot index → "win" | "lose", after a fight
    dice: null, // [{blue, red}] from the last roll, kept on the floor
    aiCard: null, // the house card, revealed once the fight is rolled
    aiVerdict: "",
    last: null, // { ack, job } of the latest fight
  };

  const sideName = (i) => (state.mode === "teams" ? (i < 3 ? "blue" : "red") : i === 0 ? "blue" : "red");
  const cost = () => CFG.cost[state.duration] || CFG.cost[String(state.duration)] || 5;
  const win = () => CFG.win[state.duration] || CFG.win[String(state.duration)] || 8;

  function setStatus(msg, cls) {
    const el = $("status");
    el.className = "bt-status" + (cls ? " " + cls : "");
    el.innerHTML = msg || "";
  }
  function renderTickets() {
    $("tixBal").textContent = String(state.tickets);
  }

  // ── arena ──────────────────────────────────────────────────────────────────────────────────
  function portalHtml(i) {
    const c = state.slots[i];
    const side = sideName(i);
    if (!c) {
      return `<button type="button" class="bt-portal ${side}" data-slot="${i}" aria-label="Pick a card for the ${side} side"><span><span class="bt-plus">+</span><span class="bt-hint">Tap to pick a card</span></span></button>`;
    }
    const cls = ["bt-portal", side, "filled", c._drop ? "dropping" : "", state.verdict[i] || ""].filter(Boolean).join(" ");
    return `<button type="button" class="${cls}" data-slot="${i}" title="Tap to change this card"><img class="bt-card" src="${esc(c.url)}" alt="" /><span class="bt-cap">${esc(c.name)} · Lv ${c.level || 1}</span></button>`;
  }
  function gateHtml(side, inner, n) {
    return `<div class="bt-gate ${side}"><div class="bt-gate-label">${side === "blue" ? "BLUE SIDE" : "RED SIDE"}</div><div class="bt-slots n${n}">${inner}</div></div>`;
  }
  function diceHtml() {
    const pairs = state.mode === "teams" ? 3 : 1;
    let out = "";
    for (let d = 0; d < pairs; d++) {
      const v = state.dice && state.dice[d];
      out += `<div class="bt-pair"><div class="bt-die blue" data-die="b${d}">${v ? v.blue : "?"}</div><div class="bt-die red" data-die="r${d}">${v ? v.red : "?"}</div></div>`;
    }
    return out;
  }
  function render() {
    const teams = state.mode === "teams";
    const per = teams ? 3 : 1;
    let blue = "";
    let red = "";
    for (let i = 0; i < per; i++) blue += portalHtml(i);
    if (state.mode === "ai") {
      const a = state.aiCard;
      red = a
        ? `<div class="bt-portal red filled ai ${state.aiVerdict}"><img class="bt-card" src="${esc(a.url)}" alt="" /><span class="bt-cap">${esc(a.name)} · Lv ${a.level}</span></div>`
        : `<div class="bt-portal red ai" aria-label="House AI card"><span><span class="bt-plus">?</span><span class="bt-hint">House AI card,<br>revealed in the fight</span></span></div>`;
    } else {
      for (let i = per; i < per * 2; i++) red += portalHtml(i);
    }
    $("stage").innerHTML =
      `<div class="bt-arena${teams ? " bt-teams" : ""}">` +
      gateHtml("blue", blue, per) +
      `<div class="bt-floor"><div class="bt-vs">VS</div><div class="bt-dice">${diceHtml()}</div></div>` +
      gateHtml("red", red, state.mode === "ai" ? 1 : per) +
      `</div>`;
    state.slots.forEach((c) => c && delete c._drop);
    updateControls();
  }

  function updateControls() {
    const need = NEED[state.mode];
    const filled = state.slots.filter(Boolean).length;
    $("dur").innerHTML = DURATIONS.map(
      (d) => `<button type="button" data-d="${d}" class="${d === state.duration ? "on" : ""}">${d}s<small>${CFG.cost[d] || CFG.cost[String(d)]} tickets</small></button>`
    ).join("");
    const go = $("go");
    go.disabled = state.busy || filled < need;
    go.textContent = state.busy ? "Fighting…" : `Battle · ${state.duration} seconds · ${cost()} tickets${CFG.isAdmin ? " (free for you)" : ""}`;
    let note;
    if (state.mode === "ai") note = `Beat the house card: +${win()} tickets (more or less, by level gap). Lose and your XP still counts.`;
    else if (state.mode === "teams") note = "Teams: 3 of your cards on each side, fought in a random order set by the server. XP only, since they're all your cards.";
    else note = "Human: two of your own cards fight. XP for both, no ticket winnings (you can't win tickets from yourself).";
    if (state.mode === "teams" && state.cards.length && state.cards.length < 6) note += ` You have ${state.cards.length} saved cards; Teams needs 6.`;
    $("note").textContent = note;
  }

  // ── picking (the corner library, Cards tab) ─────────────────────────────────────────────────
  function place(i, item) {
    if (!item || item.id == null) return;
    if (state.slots.some((s, j) => s && j !== i && String(s.id) === String(item.id))) {
      setStatus("Pick a different card for each slot.", "err");
      return;
    }
    const full = state.cards.find((c) => String(c.id) === String(item.id)) || {};
    state.slots[i] = {
      id: String(item.id),
      name: item.name || full.name || "Card",
      url: item.url || item.thumb || full.url || "",
      level: item.level || full.level || 1,
      xp: item.xp != null ? item.xp : full.xp || 0,
      _drop: true,
    };
    state.verdict = {};
    state.dice = null;
    state.aiCard = null;
    state.aiVerdict = "";
    setStatus("");
    render();
  }
  function pickSlot(i) {
    if (state.busy) return;
    if (!CFG.loggedIn) {
      location.href = "/login?next=/studios/battle-cards";
      return;
    }
    if (!window.PercfectLibrary || !PercfectLibrary.openPicker) {
      setStatus("Your library is still loading. Try again in a second.", "err");
      return;
    }
    PercfectLibrary.openPicker({
      tab: "cards",
      kind: "cards",
      max: 1,
      min: 1,
      title: `Pick a card for the ${sideName(i)} side`,
      open: true,
      autoDone: true,
      onDone: (_ids, items) => place(i, items && items[0]),
    });
  }
  function firstEmpty() {
    return state.slots.findIndex((s) => !s);
  }
  // Library → "Battle with this card"
  window.percfectPickCard = function (card) {
    const i = firstEmpty();
    if (i < 0) {
      setStatus("All slots are full. Tap a card to change it.", "err");
      return;
    }
    place(i, card);
  };

  function setMode(m) {
    if (state.busy || !NEED[m]) return;
    state.mode = m;
    state.slots = new Array(NEED[m]).fill(null);
    state.verdict = {};
    state.dice = null;
    state.aiCard = null;
    state.aiVerdict = "";
    document.querySelectorAll("#modes button").forEach((b) => b.classList.toggle("on", b.dataset.mode === m));
    setStatus("");
    render();
  }

  // ── the fight ──────────────────────────────────────────────────────────────────────────────
  async function playShuffle() {
    const page = $("page");
    page.classList.add("bt-shuffling");
    const portals = [...document.querySelectorAll(".bt-portal.filled")];
    for (let r = 0; r < 3; r++) {
      portals.forEach((p) => (p.style.transform = `translate(${(Math.random() - 0.5) * 90}px, ${(Math.random() - 0.5) * 40}px) rotate(${(Math.random() - 0.5) * 12}deg)`));
      await sleep(340);
    }
    portals.forEach((p) => (p.style.transform = ""));
    page.classList.remove("bt-shuffling");
  }

  // Server decided the real order (teams): show the slots that way.
  function applyOrder(order) {
    if (!order) return;
    const byId = {};
    state.slots.forEach((c) => c && (byId[c.id] = c));
    const next = [...order.blue, ...order.red].map((id) => byId[String(id)]).filter(Boolean);
    if (next.length === state.slots.length) state.slots = next;
    render();
  }

  async function rollDice(duels) {
    const els = [...document.querySelectorAll(".bt-die")];
    els.forEach((e) => e.classList.add("rolling"));
    const spin = setInterval(() => els.forEach((e) => (e.textContent = 1 + Math.floor(Math.random() * 6))), 70);
    await sleep(950);
    clearInterval(spin);
    els.forEach((e) => e.classList.remove("rolling"));
    state.dice = (duels || []).map((d) => d.dice);
    (duels || []).forEach((d, i) => {
      const b = document.querySelector(`[data-die="b${i}"]`);
      const r = document.querySelector(`[data-die="r${i}"]`);
      if (b) b.textContent = d.dice.blue;
      if (r) r.textContent = d.dice.red;
    });
  }

  function fail(msg, ack) {
    let text = esc(msg || "The fight failed.");
    if (ack && ack.needed_tickets) text += ` <a href="/buy-credits">Buy credits</a> or come back for your free daily tickets.`;
    setStatus(text, "err");
  }

  async function startBattle() {
    if (state.busy) return;
    if (!CFG.loggedIn) {
      location.href = "/login?next=/studios/battle-cards";
      return;
    }
    if (state.slots.filter(Boolean).length !== NEED[state.mode]) return;
    if (!CFG.isAdmin && state.tickets < cost()) {
      setStatus(`You need ${cost()} tickets and have ${state.tickets}. Buy tickets, or come back for your free daily ones.`, "err");
      return;
    }
    state.busy = true;
    state.verdict = {};
    state.dice = null;
    state.aiCard = null;
    state.aiVerdict = "";
    render();
    $("page").classList.add("fighting");
    let charged = false;
    try {
      if (state.mode === "teams") await playShuffle();
      setStatus("Spending tickets and rolling the dice…");
      const fd = new FormData();
      fd.append("mode", state.mode);
      fd.append("character_ids", state.slots.map((c) => c.id).join(","));
      fd.append("duration", String(state.duration));
      fd.append("finisher", $("finisher").value.trim());
      const res = await fetch("/studios/battle-cards/generate", { method: "POST", body: fd, credentials: "same-origin" });
      const ack = await res.clone().json().catch(() => ({}));
      if (!res.ok) {
        fail(ack.error, ack);
        if (ack.tickets != null) {
          state.tickets = ack.tickets;
          renderTickets();
        }
        return;
      }
      charged = !CFG.isAdmin;
      if (ack.tickets != null) {
        state.tickets = ack.tickets;
        renderTickets();
      }
      if (state.mode === "teams") applyOrder(ack.order);
      if (state.mode === "ai" && ack.duels && ack.duels[0]) {
        const r = ack.duels[0].red_fighter;
        state.aiCard = { name: r.name, url: r.art, level: r.level };
        render();
      }
      $("page").classList.add("fighting");
      await rollDice(ack.duels);
      setStatus("The fight is being filmed…");
      const job = await PercfectStudioJobs.resolveGenerationResponse(res, {
        kind: "arena",
        onProgress: (_d, label) => setStatus(label || "The fight is being filmed…"),
      });
      charged = false; // it made it: the entry ticket is spent for real
      showResult(ack, job);
    } catch (e) {
      if (charged) {
        // The server hands the entry tickets back when no video comes out.
        state.tickets += cost();
        renderTickets();
      }
      fail((e && e.message) || "The fight failed.");
      if (charged) setStatus($("status").innerHTML + " Your entry tickets were returned.", "err");
    } finally {
      state.busy = false;
      $("page").classList.remove("fighting");
      updateControls();
    }
  }

  // ── result ─────────────────────────────────────────────────────────────────────────────────
  function skillLine(color, d, name) {
    const s = d.skills[color];
    const roll = d.dice[color];
    if (d.finisher[color]) return `<p class="${color}"><b>${color === "blue" ? "Blue" : "Red"}</b> rolled a ${roll} at level 4: <b>the finisher</b>${s ? " · " + esc(s.name) : ""}</p>`;
    if (!s) return `<p class="${color}"><b>${color === "blue" ? "Blue" : "Red"}</b> rolled a ${roll}: no special skill this round.</p>`;
    return `<p class="${color}"><b>${color === "blue" ? "Blue" : "Red"}</b> rolled a ${roll}: Level ${s.level} · <b>${esc(s.name)}</b> (${esc(s.effect)})</p>`;
  }

  function showResult(ack, jobRaw) {
    const job = Object.assign({}, jobRaw, (jobRaw && jobRaw.result) || {});
    const teams = state.mode === "teams";
    const duels = ack.duels || [];
    const blueWins = duels.filter((d) => d.winner_side === 0).length;
    const w = ack.winner || {};
    const h = $("winnerLine");
    h.className = w.side === 0 ? "blue" : "red";
    h.textContent = teams ? `🏆 ${w.name} wins ${Math.max(blueWins, duels.length - blueWins)}–${Math.min(blueWins, duels.length - blueWins)}` : `🏆 ${w.name} wins`;

    $("duels").innerHTML = duels
      .map(
        (d, i) =>
          `<div class="bt-duel"><div class="bt-drow"><span class="bt-die blue small">${d.dice.blue}</span>${teams ? `Duel ${i + 1}: ` : ""}${esc(d.blue_fighter.name)} <span style="opacity:.5">vs</span> ${esc(d.red_fighter.name)}<span class="bt-die red small">${d.dice.red}</span></div>` +
          skillLine("blue", d) +
          skillLine("red", d) +
          `</div>`
      )
      .join("");
    $("beats").innerHTML = (ack.beats || []).map((b) => `<li>${esc(b)}</li>`).join("");

    // Highlight the winners in the arena and update each card's level.
    const slotOf = {};
    state.slots.forEach((c, i) => c && (slotOf[c.id] = i));
    duels.forEach((d) => {
      const wId = d.winner_side === 0 ? d.blue_fighter.id : d.red_fighter.id;
      const lId = d.winner_side === 0 ? d.red_fighter.id : d.blue_fighter.id;
      if (slotOf[wId] != null) state.verdict[slotOf[wId]] = "win";
      if (slotOf[lId] != null) state.verdict[slotOf[lId]] = "lose";
    });

    const names = {};
    duels.forEach((d) => {
      names[d.blue_fighter.id] = d.blue_fighter.name;
      names[d.red_fighter.id] = d.red_fighter.name;
    });
    const gains = [];
    Object.entries(job.progress || {}).forEach(([id, p]) => {
      if (slotOf[id] != null) {
        state.slots[slotOf[id]].level = p.level || state.slots[slotOf[id]].level;
        state.slots[slotOf[id]].xp = p.xp != null ? p.xp : state.slots[slotOf[id]].xp;
      }
      gains.push(`<li>${esc(names[id] || "Card")}: <b>+${p.gained} XP</b> · Lv ${p.level}${p.xp_to_next ? ` · ${p.xp_to_next.toLocaleString()} XP to the next level` : ""}</li>`);
    });
    if (!CFG.isAdmin) gains.push(`<li>Entry: −${ack.ticket_cost} tickets</li>`);
    if (state.mode === "ai") {
      if (ack.ticket_win) gains.push(`<li class="tix">+${ack.ticket_win} tickets won</li>`);
      else if (ack.ticket_refund) gains.push(`<li class="tix">+${ack.ticket_refund} tickets back for fighting up</li>`);
      else gains.push(`<li>No tickets this time. Your XP still counts.</li>`);
    } else {
      gains.push(`<li>Your own cards fought each other: XP only, no ticket winnings.</li>`);
    }
    $("gains").innerHTML = gains.join("");
    if (job.tickets != null) {
      state.tickets = job.tickets;
      renderTickets();
    }

    state.aiVerdict = state.mode === "ai" ? (w.side === 1 ? "win" : "lose") : "";
    state.last = { ack, job };
    const v = $("vid");
    v.src = job.url || "";
    const box = $("result");
    box.classList.add("open");
    box.setAttribute("aria-hidden", "false");
    v.play().catch(() => {});
    setStatus("");
    render();
  }

  function closeResult() {
    const v = $("vid");
    try {
      v.pause();
    } catch (_e) {}
    $("result").classList.remove("open");
    $("result").setAttribute("aria-hidden", "true");
  }

  // ── wiring ─────────────────────────────────────────────────────────────────────────────────
  $("modes").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-mode]");
    if (b) setMode(b.dataset.mode);
  });
  $("stage").addEventListener("click", (e) => {
    const p = e.target.closest(".bt-portal[data-slot]");
    if (p) pickSlot(Number(p.dataset.slot));
  });
  $("dur").addEventListener("click", (e) => {
    const b = e.target.closest("button[data-d]");
    if (!b || state.busy) return;
    state.duration = Number(b.dataset.d);
    updateControls();
  });
  $("go").addEventListener("click", startBattle);
  $("rematch").addEventListener("click", () => {
    closeResult();
    state.verdict = {};
    startBattle();
  });
  $("back").addEventListener("click", () => {
    closeResult();
    state.slots = new Array(NEED[state.mode]).fill(null);
    state.verdict = {};
    state.dice = null;
    state.aiCard = null;
    state.aiVerdict = "";
    render();
  });
  $("result").addEventListener("click", (e) => {
    if (e.target === $("result")) closeResult();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeResult();
  });
  $("buyTix").addEventListener("click", async () => {
    if (!CFG.loggedIn) {
      location.href = "/login?next=/studios/battle-cards";
      return;
    }
    try {
      const res = await fetch("/studios/battle-cards/buy-tickets", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ amount: 5 }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setStatus(esc(data.error || "Could not buy tickets.") + (res.status === 402 ? ' <a href="/buy-credits">Buy credits</a>' : ""), "err");
        return;
      }
      if (data.tickets != null) {
        state.tickets = data.tickets;
        renderTickets();
      }
      setStatus(esc(data.message || "+5 tickets"), "ok");
    } catch (_e) {
      setStatus("Network error. Try again.", "err");
    }
  });

  async function boot() {
    render();
    if (!CFG.loggedIn) {
      $("stage").insertAdjacentHTML("beforeend", `<div class="bt-empty"><div>Please <a href="/login?next=/studios/battle-cards">log in</a> to battle. You get free tickets every day.</div></div>`);
      return;
    }
    try {
      const res = await fetch("/api/my-library", { credentials: "same-origin" });
      const lib = res.ok ? await res.json() : {};
      state.cards = lib.cards || [];
    } catch (_e) {
      state.cards = [];
    }
    if (!state.cards.length) {
      $("stage").insertAdjacentHTML("beforeend", `<div class="bt-empty"><div>No saved cards yet.<br><a href="/studios/trading-cards">Make one in Card Studio</a>, tap <b>Save card</b>, then come back to battle.</div></div>`);
      return;
    }
    updateControls();
    // "Battle with this card" from the library on another page
    let pending = null;
    try {
      pending = sessionStorage.getItem("percfect_battle_pick");
      sessionStorage.removeItem("percfect_battle_pick");
    } catch (_e) {}
    const hit = pending && state.cards.find((c) => String(c.id) === String(pending));
    if (hit) place(0, hit);
  }
  boot();
})();
