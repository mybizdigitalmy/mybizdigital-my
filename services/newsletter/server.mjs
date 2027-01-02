// Node 24, no third-party packages. Deploy only this runtime directory after approval.
import { createServer } from 'node:http';
import { identity, limiter } from './limits.mjs';

const host = 'mybizdigital.my',
  origin = 'https://' + host,
  api = 'https://api.brevo.com/v3/';
const challenge = 'https://challenges.cloudflare.com/turnstile/v0/siteverify';
const fail = () => {
  throw Error('Configuration or provider unavailable');
};
const validEmail = (s) =>
  typeof s === 'string' &&
  s.length <= 254 &&
  s.split('@')[0].length <= 64 &&
  /^[a-z0-9_+%'-]+(?:\.[a-z0-9_+%'-]+)*@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/i.test(s);

export async function prepare(env, send = fetch, now = Date.now()) {
  const {
    MBD_PROJECT: project,
    MBD_MODE: mode,
    TURNSTILE_SITE_KEY: sitekey,
    TURNSTILE_SECRET: secret,
    BREVO_API_KEY: brevo,
    LIMIT_KEY: pepper,
    TEST_RECIPIENT: recipient,
  } = env;
  if (!mode || mode === 'off') return null;
  const once = mode === 'supervised',
    end = Date.parse(env.TEST_END);
  if (
    !['verify', 'supervised', 'live'].includes(mode) ||
    env.K_SERVICE !== 'mbd-newsletter-023' ||
    !/^mybizdigital-(?:prod|production)(?:-[a-z0-9]{1,8})?$/.test(project) ||
    ![brevo, secret, pepper].every((s) => typeof s === 'string' && /^[!-~]{32,}$/.test(s)) ||
    new Set([brevo, secret, pepper]).size !== 3 ||
    !/^0x[a-zA-Z0-9_-]{18,64}$/.test(sitekey) ||
    (once
      ? !validEmail(recipient) || !(end > now && end <= now + 600000)
      : recipient !== undefined || env.TEST_END !== undefined)
  )
    fail();
  await identity(send, project);
  const request = (path, body) =>
    send(api + path, {
      redirect: 'error',
      method: body ? 'POST' : 'GET',
      headers: { 'api-key': brevo, 'Content-Type': 'application/json' },
      signal: AbortSignal.timeout(body ? 7000 : 4000),
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
  const [list, tpl] = await Promise.all(
    ['contacts/lists/3', 'smtp/templates/5'].map(async (path) => {
      const r = await request(path);
      if (r.status !== 200) fail();
      return r.json();
    }),
  );
  if (
    list.id !== 3 ||
    list.name !== 'MyBizDigital Newsletter Subscribers' ||
    tpl.id !== 5 ||
    tpl.isActive !== true ||
    tpl.sender?.email !== 'support@mybizdigital.my' ||
    !/href\s*=\s*["']{{\s*params\.DOIurl\s*}}["']/.test(tpl.htmlContent)
  )
    fail();
  if (mode === 'verify') return null;
  const reserve = limiter(send, project, pepper);
  const available = () => !once || Date.now() < end;
  return {
    available,
    sitekey,
    once,
    async submit(email, token) {
      if (!available() || (once && recipient !== email)) return 403;
      if (typeof token !== 'string' || !/^[!-~]{1,2048}$/.test(token)) return 400;
      const validation = await send(challenge, {
        method: 'POST',
        redirect: 'error',
        signal: AbortSignal.timeout(4000),
        body: new URLSearchParams({ secret, response: token }),
      });
      if (validation.status !== 200) fail();
      const result = await validation.json();
      if (result.success !== true || result.action !== 'newsletter' || result.hostname !== host) return 403;
      if (!(await reserve(email, token, once))) return 429;
      const found = await request('contacts/' + encodeURIComponent(email) + '?identifierType=email_id');
      // Existing contacts, including suppressed or other-list contacts, never get changed.
      if (found.status === 200) {
        await found.body?.cancel();
        return 202;
      }
      if (found.status !== 404 || (await found.json()).code !== 'document_not_found') fail();
      if (!available()) return 403;
      const r = await request('contacts/doubleOptinConfirmation', {
        email,
        includeListIds: [3],
        templateId: 5,
        redirectionUrl: origin + '/#mbd-footer-newsletter-title',
      });
      await r.body?.cancel();
      if (r.status !== 201) fail();
      return 202;
    },
  };
}
export function server(runtime) {
  let next = 0,
    requests = 0;
  return createServer({ requestTimeout: 10000, headersTimeout: 8000 }, async (req, res) => {
    function reply(code, data = { status: 'unavailable' }) {
      res.writeHead(code, {
        'Content-Type': 'application/json',
        'Cache-Control': 'private, no-store',
        'X-Content-Type-Options': 'nosniff',
      });
      res.end(JSON.stringify(data));
    }
    try {
      if (req.url !== '/api/newsletter') return reply(404);
      if (!runtime?.available()) return reply(503);
      if (req.method === 'GET')
        return reply(200, { status: 'newsletter-023', sitekey: runtime.sitekey, supervised: runtime.once });
      if (req.method !== 'POST') return reply(405);
      const h = req.headers;
      if (h.origin !== origin || (h['sec-fetch-site'] && h['sec-fetch-site'] !== 'same-origin'))
        return reply(403);
      if (
        h['content-encoding'] ||
        !/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(h['content-type'] || '')
      )
        return reply(415);
      if (Number(h['content-length']) > 1024) return reply(413);
      let bytes = 0;
      const chunks = [];
      for await (const chunk of req) {
        bytes += chunk.length;
        if (bytes > 1024) return reply(413);
        chunks.push(chunk);
      }
      let input;
      try {
        input = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(Buffer.concat(chunks)));
      } catch {
        return reply(400);
      }
      if (input?.consent !== true || Object.keys(input).length !== 2 || !validEmail(input.email))
        return reply(400);
      if (Date.now() >= next) {
        next = Date.now() + 60000;
        requests = 0;
      }
      if (++requests > 20) return reply(429);
      const code = await runtime.submit(input.email, h['x-turnstile-token']);
      return code === 202 ? reply(202, { status: 'accepted' }) : reply(code);
    } catch {
      if (!res.headersSent) reply(503);
    }
  });
}
if (import.meta.main) {
  try {
    const runtime = await prepare(process.env);
    if (process.env.MBD_MODE === 'verify')
      console.log('PASS production identity, list and API template. Delivery disabled.');
    server(runtime).listen(Number(process.env.PORT || 8080), '0.0.0.0');
  } catch {
    console.error('HOLD newsletter startup checks');
    process.exitCode = 1;
  }
}
