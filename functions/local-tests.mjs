// Loopback alternative for CI hosts without Unix-domain sockets.
// Uses the same exported v2 handler. Never imports or binds a real Firebase project.
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import express from 'express';
import {newsletter} from './emulator.mjs';
import {deleteApp,getApps} from 'firebase-admin/app';

if(process.env.GCLOUD_PROJECT!=='demo-mbd-020a'||process.env.FIRESTORE_EMULATOR_HOST!=='127.0.0.1:8086')
  throw Error('Requires the local demo Firestore emulator');
process.env.FUNCTIONS_EMULATOR='true';
const app=express();
app.disable('x-powered-by');
app.use((req,res,next)=>{
  res.set('Content-Security-Policy',"connect-src 'self'; form-action 'none'; frame-ancestors 'none'");
  next();
});
app.all('/api/newsletter',express.json({limit:'4kb',verify(req,res,buf){req.rawBody=buf;}}),newsletter);
app.use(express.static('.cache/020a-public'));
const server=app.listen(5020,'127.0.0.1');
await once(server,'listening');
try{
  for(const [bin,...args] of [
    [process.execPath,'--test','tests/phase1/020a-emulators.mjs'],
    ['python','tests/phase1/020a-browser.py']
  ]){
    const child=spawn(bin,args,{stdio:'inherit'});
    const [code]=await once(child,'exit');
    if(code!==0)throw Error('Local integration check failed');
  }
} finally {
  server.close();
  await Promise.all(getApps().map(deleteApp));
}
