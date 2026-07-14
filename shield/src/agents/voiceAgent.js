// Voice Agent — real phone calls on critical threats via Twilio.
// Reads credentials from environment ONLY (.env). If credentials are absent,
// it logs what the call WOULD have been and stays healthy — no fake success.

const bridge = require('../bridge/pipeline');
const alerts = require('../store/alerts');

const AGENT = 'voice-agent';
const COOLDOWN_MS = 5 * 60 * 1000; // max one call per 5 min to avoid call storms
let lastCallAt = 0;

const {
  TWILIO_ACCOUNT_SID,
  TWILIO_AUTH_TOKEN,
  TWILIO_FROM_NUMBER,
  ADMIN_PHONE_NUMBER,
} = process.env;

const configured = !!(TWILIO_ACCOUNT_SID && TWILIO_AUTH_TOKEN && TWILIO_FROM_NUMBER && ADMIN_PHONE_NUMBER);
const twilio = configured ? require('twilio')(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN) : null;

async function placeCall(alert) {
  const message =
    `Percfect Shield critical alert. A bot with threat score ${alert.score} ` +
    `was detected from I P ${String(alert.ip).split('').join(' ')}. ` +
    `Session ${alert.sessionId}. Check your dashboard immediately.`;

  if (!configured) {
    console.warn('[voice-agent] Twilio not configured — call suppressed. Would say:', message);
    alerts.log({ level: 'SYSTEM', message: 'Voice call skipped: Twilio env vars missing' });
    return { placed: false, reason: 'not-configured' };
  }

  const call = await twilio.calls.create({
    to: ADMIN_PHONE_NUMBER,
    from: TWILIO_FROM_NUMBER,
    twiml: `<Response><Say voice="Polly.Matthew">${message}</Say><Pause length="1"/><Say>Repeating.</Say><Say voice="Polly.Matthew">${message}</Say></Response>`,
  });
  return { placed: true, sid: call.sid };
}

function start() {
  bridge.registerAgent(AGENT, { role: 'alerting', configured });

  bridge.subscribe('threat:critical', async ({ payload }) => {
    bridge.heartbeat(AGENT);
    const now = Date.now();
    if (now - lastCallAt < COOLDOWN_MS) {
      alerts.log({ level: 'SYSTEM', message: `Voice call throttled (cooldown) for ${payload.sessionId}` });
      return;
    }
    lastCallAt = now;
    try {
      const result = await placeCall(payload);
      bridge.publish('voice:call-result', { alertId: payload.id, ...result });
    } catch (err) {
      alerts.log({ level: 'SYSTEM', message: `Twilio call failed: ${err.message}` });
      bridge.publish('voice:call-result', { alertId: payload.id, placed: false, error: err.message });
    }
  });

  // Keepalive so Sentinel doesn't think we died between threats
  setInterval(() => bridge.heartbeat(AGENT), 5000);
  console.log(`[voice-agent] online — Twilio ${configured ? 'CONFIGURED' : 'not configured (set .env)'}`);
}

module.exports = { start, name: AGENT };
