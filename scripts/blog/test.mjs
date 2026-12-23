import {readFileSync as read,existsSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import assert from 'node:assert/strict';
const root=fileURLToPath(new URL('../../dist/',import.meta.url));
for(const slug of ['','google-review-link','social-media-followers-for-business','qr-code-menu-vs-nfc-menu']){
 const path=resolve(root,'blog',slug,'index.html');
 const page=read(path,'utf8');
 assert.match(page,/name="robots" content="noindex/);
 assert.equal(page.match(/<h1\b/g)?.length,1);
 assert.match(page,/tiktok.com\/@mybizdigital1/);
 const data=JSON.parse(page.match(/application\/ld\+json">([^<]+)/)[1]);
 assert.equal(data['@graph'][0]['@type'],'BreadcrumbList');
 if(slug){
   assert.equal(data['@graph'][1].author.name,'MyBizDigital.my');
   assert.match(page,/<video controls playsinline preload="none" poster=/);
   assert.match(page,/wa.me\/601128194900/);
   assert.doesNotMatch(page,/## |hiw-menu-demo\.mp4/);
   if(slug==='google-review-link'){
     assert(page.includes('<h2 id="why-reviews-matter-when-customers-choose-where-to-eat">Why reviews matter when customers choose where to eat</h2>'));
     assert(page.includes('Italian restaurant in Setapak, Kuala Lumpur'));
     assert(page.includes('Setapak, Kuala Lumpur • customer review link'));
   }
   const related=slug==='google-review-link'?'qr-code-menu-vs-nfc-menu':'google-review-link';
   assert(page.includes(`href="../${related}/index.html"`));
 }
 for(const [,url] of page.matchAll(/(?:src|href|poster)="([^"]+)"/g)){
   if(/^(?:https?:|mailto:|tel:|data:)/.test(url)) continue;
   const [file,anchor]=url.split('#');
   const target=file?resolve(dirname(path),file):path;
   assert(existsSync(target),url);
   if(anchor)assert(read(target,'utf8').includes('id="'+anchor+'"'),url);
 }
}
console.log('PASS: blog, 3 articles, internal links, media paths, metadata and staging guard');
