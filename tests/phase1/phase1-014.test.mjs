import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
const script=readFileSync(new URL('../../assets/page-entrance.js',import.meta.url),'utf8');
function setup({reduced=false,io=true}={}){
  const pending=new Set(), nodes={}, events={}, media={matches:reduced,addEventListener:(k,f)=>events[k]=f};
  const footer={
    addEventListener:(k,f)=>events[k]=f,
    querySelectorAll(selector){
      const children=[];
      const el={parentElement:{children},children:[],dataset:{},classList:{add(...args){el.classes.push(...args);}},
        classes:[],textContent:'Product',setAttribute(){},replaceChildren(){},contains:other=>other===el||other===el.input,
        input:{},animate(frames,options){el.options=options;el.count++;return {cancel(){el.cancelled=true;this.oncancel();}};},count:0};
      children.push(el);nodes[selector]=el;return children;
    }
  };
  const stub=()=>({style:{},setAttribute(){},appendChild(){}});
  const document={readyState:'loading',activeElement:null,getElementById:()=>footer,querySelector:()=>null,
    createElement:stub,createDocumentFragment:stub,addEventListener(){}};
  class Observer{
    constructor(fn){events.io=fn;}
    observe(el){pending.add(el);}
    unobserve(el){pending.delete(el);}
    disconnect(){pending.clear();}
  }
  runInNewContext(script,{document,window:{matchMedia:()=>media},IntersectionObserver:io?Observer:undefined,requestAnimationFrame:f=>f()});
  return {events,nodes,pending,enter:(el,visible=true)=>events.io([{target:el,isIntersecting:visible}])};
}
test('all footer areas reveal independently once, including links and newsletter controls',()=>{
  const {nodes,pending,enter}=setup();
  assert.equal(pending.size,10);
  for(const selector of ['.mbd-f-title','.mbd-f-subtitle','.mbd-f-col-title','.mbd-f-contact-label']){
    const item=nodes[selector];enter(item);
    assert.ok(item.classes.includes('mbd-rise-visible'));
  }
  for(const selector of ['.mbd-f-newsletter','.mbd-f-wordmark','.mbd-f-contact-link','.mbd-f-socials > a','.mbd-f-nav > *','.mbd-f-bottom > *']){
    const item=nodes[selector];enter(item,false);assert.equal(item.count,0);
    enter(item);enter(item);assert.equal(item.count,1);
    assert.equal(item.options.fill,'backwards');
  }
  assert.equal(pending.size,0);
});
test('keyboard focus bypasses waiting and cancels an active entrance',()=>{
  const {events,nodes,enter}=setup();
  const form=nodes['.mbd-f-newsletter'], link=nodes['.mbd-f-nav > *'];
  events.focusin({target:form.input});enter(form);assert.equal(form.count,0);
  enter(link);events.focusin({target:link});assert.ok(link.cancelled);
});
test('reduced motion and missing observer leave ordinary content intact',()=>{
  assert.equal(setup({reduced:true}).pending.size,0);
  assert.equal(setup({io:false}).pending.size,0);
  const {events,nodes,enter,pending}=setup();
  const logo=nodes['.mbd-f-wordmark'];enter(logo);events.change({matches:true});
  assert.equal(pending.size,0);assert.ok(logo.cancelled);
});
