// Create a separate, disposable copy. The default dist stays disabled.
import {cpSync,copyFileSync,readFileSync,readdirSync,writeFileSync,rmSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
import {execFileSync} from 'node:child_process';
const root=fileURLToPath(new URL('../',import.meta.url));
execFileSync(process.execPath,['scripts/build-phase1-staging.mjs'],{cwd:root,stdio:'inherit'});
const out=join(root,'.cache/020a-public');
rmSync(out,{force:true,recursive:true});
cpSync(join(root,'dist'),out,{recursive:true});
for(const name of ['phase1-newsletter.mjs','newsletter-020a-local.mjs'])
  copyFileSync(join(root,'scripts',name),join(out,name));
let count=0;
for(const entry of readdirSync(out,{recursive:true}).filter(x=>x.endsWith('.html'))){
  const path=join(out,entry);
  const html=readFileSync(path,'utf8');
  if(!html.includes('id="newsletter-status"')) continue;
  if(!html.includes('id="mbd-site-footer"')||!html.includes('</body>')) throw Error(entry);
  writeFileSync(path,html.replace('</body>','<script type="module" src="/newsletter-020a-local.mjs"></script></body>'));
  count++;
}
if(count!==21)throw Error('Unexpected footer count '+count);
console.log('Local simulation only on '+count+' pages.');
