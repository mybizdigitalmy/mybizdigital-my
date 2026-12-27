// Assembled with the existing consent UI and Turnstile handler. Never read URL parameters.
async function activate(){
  const footer=document.querySelector('#mbd-site-footer');
  if(!footer || window.top!==window || footer.querySelector('[data-mbd-newsletter-ready]')) return;
  const note=footer.querySelector('#newsletter-status');
  const button=footer.querySelector('.mbd-f-subscribe-box button');
  const field=footer.querySelector('.mbd-f-subscribe-box input');
  if(location.protocol==='file:'){
    field.pattern='[^@]+@example[.]invalid';
    field.title='Use demo@example.invalid';
    button.removeAttribute('title');
    prepareNewsletter(footer,async()=>({status:'accepted'}),true);
    return;
  }
  if(location.origin!=='https://'+preview.host) return;
  const route='/api/newsletter';
  const options={mode:'same-origin',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'};
  const response=await fetch(route,{...options,signal:AbortSignal.timeout(5000)});
  if(response.status!==200 || (await response.json()).status!=='staging-021') return;
  const slot=document.createElement('div');
  note.after(slot);
  button.removeAttribute('title');
  prepareNewsletter(footer,async payload=>{
    note.textContent='Complete the security check below.';
    let token;
    try {token=await challenge(slot);} catch {return {status:'challenge'};}
    note.textContent='Requesting confirmation…';
    const result=await fetch(route,{...options,method:'POST',signal:AbortSignal.timeout(22000),
      headers:{'Content-Type':'application/json','X-Turnstile-Token':token},
      body:JSON.stringify(payload)});
    if(result.status!==202 || (await result.json()).status!=='accepted') throw Error();
    return {status:'accepted'};
  });
}
activate().catch(()=>{}); // Keep the disabled HTML fallback when the private service is unavailable.
