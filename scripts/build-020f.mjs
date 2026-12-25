// Opt-in candidate only. Preserve the normal staging and release builds.
import {execFileSync} from 'node:child_process';
import {cp,readFile,writeFile,readdir,rm} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('../',import.meta.url)));
const out='dist-020f';
await rm(out,{recursive:true,force:true});
execFileSync(process.execPath,['scripts/build-phase1-staging.mjs'],{stdio:'inherit'});
const cfg=JSON.parse(await readFile('firebase.020f.json','utf8')).hosting;
const base=JSON.parse(await readFile('firebase.staging.phase1.json','utf8')).hosting;
const expected={...base,public:out,predeploy:['node scripts/build-020f.mjs'],
  rewrites:[{source:'/api/newsletter',run:{serviceId:'mbd-newsletter-020f',region:'asia-southeast1'}}]};
if(JSON.stringify(cfg)!==JSON.stringify(expected)) throw Error('Unexpected website configuration');
await cp('dist',out,{recursive:true});
for(const file of ['scripts/phase1-newsletter.mjs','scripts/website-020f.mjs','functions/preview-config.mjs']){
  await cp(file,out+'/assets/'+file.split('/').pop());
}
let count=0;
for(const rel of await readdir(out,{recursive:true})){
  if(!rel.endsWith('.html')) continue;
  const name=out+'/'+rel, html=await readFile(name,'utf8');
  if(!html.includes('id="newsletter-status"')) continue;
  if(!html.includes('noindex') || !html.includes('mbd-phase1-newsletter-unavailable') ||
      !html.includes('id="mbd-site-footer"') || !html.includes('</body>')) throw Error(rel);
  await writeFile(name,html.replace('</body>','<script type="module" src="/assets/website-020f.mjs"></script></body>'));
  count++;
}
if(count!==21) throw Error('Unexpected footer count');
console.log('020F staging candidate only. Integrated',count,'footers.');
