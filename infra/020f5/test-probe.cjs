const vm=require('node:vm'),assert=require('node:assert/strict'),crypto=require('node:crypto')
let src=require('node:fs').readFileSync('probe.js','utf8')
async function run(test){
 let handler,calls=[],result
 const env={K_SERVICE:'mbd-newsletter-020d',K_REVISION:'qa',GCLOUD_PROJECT:'mybizdigital-staging',MBD_STAGING_BREVO_KEY:'mock',EXPECTED_SHA:crypto.createHash('sha256').update('192.0.2.1').digest('hex'),CHECK_UNTIL:Date.now()+(test==='closed'?-1:60000)}
 vm.runInNewContext(src,{process:{env},AbortSignal,require:k=>k==='node:crypto'?crypto:{createServer:f=>{handler=f;return {listen(){}}}},fetch:async (url,opts)=>{
   assert.equal(opts.method,'GET');assert.equal(opts.redirect,'error');calls.push(url)
   if(url==='https://api.ipify.org'){assert(!Object.keys(opts.headers).length);return {status:200,text:async()=>test==='wrong_ip'?'192.0.2.2':'192.0.2.1'}}
   assert.equal(url,'https://api.brevo.com/v3/contacts/lists/4')
   assert.equal(opts.headers['api-key'],'mock')
   return {status:test==='brevo_401'?401:200,json:async()=>({id:test==='wrong_list'?3:4,folderId:1,name:'MyBizDigital Staging DOI'})}
 }})
 await handler({url:'/check-020f5',method:test==='blocked'?'POST':'GET'}, {setHeader(){},writeHead(n){result=n;return this},end(x){if(x)result=JSON.parse(x).result}})
 assert.equal(result,test==='blocked'?404:test)
 assert.equal(calls.length,['closed','blocked'].includes(test)?0:test==='wrong_ip'?1:2)
 console.log('PASS',test)
}
;(async()=>{for(const test of ['verified','closed','wrong_ip','wrong_list','brevo_401','blocked'])await run(test)})()
