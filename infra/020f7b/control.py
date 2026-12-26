"""PHASE1-020F.7B supervised staging only. Never retry a delivery."""
import copy,getpass,http.client,json,re,secrets,select,subprocess,sys,time,warnings,gzip
import base as b,checks as c,prior
from base import P,N,R,S,WEB,RUN,TARGET,ENDPOINT,SECRET,ok,log,sha,load
REC='MBD_STAGING_RECIPIENT'
KEY='MBD_STAGING_BREVO_KEY'
QUOTA='MBD_STAGING_QUOTA_KEY'
ASSET='/assets/doi-020f7b.js'
TAG=b.TAG.replace(b.ASSET.encode(),ASSET.encode())
LABEL='020F.7B single test base '
def owner():
    p,_=c.guard()
    ok(not c.grants(p,c.OLD),'default account permissions changed')
def reserved():
    v=record('website-020f7b-once')
    ok(v is None or int(v)>4,'unexpected replacement version')
    return v
def record(key):
    # Read only the dedicated one-shot record, never the contact collection.
    conn=http.client.HTTPSConnection('firestore.googleapis.com',timeout=30)
    try:
        path='/v1/projects/'+P+'/databases/(default)/documents/newsletterConsent/'+key
        conn.request('GET',path,headers={'Authorization':'Bearer '+c.cli('auth','print-access-token','--project='+P)})
        r=conn.getresponse()
        data=json.loads(r.read(16384))
        if r.status==404 and data.get('error',{}).get('status')=='NOT_FOUND':return None
        ok(r.status==200 and data['fields']['purpose']['stringValue']=='staging-020f','reservation unavailable')
        v=data['fields']['version']['stringValue']
        ok(v.isdigit() and int(v)>=3,'reservation version')
        return v
    finally:conn.close()
def recipient():
    warnings.simplefilter('error',getpass.GetPassWarning)
    log('Use a different working inbox you control. Input is hidden. Enter alone cancels before saving.')
    a=getpass.getpass('New test email: ').strip()
    ok(a and a.isascii() and len(a)<=254 and a.count('@')==1,'cancelled or invalid email')
    left,domain=a.split('@')
    ok(len(left)<=64 and re.fullmatch(r"[A-Za-z0-9_+%'-]+(?:[.][A-Za-z0-9_+%'-]+)*",left)
       and '.' in domain and re.fullmatch('[a-zA-Z]{2,63}',domain.split('.')[-1])
       and domain.lower().split('.')[-1] not in ('invalid','test','example','local')
       and all(re.fullmatch('[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?',x) for x in domain.split('.')),'check address format')
    ok(a==getpass.getpass('Retype the same address: ').strip(),'email mismatch')
    result=subprocess.run(['gcloud','secrets','versions','add',REC,'--data-file=-','--project='+P,
       '--format=json','--quiet'],input=a.encode(),capture_output=True,timeout=120)
    ok(result.returncode==0,'recipient version creation uncertain')
    name=json.loads(result.stdout)['name']
    v=name.split('/')[-1]
    ok(v.isdigit() and int(v)>4 and name in ['projects/'+x+'/secrets/'+REC+'/versions/'+v for x in (N,P)],'recipient pin')
    log('PASS pinned the new staging recipient version',v)
    return v
def prepare():
    old,msg=b.current()
    ok(msg.startswith(b.PREFIX),'expected the completed 020F.6 release')
    meta=b.fb(old)
    cfg=meta['config']
    ok(meta['status']=='FINALIZED' and cfg['rewrites']==[{'glob':ENDPOINT,'run':{'serviceId':S,'region':R}}]
       and any(h.get('glob')=='**' and 'noindex' in str(h).lower() for h in cfg['headers']),'staging route')
    paths=b.files(old)
    ok(len(paths)==int(meta['fileCount']) and b.ASSET in paths and ASSET not in paths and ENDPOINT not in paths,'Hosting inventory')
    b.checksite()
    # Change only the homepage module reference, keep all other pages byte-identical.
    status,h,raw=b.request(WEB,'/',headers={'Accept-Encoding':'gzip'})
    html=gzip.decompress(raw) if h.get('content-encoding')=='gzip' else raw
    ok(status==200 and 'noindex' in h.get('x-robots-tag','') and html.count(b.TAG)==1 and
       b'https://wa.me/601128194900?' in html and b'id="newsletter-status"' in html and
       paths['/index.html'] in {sha(raw),sha(gzip.compress(html,compresslevel=9,mtime=0))},'staging homepage mismatch')
    blobs={}
    for k,data in [('/index.html',html.replace(b.TAG,TAG)),(ASSET,load('client7.js'))]:
        packed=gzip.compress(data,compresslevel=9,mtime=0)
        paths[k]=sha(packed)
        blobs[paths[k]]=packed
    draft=b.stage(old,cfg,paths,blobs)
    b.finalize(draft,old,cfg,paths)
    return old,draft,msg[len(b.PREFIX):]
