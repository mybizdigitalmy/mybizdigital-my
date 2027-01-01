"""Run after scripts/build-021.mjs, from the repository root."""
import json, re, shutil, html
from pathlib import Path
from html.parser import HTMLParser
from hashlib import sha256
src=Path(__file__).resolve().parent
out=Path('dist-021a')
site=out/'site'
if out.exists(): raise SystemExit('Use a fresh dist-021a output directory.')
baseline=Path('dist-021')
manifest=json.loads(Path('manifest-021.json').read_text())
for name,digest in manifest.items():
    f=baseline/name
    assert f.is_file() and not f.is_symlink() and sha256(f.read_bytes()).hexdigest()==digest
    (site/name).parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(f,site/name)

class Schema(HTMLParser):
    def __init__(self):
        super().__init__()
        self.fields=[]
        self.label=None
        self.option=None
    def handle_starttag(self,t,a):
        if t=='label': self.label=''
        if t=='option': self.option=''
        if t not in ('input','select','textarea'):return
        a=dict(a)
        kind=a.get('type',t)
        if kind=='file':return
        field=dict(type=kind,required='required' in a,limit=int(a.get('maxlength',400)))
        if t=='select':field['options']=[]
        self.fields.append(field)
    def handle_data(self,v):
        if self.option is not None:self.option+=v
        elif self.label is not None:self.label+=v
    def handle_endtag(self,t):
        if t=='option':
            if self.option.strip() and not self.option.startswith('Select'):self.fields[-1]['options'].append(self.option.strip())
            self.option=None
        if t=='label':
            if self.label.strip()!='Upload your resume (CV)':self.fields[-1]['label']=self.label.strip()
            self.label=None

def replace(s,a,b):
    if s.count(a)!=1:raise ValueError(a)
    return s.replace(a,b)
forms={}
for role,count in [('general',11),('field-sales',16),('web-developer',16),('saas-developer',23),('affiliate',29)]:
    aff=role=='affiliate'
    path=site/('affiliate/apply.html' if aff else 'careers/'+role+'/index.html')
    s=path.read_text()
    parser=Schema()
    parser.feed(s.split('<form ',1)[1].split('</form>',1)[0])
    fields=parser.fields
    assert len(fields)==count and all(f['label'] for f in fields),(role,len(fields))
    assert fields[1]['type']=='email' and fields[2]['type']=='tel'
    forms[role]=fields
    for field in fields:
        if field['label'] in ('City and state','Country','City','Languages spoken','Preferred sales territory','Availability for field visits'):
            field['picker']=True
    s=replace(s,'</head>','<link rel="stylesheet" href="/assets/apply.css">\n</head>')
    # Keep the original controls in their original order for the 021A API.
    s=replace(s,'<form ','<form data-labels="'+html.escape(json.dumps([f['label'] for f in fields],ensure_ascii=False))+'" ')
    s=re.sub(r'<a (?=[^>]*href="[^"]*(?:terms|privacy)[^"]*")', '<a target="_blank" rel="noopener noreferrer" ',s)

    s=replace(s,'Check application →','Submit application →')
    s=replace(s,'<form ','<form data-role="'+role+'" method="post" ')
    s=re.sub('<p class="notice"><strong>Local preview only.*?</p>',
        '<p class="notice" data-notice>Applications require a connection to the application service.</p>',s)
    s=s.replace('Stays on this device','Private upload').replace('Enable JavaScript to check the preview.','Enable JavaScript to submit.').replace('Enable JavaScript to check the form locally.','Enable JavaScript to submit.')
    s=s.replace('Affiliate application preview','Affiliate application').replace('Preview the application requirements for MyBizDigital affiliates.','Apply to the MyBizDigital affiliate program.')
    s=replace(s,'src="application.js"' if aff else 'src="../preview.js"','src="/assets/intake.js"></script><script defer src="/'+('affiliate' if aff else 'careers')+'/application.js"')
    prefix='<script src="/assets/choices.js" defer></script>\n<script src="/assets/apply.js" defer></script>'
    s=replace(s,'<script defer src="/assets/intake.js">',prefix+'<script defer src="/assets/intake.js">')
    path.write_text(s)
(out/'fields.json').write_text(json.dumps(forms,ensure_ascii=False,indent=2))
for aff in (True,False):
    folder=site/('affiliate' if aff else 'careers')
    path=folder/('application.js' if aff else 'preview.js')
    js=path.read_text()
    if aff:
        js=js[:js.index("    status.textContent = first ?")]+"""    if(first){status.textContent='Check the highlighted fields.';first.focus();return;}
"""
    else:
        js=js[:js.index("    status.textContent = 'All required")]
        path.unlink()
    js+= """    window.submitApplication(form);
  });
  window.connectApplication(form);
})();
"""
    (folder/'application.js').write_text(js)
for name in ('index','terms'):
    p=site/('affiliate/'+name+'.html')
    s=p.read_text().replace('Affiliate Program · Preview','Affiliate Program')
    s=re.sub('<section class="trial" id="referral">.*?</section>','<section class="trial" id="referral"><h2>How your referral works</h2><p>Once approved, share your personal link. Your code appears in the customer’s WhatsApp draft. Credit begins with the first verified enquiry.</p></section>',s,flags=re.S)
    s=s.replace('Preview the application before the program opens.','Submit your application for review.').replace('Preview only. The program has not launched. No commissions are being recorded or paid.','Applications are reviewed manually. Applying does not guarantee approval or payment.')
    s=s.replace('When registration opens, MYBIZ','MYBIZ').replace('Apabila pendaftaran dibuka, MYBIZ','MYBIZ').replace('Once approved, you’ll receive a personal link and code at your registered email address.','Once approved, contact us with your application reference for your personal link and code.')
    p.write_text(s)
for asset in ('intake.js','choices.js','apply.js','apply.css'):
    shutil.copyfile(src/asset,site/'assets'/asset)
shop=(site/'assets/phase1-site.js').read_text()
shop=replace(shop,'  const openWhatsApp =', (src/'referral.js').read_text()+'\n  const openWhatsApp =')
shop=replace(shop,'openWhatsApp(messageFor(product))','openWhatsApp(withReferral(messageFor(product)))')
shop=replace(shop,'const message = messageFor(active, true);','const message = withReferral(messageFor(active, true));')
(site/'affiliate/shop-preview.js').unlink()
(site/'affiliate/shop.js').write_text(shop)
p=site/'index.html'
s=replace(p.read_text(),'affiliate/shop-preview.js','affiliate/shop.js')
marker='<span class="mbd-example-label">Example</span>'
assert s.count(marker)==60
s=s.replace(marker,'<span class="mbd-marquee-stars" role="img" aria-label="Five stars, illustrative">★★★★★</span>')
s=replace(s,'digital menus.</p>\n  </div>\n  <div class="mbd-marquee-window"',
    'digital menus.<br><small style="font-size:13px;color:#545b65">Illustrative feedback and ratings for preview.</small></p>\n  </div>\n  <div class="mbd-marquee-window"')
p.write_text(s)
for p in site.rglob('*.html'):
    s=p.read_text()
    assert 'noindex' in s and not re.search(r'\b(7|seven)[ -]years?\b|\b(7|tujuh) tahun\b|Check application|Local preview only|sample application',s,re.I),p
for file in ('index','terms-and-conditions','product-support','order-support'):
    assert re.search('5-year|five-year',(site/(file+'.html')).read_text(),re.I)
for f in ('service.py','store.py','resume.py','owner.py','local.py','mail.py','README.md'):
    shutil.copyfile(src/f,out/f)
print('Built 5 forms, 52 routes, 5-year warranty checks passed.')
