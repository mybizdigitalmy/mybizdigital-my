"""Staging-only, supervised QA. No provider delivery, contact operations or builds."""
import copy, gzip, hashlib, http.client, json, re, secrets, select, subprocess, sys, time, zipfile
from urllib.parse import quote
import checks as c, network, prior
P,N,R=c.PROJECT,c.NUMBER,c.REGION
S='mbd-newsletter-020f'
WEB=P+'.web.app'
RUN='run.googleapis.com'
SITE='sites/'+P
FIRE='firebasehosting.googleapis.com'
UP='upload-firebasehosting.googleapis.com'
COL='/v2/projects/'+P+'/locations/'+R+'/services'
TARGET=COL+'/'+S
ENDPOINT='/api/newsletter'
ASSET='/assets/qa-020f6.js'
TAG=b'<script type="module" src="/assets/qa-020f6.js"></script>'
SECRET='MBD_STAGING_TURNSTILE_KEY'
PREFIX='020F.6 synthetic QA base '
MARK='mbd-020f6'
PAGES='index about business-apps contact order-support privacy-policy product-support terms-and-conditions web-development'.split()
ok=c.require
log=prior.log
token=None
def load(path):
    with zipfile.ZipFile(sys.argv[0]) as f: return f.read(path)
def sha(data): return hashlib.sha256(data).hexdigest()
def diagnostic(raw):
    # Only fixed categories, known protobuf field names and standard reason codes.
    try:
        d=json.loads(raw)['error']
        info=[]
        if d.get('status') in ('INVALID_ARGUMENT','FAILED_PRECONDITION','NOT_FOUND',
            'ALREADY_EXISTS','PERMISSION_DENIED','UNAUTHENTICATED','RESOURCE_EXHAUSTED',
            'ABORTED','INTERNAL','UNAVAILABLE','OUT_OF_RANGE'):info.append(d['status'])
        messages=[d.get('message','')]
        for x in d.get('details',[]):
            for y in x.get('fieldViolations',[]):
                messages.extend([y.get('field',''),y.get('description','')])
            messages.append(x.get('reason',''))
        text=' '.join(messages).lower().replace('_',' ')
        for term in ('cloud run','service','region','rewrite','config','version','status','labels',
                     'hosting','glob','field','unknown name','permission','quota','already exists',
                     'invalid','disabled','not found','does not exist','missing','required','conflict',
                     'not supported','not enabled','must be','billing','api key','authentication',
                     'denied','payload','size','malformed','header','hash','project','location',
                     'allow unauthenticated','not authorized','expired','unable to','create','access'):
            if term in text:info.append(term)
        if info:return ' / '.join(info[:14])
    except (KeyError,TypeError,ValueError,AttributeError):pass
    return 'no recognized fields'
def request(host,path,method='GET',body=None,missing=False,headers=None):
    global token
    private=host in (FIRE,UP,RUN)
    ok(private or host==WEB or re.fullmatch(S+r'-[a-z0-9.-]+[.]run[.]app',host),'unexpected host')
    h=dict(headers or {})
    if private:
        if token is None: token=c.cli('auth','print-access-token','--project='+P)
        h['Authorization']='Bearer '+token
        h['X-Goog-User-Project']=P
    if isinstance(body,dict):
        body=json.dumps(body).encode()
        h['Content-Type']='application/json'
    conn=http.client.HTTPSConnection(host,timeout=55)
    try:
        conn.request(method,path,body,headers=h)
        r=conn.getresponse()
        raw=r.read(4*1024*1024)
        if not private:return r.status,dict((k.lower(),v) for k,v in r.getheaders()),raw
        if missing and r.status==404:return None
        if not 200<=r.status<300:
            reason=diagnostic(raw)
            raise c.Stop(host+' '+method+' '+path.split('?')[0]+' HTTP '+str(r.status)+' '+reason)
        return json.loads(raw) if raw and host!=UP else {}
    finally:conn.close()

def fb(path,*args):return request(FIRE,'/v1beta1/'+path,*args)
def version(name):
    ok(re.fullmatch(SITE+'/versions/[a-zA-Z0-9_-]+',name),'version identity')
    return name
def current():
    r=fb(SITE+'/releases?pageSize=1')['releases'][0]
    return version(r['version']['name']),r.get('message','')
