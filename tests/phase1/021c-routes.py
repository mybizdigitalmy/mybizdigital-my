"""Check the static site over loopback. The Firebase candidate has no catch-all route."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from urllib.request import urlopen
from urllib.error import HTTPError
import json,sys

class Silent(SimpleHTTPRequestHandler):
    def log_message(self,*args):
        pass

prod = sys.argv[1:]==['--023']
qa = prod or sys.argv[1:]==['--022']
root=Path('dist-023' if prod else 'dist-022' if qa else "dist-021c")
old=Path('dist-021a/site')
held=['/careers','/affiliate','/careers/','/affiliate/','/api/applications','/api/referrals/MBD-A111111111111']
held+=['/'+p.relative_to(old).as_posix() for folder in ['careers','affiliate']
       for p in (old/folder).rglob('*') if p.is_file()]
held+=['/assets/'+f for f in ('intake.js','apply.js','apply.css','choices.js')]
config=json.loads(Path('firebase.023.generated.json' if prod else 'firebase.022.generated.json' if qa else "firebase.021c.json").read_text())['hosting']
assert config['public']==str(root) and [r['source'] for r in config['rewrites']]==['/api/newsletter']
assert not config.get('redirects')
with ThreadingHTTPServer(('127.0.0.1',0),partial(Silent,directory=str(root))) as srv:
    Thread(target=srv.serve_forever,daemon=True).start()
    url='http://127.0.0.1:'+str(srv.server_port)
    try:
        for path in held:
            try:
                with urlopen(url+path,timeout=4) as response:
                    raise AssertionError((path,response.status))
            except HTTPError as e:
                assert e.code==404, (path,e.code)
        for path in ('/','/contact.html','/blog/','/privacy-policy.html','/terms-and-conditions.html'):
            with urlopen(url+path,timeout=4) as response:
                assert response.status==200 and response.read()==(root/path.lstrip('/')/'index.html' if path.endswith('/') else root/path.lstrip('/')).read_bytes()
        print('PASS',len(held),'held URLs return local 404, five key routes open')
    finally:
        srv.shutdown()
