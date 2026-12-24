# PHASE1-020C · Private staging newsletter
25 December 2026 · Base a77c65249a3cabbc48a16e93cfdb0ae8eab9f2bd

## Boundaries
Code for review only. No hosting rewrite, public invocation, automatic deployment or real provider test. The existing functions package still points to emulator.mjs. Never deploy that entry or the 020A simulation. The new private-staging.mjs is an independent candidate for a future isolated build, with only newsletterPrivate as its function. Keep the 52-page static release unchanged. A private endpoint is for authenticated operator testing only. A browser cannot invoke it from the current inline form.

## Prerequisites in order
1. Verify mybizdigital-staging in the console. The default database was observed in asia-southeast1 with deny-all client rules. Keep those rules. Verify the saved RM20 cap's actual scope is Cloud Run in this project before any deployment. RM50 is an account alert. Firestore, builds, secrets and artifact storage have independent costs.
2. Inspect existing IAM. Reuse only a dedicated unprivileged mbd-newsletter identity, otherwise create the service account in staging with no keys, no human impersonation grant and no broad roles. Never use the Firebase Admin SDK key download. Review inherited access. The runtime email must match the function metadata.
3. After owner authorisation, create the custom project role from infra/020c/newsletter-role.yaml and bind only to that identity, restricting scope to the default database through an IAM condition where supported. Validate transactions and denials. This role can read or alter known document paths across that database. IAM does not isolate collections. Reassess before adding any unrelated data. No delete, list or admin grant. Keep deployment and invocation permissions separate.
4. Prepare separate, staging-only Secret Manager entries. Grant roles/secretmanager.secretAccessor on each individual secret to the runtime only. Never paste values in chat, Git, screenshots or command history. Do not create JSON service account keys.
   - MBD_STAGING_BREVO_KEY for restricted DOI use
   - MBD_STAGING_TURNSTILE_KEY for a widget restricted to mybizdigital-staging.web.app
   - MBD_STAGING_QUOTA_KEY for a random high-entropy value of at least 32 bytes
   - MBD_STAGING_RECIPIENT for the exact consented operator test mailbox
5. Verify a separate Brevo test list with no live campaign or automation, an unused consenting mailbox, suppression handling and DOI template 5 in the same account. The test list ID must be explicitly supplied as MBD_STAGING_LIST. Example ID 91 in tests is fictional. Subscriber list 3 is rejected. Never use a public email address as a test recipient without consent.
6. Leave MBD_PRIVATE_DOI unset. Even a private deployment needs separate approval and a reviewed build manifest, no public invoker or Hosting rewrite, an operator identity token and an approved staging Turnstile proof flow. Review receipt retention and implement cleanup before persisting personal data. expiresAt is a timestamp only. The native Firebase worker routing test remains pending. Verify signed-in and anonymous client denials, IAM, Cloud Run invokers and logging before a test.
7. Only after separate real delivery approval may the private test enable MBD_PRIVATE_DOI=enabled. Use a single approved request and verify the email, confirmation, list isolation and unsubscribe. HTTP 202 is a request acknowledgement. It never establishes subscription. The operator bucket is shared across all callers, ignores IP headers and omits remoteip. Public release requires separate ingress and abuse controls.
8. Roll back by disabling invocation, restoring the prior non-sending configuration and verifying no further requests are accepted. Preserve audit evidence. Do not remove the database or unrelated secrets.

## Local evidence
Run npm ci --prefix functions --ignore-scripts then node --test tests/phase1/020c-private.test.mjs tests/phase1/phase1-012.test.mjs tests/phase1/phase1-011.test.mjs. Ten provider and policy checks passed with mocked transports and an in-memory transaction fixture. The separate homepage fixture also passed. No IAM or staging traffic was tested. Cloud Console returned 403 at the service account listing.

References
- https://docs.cloud.google.com/firestore/native/docs/security/iam
- https://firebase.google.com/docs/functions/config-env
- https://developers.brevo.com/reference/create-doi-contact
- https://developers.cloudflare.com/turnstile/get-started/server-side-validation/
