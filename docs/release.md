# Website release review

2 January 2027 · MYBIZ DIGITAL SOLUTIONS

## Scope

The [approved website revision](https://github.com/mybizdigitalmy/mybizdigital-my/tree/fd902322784eb9f758c6f466386480c1efb6a22f) supplies the editable site and newsletter service. This branch packages those files directly. The [earlier project tree](https://github.com/mybizdigitalmy/mybizdigital-my/tree/2e31bab56e8f27f151791be025fcb3f2a01ecd0d) retains the historical builders, infrastructure procedures, engineering records and deferred application code. Keep those records when planning a future merge. Running the historical builders on this layout would reintroduce older assets.

The package contains 202 website files, four service files and five configuration, guard and licence files. The public directory is always `site/`. The production plan remains a proposal. The review target has no project binding, the deployment guard is active, and the service defaults to off.

## Verification

Run `python scripts/release.py` with assertions enabled. Review the manifest changes alongside the actual source diff for any future edits. Never replace the manifest merely to silence a failure. Verify the revision and manifest against a trusted Git checkout before using the result.

- Confirm the review package matches the manifest, including the server and hosting configuration. Extra, missing, linked or modified files must stop packaging.
- Check all pages, links, footer forms, WhatsApp draft contents and excluded routes. No message is sent. The browser intercepts off-site traffic and uses a simulated staging hostname and provider responses.
- The review applies `no-store` to every path including directory URLs. Before public release, review the media cache policy and require revalidation for mutable names. Verify actual headers on Hosting.
- Review indexing remains disabled. An in-memory sitemap rehearsal covers 13 canonical URLs. Keep the 31 demo pages excluded. Change the global robots header, page metadata, robots file and sitemap together only in an approved public build.

## Next gates

1. Record the current staging release ID and actual recovery procedure. Confirm the project, target and permissions before an authorised staging rehearsal. A local browser pass does not verify a hosted deployment. Keep the staging backend isolated from the proposed production service. The production browser client stays inactive on staging.
2. Resolve the draft Terms and Privacy notices, effective dates, delivery estimates, refund process, applicable business disclosures and customer feedback labels. Preserve the five-year NFC chip warranty. Keep Careers, Affiliate, checkout and accounts disabled.
3. Verify ownership and availability of a separate production environment. Project creation, billing, permissions, networking, credentials, service activation and real email tests require explicit approval. Follow the [newsletter verification plan](https://github.com/mybizdigitalmy/mybizdigital-my/blob/2e31bab56e8f27f151791be025fcb3f2a01ecd0d/docs/engineering/PHASE1-023.md) using the service under `services/newsletter/`.
4. Require a separate public launch decision after hosted checks, including canonical domain, TLS, search controls, WhatsApp and double opt-in. Do not publish this review package or merge it wholesale into the original project.

## Recovery

For local recovery, use a separate checkout of the approved revision above. Keep the existing build available until the new one passes. For an authorised hosted change, record Hosting and service revisions, traffic, access settings and relevant DNS values first. Restore the prior Hosting release and verify the service revision and access separately. Recheck public routes, newsletter state and error rates. A Hosting rollback cannot reverse email delivery, subscriber changes or database writes. Never replay a submission as part of recovery.
