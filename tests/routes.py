"""Exercise the release layout on loopback and rehearse discovery in memory."""

from functools import partial
from http.client import HTTPConnection
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
import xml.etree.ElementTree as ET

ROOT = Path("site")
ORIGIN = "https://mybizdigital.my/"
HELD = """
/careers /careers/ /careers/index.html /careers/application.js /careers/careers.css
/careers/field-sales/index.html /careers/general/index.html
/careers/saas-developer/index.html /careers/web-developer/index.html
/affiliate /affiliate/ /affiliate/index.html /affiliate/apply.html /affiliate/terms.html
/affiliate/application.js /affiliate/calculator.js /affiliate/shop.js
/affiliate/affiliate.css /affiliate/referral.css
/api/applications /api/referrals/MBD-A111111111111
/assets/intake.js /assets/apply.js /assets/apply.css /assets/choices.js
/checkout.html /cart /login /admin /api/orders /api/payments
/.env /firebase.json /.firebaserc /services/newsletter/server.mjs
/config/production-plan.json /config/release-manifest.json /scripts/block-deploy.mjs
/tests/enquiries.py /sitemap.xml
""".split()


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        for key, value in headers.items():
            self.send_header(key, value)
        super().end_headers()


def check_routes():
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT))) as httpd:
        Thread(target=httpd.serve_forever, daemon=True).start()
        try:
            paths = ["/", "/contact.html", "/blog/", "/privacy-policy.html",
                     "/terms-and-conditions.html", "/assets/enquiries.js", "/assets/theme.css"]
            for path in HELD + paths:
                conn = HTTPConnection("127.0.0.1", httpd.server_port, timeout=5)
                try:
                    conn.request("GET", path)
                    response = conn.getresponse()
                    if path in HELD:
                        assert response.status == 404, path
                    else:
                        assert response.status == 200, path
                        assert response.getheader("Cache-Control") == "no-store"
                        assert "noindex" in response.getheader("X-Robots-Tag")
                        name = path.lstrip("/") + ("index.html" if path.endswith("/") else "")
                        assert response.read() == (ROOT / name).read_bytes(), path
                finally:
                    conn.close()
        finally:
            httpd.shutdown()
    print(f"PASS {len(HELD)} excluded routes and {len(paths)} local pages and assets")


def rehearse_search():
    robots = '<meta name="robots" content="noindex,nofollow,noarchive" />'
    urls = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    demos = 0
    for page in sorted(ROOT.rglob("*.html")):
        name = page.relative_to(ROOT).as_posix()
        html = page.read_text(encoding="utf-8")
        assert html.count(robots) == 1 and html.count('name="robots"') == 1, name
        if name.startswith(("apps/", "demos/")):
            demos += 1
            continue
        url = ORIGIN + name.removesuffix("index.html")
        assert html.count(f'<link rel="canonical" href="{url}"') == 1, name
        draft = html.replace(robots, '<meta name="robots" content="index,follow" />')
        assert "noindex" not in draft.lower(), name
        ET.SubElement(ET.SubElement(urls, "url"), "loc").text = url
    parsed = ET.fromstring(ET.tostring(urls)).findall(".//{*}loc")
    locations = {entry.text for entry in parsed}
    assert len(locations) == len(parsed) == 13 and demos == 31
    assert {ORIGIN, ORIGIN + "blog/"} <= locations
    assert not (ROOT / "sitemap.xml").exists()
    assert (ROOT / "robots.txt").read_text().strip() == "User-agent: *\nDisallow: /"
    print("PASS 13 unique canonical URLs in memory, 31 demos excluded, review indexing blocked")


config = json.loads(Path("firebase.json").read_text())["hosting"]
assert config["public"] == "site" and not config.get("redirects")
assert [rule["source"] for rule in config["rewrites"]] == ["/api/newsletter"]
assert [rule["source"] for rule in config["headers"]] == ["**"]
headers = {item["key"]: item["value"] for item in config["headers"][0]["headers"]}
assert "script-src-attr 'none'" in headers["Content-Security-Policy"]
check_routes()
rehearse_search()
