import pkg from './server.cjs';const {website,statusCheck}=pkg;
import {createHash} from 'node:crypto';
import {once} from 'node:events';
import test from 'node:test';
import assert from 'node:assert/strict';
const origin='https://mybizdigital-staging.web.app';
const email='qa+test@example.invalid', code='d'.repeat(64);
const env={GCLOUD_PROJECT:'mybizdigital-staging',K_SERVICE:'mbd-newsletter-020f',
  K_REVISION:'mbd-newsletter-020f-test',MBD_020F:'one-confirmation',
  MBD_TEST_UNTIL_MS:Date.now()+600000,MBD_TEST_SHA256:createHash('sha256').update(code).digest('hex'),
  BOUNCED_RECIPIENT:'old@example.invalid',RECIPIENT_VERSION:'5',MBD_STAGING_RECIPIENT:email,MBD_STAGING_QUOTA_KEY:'k'.repeat(64),
  MBD_STAGING_TURNSTILE_KEY:'fake-ts',MBD_STAGING_BREVO_KEY:'fake-api'};
function memory(){
  const rows=new Map();
  return {rows,collection:name=>({doc:id=>({id:name+'/'+id,async create(data){
    if(rows.has(this.id))throw Error();rows.set(this.id,data);
  }})}),runTransaction:async f=>f({get:async r=>({exists:rows.has(r.id),data:()=>rows.get(r.id)}),
    set:(r,d)=>rows.set(r.id,d),create:(r,d)=>rows.set(r.id,d)})};
}
export async function fixture(t,opt={},db=memory()){
  const calls=[];
  const server=website({...env,...opt.env},db,async(url,init)=>{
    calls.push({url,init});
    if(url.startsWith('https://challenges.cloudflare.com/'))return {status:200,json:async()=>({
      success:true,hostname:'mybizdigital-staging.web.app',action:'newsletter',...opt.proof})};
    if(init.method==='GET')return {status:opt.lookup??404,json:async()=>({code:opt.reason??'document_not_found'})};
    if(opt.timeout)throw Error('uncertain');
    return {status:opt.delivery??201};
  });
  server.listen(0,'127.0.0.1');await once(server,'listening');
  t.after(()=>server.close());
  const url='http://127.0.0.1:'+server.address().port+'/api/newsletter';
  const post=async(body={email,consent:true},headers={},method='POST')=>{
    const r=await fetch(url,{method,headers:{origin,'x-mbd-test':code,'x-turnstile-token':'fixture-token',
      'content-type':'application/json',...headers},body:method==='GET'?undefined:typeof body==='string'?body:JSON.stringify(body)});
    assert.match(r.headers.get('cache-control'),/no-store/);
    assert.deepEqual(await r.json(),{status:r.status===202?'accepted':'unavailable'});
    return r.status;
  };
  return {calls,post,db,url};
}
test('reject invalid input before any provider traffic',async t=>{
  const {post,calls}=await fixture(t);
  for(const [body,headers,status] of [[undefined,{origin:'https://mybizdigital.my'},403],
    [undefined,{'x-mbd-test':'c'.repeat(64)},403],[undefined,{'content-type':'text/plain'},415],
    [' ',{},400],['a'.repeat(1025),{},413],[{email,consent:false},{},400],
    [{email,consent:true,listId:3},{},400],[{email:'other@example.invalid',consent:true},{},429],
    [undefined,{'x-turnstile-token':''},429]])assert.equal(await post(body,headers),status);
  assert.equal(await post(undefined,{},'GET'),405);assert.equal(calls.length,0);
});
test('environment, time window and tester guard fail closed',async t=>{
  for(const entry of [{GCLOUD_PROJECT:'prod'},{K_SERVICE:'mbd-newsletter-020d'},{MBD_020F:''},
    {MBD_TEST_UNTIL_MS:0},{MBD_TEST_UNTIL_MS:Date.now()+7200000}]){
    const f=await fixture(t,{env:entry});assert.equal(await f.post(),403);assert.equal(f.calls.length,0);
  }
});
test('challenge failures and per-instance attempt limit',async t=>{
  for(const proof of [{success:false},{action:'other'},{hostname:'other.invalid'}]){
    const f=await fixture(t,{proof});
    for(let i=0;i<11;i++)assert.equal(await f.post(),429);
    assert.equal(f.calls.length,10);
  }
});
test('existing contacts, blocklists and uncertain lookups never send',async t=>{
  for(const opt of [{lookup:200},{lookup:401},{lookup:429},{reason:'unknown'}]){
    const f=await fixture(t,opt);assert.equal(await f.post(),503);assert.equal(f.calls.length,2);
  }
});
test('one confirmation to fixed list, minimal receipt, replay denied',async t=>{
  const f=await fixture(t);
  assert.equal(await f.post(),202);assert.equal(await f.post(),429);
  assert.equal(f.calls[1].url,'https://api.brevo.com/v3/contacts/qa%2Btest%40example.invalid?identifierType=email_id');
  assert.deepEqual(JSON.parse(f.calls[2].init.body),{email,includeListIds:[4],templateId:5,redirectionUrl:origin+'/#mbd-footer-newsletter-title'});
  assert.doesNotMatch(JSON.stringify([...f.db.rows]),/example.invalid|fixture-token|fake-api/);
});
test('ambiguous send or rejection keeps permanent lock across workers and quota resets',async t=>{
  for(const opt of [{timeout:true},{delivery:401}]){
    const f=await fixture(t,opt);assert.equal(await f.post(),503);
    const db=memory(),id='newsletterConsent/website-020f7b-once';
    assert.ok(f.db.rows.has(id));db.rows.set(id,f.db.rows.get(id));
    const retry=await fixture(t,{},db);assert.equal(await retry.post(),503);assert.equal(retry.calls.length,2);
  }
});
test('list status limited to pinned recipient and exact list',async()=>{
 const results=[
 [null,404,null,'absent'],[null,200,{},'existing'],['5',404,null,'pending'],['5',200,{email,listIds:[4],emailBlacklisted:false},'confirmed'],
 ['5',200,{email,listIds:[3,4],emailBlacklisted:false},'review'],['5',200,{email,listIds:[4],emailBlacklisted:true},'review'],
 ['5',401,null,'lookup-unavailable'],['4',200,{},'previous']]
 for(const [v,status,json,expected] of results){
 const db={collection:()=>({doc:()=>({get:async()=>({exists:!!v,data:()=>({version:v})})})})}
 const result=await statusCheck(env,db,async(url,init)=>{
 assert.equal(init.method,'GET')
 if(url.endsWith('/lists/4'))return {status:200,json:async()=>({id:4,name:'MyBizDigital Staging DOI',folderId:1})}
 return {status,json:async()=>json??{code:'document_not_found'}}
 })
 assert.equal(result,expected)
 }
})
test('check mode cannot submit',async t=>{
 const f=await fixture(t,{env:{MBD_020F:'read-only'}})
 assert.equal(await f.post(),403);assert.equal(f.calls.length,0)
})
test('two independent workers share permanent reservation',async t=>{
 const db=memory(),a=await fixture(t,{},db),b=await fixture(t,{},db)
 const response=await Promise.all([a.post(),b.post()])
 assert.equal(response.filter(x=>x===202).length,1)
 assert.equal([...a.calls,...b.calls].filter(x=>x.url.endsWith('doubleOptinConfirmation')).length,1)
 assert.equal(db.rows.get('newsletterConsent/website-020f7b-once').version,'5')
})
test('replacement denies old recipient, aliases, missing comparison or old pin',async t=>{
 for(const fields of [{BOUNCED_RECIPIENT:'QA@example.invalid'},{BOUNCED_RECIPIENT:''},{RECIPIENT_VERSION:'4'}]){
  const f=await fixture(t,{env:fields})
  assert.equal(await f.post(),503)
  assert.equal(f.calls.length,1)
  assert.equal(await statusCheck({...env,...fields},null,null),'same-inbox')
 }
 assert.equal(await statusCheck({...env,BOUNCED_RECIPIENT:'a.b@gmail.com',MBD_STAGING_RECIPIENT:'ab+2@googlemail.com'},null,null),'same-inbox')
})
test('keeps original receipt intact',async t=>{
 const db=memory(), key='newsletterConsent/website-020f-once'
 db.rows.set(key,{version:'4'})
 const f=await fixture(t,{},db)
 assert.equal(await f.post(),202)
 assert.deepEqual(db.rows.get(key),{version:'4'})
 assert.equal(db.rows.get('newsletterConsent/website-020f7b-once').version,'5')
})
