# Static staging release

This standalone Cloud Shell task publishes the verified website to `mybizdigital-staging` only. It leaves the main Firebase deployment guard and production configuration in place. No service, IAM, DNS, billing or email changes are included. The default staging URL is accessible to anyone who has it. Search indexing is disabled.

## Prepare locally

Run from the repository root with Python 3.12, Node 24, Playwright and Chromium. Use a new destination for each archive.

```sh
python scripts/release.py
python tools/staging/package.py build/mbd-staging.zip
python build/mbd-staging.zip check
python -B tools/staging/test_deploy.py build/mbd-staging.zip -v
```

The archive contains the staging command, inventory and compressed content for the 202 reviewed public files. It does not include the server implementation, tests, Google credentials or Firebase project bindings. The mock tests cover wrong projects, custom domains, unexpected releases, concurrent changes before publication, header drift, repeat runs and restoration. They do not verify a hosted release.

## Cloud Shell

Select the staging project and upload the ZIP to the home directory. Use the signed-in Cloud Shell session. Never paste an access token into a command or send it in chat.

```sh
python3 ~/mbd-staging.zip apply
```

The expected previous release is the synthetic test version ending in `e1d864`. The command checks the complete version ID and release message, reads the old inventory, creates an unpublished static version, verifies every content hash and the headers, then rechecks the target before publishing. Avoid concurrent releases during this operation. A newer release or a custom domain stops publication. A matching current release is verified without republishing.

The command checks all 44 hosted HTML documents, associated text assets, response headers and seven inactive routes. If any step stops, use `python3 ~/mbd-staging.zip audit` for read-only status. A stopped check after publication may leave the new staging release active. Do not assume rollback. Preserve the previous version until acceptance is complete.

If authorised to restore the previous staging release, use `python3 ~/mbd-staging.zip rollback`. Restoration requires a matching current candidate and a retained previous version. The old version contains the prior synthetic test route. Restoration does not change its invocation permissions.

## Browser acceptance after deployment

Check the served version against the receipt. Inspect the mobile menu, all product galleries, demo tabs, FAQ, blog and footer on phone and desktop. Open a WhatsApp draft without sending it. Verify the product, price, quantity and recipient. Check that the newsletter input and button remain disabled. Record hosted verification separately from local testing.

## Recover a stopped file comparison

`resume.py` is for the original approved Cloud Shell ZIP with SHA-256 `ad1f621e9d88a92461bad855b853f5e664ac1f9c3c8648582fb52d2977982bae`. Preserve that archive in the Cloud Shell home folder. The helper reads the original files as data. It checks the active release and enumerates finalized versions, reading file lists in pages of 75. It checks the actual path and hash pairs independently of the number of requested uploads.

From this directory, run these offline checks against the original archive and build the small helper.

```sh
python -B test_resume.py ../../build/mbd-staging.zip -v
python -B -c "import resume; resume.package('../../build/mbd-resume.zip')"
```

Upload the helper beside the original ZIP. Use `python3 ~/mbd-resume.zip audit` for a read-only comparison or `python3 ~/mbd-resume.zip apply` to resume the approved staging release. Apply reuses an exact match. Otherwise it prepares one replacement draft in groups of 50 paths. Both paths require the reviewed headers, no backend rewrite, an unchanged staging baseline and all 202 matching files before publication. An existing matching release is verified without publishing again. Retain the original ZIP for the previously documented rollback procedure.

If a comparison still fails, share only the summary and listed public file paths. A failure during hosted checks after a confirmed publication requires a read-only audit to establish the current state.

## Verify the two finalized versions

Use the verifier for the observed 204-file mismatch. Do not run the earlier upload commands again. Both reported drafts had all 202 requested paths and hashes. The earlier comparison hid the identities of the two additional files. The [Firebase Hosting FAQ](https://firebase.google.com/docs/hosting/faq-and-troubleshooting) explains that Hosting adds metadata. File counts alone cannot identify those files.

From this directory, run the offline tests and package the recovery helper.

```sh
python -B test_verify.py ../../build/mbd-staging.zip -v
python -B -c "import verify; verify.package('../../build/mbd-verify.zip')"
```

The helper needs the original staging ZIP in the Cloud Shell home directory. Use `python3 ~/mbd-verify.zip audit` to inspect without changes or `python3 ~/mbd-verify.zip apply` to verify and publish. It never creates a draft. Only the two specified finalized versions are checked. The only new release allowed by apply points to version `942fd302d409363a`. The previous release, site, headers, static-only routes and domain checks remain in force.

Approval of the two additional entries requires one complete pair from the allowlist in verify.py. Each path and hash must also match the other draft and the pinned previous staging version. These are candidate metadata pairs, not claims about what Firebase returned. Unknown entries stop publication. Only share the diagnostic paths after checking them for private information.

A post-publication failure requires a read-only audit to determine the current release. Use this same verifier for subsequent audits. An explicitly authorised restoration uses `python3 ~/mbd-verify.zip rollback`. It verifies the original fallback and current release before restoring the synthetic QA version.
