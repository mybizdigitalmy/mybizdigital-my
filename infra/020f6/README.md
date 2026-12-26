# PHASE1-020F.6 | Staging only

From the project owner's Cloud Shell, use python3 ~/mbd-020f6-v3.zip apply once.
Use an interactive terminal without logging or screen sharing. Leave staging idle during the release.
This refreshes the existing scale-to-zero QA service on existing Singapore networking. Existing Cloud Run, networking, Secret Manager, Hosting and log usage can cost money. The private 020D service stays unchanged. No provider message, contact operation, DNS change or production release.

The package checks 020F.5, reuses its exact Node image with an isolated QA entry point, and mounts only the Turnstile secret. The existing staging service account retains its broader IAM rights even though no other secrets are mounted. It verifies the prior Hosting release before creating a version from its existing files. It adds one JS module and one script reference to each of nine existing footer pages, plus a rewrite on /api/newsletter. Later feature pages are tested locally and excluded here.
The separate QA service allows public invocation during QA. The application requires an expiring invitation, a synthetic address, consent and Turnstile. It never sends marketing or confirmation email. Rate limiting is per instance. No real recipient or Brevo key is used. The synthetic test does not establish subscription or delivery. No Firestore writes or suppression changes.

After READY, privately open the link. Check the prefilled synthetic address, tick consent, choose Notify me once and wait for the inline result. Return to Cloud Shell and press Enter. The package removes public invocation after Enter or up to 15 minutes while running. The invitation expires independently within 30 minutes from service creation. The IAM binding does not expire automatically if the process dies. Do not share the link or a screenshot showing it.
On disconnection run python3 ~/mbd-020f6-v3.zip close immediately. If close fails, in Cloud Run select only mbd-newsletter-020f in mybizdigital-staging and remove the allUsers Cloud Run Invoker binding. Keep the original service private.
Read-only status uses python3 ~/mbd-020f6-v3.zip audit
Rollback uses python3 ~/mbd-020f6-v3.zip rollback to restrict invocation and restore the captured prior staging Hosting version if the QA release is still current. It preserves the service and version history. Review any HOLD before another attempt. Apply requires the verified private V2 service and the original staging release.

## V3 recovery after V2 stopped before publication
The V2 general-purpose checker disallowed adding IAM bindings. Its read-only restrictions remain in place. Only the supervised QA access function can add and remove the single staging service invoker binding. No project IAM change is made.
The existing service must have exactly the expected application, image, private access, traffic, secret, account, scaling and network. A new revision refreshes the invitation. The original private 020D service is unchanged. The tool compares finalized Hosting versions against the exact expected configuration and file hashes. If there is no match it rebuilds a draft. It never deletes an older version.
