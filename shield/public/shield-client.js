/* PercfectShield frontend collector — drop this <script> on any page:
   <script src="/shield-client.js"></script>
   Streams behavioral telemetry to the backend over WebSocket. */
(function () {
  const sessionId = (crypto.randomUUID && crypto.randomUUID()) ||
    'sid-' + Date.now() + '-' + Math.random().toString(36).slice(2);
  const wsUrl = (location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/shield';
  let ws, openedAt = Date.now();
  const buf = { mouseMoves: [], inputEvents: [], scrollEvents: 0, focusEvents: 0 };
  let formStart = null, formFillMs;

  function fingerprint() {
    let noWebGL = false;
    try {
      const c = document.createElement('canvas');
      noWebGL = !(c.getContext('webgl') || c.getContext('experimental-webgl'));
    } catch (_) { noWebGL = true; }
    return {
      ua: navigator.userAgent,
      webdriver: navigator.webdriver === true,
      headlessUA: /HeadlessChrome|PhantomJS/i.test(navigator.userAgent),
      plugins: navigator.plugins ? navigator.plugins.length : 0,
      languages: navigator.languages ? navigator.languages.length : 0,
      hardwareConcurrency: navigator.hardwareConcurrency || 0,
      inconsistentDims: Math.abs(screen.width - window.innerWidth) > screen.width, // impossible geometry
      noWebGL,
      cdpDetected: !!window.cdc_adoQpoasnfa76pfcZLmcfl_Array || !!window.__playwright,
    };
  }

  addEventListener('mousemove', (e) => {
    buf.mouseMoves.push({ x: e.clientX, y: e.clientY, t: Date.now() });
    if (buf.mouseMoves.length > 400) buf.mouseMoves.shift();
  }, { passive: true });
  addEventListener('keydown', () => buf.inputEvents.push({ type: 'key', t: Date.now() }), { passive: true });
  addEventListener('click', () => buf.inputEvents.push({ type: 'click', t: Date.now() }), { passive: true });
  addEventListener('scroll', () => buf.scrollEvents++, { passive: true });
  addEventListener('focusin', (e) => {
    buf.focusEvents++;
    if (e.target.matches && e.target.matches('input,textarea') && formStart === null) formStart = Date.now();
  });
  addEventListener('submit', () => { if (formStart) formFillMs = Date.now() - formStart; }, true);

  function flush() {
    if (!ws || ws.readyState !== 1) return;
    ws.send(JSON.stringify({
      type: 'telemetry',
      sessionId,
      data: {
        mouseMoves: buf.mouseMoves.splice(0),
        inputEvents: buf.inputEvents.splice(0),
        scrollEvents: buf.scrollEvents,
        focusEvents: buf.focusEvents,
        pageDwellMs: Date.now() - openedAt,
        formFillMs,
        fingerprint: fingerprint(),
      },
    }));
    buf.scrollEvents = 0; buf.focusEvents = 0; formFillMs = undefined;
  }

  function connect() {
    ws = new WebSocket(wsUrl);
    ws.onopen = () => setInterval(flush, 3000);
    ws.onclose = () => setTimeout(connect, 5000);
  }
  connect();
})();
