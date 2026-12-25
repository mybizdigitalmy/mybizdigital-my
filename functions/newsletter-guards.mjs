// No resources are provisioned by importing this module. Bind only in staging.
import {createHmac} from 'node:crypto';
import {isIP} from 'node:net';

const siteverify = 'https://challenges.cloudflare.com/turnstile/v0/siteverify';
const minute = 60000;

// Proposed low-volume staging limits. Expiration is enforced even before TTL cleanup.
// Shared atomic counters prevent simultaneous requests from bypassing the limit.
export function reserveQuota(db, pepper, ip, email, now = Date.now(), proofToken = null) {
  if (!db || typeof pepper !== 'string' || pepper.length < 32 || !isIP(ip)) return false;
  const key = value => createHmac('sha256', pepper).update(value).digest('hex');
  const buckets = [
    ['address:' + email.toLowerCase(), 1, 10 * minute],
    ['client:' + ip, 5, 10 * minute],
    ['staging', 25, 24 * 60 * minute]
  ].map(([id, limit, duration]) => ({
    ref: db.collection('newsletterLimits').doc(key(id)), limit, duration
  }));
  return db.runTransaction(async tx => {
    const reads = await Promise.all(buckets.map(b => tx.get(b.ref)));
    // A single-use receipt also prevents replay across simultaneous workers.
    const receipt = proofToken && db.collection('newsletterConsent').doc(key('proof:' + proofToken));
    if (receipt && (await tx.get(receipt)).exists) return false;
    const updates = [];
    for (const [i, {limit, duration}] of buckets.entries()) {
      const old = reads[i].data();
      if (old && (!Number.isSafeInteger(old.until) || !Number.isSafeInteger(old.count) || old.count < 0)) throw Error("Invalid quota state");
      const current = old && old.until > now ? old : {until: now + duration, count: 0};
      if (current.count >= limit) return false;
      updates.push({count: current.count + 1, until: current.until, expiresAt: new Date(current.until)});
    }
    buckets.forEach((b, i) => tx.set(b.ref, updates[i]));
    if (receipt) tx.create(receipt, {
      subject:key('consent:' + email.toLowerCase()), recordedAt:new Date(now),
      purpose:'newsletter', noticeVersion:'footer-020a-v1', source:'footer',
      event:'confirmation-requested', expiresAt:new Date(now + 86400000)
    });
    return true;
  });
}

export async function verifyProof(send, token, secret, expectedHost, remoteip) {
  if (typeof token !== 'string' || !/^[!-~]{1,2048}$/.test(token) ||
      typeof secret !== 'string' || !secret.trim()) return false;
  const check = await send(siteverify, {
    method:'POST', redirect:'error', signal: AbortSignal.timeout(4000),
    body: new URLSearchParams({secret, response:token, ...(remoteip ? {remoteip} : {})})
  });
  if (check.status !== 200) return false;
  const proof = await check.json();
  if (proof.success !== true || proof.hostname !== expectedHost || proof.action !== 'newsletter') return false;
  return true;
}
