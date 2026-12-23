(() => {
  const form = document.querySelector('.application form');
  const status = form.querySelector('[role=status]');
  const cv = form.querySelector('#cv');
  const drop = form.querySelector('.drop');
  const info = form.querySelector('#cv-info');
  const cvError = form.querySelector('#cv-error');
  const action = form.querySelector('#cv-action');
  const remove = form.querySelector('.selection button');
  let revision = 0;

  function clearResume(reason = '') {
    revision++;
    cv.value = '';
    cv.setCustomValidity(reason);
    cv.setAttribute('aria-invalid', String(Boolean(reason)));
    cvError.textContent = reason;
    info.textContent = status.textContent = '';
    action.textContent = 'Choose PDF';
    remove.hidden = true;
  }

  async function checkResume() {
    const current = ++revision;
    const file = cv.files[0];
    if (!file) return clearResume();
    if (file.size > 5_000_000) return clearResume('Choose a PDF no larger than 5 MB.');
    if (!/\.pdf$/i.test(file.name) || (file.type && !['application/pdf','application/octet-stream'].includes(file.type))) {
      return clearResume('Only PDF resumes are accepted.');
    }
    status.textContent = cvError.textContent = '';
    cv.setCustomValidity('Checking the PDF…');
    info.textContent = 'Checking the PDF…';
    remove.hidden = false;
    // Read only the header locally. A future server must independently check and scan files.
    let header;
    try { header = await file.slice(0,5).text(); } catch {}
    if (current !== revision) return;
    if (header !== '%PDF-') return clearResume('Unable to read a PDF header. Choose another PDF.');
    const size = file.size < 1000 ? file.size+' bytes' : file.size < 1e6 ?
      (file.size/1000).toFixed(1)+' KB' : (file.size/1e6).toFixed(2)+' MB';
    cv.setCustomValidity('');
    cv.setAttribute('aria-invalid','false');
    cvError.textContent = '';
    info.textContent = file.name+' · '+size;
    action.textContent = 'Replace PDF';
  }

  cv.addEventListener('change',checkResume);
  remove.addEventListener('click',() => { clearResume(); cv.focus(); });
  drop.addEventListener('dragover',event => {
    event.preventDefault();
    drop.classList.add('dragging');
  });
  drop.addEventListener('dragleave',() => drop.classList.remove('dragging'));
  drop.addEventListener('drop',event => {
    event.preventDefault();
    drop.classList.remove('dragging');
    const files = event.dataTransfer.files;
    if (files.length !== 1) return clearResume('Choose one PDF at a time.');
    cv.files = files;
    checkResume();
  });
  function validate(input) {
    if (input === cv) return;
    if (!input.matches('input,textarea')) return;
    let message = '';
    if (input.required && !input.value.trim()) message = 'Please complete this field.';
    if (input.type === 'url' && input.value && !/^https?:\/\//i.test(input.value)) message = 'Use a link starting with https:// or http://.';
    if (input.type === 'tel' && !/^\+?[0-9]{7,15}$/.test(input.value.replaceAll(' ',''))) message = 'Include the country code and 7 to 15 digits.';
    input.setCustomValidity(message);
  }
  let count = 0;
  function showError(input) {
    if (input === cv) {
      cv.setAttribute('aria-invalid','true');
      cvError.textContent = cv.validity.customError ? cv.validationMessage : 'Choose your PDF resume to continue.';
      return;
    }
    let error = document.getElementById(input.getAttribute('aria-describedby'));
    if (!error) {
      error = document.createElement('span');
      error.id = 'error-' + (++count);
      error.className = 'error';
      input.setAttribute('aria-describedby',error.id);
      const label = input.closest('label');
      (label.querySelector('span') || label).append(error);
    }
    error.textContent = input.validationMessage ? ' ' + input.validationMessage : '';
    input.setAttribute('aria-invalid',String(!input.validity.valid));
  }
  form.addEventListener('invalid', event => showError(event.target), true);
  form.addEventListener('input', event => {
    status.textContent = '';
    validate(event.target);
    if (event.target !== cv && event.target.hasAttribute('aria-describedby')) showError(event.target);
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    Array.from(form.elements).forEach(validate);
    if (!form.reportValidity()) return;
    status.textContent = 'All required fields are complete. Preview only. No application was sent or saved.';
    status.focus();
  });
  form.querySelectorAll('fieldset,button').forEach(el => el.disabled = false);
})();
