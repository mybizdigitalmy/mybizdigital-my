MyBizDigital staging | PHASE1-020F.5
Base cd1e8c5180b68ce2a704d9da7fb637c3896bee53
Run in the staging owner's Cloud Shell. Leave the private service idle. Do not run concurrent updates.
python3 ~/mbd-020f5.zip apply
The default mode is read-only. On disconnect or HOLD, start with
python3 ~/mbd-020f5.zip audit

The only write target is the revision template for mbd-newsletter-020d in Singapore.
Two short private deployments reuse the digest of 020D revision 00001-p9b. The original
private test endpoints are temporarily unavailable. There is no new build, NAT, service,
IAM update, Hosting rewrite, public access, contact read or email. Normal existing
Cloud Run, networking, logs and Secret Manager usage charges may apply.

The temporary revision has only the staging Brevo secret reference, pinned to version 1.
It checks the NAT IP by HTTPS GET to api.ipify.org without credentials. Only on a match
does it GET api.brevo.com/v3/contacts/lists/4. Nothing else goes to Brevo. It accepts
checks for 15 minutes at most. The final revision uses the original image entry point
and two original 020D secrets. The private probe revision remains in revision history
with a secret reference and zero traffic. Do not route traffic to it.
This checks the private probe's actual egress and the restored app's network configuration.
The website backend will need its own routing and tests.

On failed runtime verification the tool attempts a new revision restoring the original
configuration without VPC. A failed update or disconnect may leave a partial change.
For a stable probe or attached state, the explicit rollback command creates a new
revision with the original application settings and removes its VPC attachment:
python3 ~/mbd-020f5.zip rollback
Rollback leaves the IP and NAT in place and billable. If a revision failed to deploy,
review the Cloud Run Revisions screen and traffic before changing anything. If needed
route 100% to mbd-newsletter-020d-00001-p9b after checking the service is still private.
Do not share tokens, keys, IP addresses or raw logs.