def restore_site():
    current,msg=b.current()
    if not msg.startswith(LABEL):return
    previous,base=msg[len(LABEL):].split(' ')
    old=b.version(b.SITE+'/versions/'+previous)
    b.version(b.SITE+'/versions/'+base)
    ok(b.fb(old)['status']=='FINALIZED' and b.current()[0]==current,'rollback release changed')
    b.release(old,b.PREFIX+base)
    log('PASS previous Hosting version restored')
def check_site():
    for _ in range(15):
        status,h,data=b.request(WEB,'/?test=020f7b')
        if h.get('content-encoding')=='gzip':data=gzip.decompress(data)
        if status==200 and TAG in data and 'noindex' in h.get('x-robots-tag','') and b'https://wa.me/601128194900?' in data:break
        time.sleep(3)
    else:raise c.Stop('website update not verified')
    status,h,data=b.request(WEB,ASSET)
    if h.get('content-encoding')=='gzip':data=gzip.decompress(data)
    ok(status==200 and data==load('client7.js'),'test client mismatch')
def fixed(s,digest):
    b.owns(s)
    t=s['template']
    ok(s.get('etag') and not s.get('reconciling') and not s.get('invokerIamDisabled') and
       s['latestCreatedRevision']==s['latestReadyRevision'] and len(s['trafficStatuses'])==1 and
       s['trafficStatuses'][0]['percent']==100 and not s['trafficStatuses'][0].get('tag') and
       len(s['traffic'])==1 and s['traffic'][0]['type']=='TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST' and
       not b.grants() and t['serviceAccount']==c.RUNTIME and not t.get('volumes') and
       t['scaling']['maxInstanceCount']==1 and not t['scaling'].get('minInstanceCount') and
       t['maxInstanceRequestConcurrency']==1 and t['timeout']=='30s' and len(t['containers'])==1,'service drift')
    a=t['containers'][0]
    ok(a['command']==['node'] and a['image']==digest and not a.get('volumeMounts'),'container drift')
    v=t['vpcAccess']
    ok(v['egress']=='ALL_TRAFFIC' and len(v['networkInterfaces'])==1,'Direct VPC')
    i=v['networkInterfaces'][0]
    ok(i['network'].split('/')[-1]==b.network.net and i['subnetwork'].split('/')[-1]==b.network.sub,'network drift')
    ok(re.fullmatch('https://'+S+'-[a-z0-9.-]+[.]run[.]app',s['uri']),'private host')
    return a
def patch(s,t):
    t.pop('revision',None)
    op=b.request(RUN,TARGET+'?updateMask=template','PATCH',{'etag':s['etag'],'name':s['name'],'template':t})
    name=op['name']
    ok(re.fullmatch('projects/('+P+'|'+N+')/locations/'+R+'/operations/[a-zA-Z0-9_.-]+',name),'operation identity')
    for _ in range(75):
        if op.get('done'):break
        time.sleep(5)
        op=b.request(RUN,'/v2/'+name)
    ok(op.get('done') and not op.get('error'),'check revision readiness '+b.diagnostic(json.dumps(op)))
    return b.service()