def release(name,message):
    fb(SITE+'/releases?versionName='+version(name),'POST',{'message':message})
    ok(current()[0]==name,'Hosting release not confirmed')
def restore():
    active,msg=current()
    if msg.startswith(PREFIX):
        old=version(SITE+'/versions/'+msg[len(PREFIX):])
        ok(fb(old)['status']=='FINALIZED' and current()[0]==active,'rollback version changed')
        release(old,'Restore staging before 020F.6')
        log('PASS Hosting rollback')
    else:log('No active 020F.6 Hosting release to roll back')
def files(name):
    found={}
    page=''
    for _ in range(12):
        d=fb(version(name)+'/files?pageSize=500'+page)
        for f in d['files']:
            k='/'+f['path'].lstrip('/')
            ok(k not in found and re.fullmatch('[a-f0-9]{64}',f['hash']),'file inventory')
            found[k]=f['hash']
        if not d.get('nextPageToken'):return found
        page='&pageToken='+quote(d['nextPageToken'],safe='')
    raise c.Stop('incomplete file inventory')

def baseline():
    info=fb('projects/'+N+'/'+SITE)
    ok(info['name'] in ('projects/'+N+'/'+SITE,'projects/'+P+'/'+SITE) and info['defaultUrl'].rstrip('/') in ('https://'+WEB,'https://'+P+'.firebaseapp.com'),'Hosting target')
    old,msg=current()
    v=fb(old)
    ok(v['status']=='FINALIZED' and ('1ef5be3' in msg or '3c5010' in old or msg=='Restore staging before 020F.6'),'review staging release')
    cfg=copy.deepcopy(v['config'])
    ok(not cfg.get('rewrites') and not cfg.get('redirects') and not cfg.get('cleanUrls'),'review Hosting routes')
    ok(any(rule.get('glob')=='**' and any(k.lower()=='x-robots-tag' and 'noindex' in val for k,val in rule['headers'].items()) for rule in cfg['headers']),'staging robots')
    original=files(old)
    ok(len(original)==int(v['fileCount']) and 180<=len(original)<=215 and ASSET not in original
       and ENDPOINT not in original and '/robots.txt' in original,'review Hosting manifest')
    blobs={}
    paths=original.copy()
    def put(k,data):
        b=gzip.compress(data,compresslevel=9,mtime=0)
        paths[k]=sha(b)
        blobs[paths[k]]=b
    known=json.loads(load('pages.json'))
    for n in PAGES:
        path='/'+n+'.html'
        status,h,data=request(WEB,'/' if n=='index' else path,headers={'Accept-Encoding':'gzip'})
        ok(status==200 and 'noindex' in h.get('x-robots-tag',''),'staging HTML '+path)
        raw=gzip.decompress(data) if h.get('content-encoding')=='gzip' else data
        ok(sha(data)==original[path] or sha(raw)==known[path] or sha(gzip.compress(raw,mtime=0))==original[path],'review live HTML '+path)
        ok(raw.count(b'id="newsletter-status"')==1 and raw.count(b'</body>')==1 and TAG not in raw and
           b'mbd-phase1-newsletter-unavailable' in raw and b'noindex' in raw,'newsletter baseline '+path)
        if n in ('index','contact'):ok(b'https://wa.me/601128194900?' in raw,'WhatsApp destination')
        put(path,raw.replace(b'</body>',TAG+b'</body>'))
    put(ASSET,load('client.js'))
    cfg['rewrites']=[{'glob':ENDPOINT,'run':{'serviceId':S,'region':R}}]
    ok(current()[0]==old,'staging changed during review')
    log('PASS existing release, nine footer pages and WhatsApp links. Preserving other files.')
    return old,cfg,paths,blobs

def stage(old,cfg,paths,blobs):
    ok(current()[0]==old,'release drift')
    log('Creating an unpublished Hosting draft without rewrites')
    draft=fb(SITE+'/versions','POST',{'status':'CREATED'})
    name=version(draft['name'])
    ok(name!=old and draft.get('status')=='CREATED','unexpected draft status')
    result=fb(name+':populateFiles','POST',{'files':paths})
    base='/upload/'+name+'/files'
    needed=set(result.get('uploadRequiredHashes',[]))
    ok(needed<=blobs.keys() and (not needed or result['uploadUrl']=='https://'+UP+base),'unexpected upload request')
    for digest in needed:
        request(UP,base+'/'+digest,'POST',blobs[digest],headers={'Content-Type':'application/octet-stream'})
    log('PASS draft files submitted. No Hosting release yet.')
    return name

