import assert from 'node:assert/strict';
import {once} from 'node:events';
import {website} from './website-020f.mjs';
let calls=0;
const blocked=()=>{ calls++; throw Error('Unexpected external operation'); };
assert.throws(()=>website({}, {}, blocked), /Invalid staging bindings/);
const app=website({
  MBD_STAGING_RECIPIENT:'qa@example.invalid', MBD_STAGING_QUOTA_KEY:'q'.repeat(32),
  MBD_STAGING_BREVO_KEY:'dummy', MBD_STAGING_TURNSTILE_KEY:'fake'
}, {collection:blocked}, blocked);
app.listen(0,'127.0.0.1');
await once(app,'listening');
try {
  for(const [method,path,status] of [['GET','/api/newsletter',405],['POST','/api/newsletter',403],['POST','/verify',404]]){
    const res=await fetch('http://127.0.0.1:'+app.address().port+path,{
      method,headers:{Origin:'https://mybizdigital-staging.web.app'},signal:AbortSignal.timeout(3000)
    });
    assert.equal(res.status,status);
    assert.match(res.headers.get('cache-control'),/no-store/);
    assert.deepEqual(await res.json(),{status:'unavailable'});
  }
  assert.equal(calls,0);
  console.log('PASS closed routes and zero provider or database calls');
} finally {app.close();}
