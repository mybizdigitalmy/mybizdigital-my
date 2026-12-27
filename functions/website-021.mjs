// Staging candidate. No listener, ambient credentials, fallback mail transport or production mode.
import {createServer} from 'node:http';
import {newsletterHandler} from './newsletter.mjs';
import {reserveQuota, verifyProof} from './newsletter-guards.mjs';
import {preview} from './preview-config.mjs';

const origin='https://'+preview.host;
const endpoint='/api/newsletter';
const contacts='https://api.brevo.com/v3/contacts/';
export function candidate({project,service,enabled=false,db,send,turnstile,brevo,pepper}={}) {
  if (project!=='mybizdigital-staging' || service!=='mbd-newsletter-020f' ||
      preview.host!=='mybizdigital-staging.web.app' || preview.list!==4 || preview.template!==5)
    throw Error('Wrong staging destination');
  if (enabled===true && (!db || typeof db.runTransaction!=='function' ||
      typeof send!=='function' || typeof pepper!=='string' || pepper.length<32 ||
      ![turnstile,brevo,pepper].every(k=>typeof k==='string' && k.trim() && k===k.trim()) ||
      new Set([turnstile,brevo,pepper]).size!==3)) throw Error('Missing staging dependencies');

  const handle=newsletterHandler({
    origin,listId:4,secret:()=>brevo,
    async admit(req,email){
      const token=req.get('x-turnstile-token');
      if (!await verifyProof(send,token,turnstile,preview.host)) return false;
      // Conservative shared staging pool. No untrusted forwarded address or IP sent to Turnstile.
      return reserveQuota(db,pepper,'0.0.0.0',email,Date.now(),token);
    },
    async send(url,options){
      const data=JSON.parse(options.body);
      if(url!==contacts+'doubleOptinConfirmation' || options.method!=='POST' ||
         data.templateId!==5 || JSON.stringify(data.includeListIds)!=='[4]' ||
         data.redirectionUrl!==origin+'/#mbd-footer-newsletter-title') throw Error('Invalid destination');
      const lookup=await send(contacts+encodeURIComponent(data.email)+'?identifierType=email_id',{
        method:'GET',redirect:'error',headers:{'api-key':brevo},signal:AbortSignal.timeout(4000)
      });
      // Existing or suppressed contacts get the same neutral response. Never change their status.
      if(lookup.status===200) {
        // 201 is internal to the shared handler. Its HTTP response is a neutral 202
        // (processed), with no claim that Brevo accepted a new message.
        await lookup.body?.cancel();
        return {status:201};
      }
      if(lookup.status!==404 || (await lookup.json()).code!=='document_not_found') throw Error('Lookup unavailable');
      return send(url,{...options,signal:AbortSignal.timeout(7000)});
    }
  });
  let until=0, attempts=0;
  return createServer({requestTimeout:10000,headersTimeout:8000},async(req,res)=>{
    function reply(code,status='unavailable'){
      res.writeHead(code,{'Content-Type':'application/json','Cache-Control':'private, no-store','X-Content-Type-Options':'nosniff'});
      res.end(JSON.stringify({status}));
    }
    try {
      if(req.url!==endpoint) return reply(404);
      if(enabled!==true) return reply(503);
      if(req.method==='GET') return reply(200,'staging-021');
      if(req.method!=='POST') return reply(405);
      const get=name=>req.headers[name];
      if(get('origin')!==origin) return reply(403);
      if(get('content-encoding')) return reply(415);
      if(Date.now()>=until){until=Date.now()+60000;attempts=0;}
      if(++attempts>10) return reply(429);
      const chunks=[];
      let bytes=0;
      for await(const chunk of req){
        bytes+=chunk.length;
        if(bytes>1024) return reply(413);
        chunks.push(chunk);
      }
      const rawBody=Buffer.concat(chunks);
      let body;
      try {body=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(rawBody));}
      catch {return reply(400);}
      await handle({method:req.method,get,body,rawBody},{
        set:()=>({status:code=>({json:result=>reply(code,result.status)})})
      });
    } catch { if(!res.headersSent) reply(503); }
  });
}
