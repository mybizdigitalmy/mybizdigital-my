# MyBizDigital

The customer website serves product information, design demos and WhatsApp enquiries. The newsletter service handles email confirmation requests. Only the contents of `site/` belong in the public document root.

## Preview

From the repository root, run the following command and open [the local website](http://127.0.0.1:8721/).

```sh
python -m http.server 8721 --bind 127.0.0.1 --directory site
```

No build or credentials are needed. Local newsletter inputs stay disabled. WhatsApp links open a draft for the customer to review.

## Project layout

| Directory | Purpose |
| --- | --- |
| `site/` | Editable HTML, styles, JavaScript, media, articles and demos |
| `site/assets/` | Shared components, product gallery, enquiries and newsletter client |
| `services/newsletter/` | Node.js HTTP service and request limits |
| `config/` | Proposed production settings for offline review |
| `tests/` | Link, browser, hosting and service checks |
| `scripts/` | Deployment guard |

Keep public page paths stable. Use descriptive filenames for new modules and record release notes in Git. Retain protocol and storage identifiers until corresponding clients, server checks and stored records can be migrated together.

## Verification

Use Node.js 24 and Python 3.12 with Playwright and Chromium installed. Set the optional `CHROMIUM` environment variable for a custom browser executable.

```sh
node --test tests/newsletter.test.mjs tests/hosting.test.mjs
python tests/links.py
python tests/website.py
python tests/enquiries.py
```

The browser tests intercept external traffic. The newsletter checks use simulated providers. These tests cannot verify live email delivery.

## Release boundaries

This branch is a standalone review snapshot. It has no Firebase project binding. Hosting deployment is blocked, indexing is disabled and the newsletter service defaults to off. Keep credentials outside the repository.

The source baseline is [2e31bab](https://github.com/mybizdigitalmy/mybizdigital-my/tree/2e31bab56e8f27f151791be025fcb3f2a01ecd0d). It retains the previous build pipeline, release records, infrastructure tools and deferred application workflows. Switch back to that revision for the original project layout. Do not merge this snapshot as a replacement for those tools. Reconcile the publishing pipeline, cache rules, newsletter integration and release checks in a separate reviewed change before launch.
