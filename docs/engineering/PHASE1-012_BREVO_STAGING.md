# PHASE1-012 · Staging integration in development

Parent d5f95a5f5df030762c07d63eaeb0f017543fb9e0. Local preview 011A removes the owner preview caption only. The 5.0 artwork is for offline design review. No verified customer rating has been supplied. Never publish the preview ZIP.

## What runs today

Existing Hosting configuration and public sign-up state are unchanged. No real subscriber requests, billing, deployment or provider changes. Read-only Brevo check found list 3 and active template 5 with the DOI parameter. Node regression suite passed 67 checks including a simulated inline request through the staging adapter. No browser or cloud verification is implied.

## Proposed staging integration

The separate scripts/staging-newsletter.mjs entry connects the original inline consent UI to a single-use Turnstile challenge and a same-origin POST. The scripts in this module are not loaded by the ordinary builder. The functions/staging-newsletter.mjs factory accepts an Admin Firestore-compatible transaction store, secret getters, and a trusted ingress address resolver. The server validates the expected origin, challenge hostname and action before reserving quota and requesting confirmation. No address, raw IP, secret or challenge token is logged or retained in counters. Keyed identifiers are pseudonymous. Consent is checked, not durably recorded here.

Draft limits for an owner test are one request per normalized email per ten minutes, five per client per ten minutes and 25 total per 24-hour window. These bound provider calls, not cloud costs. A failed send consumes the reservation. Configure expiry cleanup and restrict client access before any use. Production thresholds and retention require review.

## Before activation

1. Owner chooses backend, cost exposure, bot protection, consent wording, retention and monitoring. No new resources have been approved. Firebase Functions deployment needs Blaze. A separate free-tier service would need its own origin, storage and abuse-control review.
2. For the Firebase option bind an HTTPS function in the staging project only, with least-privilege identity, managed secrets, reviewed client IP handling and ingress limits. Review Firestore rules, TTL, project isolation, consent evidence, duplicate-response privacy and data processing. Configure a staging-only Hosting rewrite and a dedicated staging build loading the browser module, approved public widget key and explicit Turnstile SDK. Never place secrets in the bundle. No release builder or Hosting config changes are included here.
3. After separate approval, test with a consented address through inbox confirmation, list membership, duplicate attempts, suppression, unsubscribe and failure/retry behaviour. An accepted request does not prove subscription. Check mobile and desktop layout before any release.
