# 020F.3 · Staging IAM and newsletter readiness

26 December 2026 MYT. Base 4f5d2f7aa1380e51608113cc0ac9cf027be2ee77. Separate staging branch only. The owner approved conditional removal of the staging default compute account's direct Editor role. No website release, new paid infrastructure, Brevo change, or message is included.

## Operator

Package with Python 3 from the repository root using `python3 infra/020f3/pack.py mbd-020f3-v5.zip`. Use the staging owner's Cloud Shell, with no simultaneous IAM changes or builds. Upload once and run `python3 ~/mbd-020f3-v5.zip apply`. Without apply the package only audits. On interruption or a post-write error run `python3 ~/mbd-020f3-v5.zip audit`. A HOLD before the write leaves policy untouched. Share only the summary and HOLD lines.

The package validates the staging ID and number, owner, dedicated builder, exact 020F.2 build and Docker steps, private revision, runtime role and direct secret policies. Previous evidence covers the immutable build's source archive. No new build or source upload occurs. The checks use a short-lived gcloud credential in memory for HTTPS GET requests to run.googleapis.com and cloudbuild.googleapis.com. No authentication values, secret payloads or raw logs are printed. No new APIs are requested.

The package screens enabled services, project parent, default-account key and service account grants, available 90-day logs, discovered Run regions and the published Cloud Build locations plus global. It expects one private service and the three known builds. Additional services, unknown builds, triggers, jobs, worker pools, unreviewed APIs, partial pages, unexplained inaccessible regions or unrecognized policies block the change. The API list is a conservative project-specific screen. This does not prove a lack of unlogged or external consumers. The scan and IAM write are separate. The etag protects the policy only.

If all checks pass the only permitted change is removal of the default compute member from the unconditional staging roles/editor binding. The tool compares the resulting policy and rechecks 020D. It never disables the account. Future source builds must explicitly select mbd-staging-builder. Monitor failed builds after IAM propagation. If an unrelated workload fails, pause new runs, identify the actual permission and restore only the necessary binding through a separately reviewed change. Never restore an old policy wholesale.

## Local release evidence

Node 24 build produced 52 HTML pages and 21 integrated footers. Tests passed for 20 Node cases and 13 emulator cases (overlapping coverage). Chromium passed at 360, 768 and 1440 pixels with synthetic providers. Check the candidate manifest by rebuilding with node scripts/build-020f.mjs and running sha256sum -c infra/020f3/candidate.sha256 from repository root. The manifest covers the local candidate, hosting config and Docker inputs. Review any drift before release.

## Network decision

Default shared Run egress is unsuitable for the account's IP allowlist. Compute was absent in the 020F.2 screen. A regional manual NAT candidate, if reported, still needs verification of dedicated ownership, routing and budget. No stable outbound path has been proven. Preserve the shared API and SMTP protections. Keep the website unavailable until an approved route, staging deployment approval and separate email consent exist. Do not reuse the confirmed 020E recipient.

