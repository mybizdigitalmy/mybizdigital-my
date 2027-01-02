# Customer newsletter private verification

This phase uses the existing Singapore network, project, NAT address and pinned Node image. It creates an IAM-protected Cloud Run service. Its HTTPS address is internet routable so the operator can call it from Cloud Shell. The invoker IAM check remains enabled. No anonymous or broad invoker grant is made. This is separate from a VPC-only ingress restriction.

## Running the package

Use the direct project owner session in Cloud Shell with the active project set to `mybizdigital-staging`. Verify the archive digest against the release receipt before running it. Use `python3 ~/mbd-private-v2.zip audit` to inspect or `python3 ~/mbd-private-v2.zip apply` to prepare the private service. The package checks Hosting release `a5b1b688d81d3566` and test revision `mbd-newsletter-020f-00015-dkr`. Stop on drift.

Use the account's restricted customer integration key from the owner's password manager. Enter the six-character suffix from the customer key row and the matching complete key only at the two hidden terminal prompts. Blank input cancels before creation. Never paste secrets at the shell prompt, in commands, screenshots or chat. If the saved key is unavailable, stop. Do not substitute the staging credential. The suffix comparison helps detect input errors but cannot verify key ownership or scope on its own.

The script reads the existing shared Turnstile version 1 into process memory for a dedicated customer copy, generates a separate random quota key and stores all three customer secrets in Secret Manager with single-region replication. The account `mbd-newsletter-prod` has direct secret access on those three secrets only. The verifier requires no database grants. Direct policy checks do not constitute a full review of inherited organization or group grants. No project-level binding is changed.

The private check validates service identity, the configured apex origin, and Brevo list 3 and template 5 by GET. It does not test a browser challenge on the production domain, validate mail-sending scope or deliver email. Hosting, DNS and test resources stay unchanged. Cloud Run and Secret Manager usage can incur costs.

## Recovery

If interrupted, audit first. The tool does not delete resources, overwrite existing versions or update services. A subsequent approved apply can finish a partial setup with matching labels and policies. If provisioning failed after a secret was stored, do not keep entering keys. An invalid stored version, unexpected policy, failed service revision or mismatched configuration needs separate review. Preserve the previous Hosting release and test service. Never use staging rollback scripts to remove this verifier.

## Build and offline checks

Use the verified historical QA archive as the first argument to `python3 package.py`, followed by a new ZIP path. Run `python3 test.py /path/to/archive.zip` with Node 24 and Python 3.12. Fixtures intercept external requests. No cloud credentials are required.
