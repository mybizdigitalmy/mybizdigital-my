// Adapter for a future HTTPS function. No deployment entry point or secrets here.
// admit must enforce bot checks and shared rate limits before any provider call.
export const demoOrigin = 'http://127.0.0.1:5020';
export function newsletterHandler({ origin, secret, admit, send = fetch, listId = 3 }) {
  const simulation = origin === demoOrigin && typeof send === 'function' && send !== fetch;
  if (!Number.isSafeInteger(listId) || listId <= 0 || (!simulation && origin !== 'https://mybizdigital-staging.web.app') ||
      typeof secret !== 'function' || typeof admit !== 'function') {
    throw Error('Missing staging newsletter safeguards');
  }
  return async (req, res) => {
    const reply = (code, status = 'unavailable') =>
      res.set('Cache-Control', 'no-store').status(code).json({status});
    if (req.method !== 'POST') return reply(405);
    if (req.get('origin') !== origin) return reply(403);
    if (!/^application\/json(?:\s*;\s*charset=utf-8)?$/i.test(req.get('content-type') || '')) return reply(415);
    if (!req.rawBody || req.rawBody.length > 1024) return reply(413);
    const data = req.body;
    if (!data || data.consent !== true || typeof data.email !== 'string' ||
        Object.keys(data).length !== 2) return reply(400);
    const email = data.email.trim();
    const [local, domain] = email.split('@');
    if (simulation && domain?.toLowerCase() !== 'example.invalid') return reply(400);
    if (email.length > 254 || local.length > 64 || !domain ||
        !/^[a-z0-9_+%'-]+(?:\.[a-z0-9_+%'-]+)*@[a-z0-9.-]+\.[a-z]{2,63}$/i.test(email) ||
        domain.split('.').some(label => !/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/i.test(label))) return reply(400);
    try {
      if (await admit(req, email) !== true) return reply(429);
      const key = await secret();
      if (typeof key !== 'string' || !key.trim()) return reply(503);
      const response = await send('https://api.brevo.com/v3/contacts/doubleOptinConfirmation', {
        method: 'POST', redirect: 'error', signal: AbortSignal.timeout(7000),
        headers: {'api-key': key, 'Content-Type': 'application/json'},
        body: JSON.stringify({email, includeListIds: [listId], templateId: 5,
          redirectionUrl: origin + '/#mbd-footer-newsletter-title'})
      });
      // Never publish a contact lookup, provider error, or claim a subscription.
      return response.status === 201 ? reply(202, 'accepted') : reply(503);
    } catch {
      return reply(503);
    }
  };
}
