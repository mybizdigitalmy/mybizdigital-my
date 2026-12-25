import sys,zipfile
from pathlib import Path
d=Path(__file__).resolve().parent
source=(d.parent/'020f1/harden.py').read_text()
checks=source[:source.index('def remove(')]+source[source.index('def normalized('):source.index('def apply_policy(')]+source[source.index('def find_sa('):source.index('def inventory(')]
source=(d.parent/'020f2/review.py').read_text()
review=source[:source.index('def review(')]+source[source.index('def build_checks('):source.index('def dependencies(')]
with zipfile.ZipFile(sys.argv[1],'x',zipfile.ZIP_DEFLATED) as z:
    z.writestr('checks.py',checks)
    z.writestr('review.py',review)
    z.write(d.parent/'020f2/smoke.mjs','smoke.mjs')
    z.write(d/'finish.py','__main__.py')
