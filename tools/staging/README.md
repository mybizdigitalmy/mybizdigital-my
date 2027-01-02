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
