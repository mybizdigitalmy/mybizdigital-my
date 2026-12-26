// Node 24 in the pinned 020D image. Only Turnstile is contacted.
const {createHash,timingSafeEqual}=require('node:crypto')
const {createServer}=require('node:http')
const host='mybizdigital-staging.web.app'
const hash=x=>createHash('sha256').update(x).digest()
function app(env,verifyProof,send=fetch){
  let next=0,attempts=0,done=false,busy=false
  const open=()=>env.K_SERVICE==='mbd-newsletter-020f' && env.K_REVISION?.startsWith('mbd-newsletter-020f-') &&
    env.GCLOUD_PROJECT==='mybizdigital-staging' && env.MBD_MODE==='qa-only' &&
    !env.MBD_STAGING_BREVO_KEY && !env.MBD_STAGING_RECIPIENT && !env.MBD_PRIVATE_DOI &&
    env.MBD_STAGING_TURNSTILE_KEY && Number(env.MBD_END)>Date.now() && Number(env.MBD_END)<=Date.now()+1800000
  return createServer(async (req,res)=>{
    const reply=(code,status='unavailable')=>{
      res.writeHead(code,{'Content-Type':'application/json','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'})
      res.end(JSON.stringify({status,delivery:false}))
    }
    try{
      if(req.url!=='/api/newsletter')return reply(404)
      if(req.method!=='POST')return reply(405)
      const h=req.headers,code=h['x-mbd-test']
      if(!open() || h.origin!=='https://'+host || !/^[a-f0-9]{64}$/.test(code) ||
         !timingSafeEqual(hash(code),Buffer.from(env.MBD_SHA,'hex')))return reply(403)
      if(Date.now()>=next){next=Date.now()+60000;attempts=0}
      if(++attempts>10 || busy || done)return reply(429)
      if(h['content-encoding'] || h['content-type']!=='application/json')return reply(415)
      if(Number(h['content-length'])>1024)return reply(413)
      const parts=[];let size=0
      for await(const chunk of req){
        size+=chunk.length
        if(size>1024)return reply(413)
        parts.push(chunk)
      }
      // Only the literal synthetic fixture can reach verification.
      if(!Buffer.concat(parts).equals(Buffer.from(JSON.stringify({email:'qa@example.invalid',consent:true}))))return reply(400)
      const proof=h['x-turnstile-token']
      if(!/^[!-~]{1,2048}$/.test(proof||'') || !open())return reply(403)
      if(busy||done)return reply(429)
      busy=true
      try{
        const verified=await verifyProof(send,proof,env.MBD_STAGING_TURNSTILE_KEY,host)
        if(!verified||!open())return reply(403)
        done=true
        return reply(200,'qa-verified')
      }finally{busy=false}
    }catch{if(!res.headersSent)reply(503)}
  })
}
if(process.env.K_SERVICE){
  import('file:///app/newsletter-guards.mjs').then(({verifyProof})=>{
    const server=app(process.env,verifyProof)
    server.requestTimeout=10000
    server.listen(Number(process.env.PORT),'0.0.0.0')
  })
}else module.exports=app
