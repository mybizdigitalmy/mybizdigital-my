import sys,runpy,json,gzip,copy,io,contextlib,subprocess
from unittest.mock import patch
from pathlib import Path
sys.argv[0]=sys.argv[1]
sys.path.insert(0,sys.argv[0])
d=runpy.run_path(sys.argv[0])['start'].__globals__
b=d['b']
def test(case):
    old=b.SITE+'/versions/qa'
    new=b.SITE+'/versions/doi'
    active=old
    msg=b.PREFIX+'3c5010test'
    cfg={'headers':[{'glob':'**','headers':{'X-Robots-Tag':'noindex'}}],'rewrites':[{'glob':b.ENDPOINT,'run':{'serviceId':b.S,'region':b.R}}]}
    html=b'<html>noindex https://wa.me/601128194900? id="newsletter-status"'+b.TAG+b'</html>'
    files={'/index.html':html,b.ASSET:b.load('client.js')}
    blobs={b.sha(gzip.compress(x,mtime=0)):x for x in files.values()}
    paths={old:{k:b.sha(gzip.compress(x,mtime=0)) for k,x in files.items()}}
    host=b.S+'-x.run.app'
    rev=b.S+'-00001'
    env=[dict(name=k,value=x) for k,x in [('GCLOUD_PROJECT',b.P),('MBD_MODE','qa-only'),('MBD_SHA','0'*64),('MBD_END','1')]]+[b.prior.secret(b.SECRET)]
    service=dict(name=b.TARGET[4:],uri='https://'+host,terminalCondition={'state':'CONDITION_SUCCEEDED'},
        labels={b.MARK:'synthetic'},ingress='INGRESS_TRAFFIC_ALL',etag='one',
        trafficStatuses=[dict(percent=100,revision=rev)],traffic=[dict(type='TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST')],
        latestReadyRevision=rev,latestCreatedRevision=rev,
        template=dict(containers=[dict(env=env,command=['node'],args=['-e',b.load('qa.cjs').decode()],image='digest')],
           serviceAccount=b.c.RUNTIME,scaling={'maxInstanceCount':1},maxInstanceRequestConcurrency=1,timeout='30s',vpcAccess=b.prior.VPC))
    grants=[]
    events=[]
    def cli(args,**kwargs):
        if args[1:4]==["secrets","versions","describe"]:return subprocess.CompletedProcess(args,0,json.dumps({"state":"ENABLED"}),"")
        if 'print-identity-token' in args:return subprocess.CompletedProcess(args,0,'mock','')
        if args[1:4]==['secrets','versions','add']:
            assert kwargs['input']==b'qa@example.org' and '--data-file=-' in args
            return subprocess.CompletedProcess(args,0,json.dumps(dict(name='projects/'+b.N+'/secrets/MBD_STAGING_RECIPIENT/versions/5')).encode(),b'')
        assert args[1:3]==['run','services'] and args[4]==b.S
        if args[3]=='add-iam-policy-binding':
            grants.append(dict(role='roles/run.invoker',members=['allUsers']))
            events.append('open')
        elif args[3]=='remove-iam-policy-binding':
            grants.clear();events.append('close')
        else:assert args[3]=='get-iam-policy'
        return subprocess.CompletedProcess(args,0,json.dumps({'bindings':grants}),'')
    def req(h,p,method='GET',body=None,missing=False,headers=None):
        nonlocal active,msg
        if h==b.RUN:
            if method=='GET':return copy.deepcopy(service)
            assert not grants and body['etag']==service['etag']
            service.update(template=body['template'],etag=service['etag']+'x')
            a=body['template']['containers'][0]
            if len(a['env'])==5:events.append('restored')
            else:
                assert len(a['env'])==11
                events.append('private')
                if case=='check':assert any(e.get('value')=='read-only' for e in a['env'])
            return {'name':'projects/'+b.N+'/locations/'+b.R+'/operations/op','done':True}
        if h==host and p=='/operator-020f7b':
            assert not grants and headers['Authorization']=='Bearer mock'
            state='confirmed' if case=='check' or 'open' in events else ('existing' if case=='existing' else 'absent')
            return 200,{},json.dumps(dict(status=state)).encode()
        if h in [host,b.WEB] and p==b.ENDPOINT:
            if not grants:return 403,{},b'no'
            status=400 if b'false' in body else 429 if b'other' in body else 403
            return status,{},b'{"status":"unavailable"}'
        if h==b.WEB:
            path='/index.html' if p=='/' or p.startswith('/?') else p
            return 200,{'x-robots-tag':'noindex'},blobs[paths[active][path]]
        if h==b.UP:
            blobs[b.sha(body)]=gzip.decompress(body)
            return {}
        assert h==b.FIRE
        if '/releases?' in p:
            if method=='POST':
                active=p.split('versionName=')[1]
                msg=body['message']
                events.append('publish' if active==new else 'rollback')
            return {'releases':[{'version':{'name':active},'message':msg}]}
        if p.endswith(old):return dict(status='FINALIZED',config=cfg,fileCount=len(paths[old]))
        if '/files?' in p:
            v=old if old in p else new
            return {'files':[dict(path=k,hash=v0) for k,v0 in paths[v].items()]}
        if p.endswith('/versions'):return {'status':'CREATED','name':new}
        if p.endswith(':populateFiles'):
            paths[new]=body['files']
            return {'uploadRequiredHashes':list(set(paths[new].values())-set(blobs)),'uploadUrl':'https://'+b.UP+'/upload/'+new+'/files'}
        if method=='PATCH':return body
        raise AssertionError(p)
    def window(*args):
        assert active==new and grants
        if case=='interrupt':raise KeyboardInterrupt()
    with patch.dict(d,dict(owner=lambda:None,record=lambda key:'4' if key=='website-020f-once' else None,reserved=lambda:'5' if case in ('check','locked') else None,window=window)),patch.object(b,'runtime',lambda:'digest'),patch.object(b,'request',req),patch.object(b.prior,'private',lambda:None),patch.object(subprocess,'run',cli),patch.object(d['getpass'],'getpass',lambda p:'qa@example.org'),patch.object(sys.stdin,'isatty',return_value=True),contextlib.redirect_stdout(io.StringIO()) as out,patch.object(out,'isatty',return_value=True):
        try:d['start']('check' if case=='check' else 'apply')
        except (KeyboardInterrupt,b.c.Stop):
            if case not in ('interrupt','locked','existing'):raise
        else:assert case in ('check','success')
    assert active==old and not grants and msg==b.PREFIX+'3c5010test'
    assert events==([] if case=='locked' else ['private','restored'] if case in ('existing','check') else ['private','open','publish','close','rollback','restored']),events
    print('PASS',case)
for case in ('success','interrupt','existing','locked','check'):test(case)
