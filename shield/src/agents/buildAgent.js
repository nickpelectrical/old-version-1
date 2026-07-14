// Build Agent — main detection engine.
// Subscribes to raw telemetry events from the WebSocket layer, maintains live
// sessions, runs the behavioral engine, and publishes threat events onto the
// pipeline bridge.

const bridge = require('../bridge/pipeline');
const { analyzeSession } = require('../engine/behavioral');
const sessions = require('../store/sessions');
const alerts = require('../store/alerts');

const AGENT = 'build-agent';
const ANALYZE_EVERY_MS = 2000;

let interval = null;

function start() {
  bridge.registerAgent(AGENT, { role: 'detection' });

  // Ingest raw telemetry batches from clients
  bridge.subscribe('telemetry:batch', ({ payload }) => {
    sessions.ingest(payload.sessionId, payload);
    bridge.heartbeat(AGENT);
  });

  // Periodic analysis sweep over active sessions
  interval = setInterval(() => {
    bridge.heartbeat(AGENT);
    for (const session of sessions.active()) {
      const result = analyzeSession(session);
      session.lastScore = result.threatScore;
      session.lastVerdict = result.verdict;

      bridge.publish('detection:score', {
        sessionId: session.id,
        ip: session.ip,
        ...result,
      });

      if (result.verdict === 'CRITICAL' && !session.criticalFired) {
        session.criticalFired = true;
        const alert = alerts.log({
          level: 'CRITICAL',
          sessionId: session.id,
          ip: session.ip,
          score: result.threatScore,
          signals: result.signals,
        });
        bridge.publish('threat:critical', alert);   // -> Voice Agent
      } else if (result.verdict === 'SUSPICIOUS' && !session.suspiciousFired) {
        session.suspiciousFired = true;
        const alert = alerts.log({
          level: 'SUSPICIOUS',
          sessionId: session.id,
          ip: session.ip,
          score: result.threatScore,
          signals: result.signals,
        });
        bridge.publish('threat:suspicious', alert);
      }
    }
  }, ANALYZE_EVERY_MS);

  console.log('[build-agent] online');
}

function stop() {
  if (interval) clearInterval(interval);
  bridge.markDown(AGENT);
}

module.exports = { start, stop, name: AGENT };
