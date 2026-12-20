import {before,test} from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFile,readdir} from 'node:fs/promises';
import path from 'node:path';
import {buildFixture} from './build-fixture.mjs';
const root=await buildFixture();
const get=name=>readFile(path.join(root,'dist',name),'utf8');
const source=name=>readFile(path.join(root,name),'utf8');
const pages=['index.html','about.html','business-apps.html','contact.html','order-support.html','privacy-policy.html','product-support.html','terms-and-conditions.html','web-development.html'];
before(()=>execFileSync(process.execPath,['scripts/build-phase1.mjs'],{cwd:root,stdio:'pipe'}));

test('Shipping, returns and warranty drafts have working English and BM anchors',async()=>{
 const terms=await get('terms-and-conditions.html');
 const targets=['shipping-delivery','returns-refunds','warranty-policy','penghantaran','pemulangan-bayaran-balik','waranti'];
 for(const id of targets)assert.equal(terms.split('id="'+id+'"').length,2,id);
 assert.match(terms,/Draft for review \/ Draf untuk semakan/);
 assert.match(terms,/5-Year NFC Chip Warranty/);
 assert.match(terms,/Waranti Cip NFC 5 Tahun/);
 assert.match(terms,/measured from confirmed delivery/);
 assert.match(terms,/lima tahun/);
 assert.match(terms,/Nothing in this policy limits non-excludable rights or changes the warranty already agreed for an earlier order/);
 assert.match(terms,/bayaran balik apabila diwajibkan undang-undang/);
 for(const page of pages){
  const h=await get(page);
  for(const id of targets.slice(0,3))assert.equal(h.split('href="terms-and-conditions.html#'+id+'"').length,2,page+' '+id);
  assert.doesNotMatch(h,/Page not available yet">(?:Shipping &amp; Delivery|Returns &amp; Refunds|Warranty Policy)/);
 }
});

test('all 40 candidate HTML routes reject superseded warranty and demo indexing',async()=>{
 const htmlFiles=[];
 async function walk(folder=''){
  for(const e of await readdir(path.join(root,'dist',folder),{withFileTypes:true})){
   const rel=path.posix.join(folder,e.name);
   if(e.isDirectory())await walk(rel);
   else if(e.name.endsWith('.html'))htmlFiles.push(rel);
  }
 }
 await walk();
 assert.equal(htmlFiles.length,40);
 for(const file of htmlFiles){
  const html=await get(file);
  assert.doesNotMatch(html,/\b(?:7|seven)[- ]year\b|\b(?:7|tujuh) tahun\b/i,file);
  if(/^(demos|apps)\//.test(file)){
   assert.equal((html.match(/<meta\b[^>]*name=["']robots["'][^>]*noindex[^>]*>/gi)||[]).length,1,file);
  }
 }
});
test('tablet app KPI correction is narrowly scoped and preserves source style',async()=>{
 const original=await source('assets/app-demo.css');
 const generated=await get('assets/app-demo.css');
 assert.ok(generated.startsWith(original));
 const delta=generated.slice(original.length);
 assert.match(delta,/^\s*\/\* PHASE1-007 tablet KPI fit \*\/\s*@media \(min-width:761px\) and \(max-width:1023px\)\{\.app-kpis\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)\}\.app-kpi strong\{min-width:0;white-space:normal;overflow-wrap:anywhere\}\}\s*$/);
});
test('Phase 1 identity, privacy choice, pricing and exclusions are consistent',async()=>{
 const privacy=await get('privacy-policy.html');
 assert.match(privacy,/Newsletter consent is optional/);
 assert.match(privacy,/Persetujuan surat berita adalah pilihan/);
 assert.match(privacy,/outside Malaysia/);
 assert.match(privacy,/di luar Malaysia/);
 assert.doesNotMatch(privacy,/when checkout is activated|when ordering goes live|Netlify Identity/);
 for(const page of pages){
  const h=await get(page);
  assert.match(h,/202603283464 \(003903196-T\)/,page);
  assert.doesNotMatch(h,/api\.brevo\.com|data-netlify="true"|Add to Cart/);
 }
 const home=await get('index.html');
 assert.match(home,/RM800/);
 assert.match(home,/10 NFC stands per bundle/);
 assert.doesNotMatch(home,/"offers"|"aggregateRating"|"availability"\s*:\s*"https?:\/\/schema\.org\/InStock"/i);
});
