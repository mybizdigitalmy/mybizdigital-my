"""Exercise the actual staging code with simulated providers and no network."""

from pathlib import Path
import shutil, subprocess, tempfile
from package import ROOT, sources, runtime, edit, HOST

with tempfile.TemporaryDirectory() as d:
    target = Path(d)
    (target / "tests").mkdir()
    shutil.copy(ROOT / "firebase.json", target)
    shutil.copytree(ROOT / "site", target / "site")
    limits, server, client = sources()
    (target / "site/assets/newsletter.js").write_text(client)
    spec = edit(
        (ROOT / "tests/newsletter.test.mjs").read_text(),
        [
            ("'../services/newsletter/server.mjs'", "'../runtime.cjs'"),
            ("'https://mybizdigital-staging.web.app'", "'https://other.invalid'"),
            ("'https://mybizdigital.my'", repr("https://" + HOST)),
            ("hostname: 'mybizdigital.my'", "hostname: '" + HOST + "'"),
            ("K_SERVICE: 'mbd-newsletter-020f'", "K_SERVICE: 'wrong-service'"),
            ("mbd-newsletter-023", "mbd-newsletter-020f"),
            ("'newsletter-023'", "'staging-newsletter'"),
            ("MBD_PROJECT: 'mybizdigital-staging'", "MBD_PROJECT: 'mybizdigital-production'"),
            ("id: 'mybizdigital-staging'", "id: 'mybizdigital-production'"),
            ("mybizdigital-prod-fixture", "mybizdigital-staging"),
            ("contacts/lists/3", "contacts/lists/4"),
            ("opts.list || 3", "opts.list || 4, folderId: 1"),
            ("MyBizDigital Newsletter Subscribers", "MyBizDigital Staging DOI"),
            ("list: 4", "list: 3"),
            ("includeListIds: [3]", "includeListIds: [4]"),
        ],
    )
    (target / "runtime.cjs").write_text(
        runtime(limits, server).split("startNewsletter(process.env).listen")[0]
        + "\nexports.prepare=prepare;exports.server=server;"
    )
    (target / "tests/newsletter.test.mjs").write_text(spec)
    browser = edit(
        (ROOT / "tests/enquiries.py").read_text(),
        [
            (
                'staging = "https://mybizdigital-staging.web.app"',
                'staging = "https://other.invalid"',
            ),
            ('origin = "https://mybizdigital.my"', 'origin = "https://' + HOST + '"'),
            (
                "simulated staging origin keeps the production newsletter inactive",
                "unrelated origin stays disabled",
            ),
            ("local production POST", "simulated staging POST"),
        ],
    )
    (target / "tests/browser.py").write_text(browser)
    subprocess.run(["node", "--test", "tests/newsletter.test.mjs"], cwd=d, check=True)
    subprocess.run(["python", "tests/browser.py"], cwd=d, check=True)
