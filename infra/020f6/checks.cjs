const assert=require('node:assert/strict')
const app=require('./qa.cjs')
const {once}=require('node:events')
const hash=s=>require('node:crypto').createHash('sha256').update(s).digest('hex')
const code='a'.repeat(64)
const env={K_SERVICE:'mbd-newsletter-020f',K_REVISION:'mbd-newsletter-020f-001',MBD_STAGING_TURNSTILE_KEY:'fixture',MBD_END:Date.now()+300000,GCLOUD_PROJECT:'mybizdigital-staging',MBD_MODE:'qa-only',MBD_SHA:hash(code)}
async function run(){
 let calls=0
 const svc=app(env,async(_,token)=>{calls++;return token==='pass'})
 svc.listen(0,'127.0.0.1')
 await once(svc,'listening')
 const url='http://127.0.0.1:'+svc.address().port+'/api/newsletter'
 try{
 const body=JSON.stringify({email:'qa@example.invalid',consent:true})
 const post=async(status,b=body,h={})=>{
  const r=await fetch(url,{method:'POST',headers:{'content-type':'application/json',origin:'https://mybizdigital-staging.web.app','x-mbd-test':code,'x-turnstile-token':'pass',...h},body:b})
  assert.equal(r.status,status)
  assert.deepEqual(await r.json(),{status:status===200?'qa-verified':'unavailable',delivery:false})
 }
 assert.equal((await fetch(url)).status,405)
 await post(403,body,{origin:'https://mybizdigital.my'})
 await post(403,body,{'x-mbd-test':'b'.repeat(64)})
 env.MBD_END=0;await post(403);env.MBD_END=Date.now()+300000
 env.MBD_STAGING_BREVO_KEY='unexpected';await post(403);delete env.MBD_STAGING_BREVO_KEY
 await post(400,body.replace('qa@','test@'))
 await post(400,body.replace('true','false'))
 await post(413,'x'.repeat(1025))
 await post(415,body,{'content-type':'text/plain'})
 await post(403,body,{'x-turnstile-token':''})
 assert.equal(calls,0)
 await post(403,body,{'x-turnstile-token':'bad'})
 await post(200);await post(429)
 assert.equal(calls,2)
 console.log('PASS 13 HTTP checks')
 }finally{svc.close()}
}
run()
