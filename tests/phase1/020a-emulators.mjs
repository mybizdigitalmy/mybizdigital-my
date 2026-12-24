import assert from 'node:assert/strict';
import {randomUUID} from 'node:crypto';
import test from 'node:test';

const origin='http://127.0.0.1:5020';
const base='http://127.0.0.1:8086/v1/projects/demo-mbd-020a/databases/(default)/documents/';
const token=()=> 'local-'+randomUUID();
const addr=()=> randomUUID()+'@example.invalid';
function post(email=addr(), proof=token(), changes={}, headers={}) {
  return fetch(origin+'/api/newsletter',{method:'POST', redirect:'error',
    headers:{origin,'content-type':'application/json','x-turnstile-token':proof,...headers},
    body:JSON.stringify({email,consent:true,...changes})});
}
test('Hosting only accepts consented, checked synthetic input',async()=>{
  for(const [expected,response] of [
    [403, await post(undefined,undefined,{}, {origin:'https://invalid.example'})],
    [400, await post('not-an-email')],
    [400, await post('real@example.org')],
    [400, await post(undefined,undefined,{consent:false})],
    [400, await post(undefined,undefined,{extra:'unexpected'})],
    [413, await post('a'.repeat(1030))],
    [429, await post(undefined,'unverified')]
  ]) assert.equal(response.status,expected,await response.text());
});
test('concurrent requests admit one, consume proof and never claim subscription',async()=>{
  const email=addr();
  const proofs=[token(),token()];
  const pair=await Promise.all(proofs.map(t=>post(email,t)));
  const i=pair.findIndex(r=>r.status===202);
  assert.deepEqual(pair.map(r=>r.status).sort(),[202,429]);
  assert.match(pair[i].headers.get('cache-control'),/no-store/);
  assert.deepEqual(await pair[i].json(),{status:'accepted'});
  assert.equal((await post(addr(),proofs[i])).status,429);
  assert.equal((await post(email)).status,429);
});
test('simulated provider outage returns generic unavailability',async()=>{
  const r=await post('failure@example.invalid');
  assert.equal(r.status,503);
  assert.deepEqual(await r.json(),{status:'unavailable'});
});
test('clients cannot read, list or write private records',async()=>{
  for(const collection of ['newsletterLimits','newsletterConsent','unrelated']){
    const url=base+collection;
    assert.equal((await fetch(url)).status,403);
    assert.equal((await fetch(url+'/example')).status,403);
    assert.equal((await fetch(url+'/example',{method:'PATCH',headers:{'Content-Type':'application/json'},body:'{"fields":{}}'})).status,403);
  }
});
test('emulator-only administrator observes request evidence without contact details',async()=>{
  for(const [collection,count] of [['newsletterLimits',4],['newsletterConsent',2]]){
    const r=await fetch(base+collection,{headers:{authorization:'Bearer owner'},redirect:'error'});
    assert.equal(r.status,200);
    const {documents}=await r.json();
    assert.equal(documents.length,count);
    for(const {fields} of documents){
      assert.ok(fields.expiresAt.timestampValue);
      assert.doesNotMatch(JSON.stringify(fields),/@|127\.0\.0\.1|local-|simulation/);
      if(collection==='newsletterConsent'){
        assert.equal(fields.event.stringValue,'confirmation-requested');
        assert.equal(fields.noticeVersion.stringValue,'footer-020a-v1');
        assert.match(fields.subject.stringValue,/^[a-f0-9]{64}$/);
      }
    }
  }
});
