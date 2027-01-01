# PHASE1-023 · Production newsletter and policy review

2 January 2027 MYT · MYBIZ DIGITAL SOLUTIONS

**Implemented on a feature branch and tested locally. Production remains on hold.**

Branch `feature/phase1-023-production-newsletter`. Parent `c820d78a461a928107e838af5c9d33861c64fbc9`. Tested revision `1b57b4b2761dd1d690ac304a64c43c85599da01c`.
Manifest SHA-256 `7d722d96c028bc2140de51279cf1db870cb9c17777cb70fb53480c6af1d54a55`.

## Direct account evidence

- The signed-in Firebase console listed one project, mybizdigital-staging, on Blaze. Its current Hosting row showed the 188-file 020F.6 synthetic release e1d864 after the 020F.7B rollback. There was no separate production Firebase project visible. Check any other controlled accounts and Google Cloud projects before provisioning. No production project ID, DNS, live host or billing authority inferred.
- The Brevo account showed MyBizDigital Newsletter Subscribers (3), MyBizDigital Staging DOI (4), an authenticated mybizdigital.my domain, verified support sender and API IP blocking enabled. The active MyBizDigital — Double Opt-in API template (5) showed support@mybizdigital.my and {{ params.DOIurl }}. The active original template (1) retained {{ doubleoptin }}. No Brevo changes. This does not establish access from a production network.
- Earlier supervised mail evidence applies to a prior staging version and list 4. The production endpoint has never been exercised here. No mail, DNS, IAM, billing, infrastructure, deployment, merge or subscriber change by this phase.

## Build and tests

Follow PHASE1-022.md through the protected 022 build. This run used the pinned archived baseline. Rebuild from reviewed raw sources before release. Run from a clean checkout, with Python assertions enabled, Node 24, Python Playwright and Chromium.

~~~sh
python3 scripts/qa023.py
node --test tests/phase1/phase1-012.test.mjs tests/phase1/021.test.mjs tests/phase1/023.test.mjs
python3 tests/phase1/021-links.py --023
python3 tests/phase1/021c-routes.py --023
CHROMIUM=/path/to/chromium python3 tests/phase1/021-browser.py --023
CHROMIUM=/path/to/chromium python3 tests/phase1/022-qa.py --023
~~~

22 tests passed including 11 production-candidate tests. The browser routed mybizdigital.my to local files and the loopback server. Turnstile, metadata, Firestore and Brevo used fixtures. All 13 consent interfaces and privacy links were checked. One simulated end-to-end submission exercised the backend. An unavailable service and file copies kept the controls disabled. Verified 55 WhatsApp drafts, 925 references, 25 held routes, 44 layouts with no reported errors and all 31 demo files unchanged. Physical devices, real fonts, image build, IAM, Firestore transactions, TTL, runtime secrets, Turnstile, API reachability, unsubscribe and delivery still require separate verification.

The generated dist-023 and firebase.023.generated.json are review assets with noindex, a predeploy block and an unbound Hosting target. Never upload this review build. The only planned backend rewrite is /api/newsletter. No public application, referral, payment or customer account routes. The production client enables only on https://mybizdigital.my after checking readiness. It ignores confirmation query strings. Redirect www to the canonical host after authorisation.

## Proposed production sequence