def mount(s,digest,v,op,code,end):
    b.validate(s,digest)
    t=copy.deepcopy(s['template'])
    a=t['containers'][0]
    a['args']=['-e',load('server.cjs').decode()]
    values={'GCLOUD_PROJECT':P,'OP_SHA':sha(op.encode()),'RECIPIENT_VERSION':v,
            'MBD_020F':'one-confirmation' if code else 'read-only',
            'MBD_TEST_SHA256':sha(code.encode()) if code else 'disabled','MBD_TEST_UNTIL_MS':str(end)}
    pins={REC:v,KEY:'1',QUOTA:'1',SECRET:'1'}
    a['env']=[{'name':k,'value':x} for k,x in values.items()]
    for key,version in pins.items():
        item=prior.secret(key)
        item['valueSource']['secretKeyRef']['version']=version
        a['env'].append(item)
    old=prior.secret(REC)
    old['name']='BOUNCED_RECIPIENT'
    old['valueSource']['secretKeyRef']['version']='4'
    a['env'].append(old)
    current=patch(s,t)
    live=fixed(current,digest)
    ok(live['args']==a['args'] and len(live['env'])==len(a['env']),'runtime code or environment')
    actual={e['name']:e for e in live['env']}
    ok(all(actual[k]['value']==x for k,x in values.items()),'window parameters')
    for k,x in pins.items():
        ref=actual[k]['valueSource']['secretKeyRef']
        ok(prior.ref(ref['secret'],k) and str(ref['version'])==x,'secret version drift')
    oldref=actual['BOUNCED_RECIPIENT']['valueSource']['secretKeyRef']
    ok(prior.ref(oldref['secret'],REC) and str(oldref['version'])=='4','prior recipient pin')
    return current
def restore_app(digest):
    s=b.service()
    a=fixed(s,digest)
    if a['args']==['-e',load('qa.cjs').decode()]:
        b.validate(s,digest)
        return
    ok(a['args']==['-e',load('server.cjs').decode()],'unknown revision. Keep private.')
    t=copy.deepcopy(s['template'])
    a=t['containers'][0]
    a['args']=['-e',load('qa.cjs').decode()]
    a['env']=[{'name':k,'value':x} for k,x in [('GCLOUD_PROJECT',P),('MBD_MODE','qa-only'),
      ('MBD_SHA',sha(secrets.token_bytes(32))),('MBD_END','0')]]+[prior.secret(SECRET)]
    b.validate(patch(s,t),digest)
    log('PASS private synthetic app restored without mail bindings')
def inspect(s,op):
    host=s['uri'][8:]
    ok(re.fullmatch(S+'-[a-z0-9.-]+[.]run[.]app',host),'private QA host')
    auth=c.cli('auth','print-identity-token','--project='+P)
    for _ in range(9):
        status,_,body=b.request(host,'/operator-020f7b',headers={'Authorization':'Bearer '+auth,'X-MBD-Operator':op})
        if status==200:
            result=json.loads(body).get('status')
            if result in ('absent','pending','confirmed','existing','review','previous','wrong-list','same-inbox'):return result
        if status in (401,403):break
        time.sleep(7)
    raise c.Stop('private read check unavailable. Never resend.')
def negative(host,code):
    def post(body,key,origin='https://'+WEB):
        return b.request(host,ENDPOINT,'POST',body,headers={'Origin':origin,'X-MBD-Test':key,'Content-Type':'application/json'})
    for _ in range(30):
        status,_,raw=post(b'{}','invalid')
        if status==403 and b'"unavailable"' in raw:break
        time.sleep(4)
    else:raise c.Stop('temporary access not verified')
    for body,origin,want in [(b'{}','https://invalid.example',403),
        (b'{"email":"qa@example.invalid","consent":false}','https://'+WEB,400),
        (b'{"email":"other@example.invalid","consent":true}','https://'+WEB,429)]:
        status,_,raw=post(body,code,origin)
        ok(status==want and json.loads(raw)=={'status':'unavailable'},'negative check '+str(status))
    log('PASS denied invalid invitation, origin, consent and test input')
def window(code,end):
    remaining=min(600,int(end/1000-time.time()-45))
    ok(remaining>=120,'test window too short')
    # Avoid displaying the private link in ordinary scrollback.
    try:
        print('\033[?1049h\033[H\033[2J',end='')
        log('READY | PRIVATE. Do not share this screen or URL. Open the whole link now.')
        log('https://'+WEB+'/?test=020f7b#test-020f7b='+code)
        log('Type the same address. Tick consent and click Notify me ONCE.')
        log('After the inline result, press Enter here immediately. Do not resubmit.')
        log('The window will close in at most',remaining,'seconds while connected.')
        if select.select([sys.stdin],[],[],remaining)[0]:sys.stdin.readline()
    finally:
        print('\033[2J\033[?1049l',end='',flush=True)
