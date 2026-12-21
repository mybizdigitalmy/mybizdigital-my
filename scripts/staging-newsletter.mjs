// Separate staging entry. No activation in the offline preview or public builds.
// Load the approved Turnstile explicit-render SDK before mounting.
import {prepareNewsletter, requestNewsletterConfirmation} from './phase1-newsletter.mjs';

export function mountStagingNewsletter({footer, sitekey, widget, origin = location.origin, transport = fetch}) {
  if (origin !== 'https://mybizdigital-staging.web.app' || !sitekey || !widget ||
      !footer || footer.querySelector('[data-mbd-newsletter-ready]')) return false;
  const challenge = document.createElement('div');
  footer.querySelector('#newsletter-status').before(challenge);
  let token;
  const id = widget.render(challenge, {
    sitekey, action: 'newsletter', size: 'flexible', appearance: 'interaction-only',
    callback: value => { token = value; },
    'expired-callback': () => { token = null; },
    'error-callback': () => { token = null; }
  });
  if (id == null) return false;
  prepareNewsletter(footer, async payload => {
    const proof = token;
    token = null;
    try {
      if (!proof) return {status:'challenge'};
      return await requestNewsletterConfirmation(payload, (url, init) => transport(url,{
        ...init, headers:{...init.headers,'X-Turnstile-Token':proof}
      }));
    } finally {
      // A widget failure should never change an accepted request into a retry.
      try { widget.reset(id); } catch { token = null; }
    }
  });
  return true;
}
