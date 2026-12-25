// Cloud Run IAM authenticates operators. Never expose via Hosting or a browser rewrite.
import {createServer} from 'node:http';
import {pathToFileURL} from 'node:url';
import {initializeApp} from 'firebase-admin/app';
import {getFirestore} from 'firebase-admin/firestore';
import {preview} from './preview-config.mjs';
import {reserveQuota, verifyProof} from './newsletter-guards.mjs';

const project = 'mybizdigital-staging';
export function server(env, database, send = fetch) {
  return createServer(async (req,res)=>{
    const finish=(code,status)=> {
      res.writeHead(code,{'Content-Type':'application/json','Cache-Control':'no-store',
        'X-Content-Type-Options':'nosniff'});
      res.end(JSON.stringify({status,delivery:false}));
    };
    try {
      const key=env.MBD_STAGING_QUOTA_KEY, secret=env.MBD_STAGING_TURNSTILE_KEY;
      if(env.GCLOUD_PROJECT!==project || env.K_SERVICE!=='mbd-newsletter-020d' ||
        !env.K_REVISION || env.MBD_STAGING_LIST!==String(preview.list) ||
        env.MBD_PRIVATE_DOI!==undefined || env.FIRESTORE_EMULATOR_HOST ||
        env.MBD_STAGING_BREVO_KEY!==undefined || env.MBD_STAGING_RECIPIENT!==undefined ||
        !/^[0-9a-f]{64}$/.test(key) || !secret?.trim() || secret===key)
        return finish(503,'disabled');
      if(req.method!=='POST' || req.headers['transfer-encoding'] ||
         (req.headers['content-length']??'0')!=='0') return finish(400,'rejected');
      if(req.url==='/probe'){
        // A fixed synthetic subject and isolated counters. No consent or email data.
        const db=database();
        const scope={collection:()=>db.collection('newsletterProbe020d'),
          runTransaction:fn=>db.runTransaction(fn)};
        const reserve=()=>reserveQuota(scope,key,'192.0.2.1','fixture@example.invalid');
        const first=await reserve();
        if(first && (await reserve())) return finish(503,'limit-error');
        return finish(200,first?'quota-verified':'already-limited');
      }
      if(req.url!=='/verify') return finish(404,'unavailable');
      if(req.headers.origin!=='https://'+preview.host) return finish(403,'rejected');
      const ok=await verifyProof(send,req.headers['x-turnstile-token'],secret,preview.host);
      return ok ? finish(200,'proof-verified') : finish(403,'rejected');
    } catch { return finish(503,'unavailable'); }
  });
}

if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href){
  let db;
  server(process.env,()=>db??=getFirestore(initializeApp({projectId:project})))
    .listen(Number(process.env.PORT || 8080),'0.0.0.0');
}
