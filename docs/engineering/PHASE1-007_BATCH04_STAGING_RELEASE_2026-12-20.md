# Phase 1 Batch 04 — staging release and live smoke QA

**20 December 2026 (MYT). Status: DEPLOYED — staging only; production not approved.**

## Release evidence

- Approved source: `feature/phase1-007-batch04-prestaging`, commit `1ef5be3ffbf893f8e21e48592515149e058069a3`.
- Existing Firebase project/site: `mybizdigital-staging`, Hosting target `staging-site`; Spark no-cost plan verified in Console.
- Owner ran the verified prebuilt staging package's Windows command on their PC; screenshot shows Firebase CLI 15.34.2 found 185 files in dist, finalized version, completed release and returned Hosting URL. No CLI upgrade was needed.
- Firebase Console independently confirmed current release `3c5010`, 20 December 2026 5:34 PM displayed, message "Phase 1 Batch 04 staging 1ef5be3"; previous rollback candidate `617fea` remains available. Console releases table displays 187 files; CLI reported 185 dist files. Counting difference is unverified, not proof of extra published source.
- Staging URL: https://mybizdigital-staging.web.app/ (also Firebase default firebaseapp.com domain); no custom domains shown. No production deployment, DNS or billing changes were made for this release.
- Release package SHA-256: `571004527ae4098aa9eb33dfbf158b9332b99ae0f51769a50c7eecdf44a63b32`. Local verifier checked 185 public files, 40 HTML pages and staging-only noindex/target mapping. The prebuilt package omits the original local predeploy hook only because dist had already been built. Source automated tests: 53/53 passed before delivery.

## Independently observed live-browser smoke checks

- Homepage loaded with staging HTML robots meta `noindex,nofollow,noarchive`; no horizontal document overflow at tested desktop viewport ~1348 CSS px, no failed already-loaded images in the inspection.
- 4 individual NFC stands display RM100 promotional / RM111 original; Food Menu display RM800 / RM1,111 and 10 NFC stands per bundle. Hero and Terms identify 5-year NFC chip warranty. Google Review and Food Menu detail dialogs open; Food Menu dialog closes.
- Food Menu How It Works tab selects correct panel; FAQ expands and identifies that an ordering system is separate. Homepage quote/WhatsApp links point to configured business number; contact page describes customer-controlled WhatsApp workflow. No test message was sent.
- Terms & Conditions, privacy notice, warranty/shipping/returns anchors open on staging. Policies explicitly remain drafts; final business/legal approval is pending. Privacy notice references Brevo and separate optional consent.
- Inline newsletter email input and Notify me are disabled; privacy consent wording is visible. Backend remains deferred; no subscription or confirmation test was attempted.
- Fictional review scenarios are labeled as examples, not verified reviews. Separately, seeded-looking business names under “Trusted by Malaysian Businesses & SMEs” remain unverified: obtain evidence or owner-approved truthful copy adjustment before production.
- Website Development catalogue opened; Modern Barber details and actual demo route loaded with noindex. All 31 demos were source-checked by automated tests, not individually exercised in live browser.

## Remaining production gates

1. Owner review of staging on desktop, tablet and mobile; tablet regression retest and device/keyboard interaction, broader demo/live route checks, performance and deployed response-header verification remain pending. Live smoke QA does not substitute for them. Staging is publicly reachable despite noindex.
2. Review policy drafts (Privacy, Terms, Shipping, Returns, Warranty), business facts, supplier warranty coverage, promotional-price records and business trust claims; do not treat approval of numerical price/warranty as legal approval.
3. Decide newsletter activation plan; approved inline design preserved, secure backend not activated. Do not enable billing or expose Brevo credentials. 
4. Resolve any findings, then seek explicit production publication and hosting migration approval. Preserve rollback and production. Phase 2 remains deferred.

No application code, production configuration, DNS, billing or existing releases changed by this evidence-only record.
