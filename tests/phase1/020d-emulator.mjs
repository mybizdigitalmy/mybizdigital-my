import {start} from './020d.test.mjs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
const req=createRequire(new URL('../../functions/package.json',import.meta.url));
const host='127.0.0.1:8086',projectId='demo-mbd-020d';
assert.equal(process.env.FIRESTORE_EMULATOR_HOST,host);
const db=req('firebase-admin/firestore').getFirestore(req('firebase-admin/app').initializeApp({projectId}));
test('atomic probe admits once, limits duplicate and persists only synthetic counters',async t=>{
 const post=await start(t,{},()=>db);
 const replies=await Promise.all([post('/probe'),post('/probe')]);
 assert.deepEqual(replies.map(r=>r[1]).sort(),['already-limited','quota-verified']);
 const rows=await db.collection('newsletterProbe020d').get();
 assert.equal(rows.size,3);
 for(const doc of rows.docs){
   assert.match(doc.id,/^[a-f0-9]{64}$/);
   assert.deepEqual(Object.keys(doc.data()).sort(),['count','expiresAt','until']);
   assert.equal(doc.data().count,1);
 }
});
test('anonymous and simulated signed-in clients denied get/list/write',async()=>{
 const encode=o=>Buffer.from(JSON.stringify(o)).toString('base64url');
 const now=Math.floor(Date.now()/1000);
 const token=encode({alg:'none',typ:'JWT'})+'.'+encode({iss:'https://securetoken.google.com/'+projectId,
 aud:projectId,sub:'local',user_id:'local',iat:now,auth_time:now,exp:now+600,firebase:{sign_in_provider:'password'}})+'.';
 for(const headers of [{},{authorization:'Bearer '+token}])
 for(const name of ['newsletterProbe020d','newsletterLimits','newsletterConsent']){
  const base='http://'+host+'/v1/projects/'+projectId+'/databases/(default)/documents/'+name;
  for(const [path,opts] of [['',{}],['/test',{}],['/test',{method:'PATCH',body:'{"fields":{}}'}]]){
   const r=await fetch(base+path,{...opts,headers:{...headers,'content-type':'application/json'}});
   assert.equal(r.status,403,await r.text());
  }
 }
});
