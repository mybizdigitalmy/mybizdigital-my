# PHASE1-023A · Firebase production preparation

2 January 2027 MYT · Base 4571c25c7903bcd40c765d91c2cb0dae784fc85b

## Scope and evidence

The Firebase account displayed one Firebase project, MyBizDigital-Staging, with the signed-in business identity shown as an owner. Staging uses Blaze. Firebase reported MYR billing and two budgets for staging. Alert amounts, scope and recipients are unverified. The Cloud resource manager and detailed billing console returned HTTP 403 in the review browser. The Firebase import picker listed two other business-named Google Cloud projects associated by name with newsletters and authentication. Their roles are unverified. Neither was imported or modified. No website production project was identifiable in these views. A project under another account is still possible.

This branch adds a non-executable plan and offline tests. It does not register a project, bind a Hosting target, create a service, change IAM, add a billing account, modify the approved website, send mail or alter DNS. Keep project creation evidence separate from the proposed configuration.

## Free setup

1. Confirm business ownership, recovery and MFA. Check other controlled accounts for an existing production environment. Never repurpose an unrelated project. Confirm the permanent ID in infra/023a/plan.json. If unavailable, stop for a reviewed alternative.
2. For an approved new project, use Spark with Analytics and optional integrations off. Check for automatic billing linkage or organisation policies before creation. Verify the ID and plan after creation. Do not choose a database location or enable paid services in this step.
3. Keep the deployment block, noindex preview, staging alias and existing live website intact. Record the actual project and site identifiers only after verification. No browser Firebase SDK is required for a static website using a same-origin HTTP rewrite.

## Paid activation requires separate approval

- Review the account, applicable taxes, alerts, potential additional charges and recipients before linking Blaze. Configure project-specific notifications at 50%, 80% and 100% of the approved monthly budget. Confirm the first notification route works. Budget alerts do not cap spending.
- Review all existing permissions and inherited roles, default service accounts, enabled APIs and regional controls. Provision only required services. Use the separate builder and runtime identities, no key files, private initial service and versioned secrets as specified in PHASE1-023.md. Do not send a message during setup.
- Confirm the dedicated network, static outbound IP, Brevo authorisation, correct service identity, Firestore location, rules and expiry before allowing a supervised test. Verify budget and actual charges in the first 24 hours and after seven days. Monitor releases, service requests, latency, errors, database operations, secret access and Hosting transfer.
- Preserve staging until recovery has been tested. Stopping a service alone does not release the attached IP. If an address is later retired, remove its provider authorisation before releasing it. Any deletion or production rollout needs separate permission.

## Planning model

One attached public NAT IP at USD 0.005 per hour over 730 hours costs USD 3.65. Add USD 0.0014 per assigned instance-hour up to 32 assignments and USD 0.045 per GiB processed. One continuous assignment and one GiB yield USD 4.717 per network. This is a planning example. Direct VPC Cloud Run assignment counts are unverified. Measure actual billing. Other egress, compute, build, logging, registry, secrets and database costs can be additive. Free quotas may be shared. TTL deletion is billable.

The 023 candidate contains 24,556,431 bytes. In Chromium at 390 and 1440 px the cold homepage requested 27 local assets totalling 3,415,130 bytes, approximately 3,185,106 after estimating compression of text. Loading the full first demo adds 6,008,270 bytes. Actual viewing, cache behaviour and external assets vary. Firebase's pricing table and console display 360 MB/day, while its quota guide describes 10 GB/month. Use 10 GB/month and USD 0.15/GB extra for an illustrative steady-traffic estimate and verify daily spikes on actual billing. The owner calculator keeps private financial data out of source control.

## Reproduce offline checks

After building 023 as documented in PHASE1-023.md, run the following command.

~~~sh
node --test tests/phase1/phase1-012.test.mjs tests/phase1/021.test.mjs tests/phase1/023.test.mjs tests/phase1/023a.test.mjs
~~~

25 tests passed locally. The three new tests verify separation, the deploy guard, the planned route and simulated identity checks. Cloud operations were simulated. The 023 manifest hash was unchanged. Revert locally by switching back to the base revision. No cloud rollback is implied.

## Official references

[Project identifiers](https://firebase.google.com/docs/projects/learn-more) · [Firebase plans](https://firebase.google.com/docs/projects/billing/firebase-pricing-plans) · [NAT](https://cloud.google.com/nat/pricing) · [Hosting rates](https://firebase.google.com/pricing) · [Hosting quotas](https://firebase.google.com/docs/hosting/usage-quotas-pricing) · [Cloud Run](https://cloud.google.com/run/pricing) · [Firestore](https://cloud.google.com/firestore/pricing) · [Budget alerts](https://cloud.google.com/billing/docs/how-to/budgets)
