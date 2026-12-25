"""Build a Python-runnable ZIP with a separately extractable browser helper."""
import sys
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
base=Path(__file__).resolve().parent
with ZipFile(sys.argv[1],'x') as output:
    for source,dest in [('mbd-020e.py','__main__.py'),('Turnstile-020E.html','Turnstile-020E.html')]:
        output.writestr(ZipInfo(dest),(base/source).read_bytes(),compress_type=ZIP_DEFLATED)
