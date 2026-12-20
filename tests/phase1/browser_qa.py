"""Optional offline check with Python Playwright and Chromium, after build-phase1.mjs."""
from pathlib import Path
import os
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "dist"
ORIGIN = "http://127.0.0.1:8765"
WIDTHS = (320, 390, 600, 768, 1024, 1363, 1440)


def local_only(route):
    request = route.request
    if request.method == "GET" and request.url.startswith(ORIGIN + "/"):
        path = (DIST / urlsplit(request.url).path.lstrip("/")).resolve()
        if path.is_relative_to(DIST) and path.is_file():
            route.fulfill(path=path)
            return
        route.fulfill(status=404)
    else:
        route.abort()


def typography_checks(page, width):
    expected_hero = min(55.74, max(38, width * .0409))
    expected_section = min(38.72, max(33, width * .028404))
    metrics = page.evaluate("""() => {
        const pick = e => {
            const s = getComputedStyle(e);
            return [parseFloat(s.fontSize), s.fontWeight, s.fontFamily, parseFloat(s.lineHeight)];
        };
        return {
          hero: pick(document.querySelector('h1')),
          footer: pick(document.querySelector('#mbd-site-footer .mbd-f-title')),
          optical: getComputedStyle(document.documentElement).fontOpticalSizing,
          render: getComputedStyle(document.documentElement).textRendering,
          card: document.querySelector('#products .product-name') ?
            pick(document.querySelector('#products .product-name')) : null
        };
    }""")
    for key, expected, ratio in (("hero", expected_hero, 1.05), ("footer", expected_section, 1.04)):
        size, weight, family, leading = metrics[key]
        assert abs(size - expected) < .1, (key, width, metrics)
        assert abs(leading - size * ratio) < .2, (key, width, metrics)
        assert weight == "700" and "Inter" in family, (key, metrics)
    assert metrics["optical"] == "auto"
    assert metrics["render"].lower() == "optimizelegibility"
    if metrics["card"]:
        assert metrics["card"][:2] == [15, "600"] and metrics["card"][3] == 20, metrics
    # Offline QA deliberately blocks remote fonts. Font-family CSS alone
    # cannot establish the actual rendered face. Verify font loading online separately.


def page_checks(page, paths, width):
    for path in paths:
        page.goto(ORIGIN + "/" + path)
        overflow, missing_alt, duplicate_id = page.evaluate("""() => [
            document.documentElement.scrollWidth - innerWidth,
            document.querySelectorAll('img:not([alt])').length,
            Array.from(document.querySelectorAll('[id]')).some(el=>document.getElementById(el.id)!==el)
        ]""")
        assert not missing_alt and not duplicate_id, (path, width)
        if path.startswith("apps/") and 761 <= width <= 1023:
            assert page.locator(".app-kpis").evaluate("e=>getComputedStyle(e).gridTemplateColumns.split(' ').length===2")
            assert page.locator(".app-kpi strong").evaluate_all("els=>els.every(e=>e.scrollWidth <= e.clientWidth)")
        if overflow > 0:
            print("Horizontal overflow (px)", path, width, overflow)
            assert overflow <= 0, (path, width)
        if "/" not in path:
            assert page.locator("h1").count() == 1, path
            typography_checks(page, width)
            icons = page.locator("#mbd-site-footer .mbd-f-socials a")
            assert icons.count() == 5
            tiktok = page.get_by_role("link", name="MyBizDigital on TikTok")
            assert tiktok.is_visible() and tiktok.get_attribute("href") == "https://www.tiktok.com/@mybizdigital1"
            assert icons.evaluate_all("els=>els.every(e=>e.offsetTop===els[0].offsetTop && e.getBoundingClientRect().right<=innerWidth)"), path
            assert page.locator(".mbd-f-subscribe-box input:disabled").count() == 1
            assert page.locator(".mbd-f-subscribe-box button:disabled").count() == 1
            assert page.locator("#newsletter-status").inner_text().endswith("unavailable.")
            for anchor in ("shipping-delivery","returns-refunds","warranty-policy"):
                assert page.locator('a[href="terms-and-conditions.html#'+anchor+'"]').count()==1
            if path == "terms-and-conditions.html":
                for anchor in ("shipping-delivery","returns-refunds","warranty-policy","penghantaran","pemulangan-bayaran-balik","waranti"):
                    assert page.locator("#"+anchor).count()==1


def read_draft(page):
    draft = page.evaluate("window.opened.pop()")
    assert draft.startswith("https://wa.me/601128194900?text=")
    return parse_qs(urlsplit(draft).query)["text"][0]


