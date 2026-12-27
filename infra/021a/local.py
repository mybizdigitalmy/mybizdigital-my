"""Loopback runner. Never touches live services."""
import mimetypes,sys,threading,webbrowser
from wsgiref.simple_server import make_server,WSGIRequestHandler,WSGIServer
from socketserver import ThreadingMixIn
from owner import local
from service import application,ROOT
from pathlib import Path

class BrowserServer(ThreadingMixIn,WSGIServer):
    daemon_threads=True
class Quiet(WSGIRequestHandler):
    def log_message(self,*args):pass
def handler(origin,db,secret):
    api=application(db,origin,secret)
    root=(ROOT/'site').resolve()
    def route(env,start):
        if 'http://'+env.get('HTTP_HOST','')==origin:
            path=env['PATH_INFO']
            if path.startswith('/api/'):return api(env,start)
            if env['REQUEST_METHOD']=='GET' and '\\' not in path and ':' not in path and '\0' not in path:
                file=(root/path.lstrip('/')).resolve()
                if file.is_dir():file=file/'index.html'
                if file.is_relative_to(root) and file.is_file():
                    mime={'.js':'text/javascript','.css':'text/css','.html':'text/html; charset=utf-8'}.get(file.suffix) or mimetypes.guess_type(file)[0] or 'application/octet-stream'
                    start('200 OK',[('Content-Type',mime),('X-Frame-Options','DENY'),('Referrer-Policy','no-referrer'),
                      ('Cache-Control','no-store'),('Content-Length',str(file.stat().st_size))])
                    return [file.read_bytes()]
        start('404 Not Found',[('Content-Type','text/plain')])
        return [b'Not available']
    return route
if __name__=='__main__':
    origin='http://127.0.0.1:8721'
    db,key=local()
    with make_server('127.0.0.1',8721,handler(origin,db,key),server_class=BrowserServer,handler_class=Quiet) as server:
        print('MYBIZDIGITAL | Local applications | Sample details only',flush=True)
        print(origin+'/careers/  and  '+origin+'/affiliate/apply.html',flush=True)
        print('Keep this window open. Review using Review.cmd or python owner.py. Ctrl+C stops the site.',flush=True)
        if '--no-open' not in sys.argv:webbrowser.open(origin+'/careers/')
        try:server.serve_forever()
        except KeyboardInterrupt:pass
