"""Make an isolated, non-deployable WhatsApp launch candidate from the 021B website."""
import hashlib
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile
import argparse

def digest(content):
    return hashlib.sha256(content).hexdigest()

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def once(text, old, new):
    require(text.count(old) == 1, old)
    return text.replace(old, new)

def prepare():
    source = Path('dist-021a/site')
    manifest = Path('manifest-021.json').read_bytes()
    require(digest(manifest) == '013bc84b09a087dcae2bd24591abf3da1518737a7168f545802c57beb332c0a3',
            'Review 021 baseline before changing the release allowlist')
    allow = {n: h for n, h in json.loads(manifest).items()
             if not n.startswith(('affiliate/', 'careers/'))}
    # The only retained file changed by 021B relative to 021 is the homepage.
    allow['index.html'] = '2b6cb4f27914d5354ae1160874bb2fa477e4badc9c993546cacd2a20004b9f8c'
    require(len(allow) == 196, 'Unexpected file count')
    config = json.loads(Path('firebase.021c.json').read_text())['hosting']
    base = json.loads(Path('firebase.021.json').read_text())['hosting']
    require(config == dict(base, public='dist-021c') and config['target']=='staging-site'
            and config['predeploy']==['node scripts/block-020a-deploy.mjs']
            and [r['source'] for r in config['rewrites']]==['/api/newsletter'],
            'Expected protected staging config with newsletter only')
    require('throw Error(' in Path('scripts/block-020a-deploy.mjs').read_text(), 'Deployment guard')
    files = {}
    footers = 0
    for name, expected in sorted(allow.items()):
        path = source / name
        require(path.resolve().is_relative_to(source.resolve()) and not path.is_symlink(), name)
        data = path.read_bytes()
        require(digest(data) == expected, 'Unexpected input: '+name)
        if name.endswith('.html') and not name.startswith(('apps/', 'demos/')):
            page = data.decode()
            prefix = '../' * name.count('/')
            for folder, label in [('careers','Careers'), ('affiliate','Affiliate Program')]:
                page = once(page, f'<a href="{prefix}{folder}/index.html">{label}</a>', '')
            if name == 'index.html':
                page = once(page, '<link rel="stylesheet" href="affiliate/referral.css">', '')
                page = once(page, 'src="affiliate/shop.js"', 'src="assets/phase1-site.js"')
                require(page.count('class="mbd-marquee-stars"')==60 and
                        'Illustrative feedback and ratings for preview.' in page, 'Feedback disclosure')
            require('id="newsletter-status"' in page and 'noindex' in page, name)
            footers += 1
            data = page.encode()
        if name.endswith(('.html','.js','.css','.txt','.svg')):
            require(not re.search(rb'careers?|affiliate|referral|/api/applications|/assets/(intake|apply|choices)\.|hitpay', data, re.I), name)
        files[name] = data
    require(footers==13 and sum(n.endswith('.html') for n in files)==44, 'Expected 13 pages and 31 demos')
    return files

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--zip', type=Path, help='New standalone local review ZIP outside public output')
    args=cli.parse_args()
    out=Path('dist-021c')
    require(not out.exists() and not out.is_symlink(), 'Use a fresh output directory')
    if args.zip:
        require(not args.zip.resolve().is_relative_to(out.resolve()) and args.zip.suffix=='.zip', 'ZIP path')
    files=prepare()
    with TemporaryDirectory(dir='.') as tmp:
        root=Path(tmp)/'site'
        for name,data in files.items():
            (root/name).parent.mkdir(parents=True,exist_ok=True)
            (root/name).write_bytes(data)
        root.rename(out)
    Path('manifest-021c.json').write_text(json.dumps({n:digest(d) for n,d in files.items()},indent=2)+'\n')
    if args.zip:
        with ZipFile(args.zip,'x',ZIP_DEFLATED) as archive:
            for name,data in files.items():
                archive.writestr(name,data)
        with ZipFile(args.zip) as archive:
            require(archive.namelist()==list(files) and all(archive.read(n)==d for n,d in files.items()),'Archive mismatch')
    print('PASS',len(files),'files, 44 pages, 13 footers. Staging only. No deployment.')

if __name__=='__main__':
    main()
