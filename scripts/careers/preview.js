(() => {
  const form = document.querySelector('.application form');
  const status = form.querySelector('[role=status]');
  function validate(input) {
    if (!input.matches('input,textarea')) return;
    let message = '';
    if (input.required && !input.value.trim()) message = 'Please complete this field.';
    if (input.type === 'url' && input.value && !/^https?:\/\//i.test(input.value)) message = 'Use a link starting with https:// or http://.';
    if (input.type === 'tel' && !/^\+?[0-9]{7,15}$/.test(input.value.replaceAll(' ',''))) message = 'Include the country code and 7 to 15 digits.';
    input.setCustomValidity(message);
  }
  let count = 0;
  function showError(input) {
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
    if (event.target.hasAttribute('aria-describedby')) showError(event.target);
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
