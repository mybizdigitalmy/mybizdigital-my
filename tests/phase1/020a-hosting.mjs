import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
const origin='http://127.0.0.1:5020';
const paths=readdirSync('dist',{recursive:true}).filter(name=>name.endsWith('.html'));
assert.equal(paths.length,52);
let mounted=0;
for (const name of paths) {
  const response=await fetch(origin+'/'+name.replaceAll('\\','/'));
  assert.equal(response.status,200,name);
  const text=await response.text();
  const approved=readFileSync('dist/'+name,'utf8');
  const tag='<script type="module" src="/newsletter-020a-local.mjs"></script>';
  assert.ok(text.includes('noindex'));
  assert.equal(text.includes(tag),approved.includes('id="newsletter-status"'),name);
  assert.ok(text.replace(tag,'')===approved,name);
  if(text.includes(tag)) mounted++;
}
assert.equal(mounted,21);
for (const path of ['/newsletter-020a-local.mjs','/phase1-newsletter.mjs']) {
  const response=await fetch(origin+path);
  assert.match(response.headers.get('content-type'),/javascript/);
}
console.log('PASS 52 local Hosting routes, 21 simulation hooks, 31 unchanged demos and both JS modules');
