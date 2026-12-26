# PHASE1-020F.6 | Staging only

From the project owner's Cloud Shell, use python3 ~/mbd-020f6-v2.zip apply once.
Use an interactive terminal without logging or screen sharing. Leave staging idle during the release.
This creates one scale-to-zero service on existing Singapore networking. Existing Cloud Run, networking, Secret Manager, Hosting and log usage can cost money. The private 020D service stays unchanged. No provider message, contact operation, DNS change or production release.

The package checks 020F.5, reuses its exact Node image with an isolated QA entry point, and mounts only the Turnstile secret. The existing staging service account retains its broader IAM rights even though no other secrets are mounted. It verifies the prior Hosting release before creating a version from its existing files. It adds one JS module and one script reference to each of nine existing footer pages, plus a rewrite on /api/newsletter. Later feature pages are tested locally and excluded here.
The separate QA service allows public invocation during QA. The application requires an expiring invitation, a synthetic address, consent and Turnstile. It never sends marketing or confirmation email. Rate limiting is per instance. No real recipient or Brevo key is used. The synthetic test does not establish subscription or delivery. No Firestore writes or suppression changes.

After READY, privately open the link. Check the prefilled synthetic address, tick consent, choose Notify me once and wait for the inline result. Return to Cloud Shell and press Enter. The package removes public invocation after Enter or up to 15 minutes while running. The invitation expires independently within 30 minutes from service creation. The IAM binding does not expire automatically if the process dies. Do not share the link or a screenshot showing it.
On disconnection run python3 ~/mbd-020f6-v2.zip close immediately. If close fails, in Cloud Run select only mbd-newsletter-020f in mybizdigital-staging and remove the allUsers Cloud Run Invoker binding. Keep the original service private.
Read-only status uses python3 ~/mbd-020f6-v2.zip audit
Rollback uses python3 ~/mbd-020f6-v2.zip rollback to restrict invocation and restore the captured prior staging Hosting version if the QA release is still current. It preserves the service and version history. Review any HOLD before another attempt. A second apply is intentionally refused if the service exists.

## Version 2
The initial version creation uses CREATED with no routing configuration. Upload the changed files, check the separate private QA service, then finalize with the config and status together. The Hosting release and public service invocation occur only after the draft has finalized and passed checks. An HTTP error reports only safe categories. A failure before publication can leave a draft or private service in staging. No resource is deleted automatically.
