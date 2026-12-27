"""Isolated parser process. Never return or open original PDFs in the reviewer."""
import sys,io,json,logging,hashlib
from pathlib import Path
if sys.platform.startswith('linux'):
    import resource
    resource.setrlimit(resource.RLIMIT_AS,(512*1024*1024,)*2)
    resource.setrlimit(resource.RLIMIT_CPU,(6,6))
wheel=Path(__file__).with_name('pypdf-6.21.4-py3-none-any.whl')
if wheel.exists():
    if hashlib.sha256(wheel.read_bytes()).hexdigest()!='33e4fb41ca352810eb4e9838aa0d82d6888a5f8bf682f43e99cce5faa666255c':sys.exit(1)
    sys.path.insert(0,str(wheel))
from pypdf import PdfReader
from pypdf.generic import DictionaryObject, ArrayObject, IndirectObject
logging.disable(logging.CRITICAL)
reader=PdfReader(io.BytesIO(sys.stdin.buffer.read(5000001)),strict=True)
if reader.is_encrypted or not 1<=len(reader.pages)<=30:sys.exit(2)
seen=set()
forbidden={'/JavaScript','/JS','/Launch','/EmbeddedFiles','/EmbeddedFile','/RichMedia','/OpenAction',
           '/AA','/SubmitForm','/ImportData','/GoToR','/Sound','/Movie','/XFA','/EF','/FileAttachment'}
def inspect(obj):
    if isinstance(obj,IndirectObject):
        if obj.idnum in seen:return
        seen.add(obj.idnum)
        if len(seen)>20000:sys.exit(2)
        obj=obj.get_object()
    if isinstance(obj,DictionaryObject):
        if forbidden.intersection(obj.keys()) or str(obj.get('/S','')) in forbidden:sys.exit(2)
        for item in obj.values():inspect(item)
    elif isinstance(obj,ArrayObject):
        for item in obj:inspect(item)
inspect(reader.trailer['/Root'])
text='\n'.join(page.extract_text()[:8000] for page in reader.pages)
print(json.dumps(dict(pages=len(reader.pages),text=text[:40000])))
