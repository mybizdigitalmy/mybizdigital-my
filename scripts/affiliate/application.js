(() => {
  const form = document.querySelector('#affiliate-form');
  const status = form.querySelector('[role=status]');
  const controls = [...form.querySelectorAll('input,select,textarea')];
  const checks = controls.filter(input => {
    const group = input.closest('[data-choice]');
    return !group || group.querySelector('input') === input;
  });
  function message(input) {
    const group = input.closest('[data-choice]');
    if (group) return group.querySelector(':checked') ? '' : 'Select at least one option.';
    if (input.type === 'checkbox') return input.checked ? '' : 'Confirm this declaration to continue.';
    if (input.validity.badInput) return 'Enter a number.';
    const value = input.value.trim();
    if (!value) return input.required ? 'Please complete this field.' : '';
    if (input.type === 'email' && (!input.validity.valid || !/@[^@]+\.[^@]+$/.test(value))) return 'Enter a valid email address.';
    if (input.type === 'tel' && !/^\+?\d{7,15}$/.test(value.replace(/[ ()-]/g,''))) return 'Enter 7 to 15 digits, including your area or country code.';
    if (input.type === 'number' && (!Number.isSafeInteger(Number(value)) || Number(value)<0)) return 'Enter a whole number of zero or more.';
    if (input.type === 'url') {
      try {
        const address = new URL(value);
        if (!['https:','http:'].includes(address.protocol) || address.username || address.password) throw Error();
      } catch { return 'Enter a complete http or https URL without login details.'; }
    }
    return '';
  }
  const errors = checks.map((input,i)=>{
    const error = document.createElement('span');
    error.id = 'affiliate-error-'+i;
    error.className = 'error';
    error.hidden = true;
    const group = input.closest('[data-choice]');
    (group || input.closest('label').querySelector('span') || input.closest('label')).append(error);
    input.setAttribute('aria-describedby',error.id);
    return error;
  });
  function render(i,reason) {
    errors[i].hidden = !reason;
    errors[i].textContent = reason;
    checks[i].setAttribute('aria-invalid',String(!!reason));
  }
  form.addEventListener('input',event=>{
    status.textContent = '';
    const input = event.target.closest('[data-choice]')?.querySelector('input') || event.target;
    const i=checks.indexOf(input);
    if(i>=0 && !errors[i].hidden) render(i,message(input));
  });
  form.addEventListener('reset',()=>{
    status.textContent = '';
    checks.forEach((_,i)=>render(i,''));
  });
  form.addEventListener('submit',event=>{
    event.preventDefault();
    let first;
    checks.forEach((input,i)=>{
      const reason = message(input);
      render(i,reason);
      if(reason && !first) first=input;
    });
    status.textContent = first ? 'Check the highlighted fields.' : 'Your sample application is complete. Nothing was sent or saved. No affiliate code was issued.';
    (first || status).focus();
  });
  form.querySelectorAll('fieldset,button').forEach(el=>el.disabled=false);
})();
