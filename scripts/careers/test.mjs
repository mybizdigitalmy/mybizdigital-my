import {readFileSync,readdirSync,existsSync} from 'node:fs';
import {join,dirname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../../dist/',import.meta.url));
const pages=readdirSync(root,{recursive:true}).filter(p=>p.endsWith('.html')&&(!p.includes('/')||/^(careers|blog)\//.test(p)));
assert.equal(pages.length,18);
for(const file of pages){
 const path=join(root,file),page=readFileSync(path,'utf8');
 assert(page.includes('noindex'),file);
 assert(page.includes('careers/index.html">Careers</a>'),file);
 if(!file.startsWith('careers/'))continue;
 assert.equal(page.match(/<h1>/g)?.length,1);
 for(const [,link] of page.matchAll(/(?:href|src)="([^"]+)"/g)){
   if(/^(https?:|mailto:|data:|tel:)/.test(link))continue;
   const [name,anchor]=link.split('#');
   const dest=name?resolve(dirname(path),name):path;
   assert(existsSync(dest),link);
   if(anchor)assert(readFileSync(dest,'utf8').includes('id="'+anchor+'"'),link);
 }
 if(file==='careers/index.html'){
   assert.deepEqual([...page.matchAll(/<details id="(.*?)">/g)].map(m=>m[1]),['field-sales','web-developer','saas-developer']);
 }else{
   assert(page.includes('Local preview only.'));
   assert.equal(page.match(/type="file"/g)?.length,1);
   assert(page.includes('id="cv" accept=".pdf,application/pdf" required'));
   assert(!page.includes('CV link'));
   assert.equal(page.includes('Portfolio or project link<input type="url"'),file.includes('developer'));
   assert(page.includes('<fieldset disabled>'));
   assert(!page.match(/<form[^>]+action=/));
 }
}
console.log('PASS: 18 footer links, role order, Careers files, anchors and preview guards');
