"""Package only the local app and approved public files. Never include the database."""
import hashlib,zipfile,sys
from pathlib import Path
out=Path('dist-021a')
wheel=Path(sys.argv[1])
assert hashlib.sha256(wheel.read_bytes()).hexdigest()=='33e4fb41ca352810eb4e9838aa0d82d6888a5f8bf682f43e99cce5faa666255c'
(out/wheel.name).write_bytes(wheel.read_bytes())
files=['service.py','owner.py','resume.py','local.py','store.py','mail.py','fields.json','README.md',wheel.name]
for title,script in [('Start','local.py'),('Review','owner.py')]:
    name=title+'.cmd'
    (out/name).write_text('@echo off\ncd /d "%~dp0"\nwhere py >nul 2>&1\nif errorlevel 1 (\n  python -X utf8 '+script+'\n) else (\n  py -3 -X utf8 '+script+'\n)\npause\n',newline='\r\n')
    files.append(name)
with zipfile.ZipFile(sys.argv[2],'w',zipfile.ZIP_DEFLATED) as z:
    for name in files:z.write(out/name,name)
    for f in sorted((out/'site').rglob('*')):
        if f.is_file():
            assert f.suffix not in ('.db','.sqlite3','.pem','.env','.py','.pyc')
            z.write(f,f.relative_to(out))
