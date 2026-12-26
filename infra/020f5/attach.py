"""020F.5 private staging only. No build, public routes, email or IAM writes."""
import copy, hashlib, http.client, ipaddress, json, re, sys, time, zipfile
import checks as c
import network
ok=c.require
P,R,S,N=c.PROJECT,c.REGION,c.SVC,c.NUMBER
OLD=S+'-00001-p9b'
ROOT=f'projects/{P}/locations/{R}/services/{S}'
HOST=f'{S}-{N}.{R}.run.app'
REPO=f'{R}-docker.pkg.dev/{P}/cloud-run-source-deploy/{S}'
KEY='MBD_STAGING_BREVO_KEY'
ORIG=['MBD_STAGING_QUOTA_KEY','MBD_STAGING_TURNSTILE_KEY']
LABEL='mbd-phase-020f5'
VPC={'egress':'ALL_TRAFFIC','networkInterfaces':[{'network':network.net,'subnetwork':network.sub}]}
def log(*a): print(*a,flush=True)
def request(host,path,kind='access',payload=None):
    headers={}
    if kind:
        headers['Authorization']='Bearer '+c.cli('auth','print-'+kind+'-token','--project='+P)
    conn=http.client.HTTPSConnection(host,timeout=50)
    try:
        if payload is not None:
            ok(host=='run.googleapis.com' and path=='/v2/'+ROOT+'?updateMask=template','write target')
            headers['Content-Type']='application/json'
            conn.request('PATCH',path,json.dumps(payload),headers)
        else:
            conn.request('GET',path,headers=headers)
        r=conn.getresponse()
        body=r.read(1048576)
        if not kind or (host==HOST and path=='/api/newsletter'): return r.status
        ok(r.status==200,'HTTP '+str(r.status)+' '+('Run API' if kind=='access' else 'private check'))
        return json.loads(body)
    finally: conn.close()

def iam():
    p,_=c.guard()
    ok(not c.grants(p,c.OLD) and c.grants(p,c.MEMBER),'builder or default grants changed')
    role=c.cloud('iam','roles','describe','mbdNewsletterBackend')
    ok(set(role['includedPermissions'])=={'datastore.databases.get','datastore.entities.get',
       'datastore.entities.create','datastore.entities.update'} and not role.get('deleted'),'runtime role')
    for name in ORIG+[KEY,'MBD_STAGING_RECIPIENT']:
        b=c.cloud('secrets','get-iam-policy',name).get('bindings',[])
        ok(len(b)==1 and b[0]['role']=='roles/secretmanager.secretAccessor' and
           b[0]['members']==['serviceAccount:'+c.RUNTIME] and not b[0].get('condition'),'secret policy')
    log('PASS direct staging project, runtime, builder grants and four secret policies')

def private():
    policy=c.cloud('run','services','get-iam-policy',S,c.REGION_ARG)
    ok(not policy.get('bindings'),'review direct service grants')
    ok(request(HOST,'/check-020f5',None) in (401,403),'anonymous invocation was not denied')

def pinned():
    r=c.cloud('run','revisions','describe',OLD,c.REGION_ARG)
    ok(r['metadata']['name']==OLD and r['spec']['serviceAccountName']==c.RUNTIME,'original revision')
    d=r['status']['imageDigest']
    ok(re.fullmatch(re.escape(REPO)+r'@sha256:[0-9a-f]{64}',d),'original image digest')
    return d

def secret(k):
    return {'name':k,'valueSource':{'secretKeyRef':{'secret':k,'version':'1'}}}
def script():
    with zipfile.ZipFile(sys.argv[0]) as f: return f.read('probe.js').decode()
def ref(s,name):
    return s==name or s in ('projects/'+P+'/secrets/'+name,'projects/'+N+'/secrets/'+name)
def inspect(s,digest):
    ok(s['name'] in (ROOT,ROOT.replace('/'+P+'/', '/'+N+'/')) and s.get('etag')
       and not s.get('invokerIamDisabled') and not s.get('defaultUriDisabled'),'service identity or IAM')
    rev=s['latestReadyRevision'].split('/')[-1]
    ok(not s.get('reconciling') and s['latestCreatedRevision'].split('/')[-1]==rev and
       s['terminalCondition']['state']=='CONDITION_SUCCEEDED','revision not stable')
    t=s['template']
    ts=s['trafficStatuses']
    ok(len(ts)==1 and ts[0]['percent']==100 and not ts[0].get('tag') and
       ts[0].get('revision',rev).split('/')[-1]==rev and len(s['traffic'])==1 and
       s['traffic'][0]['type']=='TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST','traffic changed')
    ok(t['serviceAccount']==c.RUNTIME and len(t['containers'])==1 and not t.get('volumes') and
       t['scaling']['maxInstanceCount']==1 and not t['scaling'].get('minInstanceCount') and
       t['maxInstanceRequestConcurrency']==1 and t['timeout']=='20s','runtime configuration')
    a=t['containers'][0]
    state=t.get('labels',{}).get(LABEL,'original')
    ok(state in ('original','probe','attached','restored'),'phase marker')
    if state=='original':
        ok(rev==OLD,'unexpected starting revision')
    else: ok(a['image']==digest,'image drift')
    if state in ('probe','attached'):
        v=t['vpcAccess']
        ok(v['egress']=='ALL_TRAFFIC' and not v.get('connector') and len(v['networkInterfaces'])==1,'routing')
        i=v['networkInterfaces'][0]
        for key,obj,path in [('network',network.net,'global/networks/'),('subnetwork',network.sub,'regions/'+R+'/subnetworks/')]:
            ok(i[key]==obj or any(i[key]=='projects/'+project+'/'+path+obj for project in (P,N)),'network drift')
        ok(not i.get('tags'),'network tags')
    else: ok(not t.get('vpcAccess'),'unexpected original network')
    env={x['name']:x for x in a['env']}
    ok(len(env)==len(a['env']) and env['GCLOUD_PROJECT']['value']==P,'project binding')
    if state=='probe':
        ok(a.get('command')==['node'] and a.get('args')==['-e',script()] and
           set(env)=={'GCLOUD_PROJECT','EXPECTED_SHA','CHECK_UNTIL',KEY},'probe configuration')
        names=[KEY]
    else:
        ok(not a.get('command') and not a.get('args') and set(env)==set(ORIG+['GCLOUD_PROJECT','MBD_STAGING_LIST'])
           and env['MBD_STAGING_LIST']['value']=='4','020D application configuration')
        names=ORIG
    for k in names:
        x=env[k]['valueSource']['secretKeyRef']
        ok(ref(x['secret'],k) and str(x['version'])=='1','secret binding drift')
    log('PASS private template',state,rev)
    return state

