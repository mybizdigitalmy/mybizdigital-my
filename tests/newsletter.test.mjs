import { prepare, server } from '../services/newsletter/server.mjs';
import { once } from 'node:events';
import test from 'node:test';
import assert from 'node:assert/strict';
const origin = 'https://mybizdigital.my',
  email = 'qa@example.invalid';
const base = {
  K_SERVICE: 'mbd-newsletter-023',
  MBD_MODE: 'live',
  MBD_PROJECT: 'mybizdigital-staging',
  TURNSTILE_SITE_KEY: '0x' + 't'.repeat(22),
  TURNSTILE_SECRET: 'x'.repeat(36),
  BREVO_API_KEY: 'b'.repeat(44),
  LIMIT_KEY: 'p'.repeat(44),
};
const supervised = () => ({
  MBD_MODE: 'supervised',
  TEST_END: new Date(Date.now() + 90000).toISOString(),
  TEST_RECIPIENT: email,
});
async function fixture(t, opts = {}, env = {}) {
  const rows = opts.rows || new Map(),
    calls = [],
    out = [];
  const json = (data, status = 200) =>
    Response.json(data, { status, headers: { 'Metadata-Flavor': 'Google' } });
  let revision = 0;
  const runtime = await prepare({ ...base, ...env }, async (url, o) => {
    const u = new URL(url),
      p = u.pathname;
    calls.push(p);
    assert.equal(o.redirect, 'error');
    if (u.hostname === 'metadata.google.internal') {
      if (p.endsWith('/token')) return json({ access_token: 'test', token_type: 'Bearer' });
      return new Response(
        p.endsWith('/email')
          ? 'mbd-newsletter-prod@' + base.MBD_PROJECT + '.iam.gserviceaccount.com'
          : opts.id || base.MBD_PROJECT,
        { headers: { 'Metadata-Flavor': 'Google' } },
      );
    }
    if (u.hostname === 'challenges.cloudflare.com') {
      assert.equal(o.body.get('secret'), base.TURNSTILE_SECRET);
      return json({ success: true, hostname: 'mybizdigital.my', action: 'newsletter', ...opts.proof });
    }
    if (u.hostname === 'firestore.googleapis.com') {
      assert.equal(o.headers.Authorization, 'Bearer test');
      if (opts.dbFail) return json({}, 503);
      if (p.endsWith(':commit')) {
        const { writes } = JSON.parse(o.body);
        for (const w of writes) {
          const old = rows.get(w.update.name),
            c = w.currentDocument;
          if (old ? c.updateTime !== old.updateTime : c.exists !== false)
            return json({ error: { status: 'ALREADY_EXISTS' } }, 409);
        }
        for (const w of writes) rows.set(w.update.name, { ...w.update, updateTime: String(++revision) });
        return json({ writeResults: writes.map(() => ({})), commitTime: 'ok' });
      }
      return rows.has(p.slice(4))
        ? json(rows.get(p.slice(4)))
        : json({ error: { status: 'NOT_FOUND' } }, 404);
    }
    assert.equal(u.origin, 'https://api.brevo.com');
    assert.equal(o.headers['api-key'], base.BREVO_API_KEY);
    if (p === '/v3/contacts/lists/3')
      return json({ id: opts.list || 3, name: 'MyBizDigital Newsletter Subscribers' });
    if (p === '/v3/smtp/templates/5')
      return json({
        id: 5,
        isActive: true,
        htmlContent: '<a href="{{ params.DOIurl }}">',
        sender: { email: 'support@mybizdigital.my' },
        ...opts.template,
      });
    if (o.method === 'GET') return json({ code: opts.code || 'document_not_found' }, opts.lookup || 404);
    assert.equal(p, '/v3/contacts/doubleOptinConfirmation');
    out.push(JSON.parse(o.body));
    if (opts.timeout) throw Error('Timeout');
    return json({}, opts.status || 201);
  });
  const s = server(runtime);
  s.listen(0, '127.0.0.1');
  await once(s, 'listening');
  t?.after(() => s.close());
  const port = s.address().port,
    url = 'http://127.0.0.1:' + port + '/api/newsletter';
  const post = (data = {}, headers = {}) =>
    fetch(url, {
      method: 'POST',
      headers: { origin, 'content-type': 'application/json', 'x-turnstile-token': 'test-token', ...headers },
      body: JSON.stringify({ email, consent: true, ...data }),
    });
  return { port, post, rows, calls, out, url };
}
if (process.argv[2] === 'serve') console.log((await fixture()).port);
else {
  test('unconfigured and read-only verification cannot send', async (t) => {
    for (const mode of ['off', 'verify']) {
      const f = await fixture(t, {}, { MBD_MODE: mode });
      assert.equal((await f.post()).status, 503);
      assert.equal(f.calls.length, mode === 'off' ? 0 : 4);
    }
  });
  test('wrong deployment, expired supervision, missing key and wrong provider metadata fail closed', async (t) => {
    for (const override of [
      { K_SERVICE: 'mbd-newsletter-020f' },
      { MBD_PROJECT: 'mybizdigital-production' },
      { MBD_MODE: 'supervised' },
      { ...supervised(), TEST_END: '2000-01-01' },
      { TEST_RECIPIENT: email },
      { BREVO_API_KEY: '' },
      { TURNSTILE_SITE_KEY: '1x00000000000000000000AA' },
    ])
      await assert.rejects(fixture(t, {}, override));
    for (const opts of [
      { id: 'mybizdigital-production' },
      { list: 4 },
      { template: { isActive: false } },
      { template: { htmlContent: '{{ doubleoptin }}' } },
      { template: { sender: {} } },
    ])
      await assert.rejects(fixture(t, opts));
  });
  test('only minimal, consented, same-origin requests reach the challenge', async (t) => {
    const f = await fixture(t);
    for (const [d, h, code] of [
      [{ email: 'bad' }, {}, 400],
      [{ consent: false }, {}, 400],
      [{ templateId: 1 }, {}, 400],
      [{}, { origin: 'https://mybizdigital-staging.web.app' }, 403],
      [{}, { 'x-turnstile-token': '' }, 400],
      [{}, { 'content-type': 'text/plain' }, 415],
      [{ email: 'x'.repeat(1100) }, {}, 413],
    ])
      assert.equal((await f.post(d, h)).status, code);
    assert.equal(f.calls.length, 4);
    const get = await fetch(f.url);
    assert.equal(get.headers.get('cache-control'), 'private, no-store');
    assert.deepEqual(await get.json(), {
      status: 'newsletter-023',
      sitekey: base.TURNSTILE_SITE_KEY,
      supervised: false,
    });
    assert.equal((await fetch(f.url + '?confirmed=1')).status, 404);
  });
  test('failed or mismatched Turnstile checks never touch Firestore or contacts', async (t) => {
    for (const proof of [{ success: false }, { action: 'other' }, { hostname: 'wrong.invalid' }]) {
      const f = await fixture(t, { proof });
      assert.equal((await f.post()).status, 403);
      assert.equal(f.calls.length, 5);
    }
  });
  test('atomic duplicate and replay limits, exact API payload, no raw email or proof in receipts', async (t) => {
    const f = await fixture(t);
    const both = await Promise.all([
      f.post(),
      f.post({ email: email.toUpperCase() }, { 'x-turnstile-token': 'second' }),
    ]);
    assert.deepEqual(both.map((r) => r.status).sort(), [202, 429]);
    assert.equal(f.out.length, 1);
    assert.deepEqual(f.out[0], {
      email: f.out[0].email,
      includeListIds: [3],
      templateId: 5,
      redirectionUrl: origin + '/#mbd-footer-newsletter-title',
    });
    assert.equal(f.out[0].email.toLowerCase(), email);
    assert.equal(
      (
        await f.post(
          { email: 'other@example.invalid' },
          { 'x-turnstile-token': f.out[0].email === email ? 'test-token' : 'second' },
        )
      ).status,
      429,
    );
    assert.doesNotMatch(JSON.stringify([...f.rows]), /@|test-token|second/);
  });
  test('same neutral response for existing contacts without changes or mail', async (t) => {
    const f = await fixture(t, { lookup: 200 });
    const r = await f.post();
    assert.equal(r.status, 202);
    assert.deepEqual(await r.json(), { status: 'accepted' });
    assert.equal(f.out.length, 0);
  });
  test('unknown failures never lead to retries', async (t) => {
    for (const opts of [
      { dbFail: true },
      { lookup: 401 },
      { code: 'unknown' },
      { timeout: true },
      { status: 429 },
    ]) {
      const f = await fixture(t, opts);
      assert.equal((await f.post()).status, 503);
      assert.equal(f.out.length, opts.timeout || opts.status ? 1 : 0);
      if (f.out.length) assert.equal((await f.post()).status, 429);
    }
  });
  test('shared burst limit persists across addresses and does not trust forwarded headers', async (t) => {
    const f = await fixture(t);
    for (let i = 0; i < 6; i++)
      assert.equal(
        (
          await f.post(
            { email: i + email },
            { 'x-turnstile-token': 't' + i, 'x-forwarded-for': '192.0.2.' + i },
          )
        ).status,
        i < 5 ? 202 : 429,
      );
  });
  test('expired windows reset while the daily ceiling holds', async (t) => {
    const rows = new Map();
    for (let batch = 0; batch < 6; batch++) {
      for (const { fields } of rows.values()) {
        if (fields.count && Number(fields.until.integerValue) < Date.now() + 700000)
          fields.until.integerValue = '1';
      }
      const f = await fixture(t, { rows });
      for (let i = 0; i < 5; i++) {
        const r = await f.post({ email: i + email }, { 'x-turnstile-token': 'challenge-' + batch + '-' + i });
        assert.equal(r.status, batch === 5 ? 429 : 202);
      }
      assert.equal(f.out.length, batch === 5 ? 0 : 5);
    }
  });
  test('unrelated routes, preflights and unsupported bodies do not reach providers', async (t) => {
    const f = await fixture(t);
    assert.equal((await fetch(f.url, { method: 'OPTIONS' })).status, 405);
    assert.equal((await fetch(f.url + '/')).status, 404);
    assert.equal((await f.post({}, { 'sec-fetch-site': 'cross-site' })).status, 403);
    assert.equal((await f.post({}, { 'content-encoding': 'gzip' })).status, 415);
    assert.equal(f.calls.length, 4);
  });
  test('supervised test is restricted to one inbox with a persistent latch', async (t) => {
    const f = await fixture(t, {}, supervised());
    assert.equal((await f.post({ email: 'other@example.invalid' })).status, 403);
    assert.equal((await f.post()).status, 202);
    const g = await fixture(
      t,
      { rows: f.rows },
      { ...supervised(), TEST_RECIPIENT: 'other@example.invalid' },
    );
    assert.equal(
      (await g.post({ email: 'other@example.invalid' }, { 'x-turnstile-token': 'new' })).status,
      429,
    );
    assert.equal(g.out.length, 0);
  });
}
