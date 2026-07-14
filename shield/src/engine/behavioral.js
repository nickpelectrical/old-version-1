// Behavioral Analysis Engine — the real detection math.
// Consumes raw event streams from the frontend collector and produces a
// threat score (0-100) with named signals. No placeholders: every signal
// below is computed from actual data.

// ---------- helpers ----------------------------------------------------
function shannonEntropy(values, bins = 16) {
  if (!values.length) return 0;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;
  const hist = new Array(bins).fill(0);
  for (const v of values) {
    const idx = Math.min(bins - 1, Math.floor(((v - min) / range) * bins));
    hist[idx]++;
  }
  let H = 0;
  for (const c of hist) {
    if (c === 0) continue;
    const p = c / values.length;
    H -= p * Math.log2(p);
  }
  return H / Math.log2(bins); // normalized 0..1
}

function stddev(arr) {
  if (arr.length < 2) return 0;
  const m = arr.reduce((a, b) => a + b, 0) / arr.length;
  return Math.sqrt(arr.reduce((a, b) => a + (b - m) ** 2, 0) / (arr.length - 1));
}

// ---------- signal extractors ------------------------------------------
// Each returns { score: 0..1 (1 = bot-like), detail }

function mouseEntropySignal(moves) {
  // moves: [{x, y, t}]
  if (moves.length < 20) return { score: 0.4, detail: 'insufficient mouse data', weak: true };

  const angles = [];
  const speeds = [];
  const accels = [];
  let prevSpeed = null;

  for (let i = 1; i < moves.length; i++) {
    const dx = moves[i].x - moves[i - 1].x;
    const dy = moves[i].y - moves[i - 1].y;
    const dt = Math.max(1, moves[i].t - moves[i - 1].t);
    const dist = Math.hypot(dx, dy);
    const speed = dist / dt;
    angles.push(Math.atan2(dy, dx));
    speeds.push(speed);
    if (prevSpeed !== null) accels.push((speed - prevSpeed) / dt);
    prevSpeed = speed;
  }

  const angleH = shannonEntropy(angles);   // humans: high curvature variety
  const speedH = shannonEntropy(speeds);   // humans: irregular speed
  const accelSd = stddev(accels);          // scripted moves: near-zero jerk

  // Perfectly linear paths (angle entropy ~0) and constant velocity are the
  // classic Puppeteer/Playwright synthetic-movement tells.
  const linearity = angleH < 0.25 ? 1 : angleH < 0.45 ? 0.6 : 0;
  const uniformSpeed = speedH < 0.3 ? 1 : speedH < 0.5 ? 0.5 : 0;
  const noJerk = accelSd < 0.0005 ? 1 : 0;

  const score = Math.min(1, linearity * 0.45 + uniformSpeed * 0.35 + noJerk * 0.2);
  return { score, detail: { angleEntropy: +angleH.toFixed(3), speedEntropy: +speedH.toFixed(3), accelStddev: accelSd } };
}

function timingSignal(events) {
  // events: [{type, t}] — keydowns, clicks, etc.
  const gaps = [];
  for (let i = 1; i < events.length; i++) gaps.push(events[i].t - events[i - 1].t);
  if (gaps.length < 5) return { score: 0.3, detail: 'insufficient timing data', weak: true };

  const sd = stddev(gaps);
  const mean = gaps.reduce((a, b) => a + b, 0) / gaps.length;
  const cv = mean ? sd / mean : 0; // coefficient of variation

  // Humans typing/clicking: cv typically 0.3-1.2. Bots: metronomic (cv < 0.1)
  // or impossibly fast (mean < 30ms between distinct actions).
  let score = 0;
  if (cv < 0.08) score += 0.6;
  else if (cv < 0.18) score += 0.3;
  if (mean < 30) score += 0.4;
  return { score: Math.min(1, score), detail: { meanGapMs: Math.round(mean), cv: +cv.toFixed(3) } };
}

function fingerprintSignal(fp) {
  // fp: collected browser fingerprint from client
  if (!fp) return { score: 0.5, detail: 'no fingerprint submitted', weak: true };
  let score = 0;
  const flags = [];

  if (fp.webdriver === true) { score += 0.9; flags.push('navigator.webdriver=true'); }
  if (fp.plugins === 0 && /Chrome/.test(fp.ua || '')) { score += 0.25; flags.push('chrome with zero plugins'); }
  if (fp.languages === 0) { score += 0.3; flags.push('empty navigator.languages'); }
  if (fp.hardwareConcurrency === 0) { score += 0.2; flags.push('hardwareConcurrency=0'); }
  if (fp.headlessUA) { score += 0.8; flags.push('HeadlessChrome UA'); }
  if (fp.inconsistentDims) { score += 0.4; flags.push('screen/viewport mismatch'); }
  if (fp.noWebGL) { score += 0.2; flags.push('WebGL unavailable'); }
  if (fp.cdpDetected) { score += 0.7; flags.push('CDP runtime artifacts'); }

  return { score: Math.min(1, score), detail: { flags } };
}

function interactionShapeSignal(session) {
  // Page-level tells: instant form fills, no scroll before submit, zero focus events.
  let score = 0;
  const flags = [];
  if (session.formFillMs !== undefined && session.formFillMs < 800) {
    score += 0.5; flags.push(`form filled in ${session.formFillMs}ms`);
  }
  if (session.scrollEvents === 0 && session.pageDwellMs > 3000) {
    score += 0.25; flags.push('no scrolling despite dwell time');
  }
  if (session.focusEvents === 0 && session.keyEvents > 5) {
    score += 0.35; flags.push('typing without focus events');
  }
  return { score: Math.min(1, score), detail: { flags } };
}

// ---------- rule table (Update Agent mutates this) ----------------------
const ruleWeights = {
  mouse: 0.32,
  timing: 0.23,
  fingerprint: 0.30,
  interaction: 0.15,
};

const dynamicRules = []; // Update Agent pushes { name, test(session)->0..1, weight }

// ---------- main scorer -------------------------------------------------
function analyzeSession(session) {
  const signals = {
    mouse: mouseEntropySignal(session.mouseMoves || []),
    timing: timingSignal(session.inputEvents || []),
    fingerprint: fingerprintSignal(session.fingerprint),
    interaction: interactionShapeSignal(session),
  };

  let weighted = 0;
  let weightSum = 0;
  for (const [name, sig] of Object.entries(signals)) {
    const w = ruleWeights[name] * (sig.weak ? 0.5 : 1); // discount weak signals
    weighted += sig.score * w;
    weightSum += w;
  }

  // dynamic rules from the Update Agent
  for (const rule of dynamicRules) {
    try {
      const s = rule.test(session);
      weighted += s * rule.weight;
      weightSum += rule.weight;
      signals[rule.name] = { score: s, detail: 'dynamic rule' };
    } catch (_) { /* bad rule never crashes the engine */ }
  }

  const threatScore = Math.round((weighted / weightSum) * 100);
  const verdict = threatScore >= 80 ? 'CRITICAL'
    : threatScore >= 60 ? 'SUSPICIOUS'
    : threatScore >= 40 ? 'WATCH'
    : 'HUMAN';

  return { threatScore, verdict, signals };
}

module.exports = { analyzeSession, ruleWeights, dynamicRules, shannonEntropy };
