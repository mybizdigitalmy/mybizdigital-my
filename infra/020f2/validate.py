"""Staging only. No IAM writes, deployment or provider credentials."""
import hashlib, json, os, re, sys, tempfile, time, uuid, zipfile
from pathlib import Path
from checks import (guard,validate_sa,find_sa,preflight,inventory,require,Stop,
                    grants,MEMBER,OLD,SA,PROJECT,NUMBER,REGION,REGION_ARG,cloud,cli)

PRIOR_ID='aa9527a5-1236-4f05-b4a5-8257805a7212'
TAG='mbd-020f2-v2-8c6aa045'
BUCKET='run-sources-'+PROJECT+'-'+REGION
PREFIX='services/mbd-newsletter-020f/'+TAG+'-'
IMAGE='mbd-validation:020f2'
DOCKER='gcr.io/cloud-builders/docker'
ACCOUNT='projects/'+PROJECT+'/serviceAccounts/'+SA
STAMP=Path.home()/('.'+TAG+'.submitted')

def prepare(directory):
    with zipfile.ZipFile(sys.argv[0]) as z:
        manifest=json.loads(z.read('sha256.json'))
        require(set(manifest)==set(('Dockerfile package.json package-lock.json newsletter.mjs '
            'newsletter-guards.mjs staging-newsletter.mjs website-020f.mjs').split()),'Invalid manifest')
        for name,digest in manifest.items():
            data=z.read(name)
            require(hashlib.sha256(data).hexdigest()==digest,'Source mismatch')
            (directory/name).write_bytes(data)
        smoke=z.read('smoke.mjs').decode()
    return dict(tags=[TAG],timeout='600s',options=dict(logging='CLOUD_LOGGING_ONLY'),steps=[
        dict(name=DOCKER,args=['build','-t',IMAGE,'.']),
        dict(name=DOCKER,args=['run','--rm','--network=none',IMAGE,'node','--input-type=module','-e',smoke])
    ])

def audit():
    p,_=guard()
    require(grants(p,MEMBER) and all(b['role']=='roles/editor' for b in grants(p,OLD)),
            'Missing builder or old grant still present')
    validate_sa(find_sa() or {})
    preflight()
    print('Default compute direct Editor present:',bool(grants(p,OLD)))
    services=cloud('run','services','list',REGION_ARG,'--platform=managed')
    require(all(x['metadata']['name']!='mbd-newsletter-020f' and
        x['spec']['template']['spec'].get('serviceAccountName')!=SA for x in services),
        'Review service names and builder use')
    for region in ('global',REGION):
        try:
            triggers=cloud('builds','triggers','list','--region='+region)
            print('Triggers using default or implicit identity',region,
                sum(not t.get('serviceAccount') or t['serviceAccount'].endswith('/'+OLD.split(':')[1])
                    for t in triggers))
        except (Stop,TypeError,KeyError):
            print('REVIEW triggers unavailable',region)
    inventory()

def submit(directory,config):
    bucket=cloud('storage','buckets','describe','gs://'+BUCKET,'--raw')
    require(str(bucket['projectNumber'])==NUMBER and bucket['location'].lower()==REGION
            and bucket['name']==BUCKET,'Unexpected source bucket')
    policy=cloud('storage','buckets','get-iam-policy','gs://'+BUCKET)
    require(bucket.get('iamConfiguration',{}).get('uniformBucketLevelAccess',{}).get('enabled')
            and not any(set(b['members']) & {'allUsers','allAuthenticatedUsers'} for b in policy['bindings']),
            'Review private bucket and uniform access')
    path=directory.parent/'build.json'
    path.write_text(json.dumps(config))
    dest='gs://'+BUCKET+'/'+PREFIX+uuid.uuid4().hex+'.tgz'
    # Fixed isolated context. Only the seven checked files exist under directory.
    import tarfile
    archive=directory.parent/'source.tgz'
    def source_mode(info):
        # Docker COPY defaults to root ownership. USER node needs read access.
        # Keep the local files and archive private under umask 077.
        require(info.isfile(), 'Unexpected source entry')
        info.mode=0o644
        return info
    with tarfile.open(archive,'w:gz') as t:
        for f in sorted(directory.iterdir()):
            t.add(f,arcname=f.name,filter=source_mode,recursive=False)
    with STAMP.open('x') as marker:
        marker.write(dest)
    cli('storage','cp','--if-generation-match=0',str(archive),dest,'--project='+PROJECT)
    print('Submitting one isolated build. Reconnect with check only.',flush=True)
    result=cloud('builds','submit',dest,REGION_ARG,'--async','--config='+str(path),
                 '--service-account='+ACCOUNT)
    return result.get('id') or result.get('metadata',{}).get('build',{}).get('id')

