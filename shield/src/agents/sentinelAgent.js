// Sentinel Agent — the watchdog. Never sleeps.
// Monitors heartbeats of all registered agents via the bridge. If an agent
// misses its heartbeat window, Sentinel restarts it and logs the incident.

const bridge = require('../bridge/pipeline');
const alerts = require('../store/alerts');

const AGENT = 'sentinel-agent';
const CHECK_EVERY_MS = 3000;
const HEARTBEAT_TIMEOUT_MS = 12000;

const restartHandlers = new Map(); // agentName -> () => start()

function watch(agentModule) {
  restartHandlers.set(agentModule.name, () => {
    try { agentModule.stop && agentModule.stop(); } catch (_) {}
    agentModule.start();
  });
}

function start() {
  bridge.registerAgent(AGENT, { role: 'watchdog' });

  setInterval(() => {
    bridge.heartbeat(AGENT);
    const now = Date.now();
    for (const [name, info] of bridge.agents) {
      if (name === AGENT) continue;
      const stale = now - info.lastHeartbeat > HEARTBEAT_TIMEOUT_MS;
      if (stale && info.status !== 'restarting') {
        info.status = 'restarting';
        info.restarts += 1;
        const record = alerts.log({
          level: 'SYSTEM',
          message: `Sentinel restarting stale agent: ${name} (restart #${info.restarts})`,
        });
        bridge.publish('agent:restarted', { name, restarts: info.restarts, alertId: record.id });
        const restart = restartHandlers.get(name);
        if (restart) {
          try {
            restart();
            info.lastHeartbeat = Date.now();
            info.status = 'running';
          } catch (err) {
            info.status = 'down';
            alerts.log({ level: 'SYSTEM', message: `Restart FAILED for ${name}: ${err.message}` });
          }
        }
      }
    }
  }, CHECK_EVERY_MS);

  console.log('[sentinel-agent] online — watching all agents');
}

module.exports = { start, watch, name: AGENT };
