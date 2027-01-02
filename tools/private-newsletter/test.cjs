// Run as a preload for the exact Cloud Run command. Intercept every external call.
const assert = require('node:assert/strict');
const http = require('node:http');
const original = http.Server.prototype.listen;
const local = fetch;
let scenario = 'ok';
const project = 'mybizdigital-staging';
Object.assign(process.env,{PORT:'0',K_SERVICE:'mbd-newsletter-023', MBD_PROJECT:project, MBD_MODE:'verify',
  BREVO_API_KEY:'b'.repeat(40),LIMIT_KEY:'q'.repeat(40),TURNSTILE_SECRET:'t'.repeat(40),CUSTOMER_ORIGIN:'https://mybizdigital.my'});
let requests = 0;
global.fetch = async (url,opts) => {
  requests++;
  assert.equal(opts.method || 'GET','GET');
  assert.equal(opts.redirect,'error');
  if (url.startsWith('http://metadata.google.internal/')) {
    assert.equal(opts.headers['api-key'], undefined);
    return new Response(url.endsWith('/email')?'mbd-newsletter-prod@'+project+'.iam.gserviceaccount.com':project,
      {headers:{'Metadata-Flavor':'Google'}});
  }
  assert.equal(opts.headers['api-key'],process.env.BREVO_API_KEY);
  if (url==='https://api.brevo.com/v3/contacts/lists/3') {
    if(scenario==='denied')return new Response('private detail',{status:401});
    return Response.json({id:scenario==='wrong'?4:3,name:'MyBizDigital Newsletter Subscribers'});
  }
  assert.equal(url,'https://api.brevo.com/v3/smtp/templates/5');
  if(scenario==='timeout')throw Error('private detail');
  return Response.json({id:5,isActive:true,sender:{email:'support@mybizdigital.my'},
    htmlContent:scenario==='link'?'bad':'<a href="{{ params.DOIurl }}">ok</a>'});
};
http.Server.prototype.listen=function(port){
  return original.call(this,port,'127.0.0.1',async()=>{
    try {
      const root='http://127.0.0.1:'+this.address().port;
      for (const [path,method] of [['/api/newsletter','GET'],['/api/newsletter','POST'],['/private-check','POST']]){
        assert.equal((await local(root+path,{method})).status,404);
      }
      assert.equal(requests,0);
      for(const [mode,expected] of [['denied','list-401'],['wrong','list-settings'],['timeout','template-connection'],['link','template-link'],['ok','ready']]){
        scenario=mode;
        const r=await local(root+'/private-check');
        assert.equal(r.status,expected==='ready'?200:503);
        assert.deepEqual(await r.json(),{status:expected,delivery:false});
      }
      process.env.MBD_MODE='live';
      assert.equal((await local(root+'/private-check')).status,503);
      console.log('PASS packaged verifier, provider errors, wrong list, invalid link, no delivery or live mode');
    } finally {this.close();}
  });
};
