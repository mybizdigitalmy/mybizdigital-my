import sys,runpy,copy,io,contextlib,hashlib
from unittest.mock import patch
sys.argv[0]='mbd-020f5.zip'
sys.path.insert(0,sys.argv[0])
m=runpy.run_path(sys.argv[0])['main'].__globals__
def test(case):
    digest=m['REPO']+'@sha256:'+'a'*64
    rev=m['OLD']
    s=dict(name=m['ROOT'],etag='x',latestReadyRevision=rev,latestCreatedRevision=rev,
       traffic=[dict(type='TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST')],trafficStatuses=[dict(percent=100)],
       terminalCondition=dict(state='CONDITION_SUCCEEDED'),template=dict(serviceAccount=m['c'].RUNTIME,
       scaling=dict(maxInstanceCount=1),timeout='20s',maxInstanceRequestConcurrency=1,containers=[{}]))
    s['template']=m['template'](s,digest,'restored','')
    s['template']['labels']={}
    if case=='public':s['invokerIamDisabled']=True
    if case=='drift':s['template']['serviceAccount']='foreign'
    if case=='traffic':s['trafficStatuses'][0]['percent']=90
    writes=[]
    def request(host,path,kind='access',payload=None):
        nonlocal s
        if payload:
            assert payload['etag']==s['etag'] and set(payload)=={'template','name','etag'}
            assert path=='/v2/'+m['ROOT']+'?updateMask=template'
            s=copy.deepcopy(s)
            s['template']=payload['template']
            writes.append(s['template']['labels'][m['LABEL']])
            s['etag']+='a'
            s['latestReadyRevision']=s['latestCreatedRevision']='new'+s['etag']
            return dict(done=True,name=f"projects/{m['P']}/locations/{m['R']}/operations/op1")
        if kind=='access':return copy.deepcopy(s)
        if kind is None:return 403
        if path=='/api/newsletter':return 400
        if case=='disconnect':raise KeyboardInterrupt()
        return dict(result=case if case in ('wrong_ip','brevo_401','wrong_list') else 'verified',revision=s['latestReadyRevision'])
    with patch.dict(m,dict(request=request,iam=lambda:None,pinned=lambda:digest)),patch.object(m['c'],'cloud',lambda *args:{'state':'ENABLED'}),patch.object(m['network'],'audit',lambda:'8.8.8.8'),contextlib.redirect_stdout(io.StringIO()):
        try:m['main']('audit' if case=='audit' else 'apply')
        except (m['c'].Stop,KeyboardInterrupt):
            if case in ('wrong_ip','wrong_list','brevo_401','disconnect'):assert writes==['probe','restored']
            else:assert case in ('public','traffic','drift') and not writes
        else:
            if case=='audit':assert not writes
            else:
                assert case=='success' and writes==['probe','attached']
                m['main']('apply')
                m['main']('rollback')
                assert writes==['probe','attached','restored']
    print('PASS',case)
for case in ['success','audit','public','traffic','drift','wrong_ip','wrong_list','brevo_401','disconnect']:test(case)
