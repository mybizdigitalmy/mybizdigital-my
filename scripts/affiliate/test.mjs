import assert from 'node:assert/strict';
import {readFileSync as read,readdirSync,existsSync} from 'node:fs';
import {join,resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../../dist/',import.meta.url));
const files=readdirSync(root,{recursive:true}).filter(f=>f.endsWith('.html')&&(!f.includes('/')||/^(affiliate|blog|careers)\//.test(f)));
assert.equal(files.length,21);
for(const f of files){
 const path=join(root,f),html=read(path,'utf8');
 assert(html.includes('noindex'),f);
 const link=html.match(/href="([^"]+)">Affiliate Program<\/a>/)?.[1];
 assert(link,f);
 assert.equal(resolve(dirname(path),link),join(root,'affiliate/index.html'));
 if(!f.startsWith('affiliate/'))continue;
 assert.equal(html.match(/<h1>/g)?.length,1);
 for(const [,url] of html.matchAll(/(?:href|src)="([^"]+)"/g)){
  if(/^(https?:|mailto:|data:|tel:)/.test(url))continue;
  const [file,anchor]=url.split('#');
  const dest=file?resolve(dirname(path),file.split("?")[0]):path;
  assert(existsSync(dest),url);
  if(anchor)assert(read(dest,'utf8').includes('id="'+anchor+'"'),url);
 }
 if(f.endsWith('index.html')){
  assert.equal(html.match(/#stand-/g)?.length,5);
  assert.equal(html.match(/<details>/g)?.length,13);
  assert(html.includes('RM360.00'));
  assert(html.includes('10 stands · RM800') && html.includes('Earn RM80') && html.includes('RM3,600'));
  assert(html.includes('index.html?ref=MBD-A0001#products'));
  assert(read(join(root,'index.html'),'utf8').includes('affiliate/shop-preview.js'));
  assert.deepEqual([...html.matchAll(/data-price="(\d+)"/g)].map(m=>Number(m[1])),[100,800]);
 }
 if(f.endsWith('apply.html')){
  assert.equal(html.match(/<fieldset disabled[^>]*>/g)?.length,6);
  assert(html.includes('src="application.js"'));
  assert(html.includes('Check application'));
  assert(!html.match(/<form\b[^>]*action=/));
 }
}
console.log('PASS: 21 footer destinations, protected pages, five products, FAQ, preview controls and anchors');
