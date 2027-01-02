"""Run from project root. Local defensive release checks, network blocked outside loopback."""

from pathlib import Path
import json, os, re, threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from functools import partial
from playwright.sync_api import sync_playwright

root = Path("site")
origin_url = "https://mybizdigital.my/"


def public(name):
    return name.endswith(".html") and not name.startswith(("apps/", "demos/"))


def canonical_url(name):
    return origin_url + name.removesuffix("index.html")


files = {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}
conf = json.loads(Path("firebase.json").read_text())
headers = {x["key"]: x["value"] for x in conf["hosting"]["headers"][0]["headers"]}
assert headers["X-Frame-Options"] == "DENY" and headers["X-Content-Type-Options"] == "nosniff"
assert (
    "noindex" in headers["X-Robots-Tag"]
    and "frame-ancestors 'none'" in headers["Content-Security-Policy"]
)
assert "unsafe-eval" not in headers["Content-Security-Policy"]
assert "sitemap.xml" not in files and b"Disallow: /" in files["robots.txt"]
paths = sorted(n for n in files if public(n))
assert len(paths) == 13
for page in ("terms-and-conditions.html", "order-support.html"):
    text = " ".join(files[page].decode().lower().split())
    assert all(
        word in text for word in ("cash", "qr", "duitnow", "bank transfer", "pos laju", "dhl")
    )
    if page == "terms-and-conditions.html":
        assert all(
            word in text for word in ("tunai", "kod qr", "pindahan bank", "waranti cip nfc 5 tahun")
        )
for n, data in files.items():
    if n.endswith(".html"):
        assert b"noindex" in data
    assert not re.search(
        r"(^|/)[.]|[.](?:db|key|pem|zip|cmd|py|log|env|map|sql)$|careers|affiliate|referral|^api/",
        n,
    )
    if n.endswith((".js", ".html", ".css", ".svg", ".txt")):
        assert not re.search(
            rb"-----BEGIN [^\n]*PRIVATE KEY|xkeysib-|xapp-|AIza[\w-]{35}|gh[pousr]_[\w]{30,}|/api/(?:applications|referrals)|netlify-forms|hitpay",
            data,
            re.I,
        ), n
        if public(n):
            for raw in re.findall(
                rb'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', data, re.S
            ):
                json.loads(raw)
                assert not re.search(
                    rb'"(?:offers|aggregateRating|review|ratingValue|Offer|InStock)"', raw, re.I
                )
print(
    "PASS protected preview, 13 public pages, 31 noindex demos, JSON-LD, file and credential patterns"
)


class PreviewServer(ThreadingHTTPServer):
    request_queue_size = 64


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def end_headers(self):
        for key, val in headers.items():
            self.send_header(key, val)
        super().end_headers()

    def copyfile(self, source, output):
        try:
            super().copyfile(source, output)
        except (BrokenPipeError, ConnectionResetError):
            pass


