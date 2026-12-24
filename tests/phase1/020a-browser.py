"""Run against the loopback emulators, with Python Playwright and Chromium."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
site="http://127.0.0.1:5020"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.environ.get("CHROMIUM","/usr/bin/chromium"),args=["--no-sandbox"])
    page = browser.new_page(reduced_motion="reduce")
    page.route("**/*",lambda route: route.continue_() if route.request.url.startswith(site+"/") else route.abort())
    calls, errors=[], []
    page.on("request",lambda req: calls.append(req.url) if req.method=="POST" else None)
    page.on("pageerror",lambda e: errors.append(str(e)))
    page.set_default_timeout(12000)
    for width in [390,1440]:
        page.set_viewport_size({"width":width,"height":860})
        page.goto(site+("/blog/google-review-link/" if width==1440 else "/"))
        box=page.locator(".mbd-f-subscribe-box")
        email=box.locator("input")
        submit=box.locator("button")
        status=page.locator("#newsletter-status")
        consent=page.locator(".mbd-phase1-newsletter-consent input")
        assert "simulation" in status.inner_text()
        assert not consent.is_checked()
        assert page.locator(".mbd-phase1-newsletter-consent a").evaluate("a=>a.href")==site+"/privacy-policy.html"
        count=len(calls)
        email.fill("demo@example.org")
        submit.click()
        email.fill(f"test{width}@example.invalid")
        submit.click()
        assert len(calls)==count
        consent.check()
        submit.click()
        page.get_by_text("Simulation accepted.",exact=False).wait_for()
        assert not consent.is_checked() and email.input_value()==""
        assert len(calls)==count+1 and calls[-1]==site+"/api/newsletter"
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        print(width,"PASS inline consent, mock confirmation, reset, layout")
    assert not errors,errors
    browser.close()
