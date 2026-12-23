# PHASE1-016C · Local Careers preview

Apply scripts/careers to the approved 015C repository. In a clean working copy run

    node scripts/build-phase1-staging.mjs
    node scripts/blog/build.mjs
    node scripts/careers/build.mjs
    node scripts/blog/test.mjs
    node scripts/careers/test.mjs

Open dist/careers/index.html. Rebuild staging and blog without the Careers overlay to roll back. The separate file-only preview retains the earlier newsletter simulator. Neither preview is for release.

Forms use sample data only. No application endpoint, upload, storage, email or background submission exists. WhatsApp links include the role only. Confirm recruitment terms, privacy notice and retention before enabling collection. Keep staging noindex. No deployment step.
