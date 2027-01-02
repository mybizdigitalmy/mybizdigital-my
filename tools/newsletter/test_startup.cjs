// Execute the packaged entry point with the same node -e invocation as Cloud Run.
const assert = require('node:assert/strict');
const http = require('node:http');
const original = http.Server.prototype.listen;
let requests = 0;
let phase = 'network';
const client = fetch;
Object.assign(process.env, {
  PORT: '0', K_SERVICE: 'mbd-newsletter-020f', MBD_MODE: 'live',
  MBD_PROJECT: 'mybizdigital-staging', TURNSTILE_SITE_KEY: '0x' + 't'.repeat(22),
  TURNSTILE_SECRET: 't'.repeat(36), BREVO_API_KEY: 'b'.repeat(44), LIMIT_KEY: 'q'.repeat(40)
});
global.fetch = async (url, opts) => {
  requests++;
  assert.equal(opts.method || 'GET', 'GET');
  if (url.startsWith('http://metadata.google.internal/')) {
    const project = process.env.MBD_PROJECT;
    return new Response(url.endsWith('/email') ? 'mbd-newsletter@'+project+'.iam.gserviceaccount.com' : project,
      {headers:{'Metadata-Flavor':'Google'}});
  }
  if (url.endsWith('/lists/4')) {
    if (phase === 'network') throw Error('do not disclose');
    return Response.json({id:4, folderId:1, name:'MyBizDigital Staging DOI'});
  }
  assert.ok(url.endsWith('/templates/5'));
  return Response.json({id:5, isActive:true, sender:{email:'support@mybizdigital.my'},
    htmlContent:phase === 'bad' ? 'wrong' : '<a href="{{ params.DOIurl }}">OK</a>'});
};
http.Server.prototype.listen = function(port) {
  assert.equal(requests, 0);
  return original.call(this,port,'127.0.0.1',async () => {
    const endpoint='http://127.0.0.1:'+this.address().port+'/api/newsletter';
    try {
      const first=await client(endpoint);
      assert.equal(first.status,503);
      assert.equal(first.headers.get('x-newsletter-check'),'list-connection');
      assert.equal(await first.text(),'{"status":"unavailable"}');
      assert.equal((await client(endpoint,{method:'POST'})).status,503);
      assert.equal(requests,4);
      phase='bad';
      await new Promise(r=>setTimeout(r,4100));
      const second=await client(endpoint);
      assert.equal(second.status,503);
      assert.equal(second.headers.get('x-newsletter-check'),'template-link');
      phase='ok';
      await new Promise(r=>setTimeout(r,4100));
      assert.equal((await client(endpoint)).status,200);
      assert.equal((await client(endpoint,{method:'POST'})).status,403);
      assert.equal(requests,12);
      console.log('PASS port first, connection delay, invalid link, blocked POST and recovery');
    } finally {this.close();}
  });
};
