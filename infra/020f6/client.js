// Public configuration only. Never included by the production site.
const preview = Object.freeze({
  host: 'mybizdigital-staging.web.app',
  sitekey: '0x4AAAAAAHAzKi8Xiw1_m8aq',
  action: 'newsletter',
  list: 4,
  template: 5
});
function prepareNewsletter(footer, requestConfirmation, simulation = false, operator = false) {
  if (requestConfirmation !== null && typeof requestConfirmation !== 'function') throw Error('Missing newsletter transport');
  const box = footer.querySelector('.mbd-f-subscribe-box');
  const email = box.querySelector('input');
  const button = box.querySelector('button');
  const note = footer.querySelector('#newsletter-status');
  const consent = document.createElement('label');
  consent.className = 'mbd-phase1-newsletter-consent';
  consent.innerHTML = '<input type="checkbox" required> <span>Test only. I agree to simulate newsletter signup without subscribing. See our <a href="privacy-policy.html">Privacy Policy</a>.</span>';
  const unavailable = footer.querySelector('.mbd-phase1-newsletter-unavailable');
  const privacy = unavailable.querySelector?.('a');
  if (privacy) consent.querySelector('a').href = privacy.href;
  unavailable.replaceWith(consent);
  const check = consent.querySelector('input');
  const preview = requestConfirmation === null;
  const prompt = operator ? 'Staging check only. No email will be sent.' : simulation ? 'Local simulation only. Use an @example.invalid address. No email will be sent.' : preview ? 'Local preview only. No email will be sent.' : 'Check your email to complete sign-up after you request updates.';
  function status(message, accepted = false) {
    note.textContent = message;
    note.style.color = accepted ? '#73cfa6' : '';
  }
  status(prompt);
  box.setAttribute('data-mbd-newsletter-ready', '');
  email.value='qa@example.invalid';
  email.readOnly=true;
  email.disabled = button.disabled = false;
  async function submit() {
    if (button.disabled || !email.reportValidity() || !check.reportValidity()) return;
    if (preview) {
      status('Local check passed. No email sent or subscription created.');
      return;
    }
    email.disabled = check.disabled = button.disabled = true;
    status('Checking signup…');
    let lock = false;
    try {
      const result = await requestConfirmation({email: email.value.trim(), consent: true});
      if (result?.status === 'challenge') {
        status(operator ? 'Security check failed. Please try again.' : 'Please wait for the security check, then try again.');
        return;
      }
      if (result?.status !== 'accepted') throw Error('Request not accepted');
      lock = operator;
      email.value = '';
      check.checked = false;
      status(simulation ? 'Signup check passed. No email sent or subscription created.' : 'Almost there! Check your email to confirm your subscription.', true);
    } catch {
      lock = operator;
      status(operator ? 'Test incomplete. No email sent.' : 'We could not request confirmation. Please try again later.');
    } finally {
      email.disabled = check.disabled = button.disabled = lock;
    }
  }
  email.addEventListener('input', () => status(prompt));
  email.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.isComposing) {
      event.preventDefault();
      submit();
    }
  });
  button.addEventListener('click', submit);
}

// An ephemeral operator invitation. Never persist, log or send it to Cloudflare.
const invite = /^#qa-020f6=([a-f0-9]{64})$/.exec(location.hash);
if (invite && location.origin === 'https://' + preview.host && window.top === window) {
  history.replaceState(null, '', location.pathname + location.search);
  const footer=document.querySelector('#mbd-site-footer');
  start(footer, invite[1]);
  footer.querySelector('.mbd-f-subscribe-box').scrollIntoView({block:'center'});
}

function start(footer, access) {
  const note = footer.querySelector('#newsletter-status');
  const slot = document.createElement('div');
  note.after(slot);
  const button = footer.querySelector('.mbd-f-subscribe-box button');
  button.removeAttribute('title');
  prepareNewsletter(footer, async payload => {
    note.textContent = 'Complete the security check below.';
    let token;
    try {
      token = await challenge(slot);
    } catch {
      return {status:'challenge'};
    }
    note.textContent = 'Checking the staging connection…';
    const response = await fetch('/api/newsletter', {
      method:'POST', mode:'same-origin', credentials:'omit', redirect:'error',
      cache:'no-store', referrerPolicy:'no-referrer', signal:AbortSignal.timeout(25000),
      headers:{'Content-Type':'application/json','X-Turnstile-Token':token,'X-MBD-Test':access},
      body:JSON.stringify(payload)
    });
    const data=await response.json();
    if(response.status!==200 || data.status!=='qa-verified' || data.delivery!==false)throw Error();
    return {status:'accepted'};
  }, true, true);
}

function challenge(slot) {
  return new Promise((resolve,reject) => {
    let widget, script, done = false;
    const finish = value => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      if (script && !window.turnstile) script.remove();
      if (value && /^[!-~]{1,2048}$/.test(value)) resolve(value);
      else reject(Error());
      queueMicrotask(() => {
        try { if (widget != null) window.turnstile.remove(widget); }
        finally { slot.replaceChildren(); }
      });
    };
    const timer = setTimeout(() => finish(),90000);
    const render = () => {
      if (done) return;
      try {
        widget = window.turnstile.render(slot,{
          sitekey:preview.sitekey, action:preview.action, size:'flexible', retry:'never',
          'response-field':false, callback:finish, 'expired-callback':()=>finish(),
          'timeout-callback':()=>finish(), 'error-callback':()=>{finish();return true;}
        });
      } catch { finish(); }
    };
    if (window.turnstile) return render();
    script = document.createElement('script');
    script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
    script.onload = render;
    script.onerror = () => finish();
    document.head.append(script);
  });
}
