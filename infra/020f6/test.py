import runpy,sys,io,copy,contextlib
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
    svc=None
    hits=[]
    raw={'/'+p.name:p.read_bytes() for p in Path(sys.argv[2]).glob('*.html')}
    versions[old]={k:d['sha'](v) for k,v in raw.items()}
    versions[old].update({'/demo'+str(i):'a'*64 for i in range(175)})
    versions[old]['/robots.txt']='b'*64
    if case=='drift':msg='unrelated';active=d['SITE']+'/versions/new'
    cfg={'headers':[{'glob':'**','headers':{'X-Robots-Tag':'noindex'}}]}
    def cloud(*args):
        if 'get-iam-policy' in args:return {'bindings':copy.deepcopy(grants)}
        assert args[3]==d['S']
        if 'add-iam-policy-binding' in args:grants.append({'role':'roles/run.invoker','members':['allUsers']})
        elif 'remove-iam-policy-binding' in args:grants.clear()
        else:raise AssertionError()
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
            if p.endswith('/versions'):return {'name':new}
            if p.endswith(':populateFiles'):
                versions[new]=body['files']
                return {'uploadRequiredHashes':list(set(versions[new].values())-set(versions[old].values())),'uploadUrl':'https://'+d['UP']+'/upload/'+new+'/files'}
            if method=='PATCH':return {'status':'FINALIZED'}
        if h==d['UP']:
            assert p.endswith(d['sha'](body));import gzip;data[d['sha'](body)]=gzip.decompress(body);return {}
        if h==d['RUN']:
            if method=='GET':return svc
            assert p.endswith('?serviceId='+d['S'])
            svc=dict(body,name=d['TARGET'][4:],uri='https://'+host,terminalCondition={'state':'CONDITION_SUCCEEDED'})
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
    with patch.object(d['time'],'sleep',lambda t:None),patch.dict(d,dict(request=req,runtime=lambda:'digest')),patch.object(d['prior'],'private',lambda:None),patch.object(d['c'],'cloud',cloud),patch.object(sys.stdin,'isatty',return_value=True),patch.object(d['select'],'select',return_value=([],[],[])),contextlib.redirect_stdout(io.StringIO()) as buf,patch.object(buf,'isatty',return_value=True):
        try:d['main']('apply')
        except (KeyboardInterrupt,d['c'].Stop):
            assert case in ('badclient','drift','interrupt')
            assert not grants
            if case=='badclient':assert hits==[new,old]
            else:assert not hits
        else:
            assert case=='pass' and active==new and not grants
            assert versions[new]['/demo10']==versions[old]['/demo10']
            d['restore']()
            assert active==old
    print('PASS',case)
for case in ('pass','drift','badclient','interrupt'):run(case)
