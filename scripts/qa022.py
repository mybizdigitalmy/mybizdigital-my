"""Local-only 022 overlay. Produce a protected preview, never target production."""
from pathlib import Path
from base64 import b64encode
from hashlib import sha256
from html import escape, unescape
from xml.etree import ElementTree as ET
import re, json, tempfile, argparse, zipfile

BASE = Path('dist-021c')
OUT = Path('dist-022')
ORIGIN = 'https://mybizdigital.my/'
PIN = '9f490e841f5371a6bf0f113d8cd38480ab70d3cec25f68472f69999ba09b334f'
META = '<meta name="robots" content="noindex,nofollow,noarchive">'
CONFIG = Path('firebase.022.generated.json')

def check(condition, reason):
    if not condition:
        raise ValueError(reason)

def one(s,old,new):
    check(s.count(old)==1,old)
    return s.replace(old,new)

def public(n):
    return n.endswith('.html') and not n.startswith(('apps/','demos/'))

def url(n):
    return ORIGIN+n.removesuffix('index.html')

def amend(n,s):
    # Restrict changes to customer-facing pages. Leave every demo document intact.
    if n=='index.html':
        # Wait for the section to enter view before assigning the multi-MB video.
        s=one(s,'autoplay="" class="hiw-video"', 'class="hiw-video"')
        s=one(s,'    if (!video.src || !media[kind] || !sectionVisible) { video.pause(); return; }',
              """    if (!media[kind] || !sectionVisible) { video.pause(); return; }
    if (video.getAttribute('src')!==media[kind]) {
      video.src=media[kind];
      video.load();
    }
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      video.controls=true;
      return;
    }""")
        s=one(s,"      video.src=media[kind];\n      video.load();\n      visual.classList.add", "      visual.classList.add")
    if n=='privacy-policy.html':
        s=one(s,'How MYBIZ DIGITAL SOLUTIONS handles information you share through our website, business enquiries and customer accounts when launched.',
              'How MYBIZ DIGITAL SOLUTIONS handles website enquiries, orders and newsletter requests.')
        s=one(s,'This site does not maintain a shopping cart.',
            'Google Fonts may receive technical requests when fonts load. Interactive business app demos can save entries in this browser. Use invented details only. Choose “Reset demo” to restore the sample records or clear site data in your browser. This site does not maintain a shopping cart.')
        s=one(s,'Laman ini tidak menyediakan troli beli-belah.',
            'Google Fonts mungkin menerima permintaan teknikal apabila fon dimuatkan. Demo aplikasi perniagaan interaktif boleh menyimpan entri dalam pelayar ini. Gunakan maklumat rekaan sahaja. Pilih “Reset demo” untuk memulihkan rekod contoh atau kosongkan data laman dalam pelayar anda. Laman ini tidak menyediakan troli beli-belah.')
    if n=='order-support.html':
        s=one(s,'Live online payment processing and automated order-history features remain pending launch and verification.',
            'We accept cash, QR payments, DuitNow and bank transfers by arrangement after a WhatsApp quotation. Confirm the amount and payment method with our team. This website does not process payments.')
    if n=='terms-and-conditions.html':
        s=one(s,'Clear terms for MyBizDigital products, customer accounts, demonstrations and custom digital services.',
              'Terms for NFC Smart Stands, WhatsApp enquiries, demonstrations and custom digital services.')
        s=one(s,'<p>The advertised <strong>Food Menu',
            '<p>Google Review, Facebook, Instagram and TikTok NFC stands are advertised at RM100 each. Tap a configured stand with a compatible phone to open the linked review page or profile. The Food Menu stand opens a digital menu or a table-specific ordering link.</p><p>The advertised <strong>Food Menu')
        s=one(s,'<p>Tawaran <strong>Food Menu',
            '<p>Harga promosi bagi setiap stand NFC Google Review, Facebook, Instagram dan TikTok ialah RM100. Sentuh stand yang telah diprogramkan dengan telefon yang serasi untuk membuka halaman ulasan atau profil yang dipautkan. Stand Food Menu membuka menu digital atau pautan pesanan mengikut meja.</p><p>Tawaran <strong>Food Menu')
        s=one(s,'We do not collect payment on this site.', 'We do not collect payment on this site. After a WhatsApp quotation, you can arrange payment by cash, QR code, DuitNow or bank transfer. Confirm the payment method and full amount in writing with us before accepting a quotation.')
        s=one(s,'Kami tidak menerima bayaran di laman ini.', 'Kami tidak menerima bayaran di laman ini. Selepas menerima sebut harga melalui WhatsApp, anda boleh mengatur pembayaran secara tunai, melalui kod QR, DuitNow atau pindahan bank. Sahkan kaedah pembayaran dan jumlah penuh secara bertulis dengan kami sebelum menerima sebut harga.')
        for heading in ('14. Business contact','14. Hubungi perniagaan'):
            s=one(s,heading+'</h3>',heading+'</h3><p>MYBIZ DIGITAL SOLUTIONS · SSM 202603283464 (003903196-T) · WhatsApp +60 11-2819 4900</p>')
    def email(match):
        tag=match.group()
        if 'class="mbd-f-contact-link"' not in tag and not s.startswith('support@mybizdigital.my</a>',match.end()):
            return tag
        return re.sub(r'href="(?:[.]+/)*contact.html" data-mbd-enquiry="general"', 'href="mailto:support@mybizdigital.my"', tag)
    s=re.sub(r'<a [^>]*>',email,s)
    check(re.search('<a [^>]*class="mbd-f-contact-link"[^>]*href="mailto:support@mybizdigital.my"',s),n)
    check(s.count(META)==1 and f'<link rel="canonical" href="{url(n)}">' in s,n)
    title=unescape(re.search('<title>(.*?)</title>',s)[1])
    desc=unescape(re.search('<meta name="description" content="([^"]+)">',s)[1])
    image={'web-development.html':'assets/demos/restaurant-01/thumbnail.webp',
           'business-apps.html':'assets/apps/thumbs/restaurant-orders.webp'}.get(n,'assets/hiw-static-video-poster.jpg')
    og={'title':title,'description':desc,'type':'article' if n.count('/')==2 else 'website',
        'image':ORIGIN+image,'url':url(n),'locale':'en_MY','site_name':'MyBizDigital'}
    tags=[]
    for key,value in og.items():
        match=re.search(f'<meta property="og:{key}" content="([^"]+)"',s)
        if match:
            if key!='image':check(unescape(match[1])==value,(n,key))
            continue
        tags.append(f'<meta property="og:{key}" content="{escape(value)}">')
    tags.append('<meta name="twitter:card" content="summary_large_image">')
    return one(s,'</head>','\n'.join(tags)+'\n</head>')