1. Identify or approve a separate Firebase project and site. Record ownership, region, IAM, plan, budget alerts and rollback baseline. Estimate existing staging and incremental production costs. Do not reuse the staging VPC, runtime, API key, challenge secret or database. Obtain explicit approval for billable services, access changes and deployment.
2. Use a dedicated keyless builder and a distinct runtime identity. Review and pin the base image by digest, build only infra/023, scan and pin the resulting image. Proposed service mbd-newsletter-023 in asia-southeast1, minimum zero, maximum one, timeout 30 seconds. Verify project metadata and mbd-newsletter@PROJECT_ID.iam.gserviceaccount.com. Review the project naming guard against the actual ID before building. Set MBD_PROJECT to the reviewed ID. Keep the service private for verification.
3. Configure dedicated, verified static outbound routing and narrowly authorise its address in Brevo. Keep existing API protection active. Restrict the production Turnstile widget to the approved host and validate the exact hostname and newsletter action on the server. TURNSTILE_SITE_KEY is public. Bind specific Secret Manager versions for TURNSTILE_SECRET, BREVO_API_KEY and LIMIT_KEY, a high-entropy HMAC key. No secret values in source, images, shell history, chat, traces, request logs or screenshots. Restrict Brevo access to required operations where supported.
4. Use an isolated default Firestore database, no public client access. Review least-privilege entity read/create/update permissions, deny client rules and test them. Enable and verify expiry on expiresAt for both newsletterLimits and newsletterConsent. The one-time newsletterChecks document has no recipient and persists to prevent reruns. Avoid logging upstream URLs containing an email. Brevo remains the subscriber record. A coded request receipt is never proof of subscription.
5. Proposed low-volume limits are one reservation per address in ten minutes, five total in ten minutes and 25 total per 24-hour window. Atomic preconditions also reject concurrent reuse of a proof. The process limits valid-shaped POST attempts before provider calls. No IP attribution is inferred from forwarded headers. This shared pool can deny legitimate traffic. Review capacity, trusted ingress, abuse controls, domain restrictions, cost alerts, consent evidence and provider retention before public traffic. With a dedicated staging fixture, verify conflict handling, TTL, outages, suppression and quota reset.
6. MBD_MODE defaults to off. In verify mode private startup checks runtime identity and read-only Brevo list/template metadata. The API remains unavailable. Independently verify outbound IP, Firestore permissions and challenge keys. Record only sanitised results. Run a synthetic staging rehearsal of the current frontend and routing before any approved customer cutover.
7. Only with separate approval of the exact hosted test, access window, one test recipient and one email, use supervised mode with a fresh controlled inbox bound as TEST_RECIPIENT and TEST_END in UTC within ten minutes. The exact origin requires the controlled canonical route and valid TLS. Coordinate with migration before promising a production browser pass. Confirm no unrelated automations will fire. The latch is committed before lookup, so even a timeout or existing contact can consume it. Never clear or automatically retry. Expiry blocks new sends but does not remove IAM grants. Close access explicitly.
8. Verify submission, receipt, authentication and absence of premature subscription. After clicking once verify exact list 3 membership, consent history and no list 4 change. Verify unsubscribe and suppression under separate permission for any additional email or contact changes. Do not rely on a redirect. Existing contacts, even in unrelated lists, are deliberately left unchanged and may need support. Monitor generic failures and provider limits without storing addresses.
9. Public activation needs separate approval after completed policy, security and release reviews. Remove test bindings before live mode. Validate the real rewrite, HTTPS, headers, supported browsers, mobile devices and rollback. Recheck the domain and retained live host during migration. Production release packaging must remove preview indexing restrictions only for approved pages.

**Stop and recovery.** On wrong list, unexpected mail, exposure, excessive spend, provider failure or failed checks, stop intake, restrict invocations and route to the approved off revision. Restore the previously recorded Hosting release and verify API shutdown, previous site and WhatsApp links. Check all traffic tags and direct service access. Retain audit evidence and reservations. Never delete or resubscribe contacts as a rollback. No cloud rollback is needed for this branch alone.

## Business policy status

The paired Terms and Privacy notices retain draft labels. Preserve cash, QR, DuitNow and bank transfer after a WhatsApp quotation, Pos Laju domestically, DHL internationally and the five-year NFC chip warranty. Processing and delivery estimates in written quotations and case-specific written refund arrangements are proposals pending owner confirmation. No new fixed times or exclusion of statutory rights. Confirm supplier cover, shipping responsibility, custom programming changes, cancellation and refund practice, opt-out handling, provider contracts, transfers, expiry and effective dates. Keep the private address undisclosed. Resolve any applicable business-address, language and total-cost requirements with Malaysian advice before release. PHASE1-022.md records remaining launch gates.

## Reference material

- [Brevo DOI](https://developers.brevo.com/reference/create-doi-contact) and [template metadata](https://developers.brevo.com/reference/get-smtp-template)
- [Cloudflare server validation](https://developers.cloudflare.com/turnstile/get-started/server-side-validation/)
- [Firebase Hosting routing](https://firebase.google.com/docs/hosting/cloud-run) and [Firestore preconditions](https://firebase.google.com/docs/firestore/reference/rest/v1/Precondition)
- [KPDN P.U. (A) 449/2024](https://repositori.kpdn.gov.my/bitstream/123456789/5299/1/PERATURAN%20URUSNIAGA%20PERDAGANGAN%20DALAM%20ELEKTRONIK%202024.pdf) and [privacy notice guidance](https://www.pdp.gov.my/wp-content/uploads/2025/01/A-Quick-Guide-to-PRIVACY-NOTICE.pdf)