with PreviewServer(
    ("127.0.0.1", 0), partial(Handler, directory=str(root))
) as server, sync_playwright() as pw:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = "http://127.0.0.1:" + str(server.server_port)
    b = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"])
    page = b.new_page(reduced_motion="reduce", service_workers="block")
    page.set_default_timeout(12000)
    errors = []
    titles = set()
    descriptions = set()

    def route(r):
        req = r.request
        if req.method != "GET" or "/api/" in urlsplit(req.url).path:
            errors.append((name, "unexpected request", req.method))
            return r.abort()
        if req.url.startswith(origin + "/"):
            return r.continue_()
        if urlsplit(req.url).netloc not in ["fonts.googleapis.com", "fonts.gstatic.com"]:
            errors.append((name, "external", urlsplit(req.url).netloc))
        r.abort()

    page.route("**/*", route)
    page.on("pageerror", lambda e: errors.append((name, "script", str(e)[:130])))
    page.on(
        "response",
        lambda r: (
            errors.append((name, "response", r.status, urlsplit(r.url).path))
            if r.status >= 400
            else None
        ),
    )
    page.on(
        "console",
        lambda m: (
            errors.append((name, m.text[:140]))
            if "content security policy" in m.text.lower()
            else None
        ),
    )
    for name in paths + sorted(n for n in files if n.endswith(".html") and n not in paths):
        page.set_viewport_size({"width": 390, "height": 850})
        r = page.goto(origin + "/" + name, wait_until="load")
        assert (
            r.status == 200
            and r.headers["content-security-policy"] == headers["Content-Security-Policy"]
        )
        if public(name):
            title = page.title()
            desc = page.locator("meta[name=description]").get_attribute("content")
            assert title and title not in titles and desc and desc not in descriptions
            titles.add(title)
            descriptions.add(desc)
            assert page.locator("h1").count() == 1 and page.locator("main").count() == 1, name
            assert page.locator("link[rel=canonical]").get_attribute("href") == canonical_url(name)
            for key in ["title", "url", "description", "image", "type", "locale", "site_name"]:
                value = page.locator('meta[property="og:' + key + '"]').get_attribute("content")
                assert value
                if key == "url":
                    assert value == canonical_url(name)
                if key == "image":
                    assert value.startswith(origin_url) and value[len(origin_url) :] in files
            assert (
                page.locator(".mbd-f-contact-link").get_attribute("href")
                == "mailto:support@mybizdigital.my"
            )
            assert page.locator("img:not([alt])").count() == 0, name
            assert page.locator(".mbd-f-subscribe-box button").is_disabled()
            if page.locator(".mobile-toggle").is_visible():
                menu = page.locator(".mobile-toggle")
                menu.press("Enter")
                if menu.get_attribute("aria-expanded") != "true":
                    errors.append((name, "menu open"))
                nested = page.locator(".mobile-services-btn")
                if nested.is_visible():
                    nested.press("Enter")
                    assert nested.get_attribute("aria-expanded") == "true", name
                page.keyboard.press("Escape")
                if nested.count():
                    assert nested.get_attribute("aria-expanded") == "false", name
                if menu.get_attribute("aria-expanded") != "false":
                    errors.append((name, "menu escape"))
            if name == "index.html":
                vid = page.locator("video[data-hiw-video]")
                assert not vid.get_attribute("src")
                tab = page.locator("#hiw-tab-google")
                tab.scroll_into_view_if_needed()
                page.locator("video[data-hiw-video][controls]").wait_for(state="attached")
                assert vid.get_attribute("src").endswith("google-demo.mp4")
                tab.press("ArrowRight")
                assert vid.get_attribute("src").endswith("social-demo.mp4")
                page.keyboard.press("End")
                assert vid.get_attribute("src").endswith("menu-demo.mp4")
                ctl = page.locator("[data-mbd-details]").first
                ctl.press("Enter")
                assert page.locator(".mbd-commerce-dialog").is_visible()
                page.keyboard.press("Escape")
                assert ctl.evaluate("x=>x===document.activeElement")
            if name == "contact.html":
                assert page.locator('main a[href^="https://wa.me/601128194900?text="]').count() == 1
        close_button = page.locator("[data-close-concept]")
        if close_button.count():
            page.locator("#concept-modal").evaluate("el=>el.showModal()")
            close_button.click()
            assert not page.locator("#concept-modal").is_visible(), name
        for width in ([320, 390, 768, 1024, 1440] if public(name) else [390, 1440]):
            page.set_viewport_size({"width": width, "height": 850})
            if width == 1440 and public(name):
                desktop = page.locator(".services-trigger")
                if desktop.is_visible():
                    desktop.press("Enter")
                    assert desktop.get_attribute("aria-expanded") == "true", name
                    page.keyboard.press("Escape")
                    assert desktop.get_attribute("aria-expanded") == "false", name
            overflow = page.evaluate("document.documentElement.scrollWidth-innerWidth")
            if overflow > 1:
                errors.append((name, "overflow", width, overflow))
        print("Checked", name, flush=True)
    b.close()
    server.shutdown()
    print("Issues", len(errors), errors[:22])
    assert not errors
