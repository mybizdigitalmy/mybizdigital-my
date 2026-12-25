import assert from 'node:assert/strict';
import test from 'node:test';
import {privateHandler, newsletterPrivate} from '../../functions/private-staging.mjs';

const email = 'owner@example.invalid';
const env = {GCLOUD_PROJECT:'mybizdigital-staging',K_SERVICE:'private',K_REVISION:'test',
  MBD_PRIVATE_DOI:'enabled',MBD_STAGING_LIST:'4'};
const credentials = {email,api:'mock',challenge:'fixture',pepper:'q'.repeat(40)};
function fixture(config={}, keys={}, result=201, proof={}) {
  const calls=[], rows=new Map();
  const db = {collection:name=>({doc:id=>name+'/'+id}),runTransaction:fn=>fn({
    get:async id=>({exists:rows.has(id),data:()=>rows.get(id)}),
    create:(id,data)=>rows.set(id,data), set:(id,data)=>rows.set(id,data)
  })};
  const run=privateHandler({
    env:{...env,...config},credentials:()=>({...credentials,...keys}),getDb:()=>db,
    send:async(url,options)=>{
      calls.push({url,options});
      if(url.startsWith('https://challenges.cloudflare.com/')) return {status:200,json:async()=>({
        success:true,hostname:'mybizdigital-staging.web.app',action:'newsletter',...proof})};
      return {status:result};
    }
  });
  const post=async (body={email,consent:true}, token='test')=>run({
    method:'POST',body,rawBody:Buffer.from(JSON.stringify(body)),get:k=>({
      'content-type':'application/json',origin:'https://mybizdigital-staging.web.app',
      'x-turnstile-token':token,'x-forwarded-for':'192.0.2.100'})[k]},
    {set(){return this},status(code){this.code=code;return this},json(data){return {code:this.code,...data}}});
  return {calls,rows,post};
}
test('private Singapore function, bounded resources and scoped secret bindings',()=>{
  const m=newsletterPrivate.__endpoint;
  assert.deepEqual(m.region,['asia-southeast1']);
  assert.deepEqual(m.httpsTrigger.invoker,['private']);
  assert.deepEqual([m.minInstances,m.maxInstances,m.concurrency,m.timeoutSeconds],[0,1,1,20]);
  assert.equal(m.serviceAccountEmail,'mbd-newsletter@mybizdigital-staging.iam.gserviceaccount.com');
  assert.equal(m.secretEnvironmentVariables.length,4);
});
test('reject missing activation, unsafe list, runtime or project before any provider call',async()=>{
  for(const override of [{MBD_PRIVATE_DOI:''},{GCLOUD_PROJECT:'production'},{K_SERVICE:''},
      {FUNCTIONS_EMULATOR:'true'},{FIRESTORE_EMULATOR_HOST:'localhost'},
      ...['','2','91','04','3','03','4.5','-1','bad','1e2'].map(MBD_STAGING_LIST=>({MBD_STAGING_LIST}))]){
    const f=fixture(override);
    assert.equal((await f.post()).code,503);
    assert.equal(f.calls.length,0);
  }
});
test('missing secrets, non-test recipient and missing consent fail closed',async()=>{
  for(const k in credentials){
    const f=fixture({},{[k]:''});
    assert.equal((await f.post()).code,503);
    assert.equal(f.calls.length,0);
  }
  const f=fixture();
  assert.equal((await f.post({email:'other@example.invalid',consent:true})).code,429);
  assert.equal((await f.post({email,consent:false})).code,400);
  assert.equal(f.calls.length,0);
});
test('isolated DOI, no proxy header trust, no raw email in receipts or duplicate send',async()=>{
  const f=fixture();
  assert.deepEqual(await f.post(),{code:202,status:'accepted'});
  assert.equal(f.calls[0].options.body.has('remoteip'),false);
  assert.equal(f.calls[1].url,'https://api.brevo.com/v3/contacts/doubleOptinConfirmation');
  assert.deepEqual(JSON.parse(f.calls[1].options.body),{email,includeListIds:[4],templateId:5,
    redirectionUrl:'https://mybizdigital-staging.web.app/#mbd-footer-newsletter-title'});
  assert.equal(JSON.stringify([...f.rows]).includes(email),false);
  assert.equal((await f.post()).code,429);
  assert.equal((await f.post(undefined,'new')).code,429);
  assert.equal(f.calls.filter(c=>c.url.includes('brevo')).length,1);
});
test('bad proof and provider rejection never report acceptance',async()=>{
  const f=fixture({}, {},201,{hostname:'elsewhere'});
  assert.equal((await f.post()).code,429);
  assert.equal(f.rows.size,0);
  assert.deepEqual(await fixture({}, {},503).post(),{code:503,status:'unavailable'});
});
