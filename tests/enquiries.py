"""Offline Chromium verification. No connection to the staging project, providers or WhatsApp."""

from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urlsplit, unquote
import os, json, subprocess, http.client

root = Path("site").resolve()
origin = "https://mybizdigital.my"
staging = "https://mybizdigital-staging.web.app"


def intercept(route):
    req = route.request
    if req.url.startswith("https://challenges.cloudflare.com/turnstile/"):
        sdk.append(True)
        return route.fulfill(
            content_type="text/javascript",
            body="""window.turnstile={render:(s,o)=>{if(window.fail){o['error-callback']()}else o.callback('test-token');return 1},remove:()=>{}}""",
        )
    if not req.url.startswith((origin + "/", staging + "/")):
        return route.abort()
    path = urlsplit(req.url).path
    if path.startswith("/api/") and (path != "/api/newsletter" or not req.url.startswith(origin + "/")):
        errors.append("Unexpected route " + path)
        return route.abort()
    if path == "/api/newsletter":
        if not ready:
            return route.fulfill(status=403)
        headers = {
            k: v
            for k, v in req.headers.items()
            if k in ("origin", "content-type", "x-turnstile-token")
        }
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
        conn.request(req.method, path, req.post_data, headers)
        res = conn.getresponse()
        if req.method == "POST":
            posts.append(res.status)
        data = res.read()
        conn.close()
        return route.fulfill(status=res.status, body=data, content_type="application/json")
    f = root / unquote(path.lstrip("/"))
    if f.is_dir():
        f = f / "index.html"
    if not f.resolve().is_relative_to(root) or not f.is_file():
        return route.abort()
    if f.suffix == ".html":
        headers = {
            x["key"]: x["value"]
            for x in json.loads(Path("firebase.json").read_text())["hosting"]["headers"][0][
                "headers"
            ]
        }
        return route.fulfill(path=f, headers=headers, content_type="text/html; charset=utf-8")
    return route.fulfill(path=f)


def run(b):
    global ready
    ready = True
    p = b.new_page(reduced_motion="reduce", service_workers="block")
    p.set_default_timeout(6000)
    p.on(
        "console",
        lambda m: (
            errors.append(m.text[:170]) if "content security policy" in m.text.lower() else None
        ),
    )
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.add_init_script("window.open=u=>window.draft=decodeURIComponent(u)")
    p.route("**/*", intercept)
    field = p.locator(".mbd-f-subscribe-box input")
    check = p.locator(".mbd-newsletter-consent input")
    button = p.locator(".mbd-f-subscribe-box button")
    note = p.locator("#newsletter-status")
    pages = sorted(x for x in root.rglob("*.html") if 'id="newsletter-status"' in x.read_text())
    assert len(pages) == 13
    p.goto(staging + "/", wait_until="load")
    assert field.is_disabled() and button.is_disabled()
    assert not sdk and not posts and not errors, errors
    print("PASS simulated staging origin keeps the production newsletter inactive")
    for i, path in enumerate(pages):
        width = [320, 390, 768, 1024, 1440][i % 5]
        p.set_viewport_size({"width": width, "height": 900})
        p.goto(origin + "/" + path.relative_to(root).as_posix(), wait_until="domcontentloaded")
        check.wait_for(state="attached")
        assert not p.locator('a[href*="careers"],a[href*="affiliate"]').count()
        assert p.locator('#mbd-site-footer a[href*="blog/index.html"]').count() == 1
        assert (
            p.locator(".mbd-whatsapp-float")
            .get_attribute("href")
            .startswith("https://wa.me/601128194900?text=")
        )
        assert field.is_editable() and not check.is_checked(), path
        assert (
            p.locator(".mbd-newsletter-consent a").evaluate("a=>a.href")
            == origin + "/privacy-policy.html"
        )
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), path
        for item in [check, field, button, note]:
            rect = item.bounding_box()
            assert rect and rect["x"] >= -1 and rect["x"] + rect["width"] <= width + 1, (path, rect)
    assert not sdk and not posts
    print("PASS all", len(pages), "consent forms, privacy destinations and widths", flush=True)
    ready = False
    p.goto(origin + "/?newsletter=confirmed")
    assert field.is_disabled() and "unavailable" in note.inner_text()
    ready = True
    p.goto(origin + "/?ref=MBD-A111111111111")
    check.wait_for(state="attached")
    for w in [320, 390, 768, 1024, 1440]:
        p.set_viewport_size({"width": w, "height": 900})
        cards = p.locator(".product-card")
        assert cards.count() == 5
        for i, card in enumerate(cards.all()):
            p.evaluate("window.draft=null")
            card.locator("[data-mbd-enquire]").evaluate("e=>e.click()")
            draft = p.evaluate("window.draft")
            assert (
                draft.startswith("https://wa.me/601128194900?text=")
                and card.locator(".product-name").inner_text() in draft
            )
            assert ("RM800" if i == 4 else "RM100") in draft
            assert ("10 NFC stands" if i == 4 else "Quantity of NFC stands: 1") in draft
            assert "referral" not in draft.lower() and "MBD-A" not in draft
            card.locator("[data-mbd-details]").click()
            p.locator("#mbd-business").fill("Trial Business")
            if i != 4:
                p.locator('[data-product-qty="plus"]').click()
            p.evaluate("window.draft=null")
            p.locator("[data-product-whatsapp]").click()
            configured = p.evaluate("window.draft")
            assert (
                configured.startswith("https://wa.me/601128194900?text=")
                and "Trial Business" in configured
            )
            assert ("Option A" if i == 4 else "Quantity of NFC stands: 2.") in configured
            assert "referral" not in configured.lower() and "MBD-A" not in configured
            if i == 4:
                p.locator('input[name="mbd-food-mode"][value="order"]').check()
                p.locator("#mbd-table-9").fill("https://example.invalid/10")
                p.locator("[data-product-whatsapp]").click()
                assert "Table 10: https://example.invalid/10" in p.evaluate("window.draft")
            p.keyboard.press("Escape")
    print("PASS 25 product details drafts + 5 table ordering drafts without referrals")
    print("PASS 25 product drafts, no message sent", flush=True)
    field.fill("qa@example.invalid")
    button.click()
    assert not sdk and not posts
    check.check()
    p.evaluate("window.fail=true")
    button.click()
    p.get_by_text("Please wait for the security check", exact=False).wait_for(state="attached")
    assert not posts
    p.evaluate("window.fail=false")
    field.press("Enter")
    p.get_by_text("If eligible", exact=False).wait_for(state="attached")
    assert (
        posts == [202]
        and not check.is_checked()
        and field.input_value() == ""
        and button.is_disabled()
    )
    assert len(p.context.pages) == 1 and not errors, errors
    p.unroute("**/*", intercept)
    p.route("https://**/*", lambda r: r.abort())
    p.goto((root / "index.html").as_uri())
    p.locator("[data-mbd-enquire]").first.click()
    assert "Google Review NFC Stand" in p.evaluate("window.draft")
    assert field.is_disabled() and not errors, errors
    print("PASS fallback, consent, challenge, local production POST and disabled file copy")
    return


errors = []
posts = []
sdk = []
proc = subprocess.Popen(
    ["node", "tests/newsletter.test.mjs", "serve"], stdout=subprocess.PIPE, text=True
)
try:
    port = int(proc.stdout.readline())
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"), args=["--no-sandbox"])
        run(browser)
        browser.close()
finally:
    proc.terminate()
    proc.wait()
