"""Production newsletter candidate. The review output is intentionally blocked from release."""
from pathlib import Path
import json, re, tempfile
from hashlib import sha256
import qa022 as parent
from qa022 import check, one, public, ORIGIN, url, ET, search_rehearsal

BASE=Path('dist-022')
OUT=Path('dist-023')
CONFIG=Path('firebase.023.generated.json')
PIN='f6ce3352821acdaf37c11670b78c7d73022793467d113061371ab6c37a418ff8'

def client(original):
    # Reuse the hash-checked UI and challenge handler. No invitations or local simulations.
    helper=original[original.index('function prepareNewsletter'):original.index('// Assembled with')]
    helper=one(helper,'Staging test only.','Supervised test only.')
    helper=one(helper,'Check your email to complete sign-up after you request updates.',
               'Confirm by email to subscribe. We use Cloudflare Turnstile to prevent spam.')
    helper=one(helper,'Check the test logs before retrying.', 'Please contact the test operator.')
    return ("(()=>{'use strict';\nconst preview={action:'newsletter'};\n"+helper+"""
async function activate(){
  if(location.origin!=='https://mybizdigital.my'||window.top!==window)return;
  const footer=document.querySelector('#mbd-site-footer');
  if(!footer||footer.querySelector('[data-mbd-newsletter-ready]'))return;
  const route='/api/newsletter';
  const options={mode:'same-origin',credentials:'omit',cache:'no-store',redirect:'error',referrerPolicy:'no-referrer'};
  const response=await fetch(route,{...options,signal:AbortSignal.timeout(12000)});
  if(response.status!==200)return;
  const config=await response.json();
  if(config.status!=='newsletter-023'||typeof config.supervised!=='boolean'||
     !/^0x[a-zA-Z0-9_-]{18,64}$/.test(config.sitekey))return;
  preview.sitekey=config.sitekey;
  const note=footer.querySelector('#newsletter-status'),slot=document.createElement('div');
  note.after(slot);
  footer.querySelector('.mbd-f-subscribe-box button').removeAttribute('title');
  prepareNewsletter(footer,async payload=>{
    note.textContent='Complete the security check below.';
    let token;
    try {token=await challenge(slot);} catch {return {status:'challenge'};}
    note.textContent='Requesting confirmation…';
    const result=await fetch(route,{...options,method:'POST',signal:AbortSignal.timeout(26000),
      headers:{'Content-Type':'application/json','X-Turnstile-Token':token},body:JSON.stringify(payload)});
    if(result.status!==202 || (await result.json()).status!=='accepted') throw Error();
    return {status:'accepted'};
  },false,config.supervised);
}
activate().catch(()=>{});
})();
""").encode()

