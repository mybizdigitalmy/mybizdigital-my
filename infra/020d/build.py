"""Assemble a reproducible Cloud Shell package from the reviewed source allowlist."""
import zipfile, sys
from pathlib import Path
base=Path(__file__).resolve().parent
root=base.parents[1]
with zipfile.ZipFile(sys.argv[1],'x') as out:
    def add(name,data):
        out.writestr(zipfile.ZipInfo(name),data,compress_type=zipfile.ZIP_DEFLATED)
    add('__main__.py',(base/'deploy.py').read_bytes())
    helper=(base.parent/'020c/staging-secrets.py').read_text().split('def inspect(name):')[0]
    assert 'def verify_runtime()' in helper and 'def main(' not in helper
    add('bootstrap.py',helper[helper.index('import json'):])
    add('runtime/Dockerfile',(base/'Dockerfile').read_bytes())
    for name in ['preview.mjs','preview-config.mjs','newsletter-guards.mjs','package.json','package-lock.json']:
        add('runtime/'+name,(root/'functions'/name).read_bytes())
