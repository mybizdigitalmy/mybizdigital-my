# PHASE1-020A — Local newsletter integration

24 December 2026 · Base 84e6cb7f92a51c982c3170b693a6a5726e6c5113

This is an emulator-only development branch. The archive contains the changed files relative to the base. Use the branch directly or overlay the archive on a disposable checkout of that base. No Firebase login, live project, billing, credentials or external delivery are required. Tools and dependencies need initial downloads.

## Reproduce the checks

Run from the repository root with Node 24, Java 21, Firebase CLI 15.9.1 on PATH, Python Playwright and Chromium. Set CHROMIUM to the browser executable if different from /usr/bin/chromium. Start with a fresh demo emulator each time. Never import or export real data. Use synthetic addresses only.

```sh
npm ci --prefix functions --ignore-scripts
node scripts/prepare-020a.mjs
node --test tests/phase1/phase1-012.test.mjs
firebase emulators:exec --project demo-mbd-020a --config firebase.020a.local.json --only hosting "node tests/phase1/020a-hosting.mjs"
firebase emulators:exec --project demo-mbd-020a --config firebase.020a.local.json --only firestore "node functions/local-tests.mjs"
```

The preparation step rebuilds the standard staging dist and replaces only the temporary .cache/020a-public simulation copy. Never publish that copy. The approved staging target and disabled newsletter configuration are unchanged. Simulation code loads on the 21 shared footers, with no changes to the 31 demos.

For the native three-emulator check on a machine supporting local worker sockets, use the following command in a fresh run.

```sh
firebase emulators:exec --project demo-mbd-020a --config firebase.020a.local.json --only firestore,functions,hosting "node --test tests/phase1/020a-emulators.mjs && python tests/phase1/020a-browser.py"
```

For manual review replace emulators:exec with emulators:start and omit the quoted test command. Open http://127.0.0.1:5020 and use demo@example.invalid. The failure@example.invalid address simulates an unavailable provider. End the session with Ctrl+C. The local config includes predeploy rejection hooks and the HTTP function rejects missing demo bindings. Do not use this config for release.

## Evidence

- Rebuilt 210 files, including 52 HTML pages. Recursive comparison against the approved local 018A output found no byte differences. Blog, Careers and Affiliate checks passed.
- Firebase Hosting emulator served all 52 pages and both local modules. Simulation removed from the comparison matched the original HTML exactly.
- Five existing integration tests passed for mocked challenge and DOI contracts, quotas, failure handling and inline UX. The transaction fixture now includes a consent receipt.
- Five HTTP and database tests passed with the actual exported HTTPS handler in Express on loopback and the Firestore emulator. Anonymous client listing, reads and writes were denied. Two competing requests resulted in one acceptance. Replayed proof, foreign origin, missing consent, invalid addresses, unexpected fields, oversized requests and provider failure were covered.
- Chromium passed at 390 and 1440 pixels on home and a nested article, including unchecked consent, invalid input, correct Privacy Policy destination, one submission, truthful simulation status and reset. External browser requests were blocked.
- npm audit --omit=dev reported zero known production dependency vulnerabilities at the time of testing. This is not a security certification.
- Native Functions discovery loaded newsletter. This runner denied the worker Unix socket with EPERM. Native Hosting-to-Functions routing remains unverified. The loopback tests exercise the same handler and database separately from the Hosting check. Neither Turnstile nor Brevo received requests.

## Data and release boundaries

The local HTTP adapter supplies synthetic provider responses and a fixed loopback client identifier. Never use these for staging. The DOI contract checks template 5 and list 3. HTTP 202 acknowledges the request only. Only Brevo's verified confirmation and suppression status may establish marketing eligibility.

The transaction reserves per-address, per-client and global quotas and records a pseudonymous request receipt. It records the notice version, timestamp and purpose before provider acceptance. An outage consumes that reservation. The 24-hour expiry field is a demo proposal, not an active deletion policy. Receipt data and counters are personal-data related. Never log raw addresses, tokens, secrets or request bodies. Emulator data is disposable.

Before enabling any real integration, verify native routing, approve the data policy and persistent consent evidence, isolate testing from live marketing lists, bind managed secrets and a least-privilege service identity, verify trusted client IP extraction and actual bot checks, configure cleanup, budget alerts, monitoring and rollback. Validate duplicates, unsubscribe and suppression with a consented test address only after separate authorisation. Do not enable billing, provision services, merge or deploy as part of 020A.
