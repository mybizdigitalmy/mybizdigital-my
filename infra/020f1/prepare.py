"""Create an isolated, checksum-verified source bundle. Never run a cloud command."""
from pathlib import Path
import hashlib
import json
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from harden import PROJECT, REGION, SA, RUNTIME, SVC

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
TARGET='mbd-newsletter-020f'
FILES=('Dockerfile','package.json','package-lock.json','newsletter.mjs','newsletter-guards.mjs',
       'staging-newsletter.mjs','website-020f.mjs')

def stage(out,root=ROOT):
    if SA==RUNTIME or SVC==TARGET or PROJECT!='mybizdigital-staging' or REGION!='asia-southeast1':
        raise ValueError('Isolation guard failed')
    expected=json.loads((HERE/'sha256.json').read_text())
    if set(expected)!=set(FILES):raise ValueError('Unexpected manifest')
    data={}
    for name in FILES:
        p=root/('infra/020f' if name=='Dockerfile' else 'functions')/name
        if p.is_symlink() or root.resolve() not in p.resolve().parents:raise ValueError('Invalid path')
        data[name]=p.read_bytes()
        if hashlib.sha256(data[name]).hexdigest()!=expected[name]:
            raise ValueError('Review source drift in '+name)
    with ZipFile(out,'x') as z:
        for name,content in data.items():
            info=ZipInfo(name)
            info.external_attr=0o100644 << 16
            z.writestr(info,content,compress_type=ZIP_DEFLATED)
    with ZipFile(out) as z:
        if z.namelist()!=list(FILES) or any(z.read(n)!=data[n] for n in FILES):
            raise ValueError('Archive mismatch')
    print('Verified seven files. Future source-deploy parameters only. No build or deployment.')
    print('--project='+PROJECT,'--region='+REGION,'--no-allow-unauthenticated')
    print('--build-service-account=projects/'+PROJECT+'/serviceAccounts/'+SA)
    print('--service-account='+RUNTIME)
    print('Separate service',TARGET,'requires release review. No automatic default-account fallback.')

if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Specify a new output zip path.')
    stage(Path(sys.argv[1]))
