// Static builds are intentionally unable to activate a provider or submit data.
export function newsletterFooter(html, settings) {
  if (settings?.provider !== 'brevo' || settings.enabled !== false || Object.keys(settings).length !== 2) {
    throw Error('Only the disabled Brevo configuration is supported');
  }
  const pattern = /<div\b(?=[^>]*class="mbd-f-subscribe-box")[^>]*>[\s\S]*?<\/div>\s*<span class="mbd-f-subscribe-note">[^<]*<\/span>/g;
  if (html.match(pattern)?.length !== 1) throw Error('Expected one original newsletter footer');
  return html.replace(pattern, `<div class="mbd-f-subscribe-box" role="group" aria-label="Newsletter">
  <input type="email" aria-label="Newsletter email address" aria-describedby="newsletter-status" placeholder="you@email.com" autocomplete="email" maxlength="254" required disabled>
  <button type="button" disabled title="Newsletter sign-ups coming soon">Notify me</button>
</div>
<p class="mbd-phase1-newsletter-consent mbd-phase1-newsletter-unavailable">Marketing emails require explicit consent. See our <a href="privacy-policy.html">Privacy Policy</a>.</p>
<span id="newsletter-status" class="mbd-f-subscribe-note" role="status" aria-atomic="true">Newsletter sign-ups are currently unavailable.</span>`);
}

// The public static build stays disabled. Preview validation never submits data.
export function prepareNewsletter(footer, requestConfirmation, simulation = false, operator = false) {
  if (requestConfirmation !== null && typeof requestConfirmation !== 'function') throw Error('Missing newsletter transport');
  const box = footer.querySelector('.mbd-f-subscribe-box');
  const email = box.querySelector('input');
  const button = box.querySelector('button');
  const note = footer.querySelector('#newsletter-status');
  const consent = document.createElement('label');
  consent.className = 'mbd-phase1-newsletter-consent';
  consent.innerHTML = '<input type="checkbox" required> <span>I agree to receive product updates and promotions by email via Brevo. I can unsubscribe at any time. See our <a href="privacy-policy.html">Privacy Policy</a>.</span>';
  const unavailable = footer.querySelector('.mbd-phase1-newsletter-unavailable');
  const privacy = unavailable.querySelector?.('a');
  if (privacy) consent.querySelector('a').href = privacy.href;
  unavailable.replaceWith(consent);
  const check = consent.querySelector('input');
  const preview = requestConfirmation === null;
  const prompt = operator ? 'Staging test only. Use the approved test address.' : simulation ? 'Local simulation only. Use an @example.invalid address. No email will be sent.' : preview ? 'Local preview only. No email will be sent.' : 'Check your email to complete sign-up after you request updates.';
  function status(message, accepted = false) {
    note.textContent = message;
    note.style.color = accepted ? '#73cfa6' : '';
  }
  status(prompt);
  box.setAttribute('data-mbd-newsletter-ready', '');
  email.disabled = button.disabled = false;
  async function submit() {
    if (button.disabled || !email.reportValidity() || !check.reportValidity()) return;
    if (preview) {
      status('Local check passed. No email sent or subscription created.');
      return;
    }
    email.disabled = check.disabled = button.disabled = true;
    status('Requesting confirmation…');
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
      status(simulation ? 'Simulation accepted. No email sent or subscription created.' : 'Almost there! Check your email to confirm your subscription.', true);
    } catch {
      lock = operator;
      status(operator ? 'Confirmation request unverified. Check the test logs before retrying.' : 'We could not request confirmation. Please try again later.');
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

// Only attach after the staging endpoint and its abuse controls are approved.
export function requestNewsletterConfirmation(payload, transport = fetch) {
  return transport('/api/newsletter', {
    method: 'POST', mode: 'same-origin', redirect: 'error', credentials: 'omit',
    headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload),
    signal: AbortSignal.timeout(16000)
  }).then(async response => {
    if (response.status !== 202 || (await response.json()).status !== 'accepted') {
      throw Error('Confirmation unavailable');
    }
    return {status: 'accepted'};
  });
}
