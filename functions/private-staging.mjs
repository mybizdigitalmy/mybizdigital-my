// Standalone candidate. The package entry point remains the offline emulator.
import {onRequest} from 'firebase-functions/v2/https';
import {defineSecret} from 'firebase-functions/params';
import {initializeApp} from 'firebase-admin/app';
import {getFirestore} from 'firebase-admin/firestore';
import {stagingNewsletter} from './staging-newsletter.mjs';

const project = 'mybizdigital-staging';
const brevo = defineSecret('MBD_STAGING_BREVO_KEY');
const turnstile = defineSecret('MBD_STAGING_TURNSTILE_KEY');
const quota = defineSecret('MBD_STAGING_QUOTA_KEY');
const recipient = defineSecret('MBD_STAGING_RECIPIENT');
let database;

export function privateHandler({env, getDb, credentials, send}) {
  return async (req, res) => {
    const unavailable = () => res.set('Cache-Control','no-store').status(503).json({status:'unavailable'});
    if (env.GCLOUD_PROJECT !== project || env.FUNCTIONS_EMULATOR || env.FIRESTORE_EMULATOR_HOST ||
        env.MBD_PRIVATE_DOI !== 'enabled' || !env.K_SERVICE || !env.K_REVISION) return unavailable();
    const listId = Number(env.MBD_STAGING_LIST);
    if (!Number.isSafeInteger(listId) || listId <= 0 || listId === 3 ||
        String(listId) !== env.MBD_STAGING_LIST) return unavailable();
    try {
      const {email, api, challenge, pepper} = credentials();
      if (![email, api, challenge, pepper].every(v => typeof v === 'string' && v.trim() === v && v.length > 0)
          || pepper.length < 32 || new Set([api, challenge, pepper]).size !== 3) return unavailable();
      const handler = stagingNewsletter({
        projectId:project, db:getDb(), privateTest:{email,listId}, send,
        brevoKey:()=>api, turnstileKey:()=>challenge, quotaKey:()=>pepper
      });
      return await handler(req,res);
    } catch {
      return unavailable();
    }
  };
}

export const newsletterPrivate = onRequest({
  region:'asia-southeast1', serviceAccount:'mbd-newsletter@mybizdigital-staging.iam.gserviceaccount.com',
  invoker:'private', minInstances:0, maxInstances:1, concurrency:1, cpu:1,
  memory:'256MiB', timeoutSeconds:20, cors:false,
  secrets:[brevo, turnstile, quota, recipient]
}, privateHandler({
  env:process.env,
  getDb:()=>database ??= getFirestore(initializeApp({projectId:project})),
  credentials:()=>({email:recipient.value(),api:brevo.value(),challenge:turnstile.value(),pepper:quota.value()}),
  send:fetch
}));
