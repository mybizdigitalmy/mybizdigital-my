"""Run the built .pyz in Google Cloud Shell. Only the staging project is supported."""
from bootstrap import PROJECT, EMAIL, MEMBER, SECRETS, ACCESS, check, cloud, verify_runtime
import json
import re
import subprocess
import tempfile
import time
import zipfile
import sys
import http.client
from pathlib import Path

REGION = 'asia-southeast1'
SERVICE = 'mbd-newsletter-020d'
BOUND = ('MBD_STAGING_QUOTA_KEY', 'MBD_STAGING_TURNSTILE_KEY')
FLAGS = ('--region='+REGION, '--platform=managed')
FILES = ('Dockerfile','preview.mjs','preview-config.mjs','newsletter-guards.mjs',
         'package.json','package-lock.json')
APIS = {'run.googleapis.com','cloudbuild.googleapis.com','artifactregistry.googleapis.com'}

def private(policy):
    for binding in policy.get('bindings', []):
        check(not {'allUsers','allAuthenticatedUsers'}.intersection(binding['members']),
              'public binding found. Review IAM before proceeding.')

def preflight():
    active = subprocess.check_output(['gcloud','config','get-value','project'],text=True).strip()
    check(active == PROJECT, 'select mybizdigital-staging in Cloud Shell')
    verify_runtime()
    private(cloud('projects','get-iam-policy',PROJECT))
    db=cloud('firestore','databases','describe','--database=(default)')
    check(db['locationId']==REGION and db['type']=='FIRESTORE_NATIVE','unexpected database')
    for name in SECRETS:
        v=cloud('secrets','versions','describe','1','--secret='+name)
        check(v['state']=='ENABLED','version 1 unavailable: '+name)
        bindings=cloud('secrets','get-iam-policy',name).get('bindings',[])
        check(len(bindings)==1 and bindings[0]['role']==ACCESS and
              bindings[0]['members']==[MEMBER] and not bindings[0].get('condition'),
              'review direct grant for '+name)
    print('PASS: staging database, secret metadata and direct grants')
    enabled={s['config']['name'] for s in cloud('services','list','--enabled')}
    return sorted(APIS-enabled)

def deploy(src):
    cloud('run','deploy',SERVICE,*FLAGS,'--source='+src,'--service-account='+EMAIL,
          '--no-allow-unauthenticated','--min-instances=0','--max-instances=1',
          '--cpu=1','--memory=512Mi','--concurrency=1','--timeout=20s',
          '--labels=phase=mbd020d','--set-env-vars=GCLOUD_PROJECT='+PROJECT+',MBD_STAGING_LIST=4',
          '--set-secrets='+','.join(n+'='+n+':1' for n in BOUND))

def verify():
    service=cloud('run','services','describe',SERVICE,*FLAGS)
    meta=service['metadata']
    check(meta['labels'].get('phase')=='mbd020d','unrecognised existing service')
    check(meta.get('annotations',{}).get('run.googleapis.com/invoker-iam-disabled','false')=='false',
          'IAM invoker check disabled')
    private(cloud('run','services','get-iam-policy',SERVICE,*FLAGS))
    template=service['spec']['template']
    spec=template['spec']
    check(spec['serviceAccountName']==EMAIL and int(spec['containerConcurrency'])==1 and
          str(template['metadata']['annotations']['autoscaling.knative.dev/maxScale'])=='1',
          'unexpected runtime or scaling')
    env={e['name']:e for e in spec['containers'][0]['env']}
    check(set(env)==set(BOUND)|{'GCLOUD_PROJECT','MBD_STAGING_LIST'} and
          env['MBD_STAGING_LIST']['value']=='4' and env['GCLOUD_PROJECT']['value']==PROJECT,
          'unexpected configuration')
    for n in BOUND:
        ref=env[n]['valueFrom']['secretKeyRef']
        check(ref['name']==n and str(ref['key'])=='1','unexpected secret binding')
    status=service['status']
    check(status['latestReadyRevisionName']==status['latestCreatedRevisionName'],'revision not ready')
    url=status['url']
    check(re.fullmatch(r'https://mbd-newsletter-020d-[a-z0-9.-]+[.]run[.]app',url),'unexpected URL')
    print('PASS: private configuration',status['latestReadyRevisionName'])
    def call(path, bearer=None):
        conn=http.client.HTTPSConnection(url[8:],timeout=35)
        try:
            conn.request('POST',path,body=b'',headers={'Authorization':'Bearer '+bearer} if bearer else {})
            response=conn.getresponse()
            return response.status,response.read(8192)
        finally:
            conn.close()
    check(call('/probe')[0] in (401,403),'anonymous invocation was not denied')
    print('PASS: anonymous invocation denied')
    token=subprocess.check_output(['gcloud','auth','print-identity-token'],text=True).strip()
    for path,code,states in [('/api/newsletter',404,['unavailable']),
                             ('/verify',403,['rejected']),
                             ('/probe',200,['quota-verified','already-limited'])]:
        actual,raw=call(path,token)
        check(actual==code,'check '+path+' returned HTTP '+str(actual))
        body=json.loads(raw)
        check(body.get('delivery') is False and body.get('status') in states,'unexpected response')
        print('PASS:',path,body['status'])
    print('Verified',SERVICE,REGION,'delivery disabled. No provider messages requested.')

def main():
    missing=preflight()
    if missing:
        print('Required APIs to enable:',', '.join(missing))
    print('Staging only. Source build, artifact storage and Firestore operations may incur charges.')
    print('Check that the RM20 Cloud Run cap covers mybizdigital-staging. It does not cap all charges.')
    answer=input('Type DEPLOY to create the private service, VERIFY to check it, or Enter to stop: ').strip()
    if answer=='VERIFY':
        return verify()
    if answer!='DEPLOY': return
    if missing:
        cloud('services','enable',*missing)
    for attempt in range(4):
        try:
            services=cloud('run','services','list',*FLAGS)
            break
        except subprocess.CalledProcessError:
            if attempt==3: raise
            time.sleep(10)
    check(all(s['metadata']['name']!=SERVICE for s in services),
          'service exists. Rerun with VERIFY. No update attempted.')
    with tempfile.TemporaryDirectory() as src, zipfile.ZipFile(sys.argv[0]) as z:
        for name in FILES:
            Path(src,name).write_bytes(z.read('runtime/'+name))
        print('Building private staging service. This can take several minutes.',flush=True)
        deploy(src)
    verify()

if __name__=='__main__':
    try:
        main()
    except (KeyError,ValueError,subprocess.CalledProcessError,OSError,EOFError,http.client.HTTPException):
        sys.exit('Stopped. Check the last operation in staging. Resources may exist. No automatic redeploy.')
