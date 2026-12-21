import {before, test} from 'node:test';
import {execFileSync} from 'node:child_process';
import {newsletterFooter} from '../../scripts/phase1-newsletter.mjs';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {buildFixture} from './build-fixture.mjs';
const root = await buildFixture();
const get = name => readFile(path.join(root,'dist',name),'utf8');
const source = name => readFile(path.join(root,name),'utf8');
before(()=>execFileSync(process.execPath,['scripts/build-phase1.mjs'],{cwd:root,stdio:'pipe'}));
test('PHASE1-005: all promotional prices precede their own crossed-out regular price',async()=>{
 const html=await get('index.html');
 const pairs=[...html.matchAll(/<span class="mbd-phase1-price-pair"><span class="product-price">([^<]+)<\/span><del class="mbd-phase1-regular-price">([^<]+)<\/del><\/span>/g)];
 assert.equal(pairs.length,5);
 assert.deepEqual(pairs.map(x=>[x[1],x[2]]),[['RM100','RM111'],['RM100','RM111'],['RM100','RM111'],['RM100','RM111'],['RM800','RM1,111']]);
 assert.ok(html.includes('10 NFC stands per bundle'));
 assert.ok(html.includes('href="#products" id="shop"'));
 assert.ok(!(await source('index.html')).includes('mbd-phase1-price-pair'), 'source HTML must remain unchanged');
});
test('PHASE1-005: product details regular price is subtle and promotional price remains first',async()=>{
 const js=await get('assets/phase1-site.js'), css=await get('assets/phase1-site.css');
 assert.ok(js.includes('<strong>${escapeText(product.price)}</strong><del class="mbd-phase1-regular-price">${food?\'RM1,111\':\'RM111\'}</del>'));
 assert.match(css,/\.mbd-phase1-regular-price\{[^}]*line-through/);
 assert.match(css,/\.mbd-phase1-price-pair/);
 assert.match(js,/RM800 per 10-stand bundle/);
 assert.match(js,/optionBMessage\(product\)/);
 assert.match(js,/Table \$\{String\(table\)\.padStart\(2, '0'\)\}/);
});
test('PHASE1-005: original subtitle and individually identified examples without buyer ratings',async()=>{
 const html=await get('index.html');
 assert.match(html,/NFC Experiences in Everyday Business/);
 assert.doesNotMatch(html,/Rated 5\.0 by First-Time Buyers/);
 assert.ok(html.includes('>How MyBizDigital NFC Smart Stands support reviews, social engagement and digital menus.</p>'));
 assert.doesNotMatch(html,/Illustrative feedback for preview only|Sample business feedback scenarios only|class="mbd-marquee-stars"/);
 assert.equal(html.split('<span class="mbd-example-label">Example</span>').length-1,60);
 assert.equal((html.match(/ · Illustrative<\/span>/g)||[]).length,0);
 assert.equal((html.match(/class="mbd-marquee-card"/g)||[]).length,60);
 assert.equal((html.match(/class="mbd-marquee-set"/g)||[]).length,2,'source loop preserved; third set added at runtime');
 assert.doesNotMatch(html,/"aggregateRating"|"reviewCount"/i);
});
test('PHASE1-005: reviews use native scrolling, drag/swipe, keyboard, reduced motion and auto resume',async()=>{
 const js=await get('assets/phase1-site.js'),css=await get('assets/phase1-site.css');
 for(const needle of ['requestAnimationFrame(frame)',"event.key === 'ArrowLeft'", "event.pointerType === 'touch'", "addEventListener('wheel'", "addEventListener('pointermove'", "addEventListener('touchstart'", "prefers-reduced-motion: reduce",'reviewTrack.append(clone)','pausedUntil'])assert.ok(js.includes(needle),needle);
 assert.match(css,/overflow-x:auto!important/);
 assert.match(css,/animation:none!important/);
 assert.match(css,/scrollbar-width:none/);
});
const pages=['index.html','about.html','business-apps.html','contact.html','order-support.html','privacy-policy.html','product-support.html','terms-and-conditions.html','web-development.html'];
test('Brevo is reserved, with no submission path or fake confirmation',async()=>{
 const settings=JSON.parse(await source('scripts/phase1-newsletter-config.json'));
 assert.deepEqual(settings,{provider:'brevo',enabled:false});
 for(const page of pages){
  const html=await get(page);
  assert.match(html,/Newsletter sign-ups are currently unavailable\./);
  assert.match(html,/id="newsletter-status"[^>]+role="status"/);
  assert.match(html,/<input type="email"[^>]+disabled>/);
  assert.match(html,/<button type="button" disabled title="Newsletter sign-ups coming soon">Notify me<\/button>/);
  assert.doesNotMatch(html,/buttondown|api\.brevo|<form\b|Almost there!|You are in\.|data-mbd-newsletter-ready/);
  assert.match(html,/Marketing emails require explicit consent.*href="privacy-policy\.html"/);
  assert.match(html,/New products, straight to your inbox/);
 }
 for (const config of [{...settings,enabled:true},{...settings,provider:'buttondown'},{...settings,key:'invalid'},{}]) {
  assert.throws(()=>newsletterFooter('',config),/disabled Brevo/);
 }
 assert.throws(()=>newsletterFooter('',settings),/one original/);
});
test('5-year chip warranty matches the latest owner decision throughout the site',async()=>{
 for (const page of pages) {
  const html=await get(page);
  assert.doesNotMatch(html,/\b(?:7|seven)[- ]year\b|\b(?:7|tujuh) tahun\b/i);
  const expected={'index.html':1,'product-support.html':3,'order-support.html':4,'terms-and-conditions.html':2};
  assert.equal((html.match(/\b(?:5|five)-year\b/gi)||[]).length,expected[page]??0,page);
 }
});
test('bilingual drafts describe current enquiry channels and disabled checkout',async()=>{
 const privacy=await get('privacy-policy.html');
 const terms=await get('terms-and-conditions.html');
 assert.equal(privacy.match(/Brevo/g)?.length,2);
 assert.match(privacy,/unsubscribe/);
 assert.match(privacy,/berhenti melanggan/);
 for(const html of [privacy,terms]){
  assert.match(html,/Draft for review/);
  assert.match(html,/WhatsApp/);
  assert.match(html,/lang="ms"/);
  assert.doesNotMatch(html,/Netlify Identity|enquiry form|borang pertanyaan awam|supports product browsing and a shopping cart/);
 }
});
test('one production canonical and unique description per page, verifiable organization only',async()=>{
 const descriptions=new Set();
 for(const page of pages){
  const html=await get(page);
  const canonical=[...html.matchAll(/<link rel="canonical" href="([^"]+)"/g)];
  assert.deepEqual(canonical.map(m=>m[1]),['https://mybizdigital.my/'+(page==='index.html'?'':page)]);
  const description=[...html.matchAll(/<meta name="description" content="([^"]+)"/g)];
  assert.equal(description.length,1,page);
  descriptions.add(description[0][1]);
  assert.doesNotMatch(html,/Open MyBizDigital enquiry form/);
 }
 assert.equal(descriptions.size,9);
 const data=[...(await get('index.html')).matchAll(/<script type="application\/ld\+json">([\s\S]*?)<\/script>/g)].map(m=>JSON.parse(m[1]));
 assert.deepEqual(data.filter(x=>x['@type']==='Organization').map(x=>x.legalName),['MYBIZ DIGITAL SOLUTIONS']);
});
