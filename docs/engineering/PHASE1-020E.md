# PHASE1-020E · One private confirmation test

25 December 2026 · staging only · base 414ab9a9ef3b45d23d3a761ae3eeb3fcfa4c6ab2

Evidence: the owner's Cloud Shell capture shows revision mbd-newsletter-020d-00001-p9b serving 100% with private checks passed. The 020E script rechecks the revision before TEST. Brevo read-only inspection showed empty list 4, three subscribers on list 3, no active workflows, the hosted template 1 with doubleoptin and active API template 5 with params.DOIurl. The staging key itself has not yet been tested. No send, merge, deployment, IAM change, public endpoint or Hosting edit in this release.

## Run once
Download mbd-020e.zip. Extract Turnstile-020E.html on desktop and use it to save a temporary staging-only bookmark. The bookmark loads Cloudflare's official widget on the exact staging origin, without changing hosted files. It must never receive account credentials. Upload the original ZIP to the staging Cloud Shell home. Run python3 ~/mbd-020e.zip and choose TEST. Retype the exact stored address in the hidden prompt. The operator must own the inbox and consent to this one test. Type SEND ONCE. Open https://mybizdigital-staging.web.app/ and click the temporary bookmark, complete Turnstile and copy the proof to the hidden Cloud Shell prompt. Do not include proofs, addresses, links or secret values in chat, screenshots or logs. Remove the bookmark and close the staging tab afterwards.

## Boundaries and verification
The operator reads version 1 of the Brevo key and recipient into process memory using gcloud. A signed Cloud Run call verifies the live proof, hostname and action. The browser receives no Google credentials. The operator uses the Contacts API for the staging account and refuses an existing contact, unavailable lookup, wrong list, nonempty list, or invalid proof. Brevo still enforces provider-side blocks. No unsuppression or list import takes place. The Cloud Shell identity creates one atomic Firestore marker mbdOperatorTests/phase1-020e-v1 containing phase, list, template, test consent time and reservation state. The marker is retained to prevent duplicate sends. No raw personal data or secrets are stored in the marker. This is an operator test, not public form consent evidence.

A single POST targets template 5 and list 4. A 201 is only acknowledgement. Open the confirmation email and confirm it yourself. Verify the sender, branded button, destination and inbox delivery. Select CHECK after clicking. CHECK only reads the marker and Brevo records. Membership requires the exact address on list 4 alone with emailBlacklisted false. Check the live list separately for unintended changes. If a reservation was made, do not clear it or repeat TEST, even if a timeout occurs. Investigate Brevo delivery records without sharing personal data. No API privilege expansion or IP restriction changes are part of this release. If failure occurs before reservation, troubleshoot the specific failure before retrying with a fresh proof.

## Test evidence
- python3 infra/020e/test_operator.py passed 9 offline tests including consent, credential denial, timeout and duplicate guards.
- From infra/020e run python3 test_widget.py with CHROMIUM pointing to Chromium. Passed with simulated site and SDK. No real challenge was solved.
- firebase emulators:exec --project demo-mbd-020d --only firestore --config firebase.020d.local.json "python3 infra/020e/test_lock.py" returned one HTTP 200 and one 409 for two concurrent creates.
- 020D regression suite passed 14 tests and the Firestore run passed 6 including 4 shared tests.
- python3 infra/020e/build.py mbd-020e.zip creates an archive with SHA-256 7d1e91375f206e6e55042a14cf1f0ec81d8c04a0386e8e4f6d0657b60d2e07ad.

No persistent sender exists. The Cloud Shell operator requests DOI separately after the existing service validates the proof. This does not test public form routing, runtime access to the Brevo key, or production email readiness.
