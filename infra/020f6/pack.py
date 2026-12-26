from pathlib import Path
import hashlib,sys,json,zipfile
def build(prior,root,out):
    with zipfile.ZipFile(prior) as z:
        deps={k:z.read(k) for k in ('network.py','checks.py')}
        deps['prior.py']=z.read('__main__.py').split(b'def script():')[0]+b'\n'+b'def ref('+z.read('__main__.py').split(b'def ref(')[1].split(b'def template(')[0]
    pages={'/'+p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(root).glob('*.html')}
    if len(pages)!=9:raise ValueError('expected Batch 04 baseline')
    deps['pages.json']=json.dumps(pages).encode()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for name in ('qa.cjs','client.js','deploy.py','README.md'):
            deps['__main__.py' if name=='deploy.py' else name]=Path(name).read_bytes()
        for name,data in deps.items():
            if name.endswith('.py'):compile(data,name,'exec')
            z.writestr(name,data)
if __name__=='__main__':build(*sys.argv[1:])