def gallery_checks(page):
    cards = page.locator("#products [data-product-card]")
    assert cards.count() == 5
    for card in cards.all():
        assert card.evaluate("""card => {
            const media = card.querySelector('[data-product-media]');
            return [card, media, ...media.querySelectorAll('button, svg, img')].every(
                el => getComputedStyle(el).webkitTapHighlightColor === 'rgba(0, 0, 0, 0)'
            ) && getComputedStyle(media).userSelect === 'none'
              && getComputedStyle(card.querySelector('.product-name')).userSelect !== 'none';
        }""")
        next_button = card.locator("[data-gallery-next]")
        previous = card.locator("[data-gallery-prev]")
        next_button.dblclick()
        assert card.get_attribute("data-current-view") == "2"
        assert page.evaluate("getSelection().isCollapsed")
        previous.click()
        assert card.get_attribute("data-current-view") == "1"
        previous.press("Enter")
        assert card.get_attribute("data-current-view") == "0"
        assert previous.evaluate("el => el.matches(':focus-visible') && getComputedStyle(el).outlineStyle !== 'none'")


def product_checks(page):
    details = page.locator("[data-mbd-phase1-details]")
    assert details.count() == 5
    for i in range(5):
        trigger = details.nth(i)
        trigger.press("Enter")
        modal = page.locator(".mbd-commerce-dialog")
        assert modal.is_visible()
        assert modal.locator(".mbd-price-row strong").inner_text() == ("RM800" if i == 4 else "RM100")
        assert modal.locator(".mbd-price-row del").inner_text() == ("RM1,111" if i == 4 else "RM111")
        assert modal.evaluate("e=>e.scrollWidth<=e.clientWidth")
        page.keyboard.press("Shift+Tab")
        assert modal.evaluate("e=>e.contains(document.activeElement)")
        target = modal.locator("[data-phase1-whatsapp]")
        link = "https://example.com/menu?a=1&b=2"
        page.locator("#mbd-url").fill(link)
        target.click()
        message = read_draft(page)
        assert link in message
        if i == 4:
            assert "Option A" in message
            page.locator('[value="order"]').check()
            for j in range(10):
                page.locator(f"#mbd-table-{j}").fill(f"https://example.com/t{j}")
            target.click()
            message = read_draft(page)
            assert "Option B" in message and "Table 10: https://example.com/t9" in message
        page.keyboard.press("Escape")
        assert trigger.evaluate("e=>document.activeElement===e")


def mock_newsletter(page):
    # Inject only into this test document. There is no real endpoint or credential.
    source = (ROOT / "scripts/phase1-newsletter.mjs").read_text(encoding="utf8")
    page.evaluate("()=>{" + source.replace("export function", "function") + """
        window.reqs=[];
        prepareNewsletter(document.querySelector('.mbd-f-newsletter'), request =>
          new Promise(resolve=>{window.reqs.push(request);window.finish=resolve;}));
    }""")
    email = page.locator(".mbd-f-subscribe-box input")
    button = page.locator(".mbd-f-subscribe-box button")
    check = page.locator(".mbd-phase1-newsletter-consent input")
    status = page.locator("#newsletter-status")
    assert not check.is_checked()
    email.fill("invalid")
    button.click()
    email.fill("test@example.invalid")
    button.click()
    assert page.evaluate("reqs.length") == 0
    check.check()
    email.press("Enter")
    assert button.is_disabled()
    page.evaluate("finish({status:'rejected'})")
    assert "could not" in status.inner_text()
    button.click()
    page.evaluate("finish({status:'accepted'})")
    assert "Almost there!" in status.inner_text()
    assert not check.is_checked() and email.input_value() == ""
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    assert page.evaluate("reqs.length === 2 && opened.length === 0")


if __name__ == "__main__":
    routes = sorted(p.relative_to(DIST).as_posix() for p in DIST.rglob("*.html"))
    assert len(routes) == 40
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        tab = browser.new_page(reduced_motion="reduce", service_workers="block")
        tab.route("**/*", local_only)
        errors = []
        tab.on("pageerror", lambda error: errors.append(str(error)))
        tab.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        tab.add_init_script("window.opened=[];window.open=u=>{window.opened.push(u);return null}")
        tab.set_default_timeout(5000)
        for width in WIDTHS:
            tab.set_viewport_size({"width": width, "height": 900})
            page_checks(tab, routes, width)
            tab.goto(ORIGIN + "/index.html?newsletter=confirmed")
            assert tab.locator("#newsletter-status").inner_text().endswith("unavailable.")
            if os.getenv("MBD_QA_SCREENSHOTS"):
                target = Path(os.environ["MBD_QA_SCREENSHOTS"])
                target.mkdir(parents=True, exist_ok=True)
                tab.screenshot(path=str(target / f"home-{width}.png"), full_page=True, animations="disabled")
            gallery_checks(tab)
            product_checks(tab)
            mock_newsletter(tab)
            assert not errors, errors
            print(width, "checked", len(routes), "routes, product drafts and mock double opt-in", flush=True)
        browser.close()
