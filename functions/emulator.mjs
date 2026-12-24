// Emulator-only composition root. No live credentials or outbound provider transport.
import {onRequest} from 'firebase-functions/v2/https';
import {initializeApp} from 'firebase-admin/app';
import {getFirestore} from 'firebase-admin/firestore';
import {stagingNewsletter} from './staging-newsletter.mjs';
import {demoOrigin} from './newsletter.mjs';

const projectId = 'demo-mbd-020a';
let handler;
async function simulate(url, options) {
  if (url === 'https://challenges.cloudflare.com/turnstile/v0/siteverify') {
    const success = /^local-[a-f0-9-]{36}$/.test(options.body.get('response'));
    return {status:200,json:async()=>({success, hostname:'127.0.0.1',action:'newsletter'})};
  }
  if (url !== 'https://api.brevo.com/v3/contacts/doubleOptinConfirmation') throw Error('Unexpected destination');
  const body = JSON.parse(options.body);
  if (options.method !== 'POST' || !body.email.toLowerCase().endsWith('@example.invalid') ||
      JSON.stringify(body.includeListIds) !== '[3]' || body.templateId !== 5 ||
      body.redirectionUrl !== demoOrigin + '/#mbd-footer-newsletter-title') throw Error('Unexpected DOI payload');
  return {status:body.email === 'failure@example.invalid' ? 503 : 201};
}

export const newsletter = onRequest({region:'us-central1',minInstances:0,maxInstances:1,timeoutSeconds:15},async(req,res)=>{
  const env = process.env;
  if (env.FUNCTIONS_EMULATOR !== 'true' || env.GCLOUD_PROJECT !== projectId ||
      env.FIRESTORE_EMULATOR_HOST !== '127.0.0.1:8086') {
    return res.set('Cache-Control','no-store').status(503).json({status:'unavailable'});
  }
  handler ??= stagingNewsletter({
    projectId, db:getFirestore(initializeApp({projectId})),
    clientAddress:()=> '127.0.0.1',
    quotaKey:()=> 'public-demo-only-key-never-use-outside-emulation',
    turnstileKey:()=> 'simulation',brevoKey:()=> 'simulation',send:simulate
  });
  return handler(req,res);
});
