# PHASE1-020F · Website newsletter staging candidate

25 December 2026 MYT. Base dd40564a03e81564ac0a4290bcc4d5b55c04e125. No merge, deployment, real send, IAM, DNS, billing, Brevo or database change in this batch.

## Scope and observed state

- Firebase Hosting showed current staging release 3c5010 (Batch 04, 1ef5be3, 187 files). GitHub reports 23 commits between that baseline and the 020E parent of this change. Review the entire staging diff before release. The pre-existing 020D service must stay private. Its operator verification route is not a mail endpoint.
- 020E proved the separate operator path with one confirmation accepted and list 4 membership verified. Recipient version 2 now exists in Brevo. Never reuse it for a fresh opt-in. No further message has been requested.
- The Brevo console showed three authorized Google IPs and zero unauthorized IPs. Review temporary Cloud Shell addresses for removal once ownership and dependencies are confirmed. Keep unknown-IP blocking on. Cloud Shell access does not establish Cloud Run egress. The Google Cloud IAM page was unavailable. Run python3 ~/check-020f.py in the staging Cloud Shell for direct bindings only. Review expiry of Temporary020DBuild and inherited permissions separately. The existing custom role applies at database scope.
- The default website builds remain disabled. The separate candidate uses the existing newsletter controls on 21 of 52 pages. The 31 app and demo pages are untouched. Only the exact staging web.app origin in a top-level window with a temporary invitation activates the test. No change to production forms, contact lists, or Firestore rules.

## Controls

- The browser strips the test fragment, keeps the operator code in memory and loads Turnstile explicitly after email validation and affirmative consent. No script for ordinary visitors. No third-party marketing key or approved recipient in the build. Inline-only status, no silent resend. The client disables further attempts on an ambiguous API result.
- The dedicated service uses only POST /api/newsletter. It checks project, service, revision prefix, enable flag, short test window, invite digest, exact origin, 1 KiB maximum, strict fields, consent, approved address and Cloudflare verification with the newsletter action and exact hostname. No proxy identity assumptions. Budget of 10 authorized requests per instance per minute plus shared Firestore limits of one per address and five for the whole tester pool in 10 minutes and 25 total in 24 hours. These are private-test controls only.
- The Brevo lookup requires an explicit missing record. An existing contact, uncertain response or suppression stops delivery. Fixed list 4, template 5. A permanent create-only reservation at newsletterConsent/website-020f-once precedes the single provider POST. No automatic retry after timeout or error. A 202 means a request was accepted, never confirmed membership. Receipt expiry fields do not enable TTL.
- Never share the test link, proof, addresses, provider credentials or logs containing them. Do not store request headers, bodies or outbound URLs in logs. Brevo contact lookup uses an encoded email in the server-side URL.

## Reproduction

Use Node 24, JDK 21, Firebase CLI, Python with Playwright and Chromium. Run in a clean checkout.

    npm ci --prefix functions --ignore-scripts
    npm audit --omit=dev --prefix functions
    node scripts/build-020f.mjs
    node --test tests/phase1/020c-private.test.mjs tests/phase1/020d.test.mjs tests/phase1/phase1-012.test.mjs tests/phase1/020f.test.mjs
    firebase emulators:exec --project demo-mbd-020d --only firestore --config firebase.020d.local.json "node --test tests/phase1/020d-emulator.mjs tests/phase1/020f-emulator.mjs"
    CHROMIUM=/usr/bin/chromium python3 tests/phase1/020f-browser.py
    python3 tests/phase1/020f-audit.py

Observed 20 passing Node tests and 13 passing tests in the emulator run (10 repeated, 3 additional), including concurrent workers and client denials. Chromium used locally intercepted staging routes, the real HTTP adapter and synthetic providers at 360, 768 and 1440 pixels. It checked disabled default, malformed input, privacy link, consent, error recovery, keyboard submission, single request, clearing fields and inline feedback. Mock audit with and without temporary builder grant passed. Runtime dependency audit returned zero known vulnerabilities. No live challenge, provider or container deployment tested in 020F.

## Release gates and rollback

1. Obtain explicit staging deployment and one-message consent. Align the website baseline with the approved changes. Review IAM, privacy, budget, fixed outbound routing and Brevo authorization. Default shared dynamic egress is unsuitable for a stable allowlist. No new NAT or public permissions are authorized. Check list 4 and template 5 again. Choose a fresh owner-controlled address absent in Brevo. Preserve 020E's pinned recipient versions and reservation.
2. Prepare only the six files named by infra/020f/Dockerfile from functions/ plus that Dockerfile in a clean build context. The separate mbd-newsletter-020f service in asia-southeast1 needs a dedicated review of invoker exposure before enabling a Hosting rewrite. Set minimum instances 0, maximum 1, concurrency 1, timeout 30 seconds. Use a least-privilege staging identity. Pin MBD_STAGING_BREVO_KEY, MBD_STAGING_TURNSTILE_KEY, MBD_STAGING_QUOTA_KEY and a fresh approved MBD_STAGING_RECIPIENT version via Secret Manager. Set GCLOUD_PROJECT=mybizdigital-staging. Keep MBD_020F off until approvals and negative checks pass.
3. Only for a supervised test, generate a random 32-byte code locally as lowercase hex. Bind only the SHA-256 hex digest of its ASCII representation as MBD_TEST_SHA256 and a near-term Unix millisecond expiry as MBD_TEST_UNTIL_MS (maximum one hour from activation). Enable MBD_020F=one-confirmation. Configure the new service and firebase.020f.json together with only the staging target. Verify failure without the code. Privately open the staging site with fragment #test-020f=<code>. Verify the browser removes it. Never add this value to source or analytics.
4. Submit once after consent, check the provider log, confirm in the test inbox, verify the exact contact belongs to list 4 only and is not blocklisted. Confirm no list 3 change. On uncertainty check the reservation and provider events before any action. Never clear the lock as a retry.
5. Immediately disable access after QA. On unexpected activity restrict the new service first, restore the captured pre-test Firebase release, verify the disabled footer and no public API access, and review temporary IP and builder grants. Preserve the old private service and test records. No production promotion.

References: [Firebase Hosting and Cloud Run](https://firebase.google.com/docs/hosting/cloud-run), [Cloud Run egress](https://cloud.google.com/run/docs/configuring/static-outbound-ip), [Turnstile](https://developers.cloudflare.com/turnstile/get-started/client-side-rendering/).