def finalize(name,old,cfg,paths):
    ok(current()[0]==old,'concurrent Hosting release')
    log('Finalizing staged files and newsletter rewrite with the QA backend ready')
    final=fb(version(name)+'?updateMask=status,config','PATCH',{'status':'FINALIZED','config':cfg})
    ok(final['status']=='FINALIZED' and files(name)==paths,'Hosting file verification')
    applied=final.get('config') or fb(name)['config']
    ok(applied.get('rewrites')==cfg['rewrites'] and applied.get('headers')==cfg['headers'],
       'Hosting routing or response headers changed')
    log('PASS candidate manifest, response headers and exact QA rewrite')

def runtime():
    prior.iam()
    digest=prior.pinned()
    ok(prior.inspect(prior.read(),digest)=='attached','private service attachment')
    prior.private()
    network.audit()
    ok(c.cloud('secrets','versions','describe','1','--secret='+SECRET)['state']=='ENABLED','Turnstile version')
    return digest
def service():return request(RUN,TARGET,missing=True)
def owns(s):
    ok(s and s['name'] in [TARGET[4:],TARGET[4:].replace(P,N)] and s.get('labels',{}).get(MARK)=='synthetic','unexpected service')
def grants():
    return c.cloud('run','services','get-iam-policy',S,c.REGION_ARG).get('bindings',[])
def public(enable,etag=None):
    s=service()
    owns(s)
    if enable:
        ok(etag and s.get('etag')==etag and not s.get('invokerIamDisabled') and
           not s.get('reconciling'),'QA revision changed before opening')
    before=grants()
    grant={'role':'roles/run.invoker','members':['allUsers']}
    if not enable and not before:
        log('PASS no direct QA service invoker grants')
        return
    ok(before==([] if enable else [grant]),'unexpected service policy')
    # checks.cli stays read-only. This dedicated writer has one fixed service and binding.
    ok((P,N,R,S)==('mybizdigital-staging','421680894014','asia-southeast1','mbd-newsletter-020f')
       and type(enable) is bool,'staging invoker scope')
    action='add-iam-policy-binding' if enable else 'remove-iam-policy-binding'
    result=subprocess.run(['gcloud','run','services',action,S,'--region='+R,'--project='+P,
        '--member=allUsers','--role=roles/run.invoker','--quiet','--format=json'],
        capture_output=True,stdin=subprocess.DEVNULL,timeout=120)
    if result.returncode:
        raise c.Stop('QA '+action+' failed: '+diagnostic(json.dumps({'error':{'message':result.stderr.decode(errors='replace')}})))
    ok(grants()==([grant] if enable else []),'verify service invoker')
    log('PASS QA invocation', 'open for supervised check' if enable else 'restricted again')
def close():
    if service():
        public(False)
        s=service()
        owns(s)
        ok(not s.get('invokerIamDisabled'),'check service IAM enforcement')
        for _ in range(15):
            status,_,raw=request(s['uri'][8:],ENDPOINT)
            if status in (401,403) and b'"delivery":false' not in raw:
                log('PASS unauthenticated access denied after cleanup')
                return
            time.sleep(4)
        raise c.Stop('review invocation after IAM propagation')
    else:log('QA service absent')
def candidate_version(old,cfg,paths,blobs):
    # Reuse only an exact, finalized version. Do not re-upload or select simply by recency.
    response=fb(SITE+'/versions?pageSize=20')
    for item in response.get('versions',[]):
        if item.get('status')!='FINALIZED' or item.get('name')==old:continue
        name=version(item['name'])
        if int(item.get('fileCount',len(paths)))!=len(paths):continue
        info=fb(name)
        if info.get('status')!='FINALIZED' or info.get('config')!=cfg:continue
        if files(name)==paths:
            log('PASS reusing finalized staging candidate with exact configuration and files')
            return name
    log('No exact candidate. Rebuilding the unpublished draft from the verified baseline.')
    name=stage(old,cfg,paths,blobs)
    finalize(name,old,cfg,paths)
    return name