def report(s,op,wait):
    result=inspect(s,op)
    if result=='pending' and wait:
        log('One request reserved. Check inbox and spam. Confirm using the email link once.')
        log('Press Enter AFTER confirming. After 5 minutes use check later. Never resend.')
        if select.select([sys.stdin],[],[],300)[0]:sys.stdin.readline()
        for i in range(4):
            result=inspect(s,op)
            if result!='pending':break
            if i<3:time.sleep(5)
    if result=='confirmed':log('PASS exact test address in Brevo list 4 only, email not blocklisted.')
    elif result=='pending':log('PENDING. Delivery or confirmation not verified. Use check only. No resend.')
    elif result=='absent':log('No send reservation or contact found. Review the inline result before any retry.')
    else:log('HOLD contact state needs review. Do not retry.')
def private_cleanup(digest):
    try:b.close()
    finally:restore_site()
    restore_app(digest)
def start(mode):
    ok(mode in ('apply','check','close','audit'),'mode')
    log('020F.7B',P,R,mode)
    if mode=='close':
        ok(c.cli('config','get-value','project')==P and str(c.cloud('projects','describe',P)['projectNumber'])==N,'staging only')
        private_cleanup(prior.pinned())
        log('DONE closed. Use check only.')
        return
    owner()
    digest=b.runtime()
    ok(record('website-020f-once')=='4','original reservation must still reference version 4')
    lock=reserved()
    if mode=='audit':
        s=b.service()
        b.owns(s)
        log('Reserved',bool(lock),'test hosting',b.current()[1].startswith(LABEL),'direct bindings',len(b.grants()))
        return
    if mode=='check' and not lock:
        log('No reservation found. No email requested by check. Review any interruption first.')
        return
    if mode=='apply':
        ok(not lock,'a reservation already exists. Use check only')
        ok(sys.stdin.isatty() and sys.stdout.isatty(),'use an interactive terminal')
    b.validate(b.service(),digest)
    ok(c.cloud("secrets","versions","describe","4","--secret="+REC)["state"]=="ENABLED","previous version unavailable")
    for k in [KEY,QUOTA]:
        ok(c.cloud('secrets','versions','describe','1','--secret='+k)['state']=='ENABLED','secret version disabled')
    if mode=='apply':
        ok(b.current()[1].startswith(b.PREFIX),'expected the 020F.6 staging release')
        v=recipient()
    else:v=lock
    op=secrets.token_hex(32)
    code=secrets.token_hex(32) if mode=='apply' else ''
    end=int((time.time()+1800)*1000) if code else 0
    try:
        log('Preparing private staging revision. No email is sent by setup.')
        s=mount(b.service(),digest,v,op,code,end)
        if mode=='check':
            report(s,op,False)
            return
        status=inspect(s,op)
        ok(status=='absent','recipient already exists or verification failed ('+status+'). No send.')
        log('PASS recipient absent in Brevo and no replacement reservation.')
        old,draft,base=prepare()
        host=s['uri'][8:]
        ok(b.current()[0]==old and not reserved(),'concurrent changes')
        try:
            b.public(True,s['etag'])
            negative(host,code)
            ok(b.current()[0]==old,'staging release drift')
            b.release(draft,LABEL+old.split('/')[-1]+' '+base)
            check_site()
            negative(WEB,code)
            ok(b.current()[0]==draft and b.service()['latestReadyRevision']==s['latestReadyRevision'],'concurrent release')
            prior.private()
            window(code,end)
        finally:
            log('Closing test access now. IAM propagation can take several minutes.')
            try:b.close()
            finally:restore_site()
        report(s,op,True)
    finally:
        # Revoke first, including when the operation failed or was interrupted.
        if b.grants():b.close()
        restore_app(digest)
    log('DONE supervised window closed. No production changes.')
if __name__=='__main__':
    try:start(sys.argv[1] if len(sys.argv)==2 else 'audit' if len(sys.argv)==1 else '')
    except (Exception,KeyboardInterrupt) as e:
        log('HOLD',str(e) if isinstance(e,(c.Stop,b.network.Hold)) else type(e).__name__+' step '+str(__import__('traceback').extract_tb(e.__traceback__)[-1].lineno))
        log('Never resubmit. If interrupted during testing run python3 ~/mbd-020f7b.zip close')
        log('For membership only run python3 ~/mbd-020f7b.zip check')
        sys.exit(1)
