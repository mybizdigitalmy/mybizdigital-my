"""Offline test. All HTTPS requests intercepted, including the simulated site and widget library."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    ctx=browser.new_context(permissions=['clipboard-read','clipboard-write'])
    def fake(route):
        url=route.request.url
        if url=='https://mybizdigital-staging.web.app/' or url=='https://example.invalid/':
            return route.fulfill(content_type='text/html',body='<html><body>fixture</body></html>')
        if url=='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit':
            return route.fulfill(content_type='text/javascript',body="""
              window.turnstile={ready:fn=>fn(),render:(e,o)=>{
              if(o.action==='newsletter' && o.sitekey==='0x4AAAAAAHAzKi8Xiw1_m8aq')o.callback('mock-proof');
              window.expire=o['expired-callback'];return 1},remove:()=>{}}
            """)
        return route.abort()
    ctx.route('https://**/*',fake)
    page=ctx.new_page()
    page.goto(Path('Turnstile-020E.html').resolve().as_uri())
    href=page.locator('#tool').get_attribute('href')
    assert href.startswith('javascript:')
    for origin in ('https://example.invalid/','https://mybizdigital-staging.web.app/'):
        page.goto(origin)
        page.evaluate('url=>{location.href=url}',href)
        if 'invalid' in origin:
            assert page.locator('dialog').count()==0
            continue
        page.get_by_text('Copy proof',exact=True).click(timeout=4000)
        page.get_by_text('Copied.',exact=False).wait_for(timeout=4000)
        assert page.evaluate('navigator.clipboard.readText()')=='mock-proof'
        page.evaluate('window.expire()')
        assert page.get_by_text('Copy proof',exact=True).is_disabled()
        page.get_by_text('Close',exact=True).click()
    browser.close()
print('PASS: origin gate, staging widget, copy, expiry, close')
