// Offline checks only. No cloud credentials, access tokens, commands or external requests.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { prepare } from '../services/newsletter/server.mjs';
const read = (p) => readFileSync(new URL('../' + p, import.meta.url), 'utf8');
const plan = JSON.parse(read('config/production-plan.json')),
  service = plan.futureService;

test('initial project plan is unbound and free, with paid activation held', () => {
  assert.equal(plan.status, 'review-only');
  assert.equal(plan.projectId, 'mybizdigital-production');
  assert.equal(plan.initialPlan, 'Spark');
  for (const k of ['analytics', 'linkBilling', 'productionDeploy', 'dnsChange']) assert.equal(plan[k], false);
  assert.throws(() => read('.firebaserc'), { code: 'ENOENT' });
  assert.equal(service.mode, 'off');
  assert.equal(service.ingressAccess, 'private');
  assert.deepEqual([service.minInstances, service.maxInstances, service.timeoutSeconds], [0, 1, 30]);
  assert.match(read('services/newsletter/Dockerfile'), /MBD_MODE=off/);
});

test('review Hosting configuration is blocked and routes only the newsletter', () => {
  const h = JSON.parse(read('firebase.json')).hosting;
  assert.equal(h.public, 'site');
  assert.match(read('netlify.toml'), /command = "node scripts\/block-deploy.mjs"/);
  assert.equal(h.target, 'production-review-unbound');
  assert.deepEqual(h.predeploy, ['node scripts/block-deploy.mjs']);
  assert.match(read('scripts/block-deploy.mjs'), /^throw new Error/);
  assert.equal(service.route, '/api/newsletter');
  assert.equal(service.region, 'asia-southeast1');
  assert.deepEqual(h.rewrites, [
    { source: service.route, run: { serviceId: service.name, region: service.region } },
  ]);
});

test('proposed identity passes a simulated read-only startup, unrelated projects fail', async () => {
  const calls = [];
  async function fixture(url, opts) {
    calls.push(url);
    if (opts.method && opts.method !== 'GET') throw Error('Write attempted');
    const metadata = 'http://metadata.google.internal/computeMetadata/v1/';
    const response = (text) => new Response(text, { headers: { 'Metadata-Flavor': 'Google' } });
    if (url === metadata + 'project/project-id') return response(plan.projectId);
    if (url === metadata + 'instance/service-accounts/default/email')
      return response(service.runtimeAccount + '@' + plan.projectId + '.iam.gserviceaccount.com');
    if (url === 'https://api.brevo.com/v3/contacts/lists/3')
      return Response.json({ id: 3, name: 'MyBizDigital Newsletter Subscribers' });
    if (url === 'https://api.brevo.com/v3/smtp/templates/5')
      return Response.json({
        id: 5,
        isActive: true,
        sender: { email: 'support@mybizdigital.my' },
        htmlContent: '<a href="{{ params.DOIurl }}">Confirm</a>',
      });
    throw Error('Unexpected request');
  }
  const env = {
    MBD_PROJECT: plan.projectId,
    K_SERVICE: service.name,
    MBD_MODE: service.mode,
    TURNSTILE_SITE_KEY: '0x' + 'q'.repeat(22),
    TURNSTILE_SECRET: 't'.repeat(40),
    BREVO_API_KEY: 'x'.repeat(40),
    LIMIT_KEY: 'h'.repeat(40),
  };
  assert.equal(await prepare(env, fixture), null);
  assert.equal(calls.length, 0);
  env.MBD_MODE = 'verify';
  assert.equal(await prepare(env, fixture), null);
  assert.equal(calls.length, 4);
  for (const suffix of ['staging', 'newsletter', 'authentication']) {
    await assert.rejects(prepare({ ...env, MBD_PROJECT: 'mybizdigital-' + suffix }, fixture));
  }
  assert.equal(calls.length, 4);
});
