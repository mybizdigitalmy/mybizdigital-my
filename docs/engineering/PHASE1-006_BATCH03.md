# PHASE1-006 · Batch 03 · 20 December 2026 MYT

Development and offline testing only. No release approval. Parent `feature/phase1-005-pricing-reviews-newsletter` at `ec1c90ec48c4476f7812016e048d32cbcbb64cb1`. Review only the changes relative to that parent. For a local rollback, build the parent in a clean checkout. No live rollback is required for this work.

## What changed

- The Phase 1 builder applies the 7-year NFC chip duration to eight mentions across Home, Product Support and Order Support. Coverage, delivery and exclusions retain their previous wording. This duration decision does not approve worldwide coverage or replacement charges.
- English and Bahasa Malaysia Privacy and Terms drafts describe enquiries, the absence of sign-in and online payments, WhatsApp handoff and optional Brevo marketing. Both pages visibly identify draft status. Existing future-facing sections still need editorial and legal review. Shipping, Returns and Warranty policy placeholders remain inactive.
- The home page gains Organization data and a quotation-focused description. Service and policy descriptions reflect the actual catalogue and enquiry flow. Production output retains nine canonical sitemap URLs. Sample feedback remains labelled fictional. No ranking, stock, review or availability claim was added.
- All nine newsletter footers stay disabled. The old Buttondown activation path is removed. The build rejects activation, unknown options and other providers. The offline controller is excluded from public assets. Its injected mock checks consent and handles pending, rejection and acceptance. An accepted request prompts email confirmation. A URL parameter cannot confirm a subscription.
- Optional profile and shared-menu URLs now show validation errors instead of silently disappearing from drafts. Existing HTTPS, 500-character field limit and ten optional HTTP(S) table inputs remain. Long encoded drafts use the full manual-copy fallback. Dialog keyboard focus wraps from initial focus and includes the copy field. Contact links no longer announce an unavailable form.
- Clean builds reproduced five missing-file failures in the PHASE1-005 suite. Concurrent builds also raced on dist. Phase 1 build suites now use isolated temporary copies of allowlisted files. Root sources, imagery, CSS, demo assets, manifests and hosting configurations remain untouched.

## Reproduce locally

Use Node 20+ in a clean checkout. Launch tests and builders replace local dist. Always inspect the result of the Phase 1 builder, never serve the repository root as a Phase 1 release.

```sh
node --test tests/launch/launch.test.mjs
node --test --test-concurrency=1 tests/phase1/*.test.mjs
node --test tests/phase1/*.test.mjs
node scripts/build-phase1-staging.mjs
node scripts/build-phase1.mjs
python tests/phase1/browser_qa.py
```

The last check is optional and requires Python Playwright and Chromium. CHROMIUM_PATH can select an existing local Chromium executable. No browser dependency is included in the site. It intercepts requests, serves local files, blocks external resources and captures window.open without contacting WhatsApp. Test data is synthetic. For real-world testing, verify fonts, motion, touch and app handoff separately.

## Evidence and limits

- Node 24.24, launch 5/5 and Phase 1 44/44 in serial and parallel. The production candidate contained 186 files. The local staging overlay contained 185 files, 40 noindex pages, disallow-all robots and no sitemap.
- Headless Chromium 131 with reduced motion and fallback fonts. All 40 routes loaded at 320, 390, 768, 1024 and 1440 CSS pixels. Checked missing image alt attributes, duplicate IDs, root headings, disabled footers, product prices, keyboard return, Options A/B and mock consent, rejection and acceptance. These checks do not certify accessibility or real delivery.
- No root or website-demo horizontal overflow. The original and current app demos both show 768px horizontal overflow on cleaning-schedule (3px), gym-members (2px), homestay-bookings (4px), hotel-reservations (8px) and real-estate-crm (2px). A non-wrapping RM value exceeded its KPI card in the hotel demo. Keep approved styling intact pending review with the actual Inter font. The test logs these five unchanged bounds and fails on regression.
- Local comparison against the parent build found changes only in the nine root pages and assets/phase1-site.js. All 15 website and 16 business application demos are preserved.

## Before any release

1. Review seven-year coverage, delivery charges, fulfilment and returns. Substantiate RM111 and RM1,111 reference prices for the RM100 single stands and RM800 ten-stand bundle. Verify stock and nationwide delivery statements. Obtain approval for final bilingual notices, data recipients, transfers, retention, withdrawal, effective dates and any new policies.
2. Choose and separately approve a trusted backend and budget before connecting Brevo. No keys in the browser. Enforce server validation, origin and abuse controls, request limits, timeout handling and generic, non-identifying responses. Verify the intended double opt-in template 5 and list 3, redirect and unsubscribe in a separately authorized test. Update disabled-state privacy wording before activation.
3. Verify real devices and browsers, live domain ownership, redirect behavior, security headers, indexability, accessibility, measured performance and a tested rollback plan before a separate release decision. Do not merge the older newsletter PR directly.

Reference material for review includes [Brevo double opt-in](https://developers.brevo.com/reference/create-doi-contact), [Google Organization data](https://developers.google.com/search/docs/appearance/structured-data/organization) and [Malaysia's privacy notice guide](https://www.pdp.gov.my/ppdpv1/wp-content/uploads/2025/01/A-Quick-Guide-to-PRIVACY-NOTICE-1.pdf).
