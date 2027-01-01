# PHASE1-021C | WhatsApp-first launch preparation

2 January 2027 MYT. Branch feature/phase1-021c-whatsapp-launch. Parent f9240ce38293ea6dfc2aa88053bf8270614ed491. This is an isolated local review build. Deployment remains blocked.

## Scope

Keep Careers, Affiliate and the dashboard on hold. The 021B development build still contains private application work. Use only the separate dist-021c output for the WhatsApp candidate. Neither the repository root nor dist-021a/site is a release directory.

The builder takes only approved file paths from the pinned 021 manifest, excluding the two held directories. It pins the 021B homepage separately to retain the original stars and sample disclosure, removes both footer links and restores the existing assets/phase1-site.js without referral handling. No application code, records, bindings or public application/referral rewrites are included. Firebase config is for staging only and keeps the deployment guard, noindex and newsletter-only rewrite.

For a local review, extract the ZIP into an empty directory and open index.html. Do not overlay any previous build. The newsletter simulation accepts demo@example.invalid without sending mail. WhatsApp links can open real drafts. Do not send during review.

## Reproduce

Use a clean Linux checkout, Node 24, Python 3.11+, Playwright and Chromium. The verified run used the 018A preview archive extracted into dist/ and the existing --prepared integrity check. Re-run from raw sources without --prepared before promoting. Investigate any digest change before updating the pins.

```sh
node scripts/build-021.mjs --prepared
python3 infra/021a/build.py
python3 scripts/build-021c.py --zip ../MyBizDigital-PHASE1-021C-WhatsApp-Preview.zip
node --test tests/phase1/phase1-012.test.mjs tests/phase1/021.test.mjs
python3 tests/phase1/021-links.py --021c
python3 tests/phase1/021c-routes.py
CHROMIUM=/path/to/chromium python3 tests/phase1/021-browser.py --021c
```

The ZIP must be new. ZIP timestamps vary. Compare the file manifest for repeat builds.

- Manifest SHA-256 9f490e841f5371a6bf0f113d8cd38480ab70d3cec25f68472f69999ba09b334f
- Delivered ZIP SHA-256 70964fdefcf8e72c36d1602b8ff9c546722f297413d1fc0833aecf62901370a5

## Local evidence

196 files including 44 HTML pages, 13 footers, 3 articles and 31 unchanged demo and app pages. All 940 local references resolved. Five static WhatsApp links matched the business number. The 25 held paths returned 404 on loopback. Five key public routes matched the files. The five-year chip wording checks passed.

All 11 Node tests passed. Chromium intercepted 25 direct Buy drafts, 25 product detail drafts and five table link drafts at 320, 390, 768, 1024 and 1440 CSS pixels. A referral query did not add referral credit. The local newsletter fixture exercised all 13 consent interfaces, disabled fallback, challenge failure, retry and keyboard submission. No delivery. The extracted archive opened in Chromium at 390 and 1440 px with a working first product draft.

## Release gates

1. Confirm business details, final English and BM terms and privacy notices, effective dates, returns, delivery, chip warranty and illustrative content before publication. Keep the illustrative disclosure until real authorised testimonials replace examples.
2. Check the final production host, domain ownership and DNS, canonical URLs, robots and sitemap, headers and on-device WhatsApp behaviour. Do not publish these noindex files as production.
3. Verify production newsletter consent, permitted host, protected secrets, limits, routing and delivery to the intended live list separately. A staging double opt-in or a local mock is insufficient.
4. Record existing hosting and DNS rollback details before any approved change. Promote only a reviewed clean build. Confirm held URLs and APIs remain inaccessible on the destination. Preserve legacy hosting until verification. No deployment, merge, billing, IAM or DNS changes in this step. To roll back development, select the parent branch without overwriting either output.