def validate(s,digest,expected=None):
    owns(s)
    ok(s.get('etag') and not s.get('reconciling') and not s.get('defaultUriDisabled') and
       s.get('ingress')=='INGRESS_TRAFFIC_ALL','QA service state')
    ts=s['trafficStatuses']
    rev=s['latestReadyRevision'].split('/')[-1]
    ok(rev.startswith(S+'-') and rev==s['latestCreatedRevision'].split('/')[-1] and
       len(ts)==1 and ts[0]['percent']==100 and not ts[0].get('tag') and
       ts[0].get('revision',rev).split('/')[-1]==rev and len(s['traffic'])==1 and
       s['traffic'][0]['type']=='TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST','QA traffic drift')
    ok(not s.get('invokerIamDisabled') and not grants() and s['terminalCondition']['state']=='CONDITION_SUCCEEDED','new service IAM')
    t=s['template']
    ok(t['serviceAccount']==c.RUNTIME and len(t['containers'])==1 and not t.get('volumes') and
        not t['scaling'].get('minInstanceCount') and t['scaling']['maxInstanceCount']==1 and
        t['maxInstanceRequestConcurrency']==1 and t['timeout']=='30s','QA scaling')
    a=t['containers'][0]
    ok(a['image']==digest and a.get('command')==['node'] and
       a.get('args')==['-e',load('qa.cjs').decode()],'QA image or command drift')
    actual={x['name']:x for x in a['env']}
    ok(set(actual)=={'GCLOUD_PROJECT','MBD_MODE','MBD_SHA','MBD_END',SECRET} and len(a['env'])==5
       and actual['GCLOUD_PROJECT']['value']==P and actual['MBD_MODE']['value']=='qa-only'
       and re.fullmatch('[0-9a-f]{64}',actual['MBD_SHA']['value']) and actual['MBD_END']['value'].isdigit(),
       'QA variables')
    if expected:
        ok(all(actual[k]['value']==val for k,val in expected.items()),'QA invitation update')
    sec=actual[SECRET]['valueSource']['secretKeyRef']
    ok(prior.ref(sec['secret'],SECRET) and str(sec['version'])=='1','Turnstile binding')
    v=t['vpcAccess']
    ok(v['egress']=='ALL_TRAFFIC' and len(v['networkInterfaces'])==1,'QA routing')
    i=v['networkInterfaces'][0]
    ok(i['network'].split('/')[-1]==network.net and i['subnetwork'].split('/')[-1]==network.sub,'QA subnet')
    ok(s['uri'].startswith('https://'+S+'-'),'QA host')
    host=s['uri'][8:]
    ok(request(host,ENDPOINT)[0] in (401,403),'anonymous access before opening')
    log('PASS existing private QA service, routing, pinned image and Turnstile-only binding')
    return host

def refresh(digest,code,end):
    s=service()
    validate(s,digest)
    t=copy.deepcopy(s['template'])
    t.pop('revision',None)
    values={'MBD_SHA':sha(code.encode()),'MBD_END':str(end)}
    for item in t['containers'][0]['env']:
        if item['name'] in values:item['value']=values[item['name']]
    log('Refreshing the invitation on the existing private QA service')
    op=request(RUN,TARGET+'?updateMask=template','PATCH',{'etag':s['etag'],'name':s['name'],'template':t})
    name=op['name']
    ok(re.fullmatch('projects/('+P+'|'+N+')/locations/'+R+'/operations/[a-zA-Z0-9_.-]+',name),'operation ID')
    for _ in range(72):
        if op.get('done'):break
        time.sleep(5)
        op=request(RUN,'/v2/'+name)
    ok(op.get('done'),'QA service operation pending')
    if op.get('error'):raise c.Stop('QA service refresh '+diagnostic(json.dumps(op)))
    ready=service()
    host=validate(ready,digest,values)
    return host,ready['etag']

