import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {newsletterHandler} from '../../functions/newsletter.mjs';
import {requestNewsletterConfirmation, prepareNewsletter} from '../../scripts/phase1-newsletter.mjs';

const origin = 'https://mybizdigital-staging.web.app';
const payload = {email:'qa@example.invalid',consent:true};
function fixture(options = {}) {
  const calls = [];
  const route = newsletterHandler({origin, secret: () => 'fixture', admit: () => true,
    send: async (url, init) => {calls.push({url,init});return {status:201};}, ...options});
  const post = async (body, overrides = {}) => {
    const req = {method:'POST', body, rawBody:Buffer.from(JSON.stringify(body)),
      get: name => ({origin,'content-type':'application/json'})[name], ...overrides};
    const res = {set(){return this;},status(n){this.code=n;return this;},
      json(data){return {status:this.code,json:async()=>data};}};
    return route(req,res);
  };
  return {post,calls};
}
test('original desktop navigation source and mobile breakpoint remain intact', async()=>{
  for(const file of ['index.html','assets/site-shell.css']){
    const text = await readFile(new URL('../../'+file,import.meta.url),'utf8');
    assert.match(text,/\.nav-link, \.nav-action \{[^}]*font-size:15px; font-weight:500;/);
    assert.match(text,/\.desktop-nav \{[^}]*gap:31px;/);
    assert.match(text,/@media \(max-width:1023px\)[^@]*\.desktop-nav,\.nav-login,\.nav-signup \{ display:none/);
  }
  const css = await readFile(new URL('../../scripts/phase1-site.css',import.meta.url),'utf8');
  assert.doesNotMatch(css,/\.desktop-nav :is\(|\.mobile-nav-link/);
  assert.match(css,/min-width: 1024px[^@]*\.nav-right \{ flex: 0 1 226px;/);
});
test('inline client through staging handler to mock Brevo, accepted is not confirmed',async()=>{
  const {post,calls}=fixture();
  const result=await requestNewsletterConfirmation(payload,(url,init)=>{
    assert.equal(url,'/api/newsletter');assert.equal(init.mode,'same-origin');
    assert.equal(init.redirect,'error');assert.equal(init.headers['api-key'],undefined);
    return post(JSON.parse(init.body));
  });
  assert.deepEqual(result,{status:'accepted'});
  assert.equal(calls.length,1);
  assert.equal(calls[0].url,'https://api.brevo.com/v3/contacts/doubleOptinConfirmation');
  assert.deepEqual(JSON.parse(calls[0].init.body),{email:payload.email,includeListIds:[3],templateId:5,
    redirectionUrl:origin+'/#mbd-footer-newsletter-title'});
});
test('reject missing consent, invalid payloads and untrusted requests before contacting provider',async()=>{
  const {post,calls}=fixture();
  for(const input of [{},null,{...payload,consent:'true'},{...payload,email:'a@-bad.com'},
      {...payload,email:'x..y@example.com'},{...payload,templateId:1}]){
    assert.equal((await post(input)).status,400);
  }
  for(const [override,code] of [[{method:'GET'},405],[{get:()=>null},403],
      [{get:n=>n==='origin'?origin:'text/plain'},415],[{rawBody:Buffer.alloc(1025)},413]]){
    assert.equal((await post(payload,override)).status,code);
  }
  assert.equal(calls.length,0);
});
test('missing safeguards, bot refusal, missing secret, provider errors and fake responses fail closed',async()=>{
  assert.throws(()=>newsletterHandler({origin,secret:()=>''}));
  for(const opt of [{admit:()=>false},{secret:()=>''},{admit:()=>{throw Error('private')}}]){
    const {calls,post}=fixture(opt);
    assert.notEqual((await post(payload)).status,202); assert.equal(calls.length,0);
  }
  for(const send of [async()=>({status:400}),async()=>({status:429}),async()=>{throw Error('private');}]){
    const {post}=fixture({send});
    assert.deepEqual(await (await post(payload)).json(),{status:'unavailable'});
  }
  for(const status of [200,202,500]){
    await assert.rejects(requestNewsletterConfirmation(payload,async()=>({status,json:async()=>({status:'confirmed'})})));
  }
});
test('file preview checks validity and consent locally and never reports a subscription',async()=>{
  const listeners={}, email={value:payload.email,reportValidity:()=>true,addEventListener(){}};
  const button={addEventListener:(name,fn)=>{listeners[name]=fn;}};
  const check={checked:false,reportValidity:()=>check.checked};
  const note={style:{}};
  const box={querySelector:s=>s==='input'?email:button,setAttribute(){}};
  const footer={querySelector:s=>s==='#newsletter-status'?note:s.endsWith('box')?box:{replaceWith(){}}};
  globalThis.document={createElement:()=>({querySelector:()=>check})};
  try{
    prepareNewsletter(footer,null);
    await listeners.click(); assert.match(note.textContent,/Local preview only/);
    check.checked=true; await listeners.click();assert.match(note.textContent,/No email sent or subscription created/);
  }finally{delete globalThis.document;}
});
