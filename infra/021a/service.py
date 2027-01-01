import threading,base64,datetime,hashlib,hmac,http.client,json,os,re,secrets,subprocess,sys,time,uuid
from pathlib import Path
from urllib.parse import urlsplit,urlencode
from mail import queue

ROOT=Path(__file__).resolve().parent
FORMS=json.loads((ROOT/'fields.json').read_text(encoding='utf8'))
PDF_SLOT=threading.BoundedSemaphore(2)
STAGE='https://mybizdigital-staging.web.app'
CODE=r'MBD-A[A-F0-9]{12}'
class Reject(Exception):
    def __init__(self,code):self.code=code
def require(value,code=422):
    if not value:raise Reject(code)
def digits(value):return re.sub(r'[^0-9]','',value)
def keyed(secret,value):return hmac.digest(secret,value.encode(),'sha256').hex()
def valid_email(s):
    return (len(s)<=254 and len(s.split('@')[0])<=64 and
        re.fullmatch(r"[a-zA-Z0-9_+%'-]+(?:[.][a-zA-Z0-9_+%'-]+)*@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?[.])+[a-zA-Z]{2,63}",s))
def validate(data):
    require(isinstance(data,dict) and set(data)=={'id','role','fields','pdf'})
    require(isinstance(data['id'],str) and re.fullmatch('[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}',data['id']))
    role=data['role']
    values=data['fields']
    require(isinstance(role,str) and role in FORMS and isinstance(values,list) and len(values)==len(FORMS[role]))
    for item,value in zip(FORMS[role],values):
        kind=item['type']
        if kind=='checkbox':
            require(type(value) is bool and (not item['required'] or value))
            continue
        require(isinstance(value,str) and value.strip()==value and len(value)<=item['limit'])
        if not value:
            require(not item['required'])
            continue
        require(not re.search(r'[\x00-\x08\x0b-\x1f\x7f-\x9f]',value))
        if kind!='textarea':require('\n' not in value and '\t' not in value)
        if item.get('picker'):
            require(not re.search(r'[\u202a-\u202e\u2066-\u2069]',value))
            parts=value.split('; ') if item['label'] in ('Languages spoken','Preferred sales territory') else [value]
            require(len(parts)<=20 and len({v.casefold() for v in parts})==len(parts))
            for part in parts:
                require(part.strip()==part and 0<len(part)<= (202 if item['label']=='City and state' else 100)
                        and any(c.isalnum() for c in part) and ';' not in part and part.casefold() not in ('other','other:'))
        if kind=='email':require(valid_email(value))
        if kind=='tel':require(re.fullmatch(r'\+?[0-9 ()-]{7,28}',value) and 7<=len(digits(value))<=15)
        if kind=='url':
            u=urlsplit(value)
            require(u.scheme in ('http','https') and u.hostname and not u.username and not u.password
                    and not re.search(r'[\s\\]',value) and '@' not in u.netloc)
            _=u.port
        if kind=='select':require(value in item['options'])
        if kind=='date':require(datetime.date.fromisoformat(value).isoformat()==value)
        if kind=='number':require(re.fullmatch('[0-9]{1,10}',value) and (role=='affiliate' or 1<=int(value)<=168))
    if role=='affiliate':
        require(any(values[6:15]) and any(values[18:23]) and data['pdf']=='')
        return None
    require(isinstance(data['pdf'],str) and 0<len(data['pdf'])<=6666668)
    raw=base64.b64decode(data['pdf'],validate=True)
    require(len(raw)<=5000000 and raw.startswith(b'%PDF-') and raw.rstrip().endswith(b'%%EOF'))
    require(PDF_SLOT.acquire(blocking=False),429)
    try:
        child=subprocess.run([sys.executable,'-I',str(ROOT/'resume.py')],input=raw,capture_output=True,
             timeout=10,env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','TEMP','TMP','WINDIR')})
    except subprocess.TimeoutExpired:raise Reject(422)
    finally:PDF_SLOT.release()
    require(child.returncode==0)
    return json.loads(child.stdout)

def verify(proof,secret):
    require(re.fullmatch('[!-~]{1,2048}',proof),403)
    c=http.client.HTTPSConnection('challenges.cloudflare.com',timeout=5)
    try:
        c.request('POST','/turnstile/v0/siteverify',urlencode({'secret':secret,'response':proof}),
                  {'Content-Type':'application/x-www-form-urlencoded'})
        response=c.getresponse()
        require(response.status==200,503)
        obj=json.loads(response.read(16384))
        require(obj.get('success') is True and obj.get('hostname')=='mybizdigital-staging.web.app'
            and obj.get('action')=='application',403)
    finally:c.close()

def intake(db,secret,data,proof=''):
    resume=validate(data)
    role=data['role']
    email=data['fields'][1].lower()
    ref='MBD-'+secrets.token_hex(8).upper()
    now=int(time.time())
    idem='id-'+data['id']
    fingerprint=keyed(secret,json.dumps(data,sort_keys=True))
    unique='dup-'+keyed(secret,role+':'+email)
    quota='quota-'+keyed(secret,email)
    def save(get,put):
        prior=get(idem)
        if prior:
            require(prior['fingerprint']==fingerprint,409)
            return prior['reference']
        existing=get(unique)
        require(not existing or (role!='affiliate' and existing['time']+86400<now),409)
        require(not get('app-'+ref),503)
        if proof:
            used='proof-'+keyed(secret,proof)
            require(not get(used),403)
        limits=[]
        for key,maximum in [(quota,6),('total',100)]:
            q=get(key) or {}
            count=q.get('count',0) if q.get('day')==now//86400 else 0
            require(count<maximum,429)
            limits.append((key,dict(count=count+1,day=now//86400)))
        for key,q in limits:put(key,q)
        if proof:put(used,{'time':now})
        row=dict(role=role,fields=data['fields'],reference=ref,state='pending',created=now,notice='021A-v1')
        if resume:
            row['resume']=resume
            # Base64 chunks fit below Firestore document size. No public file URLs.
            for i,start in enumerate(range(0,len(data['pdf']),700000)):
                put('cv-'+ref+'-'+str(i),dict(content=data['pdf'][start:start+700000]))
                row['chunks']=i+1
        put('app-'+ref,row)
        put(unique,dict(time=now,reference=ref))
        put(idem,dict(fingerprint=fingerprint,reference=ref))
        queue(put,row,'received')
        return ref
    return db.atomic(save)

def application(db,origin,secret,turnstile=None):
    local=bool(re.fullmatch(r'http://127[.]0[.]0[.]1:[0-9]+',origin))
    require(len(secret)>=32 and (local or (origin==STAGE and turnstile)),503)
    budget=threading.Lock()
    recent=[]
    def api(env,start):
        def reply(code,obj):
            from http import HTTPStatus
            body=json.dumps(obj).encode()
            start(str(code)+' '+HTTPStatus(code).phrase,[('Content-Type','application/json'),
                ('Content-Length',str(len(body))),('Cache-Control','private, no-store'),('X-Content-Type-Options','nosniff')])
            return [body]
        try:
            path=env['PATH_INFO']
            method=env['REQUEST_METHOD']
            if local:require('http://'+env.get('HTTP_HOST','')==origin,403)
            require(not env.get('QUERY_STRING'),400)
            if method=='GET' and re.fullmatch('/api/referrals/'+CODE,path):
                row=db.atomic(lambda get,put:get('code-'+path.split('/')[-1]))
                return reply(200,{'active':bool(row and row['active'])})
            require(path=='/api/applications',404)
            if method=='GET':return reply(200,dict(mode='local' if local else 'stage'))
            require(method=='POST',405)
            require(env.get('HTTP_ORIGIN')==origin,403)
            require(env.get('CONTENT_TYPE')=='application/json' and not env.get('HTTP_CONTENT_ENCODING'),415)
            n=int(env.get('CONTENT_LENGTH') or 0)
            require(0<n<=6800000,413)
            with budget:
                now=time.monotonic()
                recent[:]=[stamp for stamp in recent if stamp>now-60]
                require(len(recent)<30,429)
                recent.append(now)
            proof=''
            if not local:
                proof=env.get('HTTP_X_TURNSTILE_TOKEN','')
                verify(proof,turnstile)
            data=json.loads(env['wsgi.input'].read(n).decode('utf8'))
            ref=intake(db,secret,data,proof)
            return reply(201,dict(reference=ref))
        except Reject as e:return reply(e.code,{'error':'unavailable'})
        except (ValueError,UnicodeError,RecursionError):return reply(422,{'error':'invalid'})
        except Exception:return reply(503,{'error':'unavailable'})
    return api

def staging():
    from store import Firestore
    if os.environ.get('K_SERVICE')!='mbd-applications-021a':raise RuntimeError('Wrong service')
    return application(Firestore('mybizdigital-staging'),STAGE,os.environ['INTAKE_KEY'].encode(),os.environ['TURNSTILE_SECRET'])