def negative(host,code):
    def post(content,key,origin='https://'+WEB):
        status,_,raw=request(host,ENDPOINT,'POST',content,headers={'Origin':origin,'X-MBD-Test':key,'Content-Type':'application/json'})
        return status,raw
    for _ in range(12):
        status,body=post(b'{}','invalid')
        if status==403 and b'"delivery":false' in body:break
        time.sleep(4)
    else:raise c.Stop('QA gate not reachable '+str(status))
    for payload,origin,expected in [(b'{}','https://invalid.example',403),
         (b'{"email":"qa@example.invalid","consent":false}','https://'+WEB,400),
         (b'{"email":"qa@example.invalid","consent":true}','https://'+WEB,403),
         (b'{"email":"other@example.invalid","consent":true}','https://'+WEB,400)]:
        status,body=post(payload,code,origin)
        ok(status==expected and json.loads(body)=={'status':'unavailable','delivery':False},'negative check '+str(status))
    log('PASS denied missing invitation, wrong origin, missing consent, missing proof and other address')
def checksite():
    for _ in range(10):
        status,h,raw=request(WEB,'/?check=020f6')
        if h.get('content-encoding')=='gzip':raw=gzip.decompress(raw)
        if status==200 and TAG in raw and 'noindex' in h.get('x-robots-tag','') and b'https://wa.me/601128194900?' in raw:break
        time.sleep(3)
    else:raise c.Stop('staging home verification')
    status,h,data=request(WEB,ASSET)
    if h.get('content-encoding')=='gzip':data=gzip.decompress(data)
    ok(status==200 and data==load('client.js'),'client file')
def main(mode):
    ok(mode in ('audit','apply','close','rollback'),'mode')
    log('PHASE1-020F.6 v3',mode,P,R,'No email delivery')
    if mode in ('close','rollback'):
        ok(c.cli('config','get-value','project')==P and str(c.cloud('projects','describe',P)['projectNumber'])==N,'project')
        close()
        if mode=='rollback':restore()
        return
    digest=runtime()
    server=service()
    if mode=='audit':
        log('QA service exists',bool(server),'Hosting QA active',current()[1].startswith(PREFIX))
        if server:
            owns(server)
            log('Public invoker',any('allUsers' in b['members'] for b in grants()))
        return
    ok(sys.stdin.isatty() and sys.stdout.isatty(),'run interactively without redirecting output')
    ok(server is not None,'expected existing 020F.6 QA service')
    validate(server,digest)
    args=baseline()
    old=args[0]
    candidate=candidate_version(*args)
    code=secrets.token_hex(32)
    end=int((time.time()+1800)*1000)
    ok(current()[0]==old,'staging changed before refresh')
    host,expected_etag=refresh(digest,code,end)
    ok(current()[0]==old and service()['etag']==expected_etag,'concurrent staging change')
    published=False
    attempted=False
    try:
        public(True,expected_etag)
        negative(host,code)
        ok(current()[0]==old,'concurrent release')
        attempted=True
        release(candidate,PREFIX+old.split('/')[-1])
        published=True
        checksite()
        negative(WEB,code)
        ok(current()[0]==candidate,'unexpected active version')
        prior.private()
        remaining=min(900,int(end/1000-time.time()-20))
        ok(remaining>=120,'invitation window too short')
        log('READY. Keep this terminal open. Private link below. Do not share or screenshot it.')
        log('https://'+WEB+'/#qa-020f6='+code)
        log('Check consent and click Notify me once. After checking the result, return here.')
        log('Press Enter to close public access. Waiting up to',remaining,'seconds.')
        if select.select([sys.stdin],[],[],remaining)[0]:sys.stdin.readline()
        log('Closing the QA window. Please wait for the final status.')
    except BaseException:
        if published:log('Post-release interruption. Checking rollback.')
        raise
    finally:
        failed=sys.exc_info()[0] is not None
        try:close()
        finally:
            if failed and attempted and current()[0]==candidate:restore()
    log('DONE QA service restricted. Staging footer disabled for ordinary visitors. No email sent.')
    log('Report the inline result separately. Browser success is not inferred by this script.')
if __name__=='__main__':
    try:main(sys.argv[1] if len(sys.argv)==2 else 'audit' if len(sys.argv)==1 else '')
    except (Exception,KeyboardInterrupt) as e:
        log('HOLD',str(e) if isinstance(e,(network.Hold,c.Stop)) else type(e).__name__+' at step '+str(__import__('traceback').extract_tb(e.__traceback__)[-1].lineno))
        log('If interrupted during access, use python3 ~/mbd-020f6-v3.zip close')
        log('For status use python3 ~/mbd-020f6-v3.zip audit')
        sys.exit(1)
