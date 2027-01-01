(() => {
  'use strict';
  const node=(tag,cls,text)=>{
    const el=document.createElement(tag);
    if(cls)el.className=cls;
    if(text!=null)el.textContent=text;
    return el;
  };
  function button(cls,text,action){
    const b=node('button',cls,text);
    b.type='button';
    b.addEventListener('click',action);
    return b;
  }

  // Keep the current document and file inputs alive while reading legal text.
  function policies(){
    const modal=node('dialog','mbd-policy');
    const bar=node('div','policy-bar');
    const title=node('strong','','Policy');
    title.id='policy-title';
    modal.setAttribute('aria-labelledby',title.id);
    const pane=node('div','policy-body');
    pane.tabIndex=0;
    bar.append(title,button('','Close ×',()=>modal.close()));
    modal.append(bar,pane);
    document.body.append(modal);
    let trigger,request;
    modal.addEventListener('close',()=>{
      request?.abort();
      document.documentElement.classList.remove('reading-policy');
      trigger?.focus({preventScroll:true});
    });
    for(const link of document.querySelectorAll('a[href]')){
      const url=new URL(link.href);
      if(url.origin!==location.origin||!['/privacy-policy.html','/terms-and-conditions.html','/affiliate/terms.html'].includes(url.pathname))continue;
      link.setAttribute('aria-haspopup','dialog');
      link.addEventListener('click',async e=>{
        if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||!modal.showModal)return;
        e.preventDefault();
        trigger=link;
        title.textContent=link.textContent;
        pane.textContent='Loading…';
        const controller=new AbortController();
        request=controller;
        document.documentElement.classList.add('reading-policy');
        modal.showModal();
        try{
          const response=await fetch(url,{credentials:'omit',redirect:'error',signal:controller.signal});
          if(!response.ok)throw Error();
          const doc=new DOMParser().parseFromString(await response.text(),'text/html');
          const main=doc.querySelector('main');
          if(!main||!main.querySelector('h1'))throw Error();
          if(controller.signal.aborted)return;
          // Rebuild inert text and formatting only, without running page scripts or importing IDs.
          let anchor;
          function copy(el,parent){
            if(el.nodeType===3){parent.append(el.textContent);return;}
            if(el.nodeType!==1||el.matches('script,style,svg,form,button,iframe,nav,noscript,template'))return;
            const name=el.localName;
            const dest=node(el.matches('h1,h2,h3,h4,p,strong,em,ul,li,ol,br,section,article,div,table,thead,tbody,tr,td,th,dt,dd,dl')?name:'span');
            if(el.id&&'#'+el.id===url.hash)anchor=dest;
            if(el.lang)dest.lang=el.lang;
            for(const child of el.childNodes)copy(child,dest);
            parent.append(dest);
          }
          pane.replaceChildren();
          copy(main,pane);
          const full=node('a','','Open full document in a new tab ↗');
          full.href=url.href;
          full.target='_blank';
          full.rel='noopener noreferrer';
          pane.append(full);
          pane.scrollTop=0;
          if(anchor)pane.scrollTop+=anchor.getBoundingClientRect().top-pane.getBoundingClientRect().top-8;
        }catch{
          if(controller.signal.aborted)return;
          const fallback=node('a','','Open the policy in a new tab ↗');
          fallback.href=url.href;fallback.target='_blank';fallback.rel='noopener noreferrer';
          pane.replaceChildren('Unable to load the text. ',fallback);
        }
      });
    }
  }

  window.applicationUI=(form,original,local)=>{
    policies();
    const labels=JSON.parse(form.dataset.labels);
    const data=window.applicationChoices;
    const affiliate=form.dataset.role==='affiliate';
    const pickers=[];
    const lower=s=>s.trim().toLowerCase();
    const field=label=>original[labels.indexOf(label)];
    const country=field('Country'),address=field('City and state'),city=field('City'),region=field('State or Federal Territory');
    const anchor=(region||address).closest('label');
    function hide(input){
      input.closest('label').classList.add('picker-source');
      input.required=false;
    }
    // The original controls are the stable wire format. Search text is never sent as a separate answer.
    function picker(before,label,options,{multi=false,other=true,initial='',optional=()=>false}={}){
      const id='choice-'+pickers.length;
      const box=node('div','mbd-choice');
      const caption=node('label','',label);
      const entry=node('div','choice-entry');
      const chips=node('div','choice-chips');
      const input=node('input');
      input.type='text';input.id=id;input.autocomplete='off';input.maxLength=100;
      input.placeholder=multi?'Search and add':'Search or select';
      input.spellcheck=false;
      input.value=initial;caption.htmlFor=id;
      input.setAttribute('role','combobox');
      input.setAttribute('aria-autocomplete','list');
      input.setAttribute('aria-required',String(!optional()));
      const list=node('div','choice-list');
      list.id=id+'-list';list.hidden=true;
      list.setAttribute('role','listbox');list.setAttribute('aria-label',label);
      input.setAttribute('aria-controls',list.id);
      input.setAttribute('aria-expanded','false');
      const error=node('div','error');error.id=id+'-warning';error.setAttribute('role','alert');
      input.setAttribute('aria-describedby',error.id);
      const toggle=button('choice-toggle','⌄',()=>{
        const wasOpen=!list.hidden;
        input.focus();
        if(wasOpen)close();else draw(true);
      });
      toggle.setAttribute('aria-label','Show options for '+label);
      toggle.addEventListener('mousedown',e=>e.preventDefault());
      entry.append(input,toggle,list);
      box.append(caption,entry,chips,error);before.before(box);
      const selected=[];
      let index=-1,manual=false,previous=initial;
      function warn(text=''){
        error.textContent=text;
        input.setAttribute('aria-invalid',String(Boolean(text)));
      }
      function close(){
        list.hidden=true;index=-1;
        input.removeAttribute('aria-activedescendant');
        input.setAttribute('aria-expanded','false');
      }
      function paint(){
        chips.replaceChildren();
        for(const name of selected){
          const chip=button('choice-chip',name+' ×',()=>{
            selected.splice(selected.indexOf(name),1);
            paint();warn();input.focus();draw();
          });
          chip.setAttribute('aria-label','Remove '+name);
          chips.append(chip);
        }
      }
      function commit(){
        const query=input.value.trim();
        if(!query){
          if(!multi&&previous){previous='';api.change();}
          return true;
        }
        const match=options().find(name=>lower(name)===lower(query));
        if(!match&&!other){warn('Choose one of the listed options.');return false;}
        const name=match||query;
        if(!/[\p{L}\p{N}]/u.test(name)||/[;\u202a-\u202e\u2066-\u2069]/u.test(name)||/^other:?$/i.test(name)){
          warn('Enter a specific name without semicolons.');return false;
        }
        if(multi){
          if(!selected.some(s=>lower(s)===lower(name))){
            if(selected.length>=20||[...selected,name].join('; ').length>400){warn('Remove a selection to add another.');return false;}
            selected.push(name);
            paint();
          }
          input.value='';
        }else{
          input.value=name;
          if(previous!==name){previous=name;api.change();}
        }
        manual=false;input.placeholder=multi?'Search and add':'Search or select';
        warn();return true;
      }
      function choose(name){
        if(name===null){
          manual=true;
          if(input.value===previous)input.value='';
          input.placeholder='Type your answer';
          input.focus();close();return;
        }
        input.value=name;commit();close();
      }
      function draw(all=false){
        const filter=all?'':lower(input.value);
        list.replaceChildren();index=-1;
        input.removeAttribute('aria-activedescendant');
        const items=options().filter(x=>lower(x).includes(filter)&&!selected.includes(x));
        if(other)items.push(null);
        items.forEach((name,i)=>{
          const item=node('div','',name??'Other — enter manually');
          item.id=id+'-opt-'+i;
          item.setAttribute('role','option');item.setAttribute('aria-selected','false');
          item.addEventListener('mousedown',e=>e.preventDefault());
          item.addEventListener('click',()=>choose(name));
          list.append(item);
        });
        if(!items.length)list.append(node('div','','No matching options'));
        list.hidden=false;list.scrollTop=0;input.setAttribute('aria-expanded','true');
      }
      input.addEventListener('focus',()=>{if(!manual)draw(true);});
      input.addEventListener('click',()=>{if(list.hidden&&!manual)draw(true);});
      input.addEventListener('input',()=>{warn();if(!manual)draw();});
      input.addEventListener('blur',()=>{close();commit();});
      input.addEventListener('keydown',e=>{
        if(e.isComposing)return;
        if(e.key==='Escape'&&!list.hidden){e.preventDefault();close();}
        if(['ArrowUp','ArrowDown'].includes(e.key)){
          e.preventDefault();
          if(list.hidden)draw();
          const items=list.querySelectorAll('[role=option]');
          if(!items.length)return;
          items[index]?.setAttribute('aria-selected','false');
          index=e.key==='ArrowDown'?(index+1)%items.length:(index<=0?items.length:index)-1;
          const item=items[index];item.setAttribute('aria-selected','true');
          input.setAttribute('aria-activedescendant',item.id);
          item.scrollIntoView({block:'nearest'});
        }
        if(e.key==='Enter'){
          e.preventDefault();
          if(index>=0)list.children[index].click();else{commit();close();}
        }
      });
      const api={input,caption,change(){},get value(){return multi?selected.join('; '):input.value.trim();},
        reset(){input.value=previous=initial;manual=false;selected.length=0;paint();warn();close();input.placeholder=multi?'Search and add':'Search or select';},
        valid(){
          if(!commit())return false;
          if(!api.value&&!optional()){warn('Please complete this field.');return false;}
          warn();return true;
        }};
      pickers.push(api);
      return api;
    }
    const countryBox=affiliate?null:picker(anchor,'Country',()=>data.countries,{initial:'Malaysia'});
    const nation=()=>countryBox?.value??'Malaysia';
    if(affiliate){
      const fixed=node('div','mbd-choice');
      fixed.append(node('span','','Country'),node('strong','choice-fixed','Malaysia'));
      anchor.before(fixed);
      hide(region);hide(city);
    }else{hide(address);hide(country);}
    const stateBox=picker(anchor,'State or Federal Territory',()=>Object.keys(data.places[nation()]||{}).sort(),
      {other:!affiliate,optional:()=>nation()!=='Malaysia'});
    const cityBox=picker(anchor,'City or area',()=>data.cities(nation(),stateBox.value));
    if(countryBox)countryBox.change=()=>{
      stateBox.reset();cityBox.reset();
      stateBox.input.setAttribute('aria-required',String(nation()==='Malaysia'));
      stateBox.caption.textContent=nation()==='Malaysia'?'State or Federal Territory':'State or province (if applicable)';
    };
    stateBox.change=()=>{if(!data.cities(nation(),stateBox.value).includes(cityBox.value))cityBox.reset();};
    const extra=[];
    for(const [name,items,multi] of [
      ['Preferred sales territory',data.territories,true],['Languages spoken',data.languages,true],
      ['Availability for field visits',['Weekdays','Weekends','Weekdays and weekends','By appointment','Unavailable'],false]
    ]){
      const source=field(name);
      if(!source)continue;
      hide(source);
      extra.push([source,picker(source.closest('label'),name,()=>items,{multi})]);
    }
    // Validate the visible choices before the original 021A validators run.
    form.noValidate=true;
    form.addEventListener('submit',e=>{
      let first;
      for(const item of pickers)if(!item.valid()&&!first)first=item;
      if(first){
        e.preventDefault();e.stopImmediatePropagation();
        first.input.focus();return;
      }
      if(affiliate){region.value=stateBox.value;city.value=cityBox.value;}
      else{country.value=nation();address.value=[cityBox.value,stateBox.value].filter(Boolean).join(', ');}
      for(const [input,item] of extra)input.value=item.value;
    },true);
    form.addEventListener('reset',()=>queueMicrotask(()=>{
      pickers.forEach(p=>p.reset());
      countryBox?.change();
    }));

    function receipt(reference,fields,filename){
      const card=node('section','mbd-receipt');
      const heading=node('h2','','Application submitted');
      heading.tabIndex=-1;
      const result=node('p','',local?'Application saved on this computer. No email was sent.':'Application received for review.');
      result.setAttribute('role','status');
      const ref=node('strong','receipt-code',reference);
      const feedback=node('span','copy-status');
      feedback.setAttribute('role','status');
      const copy=button('copy-ref','Copy reference',async()=>{
        try{await navigator.clipboard.writeText(reference);feedback.textContent='Copied';}
        catch{feedback.textContent='Select and copy the reference above.';}
      });
      const actions=node('div','receipt-actions');
      actions.append(copy,feedback);
      const summary=node('details','receipt-summary');
      summary.append(node('summary','','View submitted application'));
      const answers=node('dl');
      const show=(label,value)=>answers.append(node('dt','',label),node('dd','',value));
      fields.forEach((value,i)=>{
        if(affiliate&&i===3)show('Country','Malaysia');
        show(labels[i],typeof value==='boolean'?(value?'Yes':'No'):value||'—');
      });
      if(filename)show('Résumé PDF',filename);
      summary.append(answers);
      const home=node('a','pill','Return to homepage');home.href='/';
      card.append(heading,result,node('p','',affiliate?'Approval is pending. Keep this reference for your records.':'Keep this reference for your records.'),
        ref,actions,summary,node('p','receipt-tip','Your answers are only available here until you leave or refresh this page.'),home);
      form.replaceWith(card);
      document.querySelector('[data-notice]')?.remove();
      window.addEventListener('pagehide',()=>{summary.remove();card.querySelector('.receipt-tip').remove();},{once:true});
      heading.focus({preventScroll:true});card.scrollIntoView({block:'center'});
    }
    return {receipt};
  };
})();
