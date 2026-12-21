import test from 'node:test';
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import {buildFixture} from './build-fixture.mjs';

const root = await buildFixture();
execFileSync(process.execPath,['scripts/build-phase1-staging.mjs'],{cwd:root});
const read = path => readFileSync(root+'/dist/'+path,'utf8');
const html = read('index.html');
const css = read('assets/phase1-site.css');

test('benefits use the existing phone breakpoint and leave the wider layout intact',()=>{
  assert.match(css,/@media \(max-width:767px\) \{[^@]+?\.trust-benefit:last-child \{grid-column:1 \/ -1;justify-self:start\}/);
  assert.deepEqual([...html.matchAll(/class="trust-benefit">.*?<span>([^<]+)<\/span>/g)].map(x=>x[1]).slice(2),
    ['Instant NFC Tap','5-Year NFC Chip Warranty','Nationwide Malaysia Delivery']);
});
test('12 unique grey marks repeat in identical order in all four groups',()=>{
  const marks = [...html.matchAll(/class="business-mark" data-mark="(\w+)" aria-hidden="true">(\w+)<\/span><span class="business-name">([^<]+)/g)];
  assert.equal(marks.length,48);
  assert.equal(new Set(marks.map(m=>m[1])).size,12);
  for(const [i,m] of marks.entries()){
    assert.equal(m[1],m[2]);
    assert.equal(m[0],marks[i%12][0]);
    assert.ok(css.includes('[data-mark="'+m[1]+'"]'));
  }
  assert.match(css,/business-name \{font-size:17px;font-weight:750/);
  assert.match(css,/business-rail \{padding-block:22px/);
});
function element(){
  const events={};
  return {events,dataset:{},addEventListener(type,fn){events[type]=fn;},setAttribute(){},classList:{toggle(){}}};
}
function touch(card,kind,x,y,count=1,button=false){
  const point={identifier:1,clientX:x,clientY:y};
  let prevented=false;
  card.media.events['touch'+kind]({target:{closest:()=>button},cancelable:true,preventDefault(){prevented=true;},
    touches:kind==='end'?[]:Array(count).fill(point),changedTouches:[point]});
  return prevented;
}
function galleries(){
  const script = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].find(m=>m[1].includes('bindGallerySwipe'))[1];
  const cards=Array.from({length:5},()=>{
    const media=element(),next=element(),prev=element(),slides=Array.from({length:5},element);
    return {...element(),media,next,prev,querySelector:s=>({'[data-product-media]':media,'[data-gallery-next]':next,'[data-gallery-prev]':prev})[s],
      querySelectorAll:()=>slides};
  });
  runInNewContext(script,{document:{querySelectorAll:()=>cards}});
  return cards;
}
test('generated handlers lock horizontal swipes and wrap once on every gallery',()=>{
  assert.match(css,/touch-action:pan-y pinch-zoom/);
  assert.match(css,/overflow-x:clip/);
  for(const card of galleries()){
    touch(card,'start',110,140);
    assert.ok(touch(card,'move',90,143));
    assert.ok(touch(card,'end',30,145));
    assert.equal(card.dataset.currentView,'1');
    touch(card,'start',10,100);touch(card,'end',90,100);
    assert.equal(card.dataset.currentView,'0');
    card.prev.events.click({preventDefault(){},stopPropagation(){}});
    assert.equal(card.dataset.currentView,'4');
    card.next.events.click({preventDefault(){},stopPropagation(){}});
    assert.equal(card.dataset.currentView,'0');
  }
});
test('vertical, diagonal, small, cancelled, multi-touch and button gestures do not advance',()=>{
  for(const c of galleries()){
    touch(c,'start',20,20);assert.equal(touch(c,'move',30,80),false);touch(c,'end',130,90);
    touch(c,'start',20,20);touch(c,'end',70,70);
    touch(c,'start',20,20);touch(c,'end',49,22);
    touch(c,'start',20,20);touch(c,'cancel',30,20);touch(c,'end',80,20);
    touch(c,'start',20,20);touch(c,'move',30,20,2);touch(c,'end',90,20);
    touch(c,'start',20,20,1,true);touch(c,'end',90,20);
    assert.equal(c.dataset.currentView,'0');
  }
});
test('section title rises once on intersection and respects reduced motion',()=>{
  for(const reduced of [false,true]){
    const observed=new Set(),classes=new Set();
    let callback,animations=0;
    const el=()=>({children:[],dataset:{},setAttribute(){},style:{},appendChild(){},replaceChildren(){},
      classList:{add(...args){args.forEach(x=>classes.add(x));}},textContent:'Products',closest:()=>null,matches:()=>true});
    const title=el(),card={...el(),matches:()=>false,animate(){animations++;}},hero={...el(),closest:()=>true};
    const document={readyState:'complete',querySelector:()=>null,getElementById:()=>null,
      querySelectorAll:()=>[title,hero,card],createElement:el,createDocumentFragment:el};
    class IntersectionObserver{constructor(fn){callback=fn;} observe(e){observed.add(e);} unobserve(e){observed.delete(e);}}
    runInNewContext(read('assets/page-entrance.js'),{document,window:{matchMedia:()=>({matches:reduced})},IntersectionObserver,requestAnimationFrame:fn=>fn()});
    if(reduced){assert.equal(observed.size,0);continue;}
    assert.equal(observed.size,2);assert.ok(!observed.has(hero));
    callback([{target:title,isIntersecting:false}]);assert.equal(classes.size,0);
    callback([...observed].map(target=>({target,isIntersecting:true})));
    assert.ok(classes.has('mbd-rise-visible'));assert.equal(animations,1);assert.equal(observed.size,0);
  }
});
