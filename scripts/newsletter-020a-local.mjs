import {prepareNewsletter, requestNewsletterConfirmation} from './phase1-newsletter.mjs';

const footer = document.querySelector('#mbd-site-footer');
if (location.origin === 'http://127.0.0.1:5020' && footer && !footer.querySelector('[data-mbd-newsletter-ready]')) {
  const email = footer.querySelector('.mbd-f-subscribe-box input');
  email.pattern = '.+@example\\.invalid';
  email.title = 'Use a synthetic address such as demo@example.invalid';
  prepareNewsletter(footer, payload => requestNewsletterConfirmation(payload,(url,init) =>
    fetch(url,{...init,headers:{...init.headers,'X-Turnstile-Token':'local-'+crypto.randomUUID()}})),true);
}
