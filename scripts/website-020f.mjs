import {prepareNewsletter} from './phase1-newsletter.mjs';
import {preview} from './preview-config.mjs';

// An ephemeral operator invitation. Never persist, log or send it to Cloudflare.
const invite = /^#test-020f=([a-f0-9]{64})$/.exec(location.hash);
if (invite && location.origin === 'https://' + preview.host && window.top === window) {
  history.replaceState(null, '', location.pathname + location.search);
  start(document.querySelector('#mbd-site-footer'), invite[1]);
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
    note.textContent = 'Requesting your test confirmation…';
    const response = await fetch('/api/newsletter', {
      method:'POST', mode:'same-origin', credentials:'omit', redirect:'error',
      cache:'no-store', referrerPolicy:'no-referrer', signal:AbortSignal.timeout(25000),
      headers:{'Content-Type':'application/json','X-Turnstile-Token':token,'X-MBD-Test':access},
      body:JSON.stringify(payload)
    });
    if (response.status !== 202 || (await response.json()).status !== 'accepted') throw Error();
    return {status:'accepted'};
  }, false, true);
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