def policies(n,s):
    if n=='privacy-policy.html':
        s=one(s,'We use technical data and coded records of consent requests to prevent abuse.',
            'Google Cloud processes the request. To limit abuse we store coded identifiers, request times and the version of the consent notice. These records are marked for expiry within 24 hours. Deletion may take longer. They do not establish a confirmed subscription.')
        s=one(s,'Kami menggunakan data teknikal dan rekod permintaan persetujuan berkod untuk mencegah penyalahgunaan.',
            'Google Cloud memproses permintaan tersebut. Untuk mencegah penyalahgunaan, kami menyimpan pengecam berkod, masa permintaan dan versi notis persetujuan. Rekod ini ditandakan untuk luput dalam tempoh 24 jam. Pemadaman mungkin mengambil masa lebih lama. Rekod ini tidak membuktikan bahawa langganan telah disahkan.')
        s=one(s,'Enquiries do not subscribe you.', 'You can also email support@mybizdigital.my to stop marketing. We may keep a record of your opt-out to prevent further marketing. Enquiries do not subscribe you.')
        s=one(s,'Pertanyaan tidak mendaftarkan anda sebagai pelanggan surat berita.', 'Anda juga boleh menghantar e-mel kepada support@mybizdigital.my untuk menghentikan pemasaran. Kami mungkin menyimpan rekod pilihan ini bagi mengelakkan pemasaran selanjutnya. Pertanyaan tidak mendaftarkan anda sebagai pelanggan surat berita.')
        s=one(s,'Our providers for hosting, messaging, email and newsletter services','Our providers for hosting, security, messaging, email and newsletter services')
        s=one(s,'Penyedia pengehosan, pemesejan, e-mel dan surat berita kami','Penyedia pengehosan, keselamatan, pemesejan, e-mel dan surat berita kami')
    if n=='terms-and-conditions.html':
        s=one(s,'No fixed shipping charge', 'We will include the processing and delivery estimates in your written quotation, including for preorders and international shipments. No fixed shipping charge')
        s=one(s,'Laman ini tidak menawarkan kadar penghantaran tetap','Kami akan menyatakan anggaran masa pemprosesan dan penghantaran dalam sebut harga bertulis anda, termasuk bagi prapesanan dan penghantaran antarabangsa. Laman ini tidak menawarkan kadar penghantaran tetap')
        s=one(s,'Any additional change-of-mind return arrangements, refund procedure and timing must be confirmed before accepting an order.', 'Before you accept a quotation, we will confirm any change-of-mind arrangements in writing. If a refund is due, we will confirm the amount, method and expected timing in writing, subject to applicable law.')
        s=one(s,'Sebarang aturan tambahan bagi pemulangan kerana berubah fikiran, prosedur dan tempoh bayaran balik hendaklah disahkan sebelum pesanan diterima.', 'Sebelum anda menerima sebut harga, kami akan mengesahkan secara bertulis sebarang aturan pemulangan kerana berubah fikiran. Jika anda berhak menerima bayaran balik, kami akan mengesahkan jumlah, kaedah dan anggaran tempohnya secara bertulis, tertakluk pada undang-undang yang terpakai.')
    if n=='order-support.html':
        s=one(s,'Report damaged, defective or incorrect items with supporting photographs.', 'Report damaged, defective or incorrect items with your order reference. Include photographs if available.')
        s=one(s,'Report the issue promptly with your order reference and clear photographs of the stand, outer packaging and shipping label.', 'Report the issue promptly with your order reference. If possible, include clear photographs of the stand and packaging. Cover personal details on the shipping label.')
    return s

def fixtures():
    data=Path('manifest-022.json').read_bytes()
    check(sha256(data).hexdigest()==PIN,'Unexpected 022 parent')
    files={}
    for n,h in json.loads(data).items():
        path=BASE/n
        body=path.read_bytes()
        check(not path.is_symlink() and sha256(body).hexdigest()==h,n)
        files[n]=body
    old,=[n for n in files if n.startswith('assets/newsletter-')]
    js=client(files.pop(old).decode())
    check(not re.search(rb'staging|api-key|doubleOptinConfirmation|X-MBD-Test|location[.](?:search|hash)',js,re.I),'Client guard')
    new='assets/newsletter-'+sha256(js).hexdigest()[:16]+'.js'
    files[new]=js
    pages=[n for n in files if public(n)]
    check(len(pages)==13,'Customer page count')
    for n in pages:
        page=one(policies(n,files[n].decode()),old,new)
        check(parent.META in page and page.count('id="newsletter-status"')==1,n)
        if n in ('terms-and-conditions.html','privacy-policy.html'):
            check('Draft for review / Draf untuk semakan' in page,n)
        files[n]=page.encode()
    return files

def hosting(files):
    config=parent.hosting(files)
    h=config['hosting']
    h.update(target='production-review-unbound',public=OUT.name,
        rewrites=[{'source':'/api/newsletter','run':{'serviceId':'mbd-newsletter-023','region':'asia-southeast1'}}])
    check(h['predeploy']==['node scripts/block-020a-deploy.mjs'],'Blocked review only')
    return config

if __name__=='__main__':
    files=fixtures()
    conf=hosting(files)
    manifest=Path('manifest-023.json')
    for path in (OUT,CONFIG,manifest):
        check(not path.exists() and not path.is_symlink(),'Use a clean checkout')
    with tempfile.TemporaryDirectory(dir='.') as temp:
        d=Path(temp)/'review'
        for n,data in files.items():
            (d/n).parent.mkdir(exist_ok=True,parents=True)
            (d/n).write_bytes(data)
        d.rename(OUT)
    CONFIG.write_text(json.dumps(conf,indent=2)+'\n')
    manifest.write_text(json.dumps({n:sha256(v).hexdigest() for n,v in files.items()},indent=2)+'\n')
    print('023 review only. Deployment blocked.')
