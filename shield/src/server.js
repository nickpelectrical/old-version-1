// PercfectShield server — Express + WebSocket ingest + agent boot.
require('dotenv').config?.() ?? null;
try { require('dotenv').config(); } catch (_) {}

const http = require('http');
const path = require('path');
const express = require('express');
const { WebSocketServer } = require('ws');

const bridge = require('./bridge/pipeline');
const alerts = require('./store/alerts');
const buildAgent = require('./agents/buildAgent');
const sentinelAgent = require('./agents/sentinelAgent');
const voiceAgent = require('./agents/voiceAgent');
const updateAgent = require('./agents/updateAgent');

const app = express();
app.use(express.static(path.join(__dirname, '../public')));
app.get('/api/alerts', (_req, res) => res.json(alerts.recent()));
app.get('/api/agents', (_req, res) => res.json([...bridge.agents.values()]));

const server = http.createServer(app);

// ---- WebSocket ingest + live dashboard feed ---------------------------
const wss = new WebSocketServer({ server, path: '/shield' });

wss.on('connection', (ws, req) => {
  const ip = req.headers['x-forwarded-for']?.split(',')[0] || req.socket.remoteAddress;

  ws.on('message', (raw) => {
    let msg;
    try { msg = JSON.parse(raw); } catch { return; }
    if (msg.type === 'telemetry' && msg.sessionId) {
      bridge.publish('telemetry:batch', { ...msg.data, sessionId: msg.sessionId, ip });
    }
    if (msg.type === 'subscribe-dashboard') ws._dashboard = true;
  });
});

// Fan detection + system events out to dashboard sockets
bridge.subscribe('*', ({ event, payload, ts }) => {
  if (!/^(detection:|threat:|agent:|rules:|voice:)/.test(event)) return;
  const frame = JSON.stringify({ event, payload, ts });
  for (const client of wss.clients) {
    if (client._dashboard && client.readyState === 1) client.send(frame);
  }
});

// ---- Boot agents (Sentinel watches the other three) -------------------
sentinelAgent.start();
sentinelAgent.watch(buildAgent);
sentinelAgent.watch(voiceAgent);
sentinelAgent.watch(updateAgent);
buildAgent.start();
voiceAgent.start();
updateAgent.start();

const PORT = process.env.PORT || 4000;
server.listen(PORT, () => console.log(`PercfectShield online :${PORT}  (ws: /shield)`));
