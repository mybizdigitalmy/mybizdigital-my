// Run from the repository root. Default rebuilds the approved source. --prepared uses the archived output.
import {execFileSync} from 'node:child_process';
import {cp,readFile,readdir,writeFile,rm,lstat} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {relative,dirname,join} from 'node:path/posix';
import assert from 'node:assert/strict';
const read=p=>readFile(p,'utf8');
const out='dist-021';
const args=process.argv.slice(2);
assert(!args.length || JSON.stringify(args)==='["--prepared"]');
if(!args.length)execFileSync(process.execPath,['scripts/build-phase1-staging.mjs'],{stdio:'inherit'});
const host=JSON.parse(await read('firebase.staging.phase1.json')).hosting;
assert.equal(host.target,'staging-site');
assert.deepEqual(JSON.parse(await read('.firebaserc')).targets,{'mybizdigital-staging':{hosting:{'staging-site':['mybizdigital-staging']}}});
assert.deepEqual(JSON.parse(await read('firebase.021.json')),{hosting:{...host,public:out,
  predeploy:['node scripts/block-020a-deploy.mjs'],
  rewrites:[{source:'/api/newsletter',run:{serviceId:'mbd-newsletter-020f',region:'asia-southeast1'}}]}});
assert.equal((await read('dist/robots.txt')).trim(),'User-agent: *\nDisallow: /');
const files=[];
for(const f of (await readdir('dist',{recursive:true})).sort()){
  const st=await lstat(join('dist',f));
  assert(!st.isSymbolicLink() && !/(^|\/)\.|^api\/|^sitemap|\.(?:map|py|zip|env|cjs|mjs)$/i.test(f),f);
  if(st.isFile()) files.push(f);
}
assert.equal(files.length,210);
if(args.length){
  const digest=createHash('sha256');
  for(const file of files) digest.update(file+'\0'+createHash('sha256').update(await readFile(join('dist',file))).digest('hex')+'\n');
  assert.equal(digest.digest('hex'),'c8688dbd6a6812797fc7aa5243e77070417c8dd3ae13112c70494ae08d09b45d','unexpected archived site');
}
for(const name of ['phase1-site.js','phase1-site.css','theme.css'])
  assert.equal(await read('dist/assets/'+name),await read('scripts/'+name));
const pages=files.filter(f=>f.endsWith('.html'));
assert.equal(pages.length,52);
await rm(out,{recursive:true,force:true});
await cp('dist',out,{recursive:true});

// Only the shared presentation helper, widget and public site settings enter the browser bundle.
const ui=await read('scripts/phase1-newsletter.mjs');
const widget=await read('scripts/website-020f.mjs');
const {preview}=await import('../functions/preview-config.mjs');
const {host:hostname,sitekey,action}=preview;
assert.equal(hostname,'mybizdigital-staging.web.app');
assert.equal(action,'newsletter');
assert(ui.includes('export function prepareNewsletter') && ui.includes('// Only attach') && widget.includes('function challenge(slot)'));
const helper=ui.slice(ui.indexOf('export function prepareNewsletter'),ui.indexOf('// Only attach'))
  .replace('export function','function')
  .replace('Almost there! Check your email to confirm your subscription.', 'If eligible, check your inbox and spam folder for a confirmation link.')
  .replace('We could not request confirmation. Please try again later.', 'We could not verify the request. Check your inbox before trying again later.')
  .replace('lock = operator;', 'lock = !simulation;');
const js=["(()=>{'use strict';",'const preview='+JSON.stringify({host:hostname,sitekey,action})+';',
  helper,widget.slice(widget.indexOf('function challenge(slot)')),await read('scripts/newsletter-021.js'), '})();'].join('\n');
assert(!/X-MBD-Test|MBD_STAGING|api-key|operator-020f|doubleOptinConfirmation/i.test(js));
const sha=data=>createHash('sha256').update(data).digest('hex');
assert(js.includes('If eligible') && js.includes('lock = !simulation;') && js.includes('function challenge(slot)'));
const asset='assets/newsletter-'+sha(js).slice(0,16)+'.js';
await writeFile(join(out,asset),js);
let count=0;
for(const page of pages){
  const path=join(out,page);
  let html=await read(path);
  assert(html.includes('noindex') && !/href="[^"]*(?:checkout|cart[.]html)|<form[^>]*netlify/i.test(html),page);
  const expected=!/^(apps|demos)\//.test(page);
  assert.equal((html.match(/id="newsletter-status"/g)||[]).length,Number(expected),page);
  if(!expected)continue;
  assert(html.includes('mbd-phase1-newsletter-unavailable') && html.includes('id="mbd-site-footer"') && html.includes('</body>'),page);
  if(page==='privacy-policy.html'){
    const wording=[
      ['Website newsletter sign-up is currently unavailable.', 'Where sign-up is enabled, Cloudflare Turnstile checks for automated requests. We use technical data and coded records of consent requests to prevent abuse.'],
      ['Pendaftaran surat berita di laman ini belum tersedia.', 'Apabila pendaftaran tersedia, Cloudflare Turnstile menyemak permintaan automatik. Kami menggunakan data teknikal dan rekod permintaan persetujuan berkod untuk mencegah penyalahgunaan.']
    ];
    for(const [from,to] of wording){assert(html.includes(from));html=html.replace(from,to);}
  }
  await writeFile(path,html.replace('</body>','<script defer src="'+relative(dirname(page),asset)+'"></script></body>'));
  count++;
}
assert.equal(count,21);
const manifest={};
for(const f of [...files,asset].sort()) manifest[f]=sha(await readFile(join(out,f)));
await writeFile('manifest-021.json',JSON.stringify(manifest,null,2)+'\n');
console.log('PASS 52 staging pages, 21 footers and 31 unchanged demos/apps.',asset);