def read(): return request('run.googleapis.com','/v2/'+ROOT)
def template(s,digest,target,sha):
    t=copy.deepcopy(s['template'])
    t.pop('revision',None)
    for key in ('annotations','labels'):
        t[key]={k:v for k,v in t.get(key,{}).items() if not k.startswith(('run.googleapis.com/','serving.knative.dev/','autoscaling.knative.dev/','cloud.googleapis.com/'))}
    t['labels'][LABEL]=target
    t['vpcAccess']=VPC
    a=t['containers'][0]
    a['image']=digest
    a['env']=[{'name':'GCLOUD_PROJECT','value':P}]
    if target=='probe':
        a.update(command=['node'],args=['-e',script()])
        a['env'] += [secret(KEY),{'name':'EXPECTED_SHA','value':sha},
                     {'name':'CHECK_UNTIL','value':str(int(time.time()+900)*1000)}]
    else:
        a.pop('command',None)
        a.pop('args',None)
        a['env'] += [{'name':'MBD_STAGING_LIST','value':'4'}]+[secret(k) for k in ORIG]
        if target=='restored': t.pop('vpcAccess',None)
    return t

def change(s,digest,target,sha=''):
    log('Updating private revision to',target,'using the pinned 020D image')
    data={'name':s['name'],'etag':s['etag'],'template':template(s,digest,target,sha)}
    op=request('run.googleapis.com','/v2/'+ROOT+'?updateMask=template',payload=data)
    name=op['name']
    ok(re.fullmatch('projects/('+P+'|'+N+')/locations/'+R+'/operations/[a-zA-Z0-9_.-]+',name),'operation ID')
    for _ in range(75):
        if op.get('done'): break
        time.sleep(5)
        op=request('run.googleapis.com','/v2/'+name)
    ok(op.get('done'),'revision pending. Use audit')
    if op.get('error'):
        raise c.Stop('revision failed, code '+str(op['error'].get('code'))+'. Inspect Cloud Run revisions.')
    result=read()
    ok(inspect(result,digest)==target,'unexpected revision')
    return result

def check_probe(s,sha):
    private()
    env={x['name']:x.get('value') for x in s['template']['containers'][0]['env']}
    ok(env['EXPECTED_SHA']==sha,'address changed')
    rev=s['latestReadyRevision'].split('/')[-1]
    for _ in range(10):
        data=request(HOST,'/check-020f5','identity')
        ok(data.get('revision')==rev,'unexpected responding revision')
        value=data.get('result')
        if value=='verified':
            log('PASS exact NAT IPv4 and Brevo GET for staging list 4')
            return
        if value!='ip_wait':
            safe=value if re.fullmatch(r'wrong_ip|wrong_list|closed|brevo_(?:[0-9]{3}|unavailable)',str(value)) else 'unexpected'
            raise c.Stop('private verification '+safe)
        log('Waiting for Direct VPC startup')
        time.sleep(9)
    raise c.Stop('IP check unavailable')

def main(mode):
    ok(mode in ('audit','apply','rollback'),'expected audit, apply or rollback')
    log('020F.5',mode,P,R,'private service only')
    iam()
    digest=pinned()
    s=read()
    state=inspect(s,digest)
    if mode=='rollback':
        if state in ('probe','attached'):
            change(s,digest,'restored')
        private()
        log('PASS original application configuration. NAT and IP remain allocated.')
        return
    private()
    addr=network.audit()
    ok(ipaddress.IPv4Address(addr).is_global,'expected public IPv4')
    sha=hashlib.sha256(addr.encode()).hexdigest()
    if mode=='audit' or state=='attached':
        log('STATUS',state,'No writes. Status alone does not prove Brevo access.')
        return
    if state!='probe':
        ok(c.cloud('secrets','versions','describe','1','--secret='+KEY)['state']=='ENABLED','Brevo metadata')
        s=change(s,digest,'probe',sha)
    try:
        check_probe(s,sha)
    except (Exception,KeyboardInterrupt):
        log('Verification incomplete. Restoring prior application without VPC.')
        change(s,digest,'restored')
        raise
    change(s,digest,'attached')
    private()
    iam()
    ok(request(HOST,'/api/newsletter','identity') in (400,404),'unexpected private website response')
    log('DONE 020F.5 private 020D attached. Probe revision has no traffic. No website release or email.')

if __name__=='__main__':
    try:
        main(sys.argv[1] if len(sys.argv)==2 else 'audit' if len(sys.argv)==1 else '')
    except (Exception,KeyboardInterrupt) as e:
        log('HOLD',str(e) if isinstance(e,(network.Hold,c.Stop)) else type(e).__name__)
        log('No blind retry. Check python3 ~/mbd-020f5.zip audit and Cloud Run revisions.')
        sys.exit(1)
