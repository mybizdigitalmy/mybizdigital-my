# Website release review

2 January 2027 · MYBIZ DIGITAL SOLUTIONS

## Scope

The [approved website revision](https://github.com/mybizdigitalmy/mybizdigital-my/tree/fd902322784eb9f758c6f466386480c1efb6a22f) supplies the editable site and newsletter service. This branch packages those files directly. The [earlier project tree](https://github.com/mybizdigitalmy/mybizdigital-my/tree/2e31bab56e8f27f151791be025fcb3f2a01ecd0d) retains the historical builders, infrastructure procedures, engineering records and deferred application code. Keep those records when planning a future merge. Running the historical builders on this layout would reintroduce older assets.

The package contains 202 website files, four service files and five configuration, guard and licence files. The public directory is always `site/`. The owner chose to reuse the existing billed project. Only the review configuration has changed. The review target has no project binding, the deployment guard is active, and the service defaults to off.

## Verification

Run `python scripts/release.py` with assertions enabled. Review the manifest changes alongside the actual source diff for any future edits. Never replace the manifest merely to silence a failure. Verify the revision and manifest against a trusted Git checkout before using the result.

- Confirm the review package matches the manifest, including the server and hosting configuration. Extra, missing, linked or modified files must stop packaging.
- Check all pages, links, footer forms, WhatsApp draft contents and excluded routes. No message is sent. The browser intercepts off-site traffic and uses a simulated staging hostname and provider responses.
- The review applies `no-store` to every path including directory URLs. Before public release, review the media cache policy and require revalidation for mutable names. Verify actual headers on Hosting.
- Review indexing remains disabled. An in-memory sitemap rehearsal covers 13 canonical URLs. Keep the 31 demo pages excluded. Change the global robots header, page metadata, robots file and sitemap together only in an approved public build.

## Single-project launch decision

Use the existing project `mybizdigital-staging` (421680894014) in Singapore. Treat this ID as production-sensitive from now on. No new project, billing link or second static IP is planned. The owner reported Hosting release `a5b1b688d81d3566` with successful staging email confirmation on list 4. Verify the current release again before any write. The original static fallback was `942fd302d409363a`.

| Flow | Browser origin | Cloud Run service | Brevo list |
| --- | --- | --- | --- |
| Public test | https://mybizdigital-staging.web.app | mbd-newsletter-020f | 4 |
| Customer candidate, disabled | https://mybizdigital.my | mbd-newsletter-023 | 3 |

## Next gates

1. Confirm the current Hosting release, existing IAM grants, billing alerts, NAT address and recovery plan. The old staging scripts can change real infrastructure. Archive them after cutover and prevent their use against the customer release. Never run the old close action as a production rollback.
2. Prepare the customer service privately with explicit approval. Reuse the existing network and existing outbound address. Verify production-specific secret bindings, separate quota key, least-privilege runtime access, Turnstile domain, list 3 and template 5. Rehearse cold starts with delayed network availability before public invocation. Check that real test contacts in list 4 cannot be silently enrolled. The current handler suppresses requests for existing contacts. Test customer signup with a fresh consenting address.
3. Retire test access at cutover after approval. Leave list 4 intact and exclude it from customer campaigns. Do not copy test consent. Restrict the default Firebase URL and check it cannot initiate a customer subscription.
4. Resolve draft Terms and Privacy notices, effective dates, delivery estimates, refund process, business disclosures and customer feedback labels. Preserve the five-year NFC chip warranty. Keep Careers, Affiliate, checkout and accounts disabled.
5. Require a separate launch decision for public invocation, Hosting and DNS. Review canonical domain, TLS, search controls, WhatsApp messages, delivery and double opt-in. Record the approved commit and tag the launch revision.

## Later development

Branch from the tagged source. Use local emulators, synthetic contacts and offline email tests first. Hosting preview URLs may still call live services. Before testing payments, customer accounts or order writes in the cloud, provision a separate test project with sandbox credentials and synthetic records. Rebuild the configuration there without copying production secrets, customer data or live payment settings.

## Recovery

For local recovery, use a separate checkout of the approved revision above. Keep the existing build available until the new one passes. For an authorised hosted change, record Hosting and service revisions, traffic, access settings and relevant DNS values first. Restore the prior Hosting release and verify the service revision and access separately. Recheck public routes, newsletter state and error rates. A Hosting rollback cannot reverse email delivery, subscriber changes or database writes. Never replay a submission as part of recovery.
