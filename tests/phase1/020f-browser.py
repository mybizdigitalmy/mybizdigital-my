"""Chromium against the built website and real HTTP adapter, all network isolated."""
from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urlsplit
from http.client import HTTPConnection
import os, subprocess, json
root=Path('dist-020f').resolve()
origin='https://mybizdigital-staging.web.app'
invite='#test-020f='+'d'*64
sdk='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'
fixture="""
import {fixture} from './tests/phase1/020f.test.mjs';
const f=await fixture({after:()=>{}});
console.log(f.url);
"""
def handle(route):
    req=route.request
    if req.url==sdk:
        scripts.append(1)
        return route.fulfill(content_type='application/javascript',body="""
        window.turnstile={render:(slot,opts)=>{
          if(opts.action!=='newsletter'||opts.sitekey!=='0x4AAAAAAHAzKi8Xiw1_m8aq')throw Error();
          if(!window.failedOnce){window.failedOnce=true;opts['error-callback']('test')}
          else opts.callback('fixture-token');
          return 1;
        },remove:()=>{}};
        """)
    if not req.url.startswith(origin+'/'):return route.abort()
    if req.url==origin+'/api/newsletter':
        assert req.method=='POST' and req.headers['origin']==origin
        assert json.loads(req.post_data)==dict(email='qa+test@example.invalid',consent=True)
        h={k:v for k,v in req.headers.items() if k in ('content-type','origin','x-turnstile-token','x-mbd-test')}
        conn=HTTPConnection('127.0.0.1',api.port,timeout=6)
        conn.request('POST',api.path,req.post_data,h)
        response=conn.getresponse()
        calls.append(response.status)
        result=route.fulfill(status=response.status,content_type='application/json',body=response.read())
        conn.close()
        return result
    path=(root/urlsplit(req.url).path.lstrip('/')).resolve()
    if path.is_dir():path=path/'index.html'
    if not path.is_relative_to(root) or not path.is_file():return route.abort()
    if path.suffix=='.mjs':return route.fulfill(path=path,content_type='application/javascript')
    return route.fulfill(path=path)
with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),args=['--no-sandbox'])
    for width,route in [(360,'/'),(768,'/blog/google-review-link/'),(1440,'/careers/')]:
        proc=subprocess.Popen(['node','--input-type=module','-e',fixture],stdout=subprocess.PIPE,text=True)
        try:
            api=urlsplit(proc.stdout.readline().strip())
            assert api.hostname=='127.0.0.1'
            calls,scripts,errors=[],[],[]
            p=b.new_page(viewport={'width':width,'height':900},reduced_motion='reduce',service_workers='block')
            p.set_default_timeout(5000)
            p.route('**/*',handle)
            p.on('pageerror',lambda err:errors.append(str(err)))
            p.goto(origin+route)
            box=p.locator('.mbd-f-subscribe-box')
            submit=box.locator('button')
            assert submit.is_disabled() and not scripts
            p.goto(origin+route+'?qa'+invite)
            assert '#' not in p.url and submit.is_enabled()
            consent=p.locator('.mbd-phase1-newsletter-consent input')
            assert not consent.is_checked()
            assert p.locator('.mbd-phase1-newsletter-consent a').evaluate('a=>a.href')==origin+'/privacy-policy.html'
            mail=box.locator('input')
            mail.fill('bad')
            submit.click()
            mail.fill('qa+test@example.invalid')
            submit.click()
            assert not calls and not scripts
            consent.check()
            submit.click()
            p.get_by_text('Security check failed.',exact=False).wait_for()
            assert not calls and submit.is_enabled()
            mail.press('Enter')
            p.get_by_text('Almost there!',exact=False).wait_for()
            assert calls==[202] and len(scripts)==1 and submit.is_disabled()
            assert not consent.is_checked() and not mail.input_value()
            assert len(p.context.pages)==1 and p.url==origin+route+'?qa'
            for sel in [box,submit,p.locator('#newsletter-status'),p.locator('.mbd-phase1-newsletter-consent')]:
                bounds=sel.bounding_box()
                assert bounds and bounds['x']>=-1 and bounds['x']+bounds['width']<=width+1,bounds
            assert not errors,errors
            if os.environ.get('QA_CAPTURE'):
                p.locator('.mbd-f-newsletter').first.screenshot(path='/tmp/footer'+str(width)+'.png')
            print('PASS',width,route,'gating, consent, challenge recovery, HTTP 202, inline status and layout')
            p.close()
        finally:
            proc.terminate()
            proc.wait()
    b.close()
