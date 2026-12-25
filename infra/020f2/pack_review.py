import sys,zipfile
from pathlib import Path
here=Path(__file__).resolve().parent
prev=here.parent/'020f1'
s=(prev/'harden.py').read_text()
checks=s[:s.index('def remove(')]+s[s.index('def find_sa('):s.index('def main(')]
with zipfile.ZipFile(sys.argv[1],'x',zipfile.ZIP_DEFLATED) as z:
    z.writestr('checks.py',checks)
    z.write(here/'review.py','__main__.py')
    z.write(here/'smoke.mjs','smoke.mjs')
    z.write(prev/'sha256.json','sha256.json')
