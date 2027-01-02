// Bind before network I/O. Only a successful preflight can enable the request handler.
function startNewsletter(env, send = fetch, clock = Date.now) {
  let active, pending, retryAt = 0, reason = 'initializing';
  async function initialize() {
    let step = 'configuration';
    try {
      const runtime = await prepare(env, send, clock(), (s) => { step = s; });
      if (!runtime) throw Error();
      active = server(runtime).listeners('request')[0];
    } catch {
      reason = step;
      retryAt = clock() + 4000;
    } finally {
      pending = null;
    }
  }
  return createServer({requestTimeout: 10000, headersTimeout: 8000}, async (req, res) => {
    if (req.url === '/api/newsletter' && !active && clock() >= retryAt) {
      pending ??= initialize();
      await pending;
    }
    if (active) return active(req, res);
    res.writeHead(503, {
      'Content-Type': 'application/json',
      'Cache-Control': 'private, no-store',
      'Retry-After': '4',
      'X-Newsletter-Check': reason,
    });
    res.end('{"status":"unavailable"}');
  });
}
startNewsletter(process.env).listen(Number(process.env.PORT), '0.0.0.0');
