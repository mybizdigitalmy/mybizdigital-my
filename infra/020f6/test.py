import json,subprocess,runpy,sys,io,copy,contextlib
from unittest.mock import patch
from pathlib import Path
sys.argv[0]=sys.argv[1]
sys.path.insert(0,sys.argv[0])
d=runpy.run_path(sys.argv[0])['main'].__globals__
def run(case):
    host=d['S']+'-example.run.app'
    old=d['SITE']+'/versions/3c5010test'
    new=d['SITE']+'/versions/candidate'
    active=old
    msg='staging 1ef5be3'
    versions={}
    data={}
    grants=[]
    first=d['S']+'-00001-test'
    env=[dict(name=k,value=v) for k,v in [('GCLOUD_PROJECT',d['P']),('MBD_MODE','qa-only'),('MBD_SHA','0'*64),('MBD_END','1')]]+[d['prior'].secret(d['SECRET'])]
    svc=dict(name=d['TARGET'][4:],uri='https://'+host,terminalCondition={'state':'CONDITION_SUCCEEDED'},
        labels={d['MARK']:'synthetic'},ingress='INGRESS_TRAFFIC_ALL',etag='one',
        trafficStatuses=[dict(percent=100,revision=first)],traffic=[dict(type='TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST')],
        latestReadyRevision=first,latestCreatedRevision=first,
        template=dict(containers=[dict(env=env,command=['node'],args=['-e',d['load']('qa.cjs').decode()],image='digest')],
           serviceAccount=d['c'].RUNTIME,scaling={'maxInstanceCount':1},maxInstanceRequestConcurrency=1,timeout='30s',vpcAccess=d['prior'].VPC))
    if case=='foreign':svc['labels']={}
    if case=='extra':env.append(dict(name='OTHER',value='bad'))
    if case=='image':svc['template']['containers'][0]['image']='other'
    if case=='traffic':svc['trafficStatuses'][0]['tag']='other'
    if case=='missing':svc=None
    hits=[]
    events=[]
    raw={'/'+p.name:p.read_bytes() for p in Path(sys.argv[2]).glob('*.html')}
    versions[old]={k:d['sha'](v) for k,v in raw.items()}
    versions[old].update({'/demo'+str(i):'a'*64 for i in range(175)})
    versions[old]['/robots.txt']='b'*64
    if case=='drift':msg='unrelated';active=d['SITE']+'/versions/new'
    cfg={'headers':[{'glob':'**','headers':{'X-Robots-Tag':'noindex'}}]}
    def process(args,**kw):
        assert args[:3]==['gcloud','run','services'] and args[4]=='mbd-newsletter-020f'
        assert '--project=mybizdigital-staging' in args and '--region=asia-southeast1' in args
        if args[3]!='get-iam-policy':
            assert args[3] in ['add-iam-policy-binding','remove-iam-policy-binding']
            assert set(args[5:])=={'--project=mybizdigital-staging','--region=asia-southeast1','--member=allUsers','--role=roles/run.invoker','--quiet','--format=json'}
            if args[3]=='add-iam-policy-binding':
                assert not grants
                if case=='deny':return subprocess.CompletedProcess(args,1,b'',b'PERMISSION_DENIED')
                events.append('public')
                grants.append(dict(role='roles/run.invoker',members=['allUsers']))
            else:
                assert grants
                grants.clear()
                events.append('closed')
        return subprocess.CompletedProcess(args,0,json.dumps({'bindings':grants}),'')
    def req(h,p,method='GET',body=None,missing=False,headers=None):
        nonlocal svc,active,msg
        if h==d['FIRE']:
            if p.endswith('/'+d['SITE']):return {'name':'projects/'+d['N']+'/'+d['SITE'],'defaultUrl':'https://'+d['WEB']}
            if '/releases?' in p:
                if method=='POST':
                    active=p.split('versionName=')[1]; msg=body['message']
                    hits.append(active)
                return {'releases':[{'version':{'name':active},'message':msg}]}
            if p.endswith(old) or p.endswith('versions/new'):return {'status':'FINALIZED','config':cfg,'fileCount':len(versions[old])}
            if '/files?' in p:
                v=old if old in p else new
                return {'files':[dict(path=k,hash=v0) for k,v0 in versions[v].items()]}
            if p.endswith('/versions?pageSize=20'):
                if case=='reuse':
                    _,config,paths,blobs=d['baseline']()
                    versions[new]=paths
                    import gzip
                    data.update({k:gzip.decompress(v) for k,v in blobs.items()})
                    return {'versions':[dict(name=new,status='FINALIZED')]}
                return {}
            if p.endswith(new):
                return {'status':'FINALIZED','config':d['baseline']()[1]}
            if p.endswith('/versions'):
                assert body=={'status':'CREATED'} and svc and not grants
                events.append('draft')
                if case=='400':raise d['c'].Stop('HTTP 400')
                return {'name':new,'status':'CREATED'}
            if p.endswith(':populateFiles'):
                versions[new]=body['files']
                return {'uploadRequiredHashes':list(set(versions[new].values())-set(versions[old].values())),'uploadUrl':'https://'+d['UP']+'/upload/'+new+'/files'}
            if method=='PATCH':
                assert p.endswith('?updateMask=status,config') and svc and not grants
                assert body['config']['rewrites']==[{'glob':'/api/newsletter','run':{'serviceId':'mbd-newsletter-020f','region':'asia-southeast1'}}]
                assert body['status']=='FINALIZED'
                events.append('final')
                if case=='reject':raise d['c'].Stop('rejected config')
                if case=='mismatch':return {'status':'FINALIZED','config':cfg}
                return body
        if h==d['UP']:
            assert p.endswith(d['sha'](body));import gzip;data[d['sha'](body)]=gzip.decompress(body);return {}
        if h==d['RUN']:
            if method=='GET':return svc
            assert p==d['TARGET']+'?updateMask=template' and method=='PATCH' and body['etag']==svc['etag']
            assert not grants
            assert body['name']==svc['name']
            clone=copy.deepcopy(svc['template'])
            for a,b in zip(clone['containers'][0]['env'],body['template']['containers'][0]['env']):
                if a['name'] in ('MBD_SHA','MBD_END'):
                    assert a['value']!=b['value']
                    a['value']=b['value']
            assert clone==body['template']
            events.append('refresh')
            svc.update(template=clone,etag='two')
            return {'name':'projects/'+d['N']+'/locations/'+d['R']+'/operations/test','done':True}
        if h==d['WEB'] and p!=d['ENDPOINT']:
            k='/index.html' if p.startswith('/?') or p=='/' else p
            v=raw[k] if active==old else data[versions[new][k]]
            if case=='badclient' and k==d['ASSET']:v=b'wrong'
            return 200,{'x-robots-tag':'noindex'},v
        assert h in (host,d['WEB']) and p==d['ENDPOINT']
        if not grants:return 403,{},b'denied'
        if case=='interrupt':raise KeyboardInterrupt()
        return (400 if b'false' in body or b'other' in body else 403),{},b'{"status":"unavailable","delivery":false}'
    with patch.object(d['time'],'sleep',lambda t:None),patch.dict(d,dict(request=req,runtime=lambda:'digest')),patch.object(d['prior'],'private',lambda:None),patch.object(subprocess,'run',process),patch.object(sys.stdin,'isatty',return_value=True),patch.object(d['select'],'select',return_value=([],[],[])),contextlib.redirect_stdout(io.StringIO()) as buf,patch.object(buf,'isatty',return_value=True):
        try:d['main']('apply')
        except (KeyboardInterrupt,d['c'].Stop):
            assert case in ('badclient','drift','interrupt','400','reject','mismatch','foreign','image','traffic','extra','missing','deny')
            if case=='400':assert events==['draft']
            if case in ['reject','mismatch']:assert events==['draft','final']
            assert not grants
            if case=='badclient':assert hits==[new,old]
            else:assert not hits
        else:
            assert case in ('pass','reuse') and active==new and not grants and events==(['draft','final'] if case=='pass' else [])+['refresh','public','closed']
            assert versions[new]['/demo10']==versions[old]['/demo10']
            d['restore']()
            assert active==old
    print('PASS',case)
for case in ('pass','reuse','drift','badclient','interrupt','400','reject','mismatch','foreign','image','traffic','extra','missing','deny'):run(case)

error=b'{"error":{"status":"INVALID_ARGUMENT","message":"Cloud Run service does not exist example@invalid.test","details":[{"fieldViolations":[{"field":"version.config.rewrites","description":"bad privatevaluehere"}]}]}}'
safe=d['diagnostic'](error)
assert 'INVALID_ARGUMENT' in safe and 'rewrite' in safe and '@' not in safe and 'privatevaluehere' not in safe
print('PASS redaction')

with patch.object(subprocess,'run') as mock:
    try:d['c'].cloud('run','services','add-iam-policy-binding',d['S'])
    except d['c'].Stop as e:assert str(e)=='Unexpected operation' and not mock.called
    else:raise AssertionError('read-only guard removed')
print('PASS original read-only guard still active')
