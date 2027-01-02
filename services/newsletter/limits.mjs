// Only coded keys leave the service. Do not trust forwarded IPs from public requests.
import { createHmac } from 'node:crypto';
const minute = 60000,
  day = 1440 * minute;
const meta = 'http://metadata.google.internal/computeMetadata/v1/';
const account = 'instance/service-accounts/default/';
const fail = () => {
  throw Error('Production guard unavailable');
};
export async function metadata(send, path) {
  const r = await send(meta + path, {
    headers: { 'Metadata-Flavor': 'Google' },
    redirect: 'error',
    signal: AbortSignal.timeout(1800),
  });
  if (r.status !== 200 || r.headers.get('metadata-flavor') !== 'Google') fail();
  return r;
}
export async function identity(send, project) {
  const [id, sa] = await Promise.all(
    ['project/project-id', account + 'email'].map(async (path) => (await metadata(send, path)).text()),
  );
  if (id !== project || sa !== 'mbd-newsletter-prod@' + project + '.iam.gserviceaccount.com') fail();
}
export function limiter(send, project, pepper) {
  const root = 'projects/' + project + '/databases/(default)/documents';
  const api = 'https://firestore.googleapis.com/v1/';
  const key = (s) => createHmac('sha256', pepper).update(s).digest('hex');
  const timestamp = (t) => ({ timestampValue: new Date(t).toISOString() });
  const number = (n) => ({ integerValue: String(n) });
  return async (email, proof, once, now = Date.now()) => {
    const token = await (await metadata(send, account + 'token')).json();
    if (!token.access_token || token.token_type !== 'Bearer') fail();
    const options = {
      headers: { Authorization: 'Bearer ' + token.access_token, 'Content-Type': 'application/json' },
      redirect: 'error',
      signal: AbortSignal.timeout(4000),
    };
    // Fixed-duration windows start on the first successful reservation.
    const limits = [
      ['email:' + email.toLowerCase(), 1, 10 * minute],
      ['burst', 5, 10 * minute],
      ['daily', 25, day],
    ];
    const writes = await Promise.all(
      limits.map(async ([label, cap, period]) => {
        const name = root + '/newsletterLimits/' + key(label);
        const res = await send(api + name, options);
        const json = await res.json();
        let count = 0,
          until = now + period,
          currentDocument = { exists: false };
        if (res.status === 200) {
          if (json.name !== name || !json.updateTime) fail();
          currentDocument = { updateTime: json.updateTime };
          const n = Number(json.fields.count.integerValue),
            t = Number(json.fields.until.integerValue);
          if (!Number.isSafeInteger(n) || n < 1 || !Number.isSafeInteger(t) || t <= 0) fail();
          if (t > now) {
            count = n;
            until = t;
          }
        } else if (res.status !== 404 || json.error?.status !== 'NOT_FOUND') fail();
        if (count >= cap) return null;
        return {
          currentDocument,
          update: {
            name,
            fields: { count: number(count + 1), until: number(until), expiresAt: timestamp(until) },
          },
        };
      }),
    );
    if (writes.includes(null)) return false;
    const fields = {
      subject: { stringValue: key('subject:' + email.toLowerCase()) },
      event: { stringValue: 'confirmation-requested' },
      noticeVersion: { stringValue: 'footer-023-v1' },
      recordedAt: timestamp(now),
      expiresAt: timestamp(now + day),
    };
    writes.push({
      currentDocument: { exists: false },
      update: { name: root + '/newsletterConsent/' + key('proof:' + proof), fields },
    });
    // This fixed, non-expiring latch prevents a second supervised send, even after restart.
    if (once)
      writes.push({
        currentDocument: { exists: false },
        update: {
          name: root + '/newsletterChecks/phase1-023',
          fields: { reservedAt: timestamp(now) },
        },
      });
    const r = await send(api + root + ':commit', {
      ...options,
      method: 'POST',
      body: JSON.stringify({ writes }),
    });
    const data = await r.json();
    if (
      [409, 400].includes(r.status) &&
      ['ABORTED', 'ALREADY_EXISTS', 'FAILED_PRECONDITION'].includes(data.error?.status)
    )
      return false;
    if (r.status !== 200 || data.writeResults?.length !== writes.length || !data.commitTime) fail();
    return true;
  };
}
