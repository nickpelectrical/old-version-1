// Pipeline Bridge — the event-driven spine of PercfectShield.
// Every agent communicates ONLY through this bus. No direct agent-to-agent calls.
// Swap-ready: the same interface can be backed by Redis pub/sub later
// (see publishRemote stub) without touching any agent code.

const { EventEmitter } = require('events');

class PipelineBridge extends EventEmitter {
  constructor() {
    super();
    this.setMaxListeners(50);
    this.eventLog = [];       // ring buffer of last 500 events for diagnostics
    this.agents = new Map();  // agentName -> { lastHeartbeat, status, restarts }
  }

  // ---- Core messaging -------------------------------------------------
  publish(event, payload = {}) {
    const envelope = {
      event,
      payload,
      ts: Date.now(),
      id: `${event}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    };
    this.eventLog.push(envelope);
    if (this.eventLog.length > 500) this.eventLog.shift();
    this.emit(event, envelope);
    this.emit('*', envelope); // wildcard for Sentinel + dashboards
    return envelope.id;
  }

  subscribe(event, handler) {
    this.on(event, handler);
    return () => this.off(event, handler);
  }

  // ---- Agent lifecycle (used by Sentinel) ------------------------------
  registerAgent(name, meta = {}) {
    this.agents.set(name, {
      name,
      status: 'running',
      lastHeartbeat: Date.now(),
      restarts: 0,
      ...meta,
    });
    this.publish('agent:registered', { name });
  }

  heartbeat(name) {
    const a = this.agents.get(name);
    if (a) {
      a.lastHeartbeat = Date.now();
      a.status = 'running';
    }
  }

  markDown(name) {
    const a = this.agents.get(name);
    if (a) a.status = 'down';
  }

  // ---- Future: Redis-backed transport ---------------------------------
  // async publishRemote(event, payload) {
  //   await this.redis.publish('percfectshield', JSON.stringify({ event, payload }));
  // }
}

module.exports = new PipelineBridge(); // singleton bus
