from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urlsplit
from http.client import HTTPConnection
import os, subprocess, json
origin='https://mybizdigital-staging.web.app'
sdk='https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit'
invite='#qa-020f6='+'d'*64
fixture="""
const app=require('./qa.cjs')
import('../phase020d/functions/newsletter-guards.mjs').then(({verifyProof})=>{
const env={K_SERVICE:'mbd-newsletter-020f',K_REVISION:'mbd-newsletter-020f-00001',GCLOUD_PROJECT:'mybizdigital-staging',MBD_MODE:'qa-only',MBD_END:Date.now()+600000,MBD_STAGING_TURNSTILE_KEY:'mock',MBD_SHA:require('node:crypto').createHash('sha256').update('d'.repeat(64)).digest('hex')}
const f=app(env,verifyProof,async(url,o)=>{
 if(url!=='https://challenges.cloudflare.com/turnstile/v0/siteverify'||o.body.get('response')!=='fixture-proof')throw Error()
 return {status:200,json:async()=>({success:true,action:'newsletter',hostname:'mybizdigital-staging.web.app'})}
})
f.listen(0,'127.0.0.1',()=>console.log(f.address().port))
})
"""
def handle(route):
 req=route.request
 if req.url==sdk:
  scripts.append(1)
  return route.fulfill(content_type='application/javascript',body="""window.turnstile={render:(s,o)=>{if(!window.try1){window.try1=true;o['error-callback']()}else o.callback('fixture-proof');return 1},remove:()=>{}}""")
 if not req.url.startswith(origin+'/'):return route.abort()
 if req.url==origin+'/api/newsletter':
  h={k:v for k,v in req.headers.items() if k in ('content-type','origin','x-turnstile-token','x-mbd-test')}
  conn=HTTPConnection('127.0.0.1',port,timeout=5)
  conn.request('POST','/api/newsletter',req.post_data,h)
  r=conn.getresponse()
  calls.append(r.status)
  body=r.read()
  conn.close()
  return route.fulfill(status=r.status,content_type='application/json',body=body)
 path=(root/urlsplit(req.url).path.lstrip('/')).resolve()
 if path.is_dir(): path=path/'index.html'
 if path.name=='qa-020f6.js':return route.fulfill(path=Path('client.js').resolve(),content_type='application/javascript')
 if not path.is_relative_to(root) or not path.is_file():return route.abort()
 if path.suffix=='.html':
  html=path.read_text().replace('<script type="module" src="/assets/website-020f.mjs"></script>','').replace('</body>','<script type="module" src="/assets/qa-020f6.js"></script></body>')
  return route.fulfill(content_type='text/html',body=html)
 return route.fulfill(path=path)
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM','/tmp/chromium'),args=['--no-sandbox'])
 for folder,page,width in [('baseline6/dist','/',360),('baseline6/dist','/contact.html',768),('baseline6/dist','/',1440),('phase020f/dist-020f','/careers/',360),('phase020f/dist-020f','/blog/google-review-link/',768),('phase020f/dist-020f','/',1440)]:
  root=Path('..',folder).resolve()
  proc=subprocess.Popen(['node','-e',fixture],stdout=subprocess.PIPE,text=True)
  try:
   port=int(proc.stdout.readline())
   p=b.new_page(viewport={'width':width,'height':900},reduced_motion='reduce',service_workers='block')
   p.set_default_timeout(6000)
   calls,scripts,errors=[],[],[]
   p.on('pageerror',lambda e:errors.append(str(e)))
   p.route('**/*',handle)
   p.goto(origin+page)
   box=p.locator('.mbd-f-subscribe-box')
   submit=box.locator('button')
   assert submit.is_disabled() and not scripts
   links=lambda:p.locator('a[href^="https://wa.me/"]').evaluate_all('els=>els.map(e=>e.href)')
   before=links()
   assert before and all(x.startswith('https://wa.me/601128194900?text=') for x in before)
   p.goto(origin+page+'?qa'+invite)
   assert '#' not in p.url and submit.is_enabled(),errors
   consent=p.locator('.mbd-phase1-newsletter-consent input')
   mail=box.locator('input')
   assert mail.input_value()=='qa@example.invalid' and not mail.is_editable()
   assert not consent.is_checked() and p.locator('.mbd-phase1-newsletter-consent a').evaluate('a=>a.href')==origin+'/privacy-policy.html'
   submit.click()
   assert not calls and not scripts
   consent.check()
   submit.click()
   p.get_by_text('Security check failed.',exact=False).wait_for()
   assert not calls and submit.is_enabled()
   mail.press('Enter')
   p.get_by_text('Signup check passed.',exact=False).wait_for()
   assert calls==[200] and len(scripts)==1 and submit.is_disabled() and not consent.is_checked()
   assert links()==before and len(p.context.pages)==1 and not errors,errors
   for sel in [box,submit,p.locator('#newsletter-status'),consent]:
    bounds=sel.bounding_box()
    assert bounds and bounds['x']>=-1 and bounds['x']+bounds['width']<=width+1,bounds
   print('PASS',folder,width,page)
   p.close()
  finally:
   proc.terminate()
   proc.wait()
 b.close()
