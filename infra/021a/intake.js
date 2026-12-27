(() => {
  const local=location.hostname==='127.0.0.1';
  const stage=location.origin==='https://mybizdigital-staging.web.app';
  const url='/api/applications';
  const opts={cache:'no-store',credentials:'omit',redirect:'error',referrerPolicy:'no-referrer'};
  const active=new WeakSet();
  const keys=new WeakMap();
  function challenge(form){
    if(local)return Promise.resolve('');
    return new Promise((resolve,reject)=>{
      const div=document.createElement('div');
      form.querySelector('[role=status]').before(div);
      let widget,done=false;
      const end=token=>{
        if(done)return;
        done=true;
        clearTimeout(timer);
        if(token)resolve(token);else reject(Error());
        queueMicrotask(()=>{if(widget!=null)window.turnstile.remove(widget);div.remove();});
      };
      const timer=setTimeout(()=>end(),90000);
      const render=()=>{
        if(done)return;
        try{widget=window.turnstile.render(div,{sitekey:'0x4AAAAAAHAzKi8Xiw1_m8aq',action:'application',
          size:'flexible',retry:'never','response-field':false,callback:end,'expired-callback':()=>end(),
          'error-callback':()=>{end();return true;}});}catch{end();}
      };
      if(window.turnstile)return render();
      const script=document.createElement('script');
      script.src='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.onload=render;script.onerror=()=>end();document.head.append(script);
    });
  }
  window.connectApplication=async form=>{
    const note=document.querySelector('[data-notice]');
    try{
      if(!(local||stage)||window.top!==window)throw Error();
      const r=await fetch(url,{...opts,signal:AbortSignal.timeout(5000)});
      if(!r.ok||(await r.json()).mode!==(local?'local':'stage'))throw Error();
      note.textContent=local?'Local mode. Use sample details. Applications are saved on this computer only. No email is sent.':'Staging only. Use test details. Submissions are saved for review.';
      form.querySelectorAll('fieldset,button').forEach(el=>el.disabled=false);
      active.add(form);
    }catch{note.textContent='Applications are temporarily unavailable. Please contact us using the links below.';}
  };
  window.submitApplication=async form=>{
    if(!active.has(form))return;
    active.delete(form);
    const note=form.querySelector('[role=status]');
    const fields=[...form.querySelectorAll('input:not([type=file]),textarea,select')].map(x=>x.type==='checkbox'?x.checked:x.value.trim());
    const file=form.querySelector('#cv')?.files[0];
    const controls=[...form.querySelectorAll('fieldset,button,input,textarea,select')];
    controls.forEach(el=>el.disabled=true);
    let saved=false;
    try{
      note.textContent='Checking your application…';
      const token=await challenge(form);
      let pdf='';
      if(file){
        const data=new Uint8Array(await file.arrayBuffer());
        for(let i=0;i<data.length;i+=24576)pdf+=btoa(String.fromCharCode(...data.subarray(i,i+24576)));
      }
      const id=keys.get(form)||crypto.randomUUID();
      keys.set(form,id);
      note.textContent='Saving your application…';
      const result=await fetch(url,{...opts,method:'POST',signal:AbortSignal.timeout(45000),
        headers:{'Content-Type':'application/json','X-Turnstile-Token':token},
        body:JSON.stringify({id,role:form.dataset.role,fields,pdf})});
      const data=await result.json();
      if(result.status===201 && /^MBD-[A-F0-9]{16}$/.test(data.reference)){
        saved=true;
        form.reset();
        form.querySelector('.selection')?.replaceChildren();
        form.querySelector('button[type=submit]').textContent='Application submitted';
        note.textContent=(local?'Application saved on this computer. ':'Application received. ')+'Reference '+data.reference+'. Keep this for your records.'+(form.dataset.role==='affiliate'?' Approval is pending.':'');
      }else if(result.status===422)note.textContent='Please check your answers'+(file?' and use a readable, unencrypted PDF up to 5 MB without active content.':'.');
      else if(result.status===429)note.textContent='Too many requests. Please try again later.';
      else if(result.status===409)note.textContent='A recent submission already exists. Please contact us before applying again.';
      else throw Error();
    }catch{note.textContent='Saving could not be verified. Check your connection and retry here with the same details.';}
    finally{
      if(!saved){controls.forEach(el=>el.disabled=false);active.add(form);}
      note.focus();
    }
  };
})();
