// Verification image entry point. No contact lookup, delivery or database client.
'use strict';
const { createServer } = require('node:http');
const project = 'mybizdigital-staging';
const account = 'mbd-newsletter-prod@' + project + '.iam.gserviceaccount.com';
const metadata = 'http://metadata.google.internal/computeMetadata/v1/';
const provider = 'https://api.brevo.com/v3/';
const origin = 'https://mybizdigital.my';

async function inspect(env, get = fetch) {
  let stage = 'bindings';
  try {
    const keys = [env.BREVO_API_KEY, env.LIMIT_KEY, env.TURNSTILE_SECRET];
    if (env.K_SERVICE !== 'mbd-newsletter-023' || env.MBD_PROJECT !== project ||
        env.MBD_MODE !== 'verify' || env.CUSTOMER_ORIGIN !== origin ||
        env.TURNSTILE_SITE_KEY !== '__SITE_KEY__' || new Set(keys).size !== 3 ||
        keys.some(k => typeof k !== 'string' || !/^[!-~]{32,}$/.test(k))) return stage;
    stage = 'identity';
    for (const [path, expected] of [['project/project-id', project],
      ['instance/service-accounts/default/email', account]]) {
      const res = await get(metadata + path, {redirect: 'error', headers: {'Metadata-Flavor':'Google'},
        signal: AbortSignal.timeout(2500)});
      if (res.status !== 200 || res.headers.get('metadata-flavor') !== 'Google' ||
          (await res.text()).trim() !== expected) return stage;
    }
    for (const [kind, path] of [['list','contacts/lists/3'], ['template','smtp/templates/5']]) {
      stage = kind + '-connection';
      const r = await get(provider + path, {method:'GET', redirect:'error',
        headers:{'api-key':env.BREVO_API_KEY, Accept:'application/json'}, signal:AbortSignal.timeout(6000)});
      if (r.status !== 200) return kind + '-' + r.status;
      stage = kind + '-settings';
      const data = await r.json();
      if (kind === 'list') {
        if (data.id !== 3 || data.name !== 'MyBizDigital Newsletter Subscribers') return stage;
      } else {
        if (data.id !== 5 || data.isActive !== true || data.sender?.email !== 'support@mybizdigital.my') return stage;
        if (!/href\s*=\s*["']{{\s*params\.DOIurl\s*}}["']/.test(data.htmlContent)) return 'template-link';
      }
    }
    return 'ready';
  } catch { return stage; }
}

function verifier(env, get) {
  return createServer(async (req, res) => {
    const allowed = req.method === 'GET' && req.url === '/private-check';
    const status = allowed ? await inspect(env, get) : 'disabled';
    res.writeHead(allowed ? (status === 'ready' ? 200 : 503) : 404,
      {'Cache-Control':'no-store','Content-Type':'application/json'});
    res.end(JSON.stringify({status,delivery:false}));
  });
}
verifier(process.env).listen(Number(process.env.PORT), '0.0.0.0');