References: [Cloud Build locations](https://docs.cloud.google.com/build/docs/locations), [IAM policy updates](https://docs.cloud.google.com/iam/docs/granting-changing-revoking-access), [Cloud Run egress](https://docs.cloud.google.com/run/docs/configuring/static-outbound-ip), [Brevo IP review](https://help.brevo.com/hc/en-us/articles/5740111683858).

## v2 evidence and limits

The operator reported no IAM write during v1. All three Cloud Run list calls in Dammam returned LOCATION_POLICY_VIOLATED. The other 210 calls returned one service, three builds and no jobs, worker pools or triggers. The enabled-service screen flagged Analytics Hub, App Engine, App Topology, BigQuery Data Transfer, Dataplex and Telemetry.

v2 requires an independent Admin Activity check for these six services and Cloud Run. It reads up to 301 entries for 399 days. A project at least 395 days old, 301 results, missing positive evidence of the Singapore 020D creation, any unexpected Run target, method or region, or any admin activity for the six other services blocks the write. Only an exact triple of Cloud Run location-policy denials in me-central2 may use this evidence instead of a direct inventory there. Other denials still block the write. This is indirect evidence. Log ingestion may lag. Keep staging idle during checks. No policy or billing exception is requested.

[Admin Activity](https://docs.cloud.google.com/logging/docs/audit) · [Retention](https://docs.cloud.google.com/logging/quotas) · [Cloud Run audit methods](https://docs.cloud.google.com/run/docs/audit-logging)

## v3 query timeout repair

The operator's v2 run passed the direct and regional screens but hit the local 100-second timeout on the 399-day Admin Activity query. No IAM write occurred. The new query runs from the staging project's creation time rounded down to the second until a fixed UTC cutoff. Adjacent seven-day UTC intervals include their start and exclude their end. A timeout repeats only the unfinished read in one-day intervals. A second timeout, incomplete evidence or a cumulative total of 301 or more records blocks the write. The original project-age guard and positive Singapore creation requirement remain. The one-paste recovery command for the verified v2 ZIP applies equivalent batching in memory and leaves the local ZIP intact. No write is retried.

## v4 historical Cloud Run build review

The live v2 operator run with bounded queries reviewed five admin events over 54 days and identified the original Singapore service creation. It held the IAM change because SubmitBuild lacked a service target. [Google's Cloud Run audit reference](https://docs.cloud.google.com/run/docs/audit-logging) classifies google.cloud.run.v2.Builds.SubmitBuild as a cloudbuild.builds.create operation. The regional build inventory remains mandatory.

v4 handles that method separately. It reads the known successful 020D build from Singapore and checks its ID, project, time, default identity and image or source. It requires one successful submission from the staging owner in Singapore within 60 seconds of that build. It permits at most one earlier permission denial within two minutes of the recorded 020D upload at 06:55:30 UTC on December 25. It rejects conflicting targets, unexpected actors, regions, outcomes, and explicit incompatible build references. Where logs omit the build ID this is historical correlation using time, actor, project, location and inventory. Direct Dammam inventory remains unavailable. Other IAM gates and release restrictions are unchanged.

Run once during an idle period. Do not run simultaneous deployments. The default account may lose abilities used by future implicit builds. Explicitly select the dedicated builder for future source builds. Only the operator's post-write output can establish whether the grant was removed.

## v5 generation-only audit records

The operator's read-only check showed that both SubmitBuild requests omitted bucket and object. Neither response exposed the build ID. The successful event at 07:02:49 UTC on 25 December 2026 matched the resolved generation. The earlier denied event at 06:55:31 UTC had a different generation. Both matched the owner and expected image pattern. The previous script stopped before changing IAM.

This revision supersedes the v4 submission rules. It requires both known events to the second, the expected owner, Singapore location and 020D image pattern, plus the independent Cloud Build record with the expected build ID, time, account, images, service source prefix and resolved generation. The success must match that generation and any reported path must agree. The permission denial must have a different generation and cannot count as a successful build. A generation alone does not identify an object. This is correlation for the IAM dependency review, not independent proof of the omitted audit paths. The conditional IAM change still requires all other checks. A delayed readback can trigger additional reads only, never another write. Require a final false Editor result and successful post-checks before recording removal.

[Audit request omissions](https://docs.cloud.google.com/logging/docs/reference/audit/auditlog/rest/Shared.Types/AuditLog) · [Object generations](https://docs.cloud.google.com/storage/docs/metadata)

## Closure · 26 December 2026 MYT

The owner's Cloud Shell v5 output for mybizdigital-staging confirms removal of the direct project Editor binding on the default compute account. The post-write comparison reported other bindings preserved, the private 020D identity, builder permissions and direct service and secret checks passed again, and the final direct Editor result was false. Evidence is operator-supplied. The Dammam location policy still restricted direct inventory. The separate Admin Activity review passed with five events, including the historical 020D submission and one earlier denial. No claim of complete visibility into inherited or unlogged use is made.

The staging IAM milestone is closed. Do not repeat apply. Future source builds must explicitly use mbd-staging-builder. No new build, website release or email was part of this run. Website delivery remains disabled. Next verify an existing trusted outbound route for Brevo under the no-new-paid-infrastructure constraint. Keep IP protection enabled. Staging website deployment and a further confirmation email require separate authorization.
