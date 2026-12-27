  let verifiedCode='';
  const refs=new URLSearchParams(location.search).getAll('ref');
  if(refs.length===1 && /^MBD-A[A-F0-9]{12}$/.test(refs[0])){
    const panel=document.createElement('div');
    panel.className='ref-preview';
    panel.setAttribute('role','status');
    panel.textContent='Checking your referral code…';
    document.querySelector('#products').prepend(panel);
    fetch('/api/referrals/'+refs[0],{credentials:'omit',cache:'no-store',redirect:'error',signal:AbortSignal.timeout(5500)})
      .then(async r=>{
        if(!r.ok || (await r.json()).active!==true)throw Error();
        verifiedCode=refs[0];
        panel.textContent='Referral '+verifiedCode+' will be included in your WhatsApp enquiry.';
      }).catch(()=>{panel.textContent='Referral could not be verified. Check the link before ordering.';});
  }
  function withReferral(message){
    return message && verifiedCode ? message+'\n\nReferral code: '+verifiedCode : message;
  }
