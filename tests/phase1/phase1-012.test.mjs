import test from 'node:test';
import assert from 'node:assert/strict';
import {reserveQuota, stagingNewsletter} from '../../functions/staging-newsletter.mjs';
import {mountStagingNewsletter} from '../../scripts/staging-newsletter.mjs';

const hostname = 'mybizdigital-staging.web.app';
const origin = 'https://' + hostname;
const email = 'qa@example.invalid';
const ip = '192.0.2.10';
const pepper = 'x'.repeat(32);
function store() {
  const rows = new Map();
  let queue = Promise.resolve();
  return {rows, collection:()=>({doc:id=>id}),runTransaction(fn) {
    queue = queue.then(()=>fn({get:id=>({exists:rows.has(id),data:()=>rows.get(id)}),create:(id,data)=>rows.set(id,data),set:(id,data)=>rows.set(id,data)}));
    return queue;
  }};
}
function fixture({proof={}, client=ip, provider=201, db=store()}={}) {
  const sent=[], used=new Set();
  const handler=stagingNewsletter({
    projectId:'mybizdigital-staging', db, clientAddress:()=>client, quotaKey:()=>pepper,
    turnstileKey:()=> 'verification-fixture', brevoKey:()=> 'provider-fixture',
    send:async(url,opts)=>{
      if(url==='https://challenges.cloudflare.com/turnstile/v0/siteverify') {
        const token=opts.body.get('response');
        const success=!used.has(token);
        used.add(token);
        return {status:200,json:async()=>({hostname,action:'newsletter',success,...proof})};
      }
      assert.equal(url,'https://api.brevo.com/v3/contacts/doubleOptinConfirmation');
      sent.push(JSON.parse(opts.body));
      return {status:provider};
    }
  });
  async function post(token, address=email) {
    const body={email:address,consent:true};
    const rawBody=Buffer.from(JSON.stringify(body));
    return handler({method:'POST',body,rawBody,get:k=>({origin,'x-turnstile-token':token,'content-type':'application/json'})[k]},
      {set(){return this;},status(code){this.code=code;return this;},json(value){return {status:this.code,json:async()=>value};}});
  }
  return {sent,post,db};
}
test('staging only, missing or invalid challenge and client IP fail closed',async()=>{
  assert.throws(()=>stagingNewsletter({projectId:'production'}));
  assert.equal(mountStagingNewsletter({origin:'https://mybizdigital.my'}),false);
  for (const options of [{proof:{hostname:'invalid'}},{proof:{action:'login'}},{proof:{success:false}},{client:'unknown'}]) {
    const f=fixture(options);
    assert.equal((await f.post('test')).status,429);
    assert.equal(f.sent.length,0);
    assert.equal(f.db.rows.size,0);
  }
  for (const bad of [undefined,'','a'.repeat(2049),'two words']) assert.equal((await fixture().post(bad)).status,429);
});
test('single-use proof, duplicate address and concurrent requests do not send twice',async()=>{
  const f=fixture();
  const results=await Promise.all([f.post('one'),f.post('two',email.toUpperCase())]);
  assert.deepEqual(results.map(r=>r.status).sort(),[202,429]);
  assert.equal((await f.post('one','another@example.invalid')).status,429);
  assert.equal(f.sent.length,1);
  assert.equal(f.db.rows.size,4);
  const saved=JSON.stringify([...f.db.rows]);
  for(const data of [email,ip,'provider-fixture','verification-fixture']) assert.ok(!saved.includes(data));
});
test('staging quotas enforce per-client and global limits, expiry and secret checks',async()=>{
  const db=store();
  assert.equal(await reserveQuota(db,'',ip,email,0),false);
  for(let i=0;i<25;i++) assert.equal(await reserveQuota(db,pepper,'192.0.2.'+Math.floor(i/5),i+email,0),true);
  assert.equal(await reserveQuota(db,pepper,ip,email,0),false);
  assert.equal(await reserveQuota(db,pepper,ip,email,86400001),true);
  const other=store();
  for(let i=0;i<5;i++) assert.equal(await reserveQuota(other,pepper,ip,i+email,0),true);
  assert.equal(await reserveQuota(other,pepper,ip,email,0),false);
  assert.equal(await reserveQuota(other,pepper,ip,email,600001),true);
});
test('storage failure and provider failure do not confirm or automatically retry',async()=>{
  const broken=fixture({db:{collection(){throw Error('private');}}});
  assert.equal((await broken.post('one')).status,503);assert.equal(broken.sent.length,0);
  const f=fixture({provider:500});
  assert.deepEqual(await (await f.post('one')).json(),{status:'unavailable'});
  assert.equal((await f.post('two')).status,429);assert.equal(f.sent.length,1);
});
test('inline form through challenge, server checks and mock DOI API, without real network',async t=>{
  const f=fixture();
  let options, clicks=0;
  const input={value:email,reportValidity:()=>true,addEventListener(){}};
  const button={addEventListener:(name,fn)=>{button.click=fn;}};
  const check={checked:true,reportValidity:()=>check.checked};
  const note={style:{},before(){}};
  const box={querySelector:key=>key==='input'?input:button,setAttribute(){}};
  const footer={querySelector:key=>key.startsWith('[')?null:key==='#newsletter-status'?note:key.endsWith('box')?box:{replaceWith(){}}};
  globalThis.document={createElement:()=>({querySelector:()=>check})};
  t.after(()=>{delete globalThis.document;});
  const widget={render(el,config){options=config;return 'widget';},reset(){}};
  const transport=async(url,init)=>{
    clicks++;
    assert.equal(url,'/api/newsletter');
    assert.deepEqual(JSON.parse(init.body),{email,consent:true});
    assert.equal(init.headers['api-key'],undefined);
    return f.post(init.headers['X-Turnstile-Token']);
  };
  assert.equal(mountStagingNewsletter({origin,footer,sitekey:'public-fixture',widget,transport}),true);
  await button.click();assert.equal(clicks,0);assert.match(note.textContent,/security check/);
  options.callback('expired');options['expired-callback']();
  await button.click();assert.equal(clicks,0);
  options.callback('valid');await Promise.all([button.click(),button.click()]);
  assert.equal(clicks,1);
  assert.deepEqual(f.sent,[{email,includeListIds:[3],templateId:5,redirectionUrl:origin+'/#mbd-footer-newsletter-title'}]);
  assert.match(note.textContent,/Check your email/);assert.equal(check.checked,false);
});
