import {candidate} from '../../functions/website-021.mjs';
import assert from 'node:assert/strict';
import {once} from 'node:events';
import test from 'node:test';
const origin='https://mybizdigital-staging.web.app';
const config={project:'mybizdigital-staging',service:'mbd-newsletter-020f'};
const email='qa@example.invalid';
async function fixture(t,options={}){
  let queue=Promise.resolve();
  const rows=new Map(),out=[];
  const db={collection:name=>({doc:key=>name+'/'+key}),runTransaction(fn){
    if(options.broken)throw Error();
    return queue=queue.then(()=>fn({get:id=>({exists:rows.has(id),data:()=>rows.get(id)}),
      set:(id,val)=>rows.set(id,val),create:(id,val)=>rows.set(id,val)}));
  }};
  const server=candidate({...config,db,enabled:!options.disabled,turnstile:'challenge',brevo:'fixture',pepper:'p'.repeat(32),
    async send(url,init){
      if(url==='https://challenges.cloudflare.com/turnstile/v0/siteverify')return {status:200,json:async()=>({hostname:options.hostname||new URL(origin).hostname,action:'newsletter',success:true})};
      if(init.method==='GET')return {status:options.lookup||404,json:async()=>({code:'document_not_found'})};
      assert.equal(url,'https://api.brevo.com/v3/contacts/doubleOptinConfirmation');
      out.push(JSON.parse(init.body));
      if(options.timeout)throw Error();
      return {status:201};
    }});
  server.listen(0,'127.0.0.1');await once(server,'listening');
  t?.after(()=>server.close());
  const port=server.address().port;
  const post=(fields={},headers={})=>fetch('http://127.0.0.1:'+port+'/api/newsletter',{method:'POST',
    headers:{origin,'content-type':'application/json','x-turnstile-token':'token',...headers},
    body:JSON.stringify({email,consent:true,...fields})});
  return {port,post,out,rows};
}
if(process.argv[2]==='serve') console.log((await fixture()).port);
else {
test('default closed, wrong project, missing bindings',async t=>{
  assert.throws(()=>candidate({...config,project:'production'}));
  assert.throws(()=>candidate({...config,enabled:true}));
  const f=await fixture(t,{disabled:true});assert.equal((await f.post()).status,503);
});
test('invalid requests fail before delivery',async t=>{
  const f=await fixture(t);
  for(const [body,h,status] of [[{consent:false},{},400],[{email:'bad'},{},400],[{listId:3},{},400],
    [{},{origin:'https://mybizdigital.my'},403],[{},{'x-turnstile-token':''},429],[{email:'a'.repeat(1500)},{},413],
    [{},{'content-type':'text/plain'},415]]) assert.equal((await f.post(body,h)).status,status);
  assert.equal(f.out.length,0);
});
test('one request, exact destination, no plaintext receipt, concurrent duplicate denied',async t=>{
  const f=await fixture(t);
  const result=await Promise.all([f.post(),f.post()]);
  assert.deepEqual(result.map(r=>r.status).sort(),[202,429]);
  assert.deepEqual(f.out,[{email,includeListIds:[4],templateId:5,redirectionUrl:origin+'/#mbd-footer-newsletter-title'}]);
  assert(!JSON.stringify([...f.rows]).includes(email));
  assert.equal((await f.post({email:'another@example.invalid'})).status,429);
});
test('known contact receives identical response without new delivery',async t=>{
  const f=await fixture(t,{lookup:200}), fresh=await fixture(t);
  const a=await f.post(),b=await fresh.post();
  assert.equal(a.status,202);assert.equal(a.status,b.status);assert.equal(await a.text(),await b.text());assert.equal(f.out.length,0);
});
test('proof, database and contact errors fail closed',async t=>{
  for(const options of [{hostname:'other.invalid'},{broken:true},{lookup:401}]){
    const f=await fixture(t,options);
    assert.equal((await f.post()).status,options.hostname?429:503);assert.equal(f.out.length,0);
  }
});
test('uncertain response never retries',async t=>{
  const f=await fixture(t,{timeout:true});
  assert.equal((await f.post()).status,503);
  assert.equal((await f.post({},{'x-turnstile-token':'another'})).status,429);
  assert.equal(f.out.length,1);
});
}
