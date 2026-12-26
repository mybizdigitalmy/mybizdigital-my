from pathlib import Path
import hashlib,zipfile
def read(file):
    path=Path(__file__).resolve().parent/file
    if not path.exists() and file in ('harden.py','mbd-020f4.py'):
        path=path.parent.parent/('020f1' if file=='harden.py' else '020f4')/file
    return path.read_text()
def cut(source,a,b):
    return source[source.index(a):source.index(b,source.index(a))]
def build(out):
    h=read('harden.py')
    checks=h[:h.index('def remove(')]+cut(h,'def validate_sa','def preflight')
    checks=checks.replace('return subprocess.run',"""if any(x in args for x in ('create','enable','set-iam-policy','deploy','delete','update','add-iam-policy-binding','access')):
            raise Stop('Unexpected operation')
        return subprocess.run""")
    net=read('mbd-020f4.py')
    net=net[net.index('import json'):net.index("    print('DONE network")]+"""    return a['address']\n"""
    net=net.replace('def main(apply):','def audit():\n    apply=False').replace('    name = \' \'.join','    check(not set(args).intersection({"enable","create","delete","update"}),"network audit only")\n    name = \' \'.join')
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,data in [('checks.py',checks),('network.py',net),('__main__.py',read('attach.py')),('probe.js',read('probe.js')),('README.txt',read('README.txt'))]:
            if name.endswith('.py'):compile(data,name,'exec')
            z.writestr(name,data)
if __name__=='__main__':
    build('mbd-020f5.zip')
