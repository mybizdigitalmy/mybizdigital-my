# PHASE1-020D • private staging validation
25 December 2026 · based on 00997f46fa27f1f1be6f0fbc3c354055be9bf919

Status: offline tests passed. Cloud deployment, real token validation, live IAM, secret contents and provider permissions remain unverified until separate evidence. No live mail or production work authorised.

## Isolation
Use a new private Cloud Run service mbd-newsletter-020d in mybizdigital-staging, asia-southeast1. This isolates the probe from the Firebase emulator entry and the dormant sending function. No Hosting, DNS, rules, auth, email provider or public UI changes. The static form remains gated. The separate operator widget adapter uses the staging sitekey and newsletter action only. Do not load operator tokens into a browser. Positive live challenges require a separate trusted staging proof flow. Do not send proofs via chat.

The archive includes no provider sender, no delivery activation path, no contact inputs, no recipient or Brevo secret mounts. The existing runtime identity retains its four prior secret grants and database-wide conditional permissions. This is not per-collection IAM isolation. Only version 1 of quota and Turnstile are mounted. No customer data. The POST /probe check writes three fixed synthetic counters in newsletterProbe020d with logical expiry, no TTL deletion. Repeating the check within ten minutes reports already-limited. POST /verify only accepts a staging-origin challenge header, validates with Siteverify and never subscribes. Private list selection is fixed to 4. Test template 5 via mocks alone.

## Run and verify
Confirm the RM20 cap is on Cloud Run for this staging project. The account alert and cap are not total bill limits. The package can enable Run, Cloud Build and Artifact Registry, build and store a container, and run Firestore transactions. Build and artifact charges can occur even if deployment fails. Review inherited IAM and build identity first. Do not grant Owner, Editor or public invoker if blocked.
Upload mbd-020d.zip to Cloud Shell home. Run python3 ~/mbd-020d.zip and enter DEPLOY. The package checks project, direct runtime roles, database location and secret metadata. It refuses to replace a service. VERIFY performs post-deploy checks without a new deployment but can update the synthetic counters. Check the printed revision and denial results. Do not share tokens or secret contents. No live Brevo calls. A green result does not establish live Turnstile validity or email deliverability.
On unexpected access, stop testing, restrict ingress to internal on this service and investigate IAM. No previous service is overwritten. For full rollback after owner approval remove only this new service and review its build artifacts. Keep the original website and shared database intact.

## Reproduction from repository root
- npm ci --prefix functions --ignore-scripts
- node --test tests/phase1/020c-private.test.mjs tests/phase1/020d.test.mjs tests/phase1/phase1-012.test.mjs
- firebase emulators:exec --project demo-mbd-020d --only firestore --config firebase.020d.local.json "node --test tests/phase1/020d-emulator.mjs"
- python3 infra/020d/build.py mbd-020d.zip
- python3 infra/020d/test_package.py mbd-020d.zip

Observed 14 offline tests, 6 in emulator run (4 repeated, 2 additional), 7 mocked package checks. Clean runtime dependency installation and module load passed, npm audit --omit=dev reported zero known vulnerabilities. Docker image build is pending. Archive SHA-256 75f7f1c5dccb28cb5333cc20113fc094144e95645ddc42fb955ca162c55db705.
