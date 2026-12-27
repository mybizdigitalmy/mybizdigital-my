# PHASE1-021A | Applications, review and attribution

27 December 2026 MYT • feature/phase1-021a-applications • Implementation 16a7649c2a859e7dfa193e8d6da640c02e2a0571

The owner's decision is **5 years only for the NFC chip**. This supersedes contrary historical references. Current public-facing text was checked across 52 candidate pages. No warranty extension or redesign. Keep the original master checklist as historical evidence.

## Delivery boundary

Implemented locally, with simulated Firestore tests. No Git merge, Hosting release, live IAM, DNS, billing, mail delivery or production changes. No hosted applicant data was collected. No new paid services. The newsletter service and the previous permanent test reservations are untouched. Keep HitPay and automated payouts off.

- The parent branch at 219802051a75fae49e6194a8aa409b196526e71b supplies the website. The separate 021A overlay changes Careers, Affiliate and the code attached to the homepage WhatsApp draft. Use the 021A output to test. The normal staging build and previous archive retain the old preview behavior.
- Extract the delivered ZIP on a private machine. Python 3.11+ runs the loopback site and owner console. No public review API. Local test data persists in a user-local SQLite file outside the public directory. Protect the OS account. Use synthetic records only. Stop the server after use. Local links cannot be shared with external affiliates.
- Five validation schemas are derived from the existing fields. A reference is issued after the transaction commits. Identical request IDs and content resolve to the same reference. A changed request under the same ID is rejected. Career duplicates for the same role and address are held for 24 hours. Affiliate repeat applications for an existing address are held for manual review. Proposed test limits include 6 submissions per address and 100 total per UTC day. A per-process budget limits early requests. Review these limits before public use.
- Careers accepts a PDF up to 5 MB. The private parser applies structure, encryption, active-content and page checks in a timed subprocess and extracts text. It is not a malware scanner. Originals remain quarantined as private chunks and are never returned over HTTP. Owner review displays text only. Scanned image-only files may require a replacement. For cloud use, budget for chunk reads and writes, configure isolation, file scanning, access controls, retention, deletion and cost limits first.
- Staff may shortlist candidates or approve, decline or suspend affiliates. A code is created once on approval. The storefront looks up active codes without returning applicant details. Enquiry credit requires an operator to verify the first WhatsApp conversation and record the normalized international number. Only a keyed identifier is stored for the referred number. No automatic sale verification or payout. The operator checks cross-channel conflicts, aliases and eligibility manually. The eligibility timestamp uses the time of recording, so log verified enquiries promptly.
- Separate held business and applicant drafts are created transactionally. No CV attachment, no contact-list enrollment. The Brevo adapter was exercised with injected test transport only. Binding a real transport is intentionally deferred. A delivery must be separately approved. Never automatically retry a reserved or ambiguous delivery. Verify staff inboxes, sender authorization, abuse controls and recipient restrictions before any real test.

## Reproduction

From the repository root, build 021 with node scripts/build-021.mjs or use its verified archived input and --prepared. This run used the latter. Use a fresh output directory. Run python3 infra/021a/build.py. The 021A builder refuses to overwrite an existing directory.

Use Python 3.11+, pypdf 6.21.4, reportlab, Playwright with Chromium and google-cloud-firestore 2.21.0 for verification. Set CHROMIUM to your local executable. To package locally, run python3 infra/021a/package.py with the official pypdf-6.21.4-py3-none-any.whl path and a destination ZIP path. The wheel digest is checked. The archive excludes developer tests, Firebase credentials and records.

From dist-021a, run python3 ../infra/021a/verify.py. For the separate database test start a clean Firestore emulator on 127.0.0.1 port 8427 with demo-mbd-021a and infra/021a/deny.rules. Set FIRESTORE_EMULATOR_HOST to 127.0.0.1:8427. Run python3 ../infra/021a/verify.py --firestore. The rules fixture is for the emulator only.

## Evidence

- Browser submission and storage succeeded for general, field sales, web, SaaS and affiliate forms at 320, 390, 768, 1024 and 1440 px respectively. 15 WhatsApp drafts checked across valid, unknown and duplicate query parameters. No WhatsApp sends.
- SQLite and Firestore emulator tests passed for all five forms, PDF text review, invalid/active/oversized files, consent, invalid choices, duplicate and concurrent requests, staff review, suspension, self-referral and replacement denial, held mail and simulated delivery. The emulator retried transaction contention. Direct unauthenticated emulator reads and writes were denied under the fixture.
- 1,271 internal references resolved, 12 static WhatsApp links passed. 31 demo and app pages matched the original. Verified the 223 archive files against the build. Extracted Python runners tested on Linux, including persistence and operator review. Windows launchers and live routing are unverified.
- MyBizDigital-PHASE1-021A-Applications.zip SHA-256 305aa0bd9631db9714862f0bcd5e3fe79874f777ae6f71a567c4a181b985e5c7

## Staging gates and rollback

A separate deployment approval is required. firebase.021a.json preserves the deployment block. The proposed service name is mbd-applications-021a in asia-southeast1. Only serve dist-021a/site as static files. Keep the Python files and schemas private. The staging WSGI factory service.staging requires the staging project, correct service identity environment, database SDK and externally managed INTAKE_KEY and TURNSTILE_SECRET. Provide an approved production-grade WSGI runner, ingress limits, dedicated least-privilege identity, Turnstile action application, private Firestore rules and IAM review. Keep the hash key stable. Check indexes for large chunk values and verify cost, deletion and retention controls. Review anti-enumeration and throttling before opening real intake. Validate transactional email and privacy wording separately. Confirm affiliate programme terms before public launch.

For now, stop local processes and revert to the 021 branch to roll back. Do not delete submissions. Before a future release record the prior Hosting version and Cloud Run traffic and permissions. If needed, suspend intake and mail, restore those recorded versions and check denial of private access.
