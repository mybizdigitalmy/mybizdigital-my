# PHASE1-022 | Launch QA and decision record

2 January 2027 MYT · MYBIZ DIGITAL SOLUTIONS · WhatsApp-first site

**Local checks passed. Hold publication.** The preview contains draft policies, noindex and a no-send newsletter simulation when opened from disk. The approved hosting target is Firebase. Legacy Netlify is the last recorded live host. This review did not establish current DNS or production state.

## Build and rollback

Branch feature/phase1-022-launch-qa. Base 51d72503bd395c1a680cb2a807ba19efc6903eb0. The build pins the 021C manifest. The 13 customer pages and the existing site script have changed. The 31 demo pages and all images and media remain intact. Keep Careers, Affiliate, referrals, dashboard, cart, HitPay and customer accounts off.

Manifest SHA-256 f6ce3352821acdaf37c11670b78c7d73022793467d113061371ab6c37a418ff8

QA ZIP SHA-256 40d5713ddd019896b9cf45a526ecb75b802ffb53235837fb9a9183cbb7633756

Starting with a clean 021C build as specified in PHASE1-021C.md, run the following from the repository root. The test run used the archived 018A input checked by the 021 builder. A clean raw-source rebuild is still required for release.

```sh
python3 scripts/qa022.py --zip ../MyBizDigital-PHASE1-022-Launch-QA.zip
node --test tests/phase1/phase1-012.test.mjs tests/phase1/021.test.mjs
python3 tests/phase1/021-links.py --022
python3 tests/phase1/021c-routes.py --022
CHROMIUM=/path/to/chromium python3 tests/phase1/021-browser.py --022
CHROMIUM=/path/to/chromium python3 tests/phase1/022-qa.py
```

Run without Python optimisation so assertions execute. A new output folder and ZIP are required. The generated firebase.022.generated.json is staging-only with a deployment block. No production project alias is selected. Do not promote this ZIP. Restore a local baseline using the parent commit in a fresh checkout. Prior to an authorised migration record hosting IDs, previous versions and DNS values. Rehearse restoring them in staging and keep the old host available. Stop any rollout on misrouted mail, unexpected public endpoints, broken WhatsApp links or indexing mistakes.

## Evidence and limits

| Area | Local result | Still required |
|---|---|---|
| Release content | All 196 ZIP entries match the manifest. 925 internal references resolved. 25 held routes returned local 404. The 15 support-email links formerly pointing to Contact now use mailto. | Test on the actual destination, including legacy URLs, external links and support inbox. |
| WhatsApp | 5 static destinations, 25 direct drafts, 25 configured drafts and 5 table-link drafts checked. No message sent. | Verify real WhatsApp handoff on Android and iOS including optional links, pre-existing drafts and the ten-stand bundle. |
| Layout | Chromium loaded 44 pages with candidate headers. No overflow detected on 13 pages at 320, 390, 768, 1024 and 1440 px and 31 demos at 390 and 1440 px. Menu Escape, Services expansion, product dialog focus, video tabs and reduced motion checked. | Physical devices, screen reader, contrast and live fonts. External fonts were blocked in automation. This is not a WCAG certification. |
| Performance | The homepage waits for the demonstration section to enter view before assigning its video. Reduced motion users get playback controls. The three main MP4 assets total 14,562,816 bytes. | Verify mobile loading, playback, cache behaviour and Core Web Vitals on hosted pages. |
| Security | Preview headers tested on loopback. Script hashes, one legacy demo handler hash, framing denial, restricted connections and form submissions. Inline CSS remains allowed. No tested secret patterns in public text files. | Verify actual TLS, CSP, HTTP responses, service identity, secret access, trusted ingress, request quotas, alerting and rollback. Review HSTS after host checks. Pattern scanning cannot prove the absence of secrets. |
| Newsletter | 11 automated tests. All 13 consent interfaces checked with simulated providers. Confirmed fallback when service unavailable. | The server candidate is explicitly staging-only. Verify production origin, trusted client identification and limits, Brevo list 3 and correct template, double opt-in, suppression, unsubscribe and no duplicate sends with separately approved live tests. |
| Search | 13 unique titles and descriptions, canonical links, one H1 and main per public page, Open Graph metadata, image paths and JSON-LD syntax. In-memory sitemap and indexability rehearsal covers exactly 13 URLs. No offer or aggregate rating markup added. | Remove preview noindex HTML and X-Robots-Tag only from approved production pages. Publish the reviewed sitemap and robots file on the canonical host. Allow crawlers to see the demo noindex. Verify redirects, Search Console, social previews and structured data on live URLs. No rankings guaranteed. |

## Owner and compliance decisions before publication

1. Review both language versions of Terms and Privacy. Both retain draft labels. Approve final text and actual effective dates. Replace obsolete draft references only after approval.
2. The owner has not authorised a public address. None was added. Review disclosure obligations and a lawful public business address option before launch. Payment methods confirmed for WhatsApp quotations are cash, QR, DuitNow and bank transfer. Confirm stock, delivery estimates and full amount including shipping, taxes and extras before acceptance. Review the applicability and current enforcement of Malaysia's 2024 electronic trade rules for this catalogue and WhatsApp transaction model. Ensure required disclosures are available in Bahasa Malaysia where applicable. Do not publish a private home address by assumption.
3. The owner confirmed Pos Laju for Malaysia and DHL internationally. Confirm delivery timing, programming cutoff, cancellation, change-of-mind eligibility, return shipping and refund method and timing. The current draft covers verified chip failures for five years from confirmed delivery, with domestic replacement shipping covered and international charges assessed separately. Confirm operational and supplier support. Preserve applicable statutory remedies.
4. The sample feedback is labelled illustrative. Retain that disclosure and avoid presenting it as verified. Substantiate price comparisons and any public endorsements.
5. The English and BM privacy drafts now explain Google Fonts and browser-local demo entries. Confirm processor and transfer arrangements, record retention, access and correction handling and the marketing opt-out workflow. Verify email routing and actual unsubscribe behaviour.

## References checked

- [KPDN, P.U. (A) 449/2024, regulations 3–4 and schedule](https://repositori.kpdn.gov.my/bitstream/123456789/5299/1/PERATURAN%20URUSNIAGA%20PERDAGANGAN%20DALAM%20ELEKTRONIK%202024.pdf)
- [KPDN, Consumer Protection Act 1999](https://www.kpdn.gov.my/images/2024/awam/akta/ttpm/Act%20599.pdf)
- [Personal Data Protection Commissioner, privacy notice guidance](https://www.pdp.gov.my/jpdpv2/assets/2022/01/Panduan-Penyediaan-Notis-PDP-2022-compressed.pdf)
- [Google Search Central, indexing controls](https://developers.google.com/search/docs/crawling-indexing/block-indexing) and [sitemaps](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
- [Firebase Hosting configuration](https://firebase.google.com/docs/hosting/full-config) and [Turnstile CSP](https://developers.cloudflare.com/turnstile/reference/content-security-policy/)
