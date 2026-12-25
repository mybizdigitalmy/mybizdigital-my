"""Run from repository root with output path as first argument."""
from pathlib import Path
import json, hashlib, sys, zipfile
here=Path(__file__).resolve().parent
prev=here.parent/'020f1'
manifest=json.loads((prev/'sha256.json').read_text())
assert len(manifest)==7
source=(prev/'harden.py').read_text()
checks=source[:source.index('def remove(')]+source[source.index('def find_sa('):source.index('def main(')]
compile(checks,'checks.py','exec')
with zipfile.ZipFile(sys.argv[1],'x',zipfile.ZIP_DEFLATED) as z:
    z.writestr('checks.py',checks)
    z.write(here/'validate.py','__main__.py')
    z.write(here/'smoke.mjs','smoke.mjs')
    z.write(prev/'sha256.json','sha256.json')
    for name,digest in manifest.items():
        data=((here.parent/'020f' if name=='Dockerfile' else Path('functions'))/name).read_bytes()
        if hashlib.sha256(data).hexdigest()!=digest:
            raise ValueError('Source drift '+name)
        z.writestr(name,data)
