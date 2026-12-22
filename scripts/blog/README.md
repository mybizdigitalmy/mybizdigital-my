# PHASE1-015B · Standalone blog preview

From repository root, use a fresh working directory. The first command rebuilds dist using the existing staging script.

    node scripts/build-phase1-staging.mjs
    node scripts/blog/build.mjs
    node scripts/blog/test.mjs

Open dist/blog/index.html or serve dist locally. No deploy step. Running the original staging build again restores the 40-page output. No change to the default Firebase pipeline.

The three trusted article fragments use six header lines (SEO title, description, page title, category, image alt, caption), followed by the body HTML from 015A v3. Images are the supplied WebP originals. The menu clip ends before checkout. Replace the Tap to Order artwork with approved menu-only wording before public launch. Review the live offer, set actual publication dates and confirm production routing, indexing and the optional Google profile screenshot separately.