def verify(build,config):
    src=build['source']['storageSource']
    require(build['projectId']==PROJECT and build['serviceAccount'] in
            (ACCOUNT,ACCOUNT.replace('/'+PROJECT+'/', '/'+NUMBER+'/')) and
            build['tags']==[TAG] and src['bucket']==BUCKET and
            re.fullmatch(re.escape(PREFIX)+r'[a-f0-9]{32}\.tgz',src['object']) and
            not build.get('images') and not build.get('artifacts') and
            build['options']['logging']=='CLOUD_LOGGING_ONLY','Unexpected build metadata')
    if STAMP.exists():
        require(STAMP.read_text()=='gs://'+BUCKET+'/'+src['object'],'Source record differs')
    steps=build['steps']
    require(len(steps)==2 and all(s['status']=='SUCCESS' and s['name']==e['name']
        and s['args']==e['args'] and not s.get('entrypoint') for s,e in zip(steps,config['steps'])),
        'Unexpected validation steps')
    print('PASS 020F.2 dedicated builder, Docker build and offline newsletter checks.')
    print('No deployment or email. Editor and Brevo outbound access remain separate reviews.')

def main():
    os.umask(0o077)
    require(sys.argv[1:] in ([],['check']),'Use no argument or check')
    print('020F.2',PROJECT,REGION,'Checking staging access. This can take a minute.',flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        directory=Path(tmp)/'context'
        directory.mkdir()
        config=prepare(directory)
        audit()
        history=cloud('builds','list',REGION_ARG,'--filter=tags='+TAG,'--limit=2')
        require(isinstance(history,list) and len(history)<=1,'Review build history')
        if history:
            bid=history[0]['id']
        else:
            require(len(sys.argv)==1 and not STAMP.exists(),'No matching build visible. Review before retry.')
            prior=cloud('builds','describe',PRIOR_ID,REGION_ARG)
            require(prior['id']==PRIOR_ID and prior['projectId']==PROJECT and
                    prior['status']=='FAILURE' and 'mbd-020f2-d0044105' in prior['tags'],
                    'Expected previous staging failure missing. No new build.')
            print('PASS previous failure verified. Original record preserved.')
            print('One staging build, source storage and logging may incur usage charges.')
            bid=submit(directory,config)
        require(re.fullmatch('[a-f0-9-]{36}',bid or ''),'Build ID unavailable. Use check only.')
        print('Build',bid,flush=True)
        for _ in range(75):
            b=cloud('builds','describe',bid,REGION_ARG)
            require(b['id']==bid,'Build ID mismatch')
            print('Build status',b['status'],flush=True)
            if b['status']=='SUCCESS':
                verify(b,config)
                return
            require(b['status'] in ('PENDING','QUEUED','WORKING'),'Review build in Cloud Build history')
            time.sleep(10)
        raise Stop('Polling ended. Use check only.')

if __name__=='__main__':
    try:
        main()
    except (Exception,KeyboardInterrupt) as exc:
        print('STOP',str(exc) if isinstance(exc,Stop) else type(exc).__name__)
        sys.exit('Review staging. For status only use python3 ~/mbd-020f2-v2.zip check')
