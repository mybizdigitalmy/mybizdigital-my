import test from 'node:test';
import assert from 'node:assert/strict';
import {once} from 'node:events';
import {server} from '../../functions/preview.mjs';
import {preview} from '../../functions/preview-config.mjs';
const settings={GCLOUD_PROJECT:'mybizdigital-staging',K_SERVICE:'mbd-newsletter-020d',
 K_REVISION:'fixture',MBD_STAGING_LIST:'4',MBD_STAGING_QUOTA_KEY:'a'.repeat(64),
 MBD_STAGING_TURNSTILE_KEY:'fake'};
const origin='https://mybizdigital-staging.web.app';
export async function start(t,opts={},db=()=>{throw Error('unavailable')},send=()=>{throw Error('network blocked')}){
 const s=server({...settings,...opts},db,send).listen(0,'127.0.0.1');
 await once(s,'listening');
 t.after(()=>s.close());
 return async (path,headers={},body)=>{
   const r=await fetch('http://127.0.0.1:'+s.address().port+path,{method:'POST',headers,body});
   const json=await r.json();
   assert.equal(json.delivery,false);
   assert.equal(r.headers.get('access-control-allow-origin'),null);
   return [r.status,json.status];
 };
}
test('closed on wrong environment, delivery secrets or activation',async t=>{
 for(const opts of [{GCLOUD_PROJECT:'prod'},{MBD_STAGING_LIST:'3'},{K_SERVICE:'other'},
 {MBD_PRIVATE_DOI:'enabled'},{MBD_STAGING_RECIPIENT:'fake'},{MBD_STAGING_BREVO_KEY:'fake'},
 {MBD_STAGING_QUOTA_KEY:'short'},{MBD_STAGING_TURNSTILE_KEY:''}]){
   const post=await start(t,opts);
   assert.deepEqual(await post('/probe'),[503,'disabled']);
 }
});
test('reject contact payloads, unknown routes and invalid proofs before external calls',async t=>{
 let n=0;
 const post=await start(t,{},undefined,()=>n++);
 assert.equal((await post('/verify',{origin},'{"email":"test@example.invalid"}'))[0],400);
 assert.equal((await post('/api/newsletter'))[0],404);
 assert.equal((await post('/verify',{origin}))[0],403);
 assert.equal((await post('/verify',{'x-turnstile-token':'abc'}))[0],403);
 assert.equal((await post('/probe'))[0],503);
 assert.equal(n,0);
});
test('only Siteverify is called, with expected staging hostname and action',async t=>{
 let proof={success:true,hostname:preview.host,action:preview.action};
 const post=await start(t,{},undefined,async(url,opts)=>{
   assert.equal(url,'https://challenges.cloudflare.com/turnstile/v0/siteverify');
   assert.equal(opts.redirect,'error');
   assert.equal(opts.body.get('response'),'mock');
   return {status:200,json:async()=>proof};
 });
 const verify=()=>post('/verify',{origin,'x-turnstile-token':'mock'});
 assert.deepEqual(await verify(),[200,'proof-verified']);
 for(const override of [{action:'other'},{hostname:'mybizdigital.my'},{success:false}]){
   proof={success:true,hostname:preview.host,action:preview.action,...override};
   assert.equal((await verify())[0],403);
 }
});
test('operator widget is staging-only and clears expired proof',async t=>{
 const {renderStagingProof}=await import('../../scripts/020d-widget.mjs');
 let opts,proof;
 const render=()=>renderStagingProof({}, {render:(_,o)=>{opts=o;return 1}},p=>{proof=p});
 t.after(()=>delete globalThis.location);
 globalThis.location={origin:'https://mybizdigital.my'};
 assert.throws(render);
 globalThis.location={origin};
 assert.equal(render(),1);
 assert.equal(opts.sitekey,'0x4AAAAAAHAzKi8Xiw1_m8aq');
 assert.equal(opts.action,'newsletter');
 opts.callback('fixture'); assert.equal(proof,'fixture');
 opts['expired-callback'](); assert.equal(proof,null);
});
