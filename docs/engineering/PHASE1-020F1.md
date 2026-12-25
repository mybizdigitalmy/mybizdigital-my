# PHASE1-020F.1 · Staging builder and deployment preparation

25 December 2026 MYT. Base f978769dc93461a05801a5c6807ccfc626e5ac7a. Owner approved staging IAM hardening and preparation only. No deployment, new paid infrastructure, production changes, IP updates, email or billing changes.

## What is known

The supplied project records show a successful 020D build with the Compute Engine default account and a different runtime, mbd-newsletter. The temporary builder grant expired at 07:58:54 UTC on 25 December. Editor was unconditional. Policy Simulator's last visible date was 16 December and its coverage excluded the later build. Zero observed disruptions in that simulation cannot clear removal. Live state after the supplied checks remains unverified until the operator runs the package.

## Staging operator

Use Python 3 in the staging owner's Cloud Shell. The distributed mbd-020f1-v2.py is the byte-identical infra/020f1/harden.py. The default mode is audit. To perform the approved changes run once:

    python3 ~/mbd-020f1-v2.py apply

The script checks the project ID, number, direct owner, IAM v3 and etag, existing runtime role and database condition, 020D identity, public grants, four direct secret policies and Google's six expected run.builder permissions. It creates mbd-staging-builder if absent. Existing accounts must match its markers, have no user-managed keys or account-level grants, and have no unexpected direct project role. No keys are created. Only the staging project gets the builder role. This role includes object reads and artifact upload, download and deletion. Limit who can submit a build and act as this identity. Resource-level and inherited permissions require independent review.

An etag-protected write grants roles/run.builder to the dedicated account and removes only the old Compute account from Temporary020DBuild at the exact expired timestamp. Other members and audit settings are preserved. Editor, Owner and runtime roles stay unchanged. The command does not change Cloud Build's default. Always select the new builder explicitly. Post-checks compare the project policy and report aggregate regional evidence. Propagation delays may require an audit after a minute or more. Do not share IAM exports, raw logs or addresses.

    python3 ~/mbd-020f1-v2.py audit

If rollback is necessary, the following mode revokes only the dedicated direct builder role, leaving the account itself intact and preserving the expired grant cleanup. Check for dependent builds before using it. Never restore a stale project policy wholesale.

    python3 ~/mbd-020f1-v2.py rollback

## Remaining gates

- Review the default account's VM, jobs, build trigger, service, workflow, inherited and cross-project dependencies. The inventory checks VMs and regional service metadata, the last 30 regional builds, and a bounded sample of up to 100 audit log events over 30 days when APIs are enabled. Missing evidence is inconclusive. No API is explicitly enabled. Check Policy Simulator coverage again. Verify that the intended deployer can act as the new builder without broad impersonation grants.
- Before revoking Editor, test the explicit replacement in an approved build, confirm the build record's exact serviceAccount and runtime separation, and replace other legitimate dependencies with narrower grants. Record the current bindings and rollback plan, then remove only that principal's unconditional Editor binding if the review passes. If a regression appears, restore the missing scoped permission. No automated Editor removal or regrant.
- Three earlier Cloud Shell addresses were on Brevo's shared allowlist. Do not rely on them for Cloud Run. Confirm current ownership and unrelated SMTP or API dependencies before any removal. Aim to reuse existing approved static egress only. A manual NAT count is a discovery hint, not proof of reserved IP ownership, subnet routing or cost. No new NAT, public invocation, connector or IP authorization. Keep unknown-IP blocking enabled. If there is no approved existing route, keep live sends off.
- Verify the exact Hosting diff against the pre-release baseline 3c5010 (1ef5be3) again. Preserve private 020D. Review the operating cost of builds and network traffic before a build. Keep all 020F activation controls off. Do not reuse the 020E recipient or its reservation.

## Offline QA and candidate

    python3 -m unittest discover -s tests/phase1 -p 'test_020f1*.py'
    python3 infra/020f1/prepare.py /tmp/mbd-020f-source.zip

The packer only creates a new local ZIP and prints proposed identity flags for a future private source deployment. It rejects changed inputs, excludes everything outside the seven pinned files and never invokes gcloud. Use only an empty directory to extract it. The new service target is mbd-newsletter-020f in asia-southeast1. Keep the prior private service and normal Hosting configuration untouched. No artifact should be uploaded as part of the IAM step.

20 simulated and local checks passed including wrong project, unexpected permissions, unrelated members, IAM conflicts, idempotence, rollback and archive validation. Verified Node 24 import after a clean production-only dependency install from the extracted package. npm audit --omit=dev found no known vulnerabilities. Cloud IAM changes, image builds and live traffic were not executed by the QA suite.

[Cloud Run custom builder](https://docs.cloud.google.com/run/docs/configuring/services/build-service-account) · [Builder permissions](https://docs.cloud.google.com/iam/docs/roles-permissions/run) · [IAM policy concurrency](https://docs.cloud.google.com/iam/docs/granting-changing-revoking-access) · [Outbound networking](https://docs.cloud.google.com/run/docs/configuring/static-outbound-ip) · [Brevo IP review](https://help.brevo.com/hc/en-us/articles/5740111683858)


## 020F.1 v2 · Predefined role lookup

The initial apply stopped in preflight before any write. Reproduced on Google Cloud CLI 596.0.2. An explicit project flag on iam roles describe with roles/run.builder selects an invalid combination. Only this predefined-role lookup omits the flag. The staging identity checks, all project writes and the six-permission check remain in force. Errors now include the operation and a sanitized category, and report whether a write was attempted.

The corrected CLI reached /v1/roles/run.builder and completed a local IAM apply simulation with synthetic project, account, secret policy and IAM responses. Cloud Run reads were stubbed. The optional inventory was skipped in that fixture. The simulator made no live Google Cloud changes. Use the v2 file with apply and check for both the builder binding PASS and expired binding False. Editor review is expected.
