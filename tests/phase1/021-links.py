from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,unquote
import json,re
class Doc(HTMLParser):
 def __init__(self,path):
  super().__init__();self.links=[];self.ids=set();self.feed(path.read_text())
 def handle_starttag(self,t,att):
  a=dict(att)
  if 'id' in a:self.ids.add(a['id'])
  for k in ['href','src','poster']:
   if k in a and a[k]:self.links.append((t,a[k]))
root=Path('dist-021').resolve()
docs={p:Doc(p) for p in root.rglob('*.html')}
issues=[];total=0
for p,d in docs.items():
 for tag,url in d.links:
  u=urlsplit(url)
  if u.netloc or u.scheme:continue
  total+=1
  file=((root if u.path.startswith('/') else p.parent)/unquote(u.path.lstrip('/'))).resolve() if u.path else p
  if file.is_dir():file=file/'index.html'
  if not file.is_file() or (u.fragment and file in docs and unquote(u.fragment) not in docs[file].ids):issues.append((str(p.relative_to(root)),tag,url))
print(len(docs),total,len(issues));print(issues[:12])

assert len(docs)==52 and not issues
wa=0
for path,doc in docs.items():
 for tag,url in doc.links:
  if 'wa.me/' in url:
   assert url.startswith('https://wa.me/601128194900?text=') and url.split('text=')[1]
   wa+=1
 assert 'noindex' in path.read_text()
 if 'newsletter-status' not in doc.ids:
  assert (Path('dist')/path.relative_to(root)).read_bytes()==path.read_bytes()
assert wa==12
print('PASS 12 WhatsApp links and all non-footer pages unchanged')
