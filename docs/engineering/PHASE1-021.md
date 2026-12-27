# PHASE1-021 | Integrated website candidate

27 December 2026 MYT • Local QA passed • Hosting and Cloud Run unchanged

## Release decision

The candidate is ready for review. Public activation and deployment remain on hold. Branch feature/phase1-021-integrated-candidate starts at 5529345e215fdde8e6a9af84f0c0e5c23df18ff2. The tested implementation ends at 764e314b56c34389b50101babe54cc694f90316a before this note.

The owner's 020F.7B result showed the replacement recipient confirmed in staging list 4 only. The previous Hosting release and private service were restored. The earlier single-recipient test on the older homepage did not test this complete build. Preserve both one-time reservations and leave those programs retired.

## What changed

- Use the 018A staging website, including WhatsApp enquiries, approved light styling, Blog, Careers and Affiliate pages. Keep the default build untouched. No payments, accounts or new application collection.
- Add one content-hashed deferred asset on 21 pages. Keep the 31 app and demo HTML files byte-identical. Adapt the English and BM privacy notice for conditional activation and Turnstile. This is draft wording for review.
- Open extracted index.html locally and use demo@example.invalid for a no-send simulation. WhatsApp links can open a draft in the user's app. Only the staging origin can request endpoint readiness. Absent readiness keeps signup disabled. Consent is unchecked, feedback is inline and a query parameter cannot confirm membership.
- The candidate HTTP factory has no live entry point. It requires the exact staging project and service, explicit activation, injected storage, transport and server credentials. It verifies the challenge action and host, records keyed quota and replay data and pins staging list 4 and template 5. The shared staging budget covers all visitors together. No production destination, trusted production ingress or production quotas have been selected.
- Existing contacts, including suppressed addresses, receive no new message. A neutral 202 represents processing only. It does not verify inbox receipt or CRM membership. Verify confirmation with provider records. No automatic retry. The new handler uses timed quotas and proof receipts, not the earlier one-recipient permanent lock.
- firebase.021.json preserves staging headers and maps only /api/newsletter. Its predeploy guard deliberately fails. Keep the existing private services closed. Do not publish this local preview.

## Reproduction and checks

From a complete checkout with Node 24, Python 3, Playwright and Chromium, run `node scripts/verify-021.mjs`. Set CHROMIUM to your installed browser if needed. To reproduce the run here, unpack the archived 018A Local Preview into dist/ and run `node scripts/verify-021.mjs --prepared`. This verifies the original 210-file digest before assembly. The staging builder, theme, WhatsApp code and CSS matched GitHub. A fresh full build from raw sources remains a separate gate.

- Output contains 211 files. The SHA-256 of manifest-021.json was 013bc84b09a087dcae2bd24591abf3da1518737a7168f545802c57beb332c0a3.
- 11 Node tests passed. Chromium used local routes and an actual loopback HTTP adapter with simulated Turnstile, Brevo and database responses. Consent, challenge failure and recovery, duplicate handling, keyboard POST, inactive service and file preview passed.
- 52 pages retained noindex. All 1,267 internal references checked resolved. All 12 static WhatsApp links matched the business destination. Five product drafts passed at 320, 390, 768, 1024 and 1440 px. No messages were sent.
- Additional checks on the extracted ZIP covered 105 footer layouts. Adapted 018A checks covered mobile navigation, five swipe galleries, blog videos, product links and light/dark OS preference. Chromium emulation does not verify real devices, external URLs, actual WhatsApp delivery or live Firebase behavior.

## Remaining release gates

1. Reconcile five-year chip wording in the homepage, support and terms with the seven-year brief before publication. Review customer claims, evidence, privacy, consent retention, unsubscribe/suppression, operational contacts, prices and shipping/returns. Careers and Affiliate have local simulations. Agree the public treatment before launch.
2. Rebuild from raw sources and compare the manifest. Review all differences from the active Hosting version, including older pages. Check accessibility, performance, production indexing, structured data, validated canonical URLs and device handoff. Keep noindex on staging.
3. Obtain separate authorization before staging changes. Capture the actual Hosting version, Cloud Run revision, IAM state and rollback targets. Recheck the secret bindings, network, allowed IPs, cost limits, request logging, data expiry and access controls. Test a no-delivery deployment first. Never enable unrestricted staging mail. Any live request requires explicit separate consent and a server-enforced recipient restriction.
4. Design and verify production-specific bindings, provider suppression handling, anti-abuse limits, release headers and monitoring before enabling public subscription. No production, DNS, billing, Netlify, custom domain, real mail or HitPay change in this phase.

No cloud rollback is required for this local change. Discard the candidate output or return to the base branch. For any future authorized rollout, disable delivery first, restrict temporary access, restore the recorded Hosting release and prior private revision and verify anonymous denial. Preserve audit and consent history.
