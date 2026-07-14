// Live session store — in-memory now, Redis-shaped interface for later.
const SESSION_TTL_MS = 10 * 60 * 1000;
const map = new Map();

function ingest(sessionId, batch) {
  if (!sessionId) return;
  let s = map.get(sessionId);
  if (!s) {
    s = {
      id: sessionId, ip: batch.ip || 'unknown', createdAt: Date.now(),
      mouseMoves: [], inputEvents: [], fingerprint: null,
      scrollEvents: 0, focusEvents: 0, keyEvents: 0, pageDwellMs: 0,
    };
    map.set(sessionId, s);
  }
  s.updatedAt = Date.now();
  if (batch.mouseMoves) {
    s.mouseMoves.push(...batch.mouseMoves);
    if (s.mouseMoves.length > 2000) s.mouseMoves = s.mouseMoves.slice(-2000);
  }
  if (batch.inputEvents) {
    s.inputEvents.push(...batch.inputEvents);
    s.keyEvents += batch.inputEvents.filter(e => e.type === 'key').length;
    if (s.inputEvents.length > 1000) s.inputEvents = s.inputEvents.slice(-1000);
  }
  if (batch.fingerprint) s.fingerprint = batch.fingerprint;
  if (batch.scrollEvents) s.scrollEvents += batch.scrollEvents;
  if (batch.focusEvents) s.focusEvents += batch.focusEvents;
  if (batch.pageDwellMs) s.pageDwellMs = batch.pageDwellMs;
  if (batch.formFillMs !== undefined) s.formFillMs = batch.formFillMs;
}

function active() {
  const now = Date.now();
  const out = [];
  for (const [id, s] of map) {
    if (now - s.updatedAt > SESSION_TTL_MS) map.delete(id);
    else out.push(s);
  }
  return out;
}

module.exports = { ingest, active, _map: map };
