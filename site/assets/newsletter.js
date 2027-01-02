(() => {
  'use strict';
  const challengeOptions = { action: 'newsletter' };
  function prepareNewsletter(footer, requestConfirmation, operator) {
    if (typeof requestConfirmation !== 'function') throw Error('Missing newsletter transport');
    const box = footer.querySelector('.mbd-f-subscribe-box');
    const email = box.querySelector('input');
    const button = box.querySelector('button');
    const note = footer.querySelector('#newsletter-status');
    const consent = document.createElement('label');
    consent.className = 'mbd-newsletter-consent';
    consent.innerHTML =
      '<input type="checkbox" required> <span>I agree to receive product updates and promotions by email via Brevo. I can unsubscribe at any time. See our <a href="privacy-policy.html">Privacy Policy</a>.</span>';
    const unavailable = footer.querySelector('.mbd-newsletter-unavailable');
    const privacy = unavailable.querySelector?.('a');
    if (privacy) consent.querySelector('a').href = privacy.href;
    unavailable.replaceWith(consent);
    const check = consent.querySelector('input');
    const prompt = operator
      ? 'Supervised test only. Use the approved test address.'
      : 'Confirm by email to subscribe. We use Cloudflare Turnstile to prevent spam.';
    function status(message, accepted = false) {
      note.textContent = message;
      note.style.color = accepted ? '#73cfa6' : '';
    }
    status(prompt);
    box.setAttribute('data-mbd-newsletter-ready', '');
    email.disabled = button.disabled = false;
    async function submit() {
      if (button.disabled || !email.reportValidity() || !check.reportValidity()) return;
      email.disabled = check.disabled = button.disabled = true;
      status('Requesting confirmation…');
      let lock = false;
      try {
        const result = await requestConfirmation({ email: email.value.trim(), consent: true });
        if (result?.status === 'challenge') {
          status(
            operator
              ? 'Security check failed. Please try again.'
              : 'Please wait for the security check, then try again.',
          );
          return;
        }
        if (result?.status !== 'accepted') throw Error('Request not accepted');
        lock = true;
        email.value = '';
        check.checked = false;
        status('If eligible, check your inbox and spam folder for a confirmation link.', true);
      } catch {
        lock = operator;
        status(
          operator
            ? 'Confirmation request unverified. Please contact the test operator.'
            : 'We could not verify the request. Check your inbox before trying again later.',
        );
      } finally {
        email.disabled = check.disabled = button.disabled = lock;
      }
    }
    email.addEventListener('input', () => status(prompt));
    email.addEventListener('keydown', (event) => {
      if (event.key === 'Enter' && !event.isComposing) {
        event.preventDefault();
        submit();
      }
    });
    button.addEventListener('click', submit);
  }

  function challenge(slot) {
    return new Promise((resolve, reject) => {
      let widget,
        script,
        done = false;
      const finish = (value) => {
        if (done) return;
        done = true;
        clearTimeout(timer);
        if (script && !window.turnstile) script.remove();
        if (value && /^[!-~]{1,2048}$/.test(value)) resolve(value);
        else reject(Error());
        queueMicrotask(() => {
          try {
            if (widget != null) window.turnstile.remove(widget);
          } finally {
            slot.replaceChildren();
          }
        });
      };
      const timer = setTimeout(() => finish(), 90000);
      const render = () => {
        if (done) return;
        try {
          widget = window.turnstile.render(slot, {
            sitekey: challengeOptions.sitekey,
            action: challengeOptions.action,
            size: 'flexible',
            retry: 'never',
            'response-field': false,
            callback: finish,
            'expired-callback': () => finish(),
            'timeout-callback': () => finish(),
            'error-callback': () => {
              finish();
              return true;
            },
          });
        } catch {
          finish();
        }
      };
      if (window.turnstile) return render();
      script = document.createElement('script');
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.onload = render;
      script.onerror = () => finish();
      document.head.append(script);
    });
  }

  async function activate() {
    if (location.origin !== 'https://mybizdigital.my' || window.top !== window) return;
    const footer = document.querySelector('#mbd-site-footer');
    if (!footer || footer.querySelector('[data-mbd-newsletter-ready]')) return;
    const route = '/api/newsletter';
    const options = {
      mode: 'same-origin',
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      referrerPolicy: 'no-referrer',
    };
    const response = await fetch(route, { ...options, signal: AbortSignal.timeout(12000) });
    if (response.status !== 200) return;
    const config = await response.json();
    if (
      config.status !== 'newsletter-023' ||
      typeof config.supervised !== 'boolean' ||
      !/^0x[a-zA-Z0-9_-]{18,64}$/.test(config.sitekey)
    )
      return;
    challengeOptions.sitekey = config.sitekey;
    const note = footer.querySelector('#newsletter-status'),
      slot = document.createElement('div');
    note.after(slot);
    footer.querySelector('.mbd-f-subscribe-box button').removeAttribute('title');
    prepareNewsletter(
      footer,
      async (payload) => {
        note.textContent = 'Complete the security check below.';
        let token;
        try {
          token = await challenge(slot);
        } catch {
          return { status: 'challenge' };
        }
        note.textContent = 'Requesting confirmation…';
        const result = await fetch(route, {
          ...options,
          method: 'POST',
          signal: AbortSignal.timeout(26000),
          headers: { 'Content-Type': 'application/json', 'X-Turnstile-Token': token },
          body: JSON.stringify(payload),
        });
        if (result.status !== 202 || (await result.json()).status !== 'accepted') throw Error();
        return { status: 'accepted' };
      },
      config.supervised,
    );
  }
  activate().catch(() => {
    // Keep the disabled form and its fallback text if readiness cannot be verified.
  });
})();
