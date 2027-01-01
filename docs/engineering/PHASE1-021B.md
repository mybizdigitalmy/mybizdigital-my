# PHASE1-021B | Website refinements

2 January 2027 MYT. Local test build on feature/phase1-021b-website-refinements. Base afc15b4679f98680cb833f6d85b689cfa78e075a. No release, DNS, real email or cloud configuration change. The dashboard is a separate proposal.

## Changes and boundaries

- The 021A application build now restores the original gold stars on the illustrative carousel, with a visible preview disclosure and accessible labels. No review schema or verified score. Keep the disclosure while using examples.
- Four Careers forms and the Affiliate application open same-site legal text in a dialog. Escape and Close return to the original page. The full document can open separately. Native links also use a separate tab if the overlay cannot run. The previous form remains mounted, including its selected PDF. This does not save drafts across reloads.
- Local search lists include country names via Intl.DisplayNames, all Malaysian states and federal territories, and selected cities and overseas regions. These are suggestions, not address validation. Unlisted locations can be entered manually. Affiliate residence stays fixed to Malaysia with the existing state allowlist. Work territories and languages support multiple selections. Strings are validated on the server and remain compatible with existing local reviews.
- A confirmed save replaces the form with a receipt, reference, copy action and private read-only answers for the current page. No public record lookup, new persistence or client access to stored PDFs. Existing 021A storage, held notifications, restricted original CV access and duplicate checks still apply. Local stores persist outside the extracted ZIP. Use unique synthetic applicants only.

## Reproduce and check

Follow the 021A notes with a clean output directory. Build the approved 021 baseline and manifest first. Run python infra/021a/build.py then from dist-021a run CHROMIUM=/path/to/chromium python ../infra/021a/verify.py using the 021A dependencies. Use infra/021a/package.py from the project root with the same pinned pypdf wheel and a fresh archive path. This branch retains the original output directory names.

Each of the five forms passed at 320, 390, 768 and 1440 CSS pixels in Chromium. Local SQLite and Chromium checks cover all five roles, duplicate and invalid input, CV text review, concurrent submissions, policy access with focus restoration and intact form values, manual territory and multi-language choices, a simulated rate limit followed by a successful retry, receipt matching against saved records, and 15 intercepted WhatsApp drafts. No customer messages. Page changes are limited to the home page, five application pages and their assets. All 52 pages retain the noindex check and the five-year NFC chip warranty checks pass.

Local ZIP SHA-256 de3a6f488e38d9b19e11bf63c4855b41053f23db62cb2f53cad3f7afa1b39dc5. All 226 entries compared with build output. Windows, physical devices, staging and production not tested for this revision.

## Next steps

Keep the existing deployment block. Before opening public intake, verify private owner access, file scanning and storage, retention, abuse protection, team notifications and staging rollback. Verify the newsletter production configuration separately. For local rollback stop the test server and open the previous 021A package. Retain the local data directory.
