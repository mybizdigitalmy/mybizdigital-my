// No resources are provisioned by importing this module. Bind only in staging.
import {verifyProof, reserveQuota} from './newsletter-guards.mjs';
export {reserveQuota};
import {isIP} from 'node:net';
import {newsletterHandler, demoOrigin} from './newsletter.mjs';

const hostname = 'mybizdigital-staging.web.app';

// clientAddress must be provided by a trusted ingress adapter, never a submitted header.
// Supply server secret getters so values are read only during a request.
export function stagingNewsletter({projectId, db, clientAddress, brevoKey, turnstileKey, quotaKey, send = fetch, privateTest}) {
  const local = projectId === 'demo-mbd-020a' && typeof send === 'function' && send !== fetch;
  if ((!local && projectId !== 'mybizdigital-staging') || !db ||
      (!privateTest && typeof clientAddress !== 'function') ||
      ![brevoKey,turnstileKey,quotaKey].every(x=>typeof x === 'function')) {
    throw Error('Missing staging bindings');
  }
  return newsletterHandler({
    origin: local ? demoOrigin : 'https://' + hostname, secret: brevoKey, send, listId: privateTest?.listId,
    async admit(req, email) {
      const token = req.get('x-turnstile-token');
      if (typeof token !== 'string' || !/^[!-~]{1,2048}$/.test(token)) return false;
      // A single private tester shares one bucket. Never trust proxy headers or
      // pass a synthetic address to Cloudflare.
      if (privateTest && (email !== privateTest.email || !Number.isSafeInteger(privateTest.listId) ||
          privateTest.listId <= 0 || privateTest.listId === 3)) return false;
      const ip = privateTest ? '0.0.0.0' : clientAddress(req);
      if (typeof ip !== 'string' || !isIP(ip)) return false;
      const secret = await turnstileKey();
      if (typeof secret !== 'string' || !secret.trim()) return false;
      if (!await verifyProof(send, token, secret, local ? '127.0.0.1' : hostname,
          privateTest ? undefined : ip)) return false;
      return reserveQuota(db, await quotaKey(), ip, email, Date.now(), token);
    }
  });
}
