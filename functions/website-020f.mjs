import {createHash,timingSafeEqual} from 'node:crypto';
import {createServer} from 'node:http';
import {pathToFileURL} from 'node:url';
import {initializeApp} from 'firebase-admin/app';
import {getFirestore} from 'firebase-admin/firestore';
import {stagingNewsletter} from './staging-newsletter.mjs';

const project = 'mybizdigital-staging';
const service = 'mbd-newsletter-020f';
const origin = 'https://mybizdigital-staging.web.app';
const contacts = 'https://api.brevo.com/v3/contacts/';
const hex = /^[a-f0-9]{64}$/;

function authorized(env, code) {
  const remaining = Number(env.MBD_TEST_UNTIL_MS) - Date.now();
  return env.GCLOUD_PROJECT === project && env.K_SERVICE === service &&
    env.K_REVISION?.startsWith(service+'-') && env.MBD_020F === 'one-confirmation' &&
    !env.FIRESTORE_EMULATOR_HOST && !env.FUNCTIONS_EMULATOR &&
    remaining > 0 && remaining <= 3600000 &&
    hex.test(code) && hex.test(env.MBD_TEST_SHA256) &&
    timingSafeEqual(createHash('sha256').update(code).digest(),Buffer.from(env.MBD_TEST_SHA256,'hex'));
}

// No browser-supplied recipient, template or list is forwarded to the provider.
export function website(env, db, send=fetch) {
  const {MBD_STAGING_RECIPIENT:email,MBD_STAGING_QUOTA_KEY:pepper,
    MBD_STAGING_TURNSTILE_KEY:challenge,MBD_STAGING_BREVO_KEY:api} = env;
  if (![email,pepper,challenge,api].every(v=>typeof v==='string' && v && v.trim()===v) ||
      new Set([email,pepper,challenge,api]).size!==4 || pepper.length<32) throw Error('Invalid staging bindings');

  async function guardedSend(url, options) {
    if (url === 'https://challenges.cloudflare.com/turnstile/v0/siteverify') return send(url,options);
    const data = JSON.parse(options.body);
    if (url!==contacts+'doubleOptinConfirmation' || options.method!=='POST' ||
        data.email!==email || JSON.stringify(data.includeListIds)!=='[4]' ||
        data.templateId!==5 || data.redirectionUrl!==origin+'/#mbd-footer-newsletter-title')
      throw Error('Invalid destination');
    const lookup = await send(contacts+encodeURIComponent(email)+'?identifierType=email_id',{
      method:'GET',redirect:'error',headers:{'api-key':api},signal:AbortSignal.timeout(4000)
    });
    if (lookup.status!==404 || (await lookup.json()).code!=='document_not_found') throw Error('Unavailable');
    // Global one-shot guard survives concurrent workers, key rotation and ambiguous timeouts.
    // Keep even if the provider fails. Never automatically retry or delete it.
    await db.collection('newsletterConsent').doc('website-020f-once').create({
      reservedAt:new Date(), purpose:'staging-020f', list:4, template:5
    });
    if (Date.now() >= Number(env.MBD_TEST_UNTIL_MS)) throw Error('Test window closed');
    return send(url, {...options, signal:AbortSignal.timeout(7000)});
  }
  const handler=stagingNewsletter({projectId:project, db, privateTest:{email,listId:4},
    brevoKey:()=>api,turnstileKey:()=>challenge,quotaKey:()=>pepper,send:guardedSend});
  // Coarse per-instance budget before any external work. Firestore also bounds verified attempts.
  let next=0, attempts=0;
  return createServer(async (req,res)=>{
    const reply=(code,status='unavailable')=>{
      res.writeHead(code,{'Content-Type':'application/json','Cache-Control':'private, no-store',
        'X-Content-Type-Options':'nosniff'});
      res.end(JSON.stringify({status}));
    };
    try {
      if(req.url!=='/api/newsletter') return reply(404);
      if(req.method!=='POST') return reply(405);
      const get=name=>req.headers[name];
      if(get('origin')!==origin || !authorized(env,get('x-mbd-test'))) return reply(403);
      if(Date.now()>=next){next=Date.now()+60000;attempts=0;}
      if(++attempts>10) return reply(429);
      if(get('content-encoding')) return reply(415);
      if(Number(get('content-length'))>1024) return reply(413);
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
      if(!authorized(env,get('x-mbd-test'))) return reply(403);
      await handler({get,body,rawBody,method:req.method},{
        set:()=>({status:code=>({json:result=>reply(code,result.status)})})
      });
    } catch {if(!res.headersSent) reply(503);}
  });
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  const db=getFirestore(initializeApp({projectId:project}));
  const app=website(process.env,db);
  app.requestTimeout=10000;
  app.headersTimeout=8000;
  app.listen(Number(process.env.PORT||8080),'0.0.0.0');
}
