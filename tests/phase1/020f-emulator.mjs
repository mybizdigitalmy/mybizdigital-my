import {fixture} from './020f.test.mjs';
import {createRequire} from 'node:module';
import test from 'node:test';
import assert from 'node:assert/strict';
const req=createRequire(new URL('../../functions/package.json',import.meta.url));
assert.equal(process.env.FIRESTORE_EMULATOR_HOST,'127.0.0.1:8086');
const db=req('firebase-admin/firestore').getFirestore(req('firebase-admin/app').initializeApp({projectId:'demo-mbd-020d'}));
test('two simultaneous website workers reserve only one confirmation',async t=>{
  const a=await fixture(t,{},db), b=await fixture(t,{},db);
  const results=await Promise.all([a.post(),b.post(undefined,{'x-turnstile-token':'second'})]);
  assert.deepEqual(results.sort(),[202,429]);
  assert.equal([...a.calls,...b.calls].filter(c=>c.url.endsWith('doubleOptinConfirmation')).length,1);
  assert.ok((await db.doc('newsletterConsent/website-020f-once').get()).exists);
  assert.equal((await db.collection('newsletterLimits').get()).size,3);
});