def fixtures():
    manifest=Path('manifest-021c.json').read_bytes()
    check(sha256(manifest).hexdigest()==PIN,'Unexpected parent manifest')
    pages={}
    for n,h in json.loads(manifest).items():
        file=BASE/n
        data=file.read_bytes()
        check(not file.is_symlink() and sha256(data).hexdigest()==h,n)
        pages[n]=amend(n,data.decode()).encode() if public(n) else data
    # Small navigation compatibility fix after the page-specific menu handlers.
    pages['assets/phase1-site.js']+=Path('scripts/022-menu.js').read_bytes()
    return pages

def search_rehearsal(files):
    # Only used in QA. Never write indexable content into preview output.
    result=files.copy()
    xml=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for n,data in sorted(files.items()):
        if public(n):
            result[n]=one(data.decode(),META,'<meta name="robots" content="index,follow">').encode()
            ET.SubElement(ET.SubElement(xml,'url'),'loc').text=url(n)
    result['sitemap.xml']=ET.tostring(xml,encoding='utf-8',xml_declaration=True)
    result['robots.txt']=f'User-agent: *\nAllow: /\nSitemap: {ORIGIN}sitemap.xml\n'.encode()
    return result

def policy(files):
    def token(body):
        return "'sha256-"+b64encode(sha256(body.encode()).digest()).decode()+"'"
    scripts=set()
    handlers=set()
    for n,data in files.items():
        if n.endswith('.html'):
            s=data.decode().replace('\r\n','\n')
            for attrs,body in re.findall('<script\\b([^>]*)>(.*?)</script>',s,re.I|re.S):
                if 'src=' not in attrs and body.strip() and 'json' not in attrs:
                    scripts.add(token(body))
            handlers.update(re.findall(r'\sonclick="([^"]+)"',s))
    check(handlers=={"document.getElementById('concept-modal').close()"},'Review demo events')
    return '; '.join([
        "default-src 'none'", "base-uri 'none'", "object-src 'none'", "frame-ancestors 'none'",
        "form-action 'none'", "img-src 'self' data: blob:", "media-src 'self'",
        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
        "font-src 'self' https://fonts.gstatic.com", "connect-src 'self'",
        "frame-src https://challenges.cloudflare.com",
        "script-src 'self' https://challenges.cloudflare.com "+' '.join(sorted(scripts)),
        "script-src-attr 'unsafe-hashes' "+token(next(iter(handlers)))])
    
def hosting(files):
    conf=json.loads(Path('firebase.021c.json').read_text())
    h=conf['hosting']
    check(h['target']=='staging-site' and h['predeploy']==['node scripts/block-020a-deploy.mjs']
          and h['rewrites']==[{'source':'/api/newsletter','run':{'serviceId':'mbd-newsletter-020f','region':'asia-southeast1'}}], 'Hosting guard')
    h['public']=OUT.name
    headers=h['headers'][0]['headers']
    headers.extend([{'key':'X-Frame-Options','value':'DENY'},{'key':'Content-Security-Policy','value':policy(files)}])
    check(any(v['key']=='X-Robots-Tag' and 'noindex' in v['value'] for v in headers),'Preview indexing')
    return conf

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--zip',type=Path)
    args=parser.parse_args()
    files=fixtures()
    config=hosting(files)
    check(not OUT.exists() and not OUT.is_symlink(),'Use a clean checkout for dist-022')
    if args.zip:
        check(args.zip.suffix=='.zip' and not args.zip.resolve().is_relative_to(OUT.resolve()),'Keep archive outside site')
    with tempfile.TemporaryDirectory(dir='.') as temp:
        d=Path(temp)/'preview'
        for n,data in files.items():
            (d/n).parent.mkdir(exist_ok=True,parents=True)
            (d/n).write_bytes(data)
        d.rename(OUT)
    CONFIG.write_text(json.dumps(config,indent=2)+'\n')
    Path('manifest-022.json').write_text(json.dumps({k:sha256(v).hexdigest() for k,v in files.items()},indent=2)+'\n')
    if args.zip:
        with zipfile.ZipFile(args.zip,'x',zipfile.ZIP_DEFLATED) as z:
            for n,data in files.items():
                z.writestr(n,data)
    print('Local QA preview only. No deployment.')
