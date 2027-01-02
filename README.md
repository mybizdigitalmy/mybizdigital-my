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
| `config/` | Reviewed file inventory and proposed production settings |
| `tests/` | Link, browser, hosting and service checks |
| `scripts/` | Local packaging and deployment guard |

Keep public page paths stable. Use descriptive filenames for new modules and record release notes in Git. Retain protocol and storage identifiers until corresponding clients, server checks and stored records can be migrated together.

## Build and verify

Use a clean checkout with Node.js 24, Python 3.12, Playwright for Python and Chromium. For a custom browser executable, set the `CHROMIUM` environment variable. Run the following command from the repository root.

```sh
python scripts/release.py
```

The command checks files against the reviewed SHA-256 manifest, runs the tests on an isolated copy and verifies the resulting package. Successful runs put the same bytes under `build/<manifest-sha256>/`. Repeated runs verify any previous copy and stop on a mismatch. The build never publishes or contacts the newsletter provider.

Use only the `site/` subdirectory as a web root. Keep server code, configuration and test fixtures out of Hosting. See the [release checklist](docs/release.md) for the review boundary and rollback steps.
