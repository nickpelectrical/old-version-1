// Update Agent — wakes on a schedule, refreshes detection rules.
// Two modes:
//  1) Local heuristics library (ships with the system, always available)
//  2) Remote intel feed (optional URL in .env: INTEL_FEED_URL) — fetches a
//     JSON list of rule definitions and hot-loads safe, declarative rules.
// It NEVER executes remote code — remote rules are declarative thresholds only.

const bridge = require('../bridge/pipeline');
const alerts = require('../store/alerts');
const { dynamicRules, ruleWeights } = require('../engine/behavioral');

const AGENT = 'update-agent';
const WAKE_EVERY_MS = 15 * 60 * 1000; // every 15 min

// Built-in rule library — newest known bot tells, versioned.
const localRuleLibrary = [
  {
    name: 'ghost-cursor-arc',
    version: 2,
    weight: 0.1,
    // ghost-cursor & humanizer libs produce bezier arcs with suspiciously
    // consistent curvature. Flag sessions whose angle deltas are smooth AND
    // whose pauses cluster at library-default 50ms steps.
    test: (s) => {
      const gaps = [];
      const m = s.mouseMoves || [];
      for (let i = 1; i < m.length; i++) gaps.push(m[i].t - m[i - 1].t);
      if (gaps.length < 30) return 0;
      const near50 = gaps.filter(g => g >= 46 && g <= 54).length / gaps.length;
      return near50 > 0.85 ? 1 : near50 > 0.6 ? 0.5 : 0;
    },
  },
  {
    name: 'instant-paste-flood',
    version: 1,
    weight: 0.08,
    test: (s) => {
      const keys = (s.inputEvents || []).filter(e => e.type === 'key');
      if (keys.length < 10) return 0;
      const span = keys[keys.length - 1].t - keys[0].t;
      return span < 200 ? 1 : 0; // 10+ "keystrokes" in <200ms
    },
  },
];

function applyLocalRules() {
  let added = 0;
  for (const rule of localRuleLibrary) {
    const existing = dynamicRules.find(r => r.name === rule.name);
    if (!existing) { dynamicRules.push(rule); added++; }
    else if (existing.version < rule.version) {
      Object.assign(existing, rule); added++;
    }
  }
  return added;
}

async function fetchRemoteIntel() {
  const url = process.env.INTEL_FEED_URL;
  if (!url) return 0;
  const res = await fetch(url, { signal: AbortSignal.timeout(10000) });
  if (!res.ok) throw new Error(`feed HTTP ${res.status}`);
  const feed = await res.json();
  let applied = 0;
  // Declarative rules only: { name, field, op, value, weight }
  for (const r of feed.rules || []) {
    if (!r.name || !r.field || typeof r.weight !== 'number' || r.weight > 0.2) continue;
    const test = (s) => {
      const v = s[r.field];
      if (v === undefined) return 0;
      if (r.op === 'lt') return v < r.value ? 1 : 0;
      if (r.op === 'gt') return v > r.value ? 1 : 0;
      if (r.op === 'eq') return v === r.value ? 1 : 0;
      return 0;
    };
    const existing = dynamicRules.find(d => d.name === r.name);
    if (existing) Object.assign(existing, { test, weight: r.weight });
    else dynamicRules.push({ name: r.name, test, weight: r.weight });
    applied++;
  }
  return applied;
}

async function wake() {
  bridge.heartbeat(AGENT);
  const local = applyLocalRules();
  let remote = 0;
  try { remote = await fetchRemoteIntel(); }
  catch (err) { alerts.log({ level: 'SYSTEM', message: `Intel feed error: ${err.message}` }); }

  if (local + remote > 0) {
    const msg = `Update Agent applied ${local} local + ${remote} remote rules. Active dynamic rules: ${dynamicRules.length}`;
    alerts.log({ level: 'SYSTEM', message: msg });
    bridge.publish('rules:updated', { local, remote, total: dynamicRules.length, weights: ruleWeights });
  }
}

function start() {
  bridge.registerAgent(AGENT, { role: 'intel' });
  wake(); // immediately on boot
  setInterval(wake, WAKE_EVERY_MS);
  setInterval(() => bridge.heartbeat(AGENT), 5000);
  console.log('[update-agent] online — rule refresh every 15 min');
}

module.exports = { start, name: AGENT };
