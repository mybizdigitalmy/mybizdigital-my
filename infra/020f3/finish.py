"""020F.3. Conditional removal of one staging Editor membership. No deployment."""
import copy, concurrent.futures, http.client, json, os, re, sys, tempfile, time, zipfile
from datetime import datetime, timezone, timedelta
import checks as c
import review as previous

P,R,N=c.PROJECT,c.REGION,c.NUMBER
require=c.require
# Snapshot of the published Cloud Build regions, plus global.
BUILD_REGIONS="""global africa-south1 asia-east1 asia-east2 asia-northeast1 asia-northeast2
asia-northeast3 asia-south1 asia-south2 asia-southeast1 asia-southeast2 asia-southeast3
australia-southeast1 australia-southeast2 europe-central2 europe-north1 europe-north2
europe-southwest1 europe-west1 europe-west2 europe-west3 europe-west4 europe-west6
europe-west8 europe-west9 me-central1 me-central2 me-west1 northamerica-northeast1
northamerica-northeast2 northamerica-south1 southamerica-east1 southamerica-west1
us-central1 us-east1 us-east4 us-east5 us-south1 us-west1 us-west2 us-west3 us-west4""".split()
# Reject unreviewed service surfaces. Compute, Functions and schedulers require separate inspection.
BASE=set("""apikeys artifactregistry bigquery bigqueryconnection bigquerydatapolicy
bigquerymigration bigqueryreservation bigquerystorage cloudapis cloudasset cloudbuild
clouddebugger cloudlogging cloudprofiler cloudresourcemanager
cloudtrace containerregistry dataform datastore fcm fcmregistrations firebase
firebaseappcheck firebaseappdistribution firebaseauth
firebasedatabase firebasedynamiclinks firebasehosting
firebaseinstallations firebaseml firebaseremoteconfig firebaseremoteconfigrealtime
firebaserules firebasestorage firestore iam iamcredentials identitytoolkit logging
mobilecrashreporting monitoring oauth2 oslogin policyanalyzer policysimulator
pubsub recommender run runtimeconfig secretmanager securetoken servicemanagement
serviceusage sql-component storage storage-api storage-component sts testing
toolresults cloudbilling firebasevertexai""".split())
EXTRA={'analyticshub','appengine','apptopology','bigquerydatatransfer','dataplex','telemetry'}
RESTRICTED='me-central2'
RUN_KINDS=('services','jobs','workerPools')
class LocationDenied(c.Stop):
    pass

hold=[]
def check(label,fn):
    try:
        fn()
        print('PASS',label,flush=True)
    except Exception as e:
        reason=str(e) if isinstance(e,c.Stop) else type(e).__name__
        print('HOLD',label,reason,flush=True)
        hold.append(label)

def direct(p):
    old=c.grants(p,c.OLD)
    require(len(old)<=1 and all(b['role']=='roles/editor' and not b.get('condition') and
        b['members'].count(c.OLD)==1 for b in old),'Unexpected default account grants')
    return bool(old)

def change(p):
    q=copy.deepcopy(p)
    if direct(q):
        b=c.grants(q,c.OLD)[0]
        b['members'].remove(c.OLD)
        if not b['members']:
            q['bindings'].remove(b)
    return q

def context(p,owner):
    require(not c.cloud('projects','describe',P).get('parent'),'Review inherited organization/folder policy')
    require(c.grants(p,c.MEMBER),'Builder role missing')
    require(not any(b['role'] in ('roles/owner','roles/editor') and
        set(b['members'])-{owner,c.OLD} for b in p['bindings']),'Additional privileged principals')
    c.validate_sa(c.find_sa() or {})
    for email in (c.DEFAULT,c.RUNTIME):
        require(c.cloud('iam','service-accounts','keys','list','--iam-account='+email,'--managed-by=user')==[],
                'User-managed key present')
        require(not c.cloud('iam','service-accounts','get-iam-policy',email).get('bindings'),
                'Direct impersonation grant present')
    revisions=c.cloud('run','revisions','list','--service='+c.SVC,c.REGION_ARG)
    require(len(revisions)==1 and revisions[0]['metadata']['name']==c.SVC+'-00001-p9b'
            and revisions[0]['spec']['serviceAccountName']==c.RUNTIME,'Check active revision identities')
    role=c.cloud('iam','roles','describe','mbdNewsletterBackend')
    require(role.get('stage')=='GA' and not role.get('deleted') and set(role['includedPermissions'])=={
            'datastore.entities.get','datastore.entities.update','datastore.entities.create','datastore.databases.get'},
            'Runtime role requires inspection')

def build():
    b=c.cloud('builds','describe',previous.ID,c.REGION_ARG)
    with zipfile.ZipFile(sys.argv[0]) as z:
        previous.build_checks(b,z.read('smoke.mjs').decode())
    # Source bytes previously verified for this immutable build ID.
    s=b['sourceProvenance']['resolvedStorageSource']
    require(s['bucket']==P+'_cloudbuild' and s['generation'] and s['object'].startswith('source/'),
            'Build provenance changed')

def services():
    active={s['config']['name'] for s in c.cloud('services','list','--enabled')}
    require({x+'.googleapis.com' for x in ('cloudbuild','run','logging')}<=active,'Incomplete API inventory')
    if 'compute.googleapis.com' in active:
        routers=c.cloud('compute','routers','list')
        print('Regional manual NAT candidates',sum(x.get('region','').endswith('/'+R) and
            any(n.get('natIpAllocateOption')=='MANUAL_ONLY' and n.get('natIps') for n in x.get('nats',[]))
            for x in routers))
    else:
        print('Compute API absent. No local NAT path verified.')
    other=active-{x+'.googleapis.com' for x in BASE|EXTRA}
    if other:
        print('Review additional Google APIs')
        for api in sorted(other):
            if re.fullmatch('[a-z0-9.-]+[.]googleapis[.]com',api): print(api)
    require(not other,'Unreviewed API dependencies')

def logs():
    events=c.cloud('logging','read','protoPayload.authenticationInfo.principalEmail="'+c.DEFAULT+
        '" OR protoPayload.authenticationInfo.serviceAccountDelegationInfo.firstPartyPrincipal.principalEmail="'+
        c.DEFAULT+'"','--freshness=90d','--limit=101')
    require(isinstance(events,list) and not events,'Observed use of default identity in available logs')
    print('No default identity events returned. Logging coverage is limited.')

OLD_BUILD='cbe7c95b-32b2-4764-b6de-90b2256469a2'
OLD_TIME=datetime(2026,12,25,7,2,49,tzinfo=timezone.utc)
DENIED_TIME=datetime(2026,12,25,6,55,31,tzinfo=timezone.utc)

def instant(value):
    t=datetime.fromisoformat(value.replace('Z','+00:00'))
    require(t.tzinfo is not None,'Timestamp missing zone')
    return t.astimezone(timezone.utc)

def old_image(uri):
    repo=R+'-docker.pkg.dev/'+P+'/cloud-run-source-deploy/'+c.SVC
    return re.fullmatch(re.escape(repo)+r'(?::[\w.-]+)?(?:@sha256:[0-9a-f]{64})?',uri) is not None

def original_build():
    b=c.cloud('builds','describe',OLD_BUILD,c.REGION_ARG)
    require(b['projectId']==P and b['id']==OLD_BUILD and b['status']=='SUCCESS' and
            b['serviceAccount'].split('/')[-1]==c.DEFAULT and
            abs((instant(b['createTime'])-OLD_TIME).total_seconds())<2,
            'Unexpected historical build identity or creation time')
    images=set(b.get('images',[]))
    images.update(x['name'] for x in b.get('results',{}).get('images',[]) if x.get('name'))
    src=b.get('sourceProvenance',{}).get('resolvedStorageSource') or b.get('source',{}).get('storageSource',{})
    named=src.get('bucket')==previous.ORIGINAL and src.get('object','').startswith('services/'+c.SVC+'/')
    print('020D archive path match',named,'| image references',len(images),'| all expected',all(old_image(x) for x in images))
    require(images and all(old_image(x) for x in images) and named,
            'Historical build lacks a verified 020D source or image')
    return b

def check_submissions(entries,owner):
    require(owner and owner.startswith('user:'),'Owner identity unavailable')
    require(len(entries)==2,'Review number of SubmitBuild events')
    b=original_build()
    ref=b['sourceProvenance']['resolvedStorageSource']
    generation=str(ref.get('generation',''))
    require(re.fullmatch('[1-9][0-9]{0,23}',generation),'Missing resolved build generation')
    for key in ('bucket','object','generation'):
        raw=b.get('source',{}).get('storageSource',{}).get(key)
        if raw and not (key=='generation' and str(raw)=='0'):
            require(str(raw)==str(ref[key]),'Cloud Build source conflict: '+key)
    successful=denied=0
    for event,locations,targets in entries:
        a=event['protoPayload']
        request=a.get('request',{})
        response=a.get('response',{})
        when=instant(event['timestamp'])
        code=a.get('status',{}).get('code',0)
        caller=a.get('authenticationInfo',{}).get('principalEmail','')
        who=('user:'+caller==owner)
        print('SubmitBuild UTC',when.strftime('%Y-%m-%d %H:%M:%S'),'code',code,
              'owner match',who,'Singapore only',locations=={R},'service label present',bool(targets))
        require(a['methodName']=='google.cloud.run.v2.Builds.SubmitBuild' and
                locations=={R} and targets<={c.SVC} and who,'Unexpected submission method, location, target or caller')
        path=a.get('resourceName','')+' '+request.get('parent','')
        require(set(re.findall(r'projects/([^/ ]+)',path))<={P,N}
                and set(re.findall(r'locations/([^/ ]+)',path))<={R},'Submission project or region drift')
        require(not request.get('workerPool') and (not request.get('serviceAccount') or
                request['serviceAccount'].split('/')[-1]==c.DEFAULT),'Unexpected build account or pool')
        uri=request.get('imageUri')
        source=request.get('storageSource') or {}
        require(uri and old_image(uri),'Missing or unexpected submission image')
        require(isinstance(source,dict),'Malformed request source')
        # Audit logs may omit both path fields. Never infer them from the generation.
        bucket=source.get('bucket')
        obj=source.get('object')
        gen=str(source.get('generation',''))
        require(re.fullmatch('[1-9][0-9]{0,23}',gen),'Missing submission generation')
        require(not bucket or bucket==ref['bucket'],'Conflicting request bucket')
        require(not obj or (isinstance(obj,str) and obj.startswith('services/'+c.SVC+'/')),
                'Conflicting request service')
        print('Source fields present: bucket',bool(bucket),'object',bool(obj),'generation match',gen==generation)
        metadata=response.get('buildOperation',{}).get('metadata',{}).get('build',{})
        ids={x for x in [metadata.get('id'),response.get('buildId')] if x}
        ids.update(re.findall(r'/builds/([0-9a-f-]{36})(?:/|$)',a.get('resourceName','')))
        require(ids<={OLD_BUILD},'Different build ID in response')
        if code==7:
            # Earlier failure while reading the original 020D source. Never count as success.
            require(not ids and when.replace(microsecond=0)==DENIED_TIME and gen!=generation,
                    'Unexpected denied submission')
            denied+=1
        else:
            require(code==0 and when.replace(microsecond=0)==OLD_TIME and
                    abs((when-instant(b['createTime'])).total_seconds())<2,
                    'Unmatched submission time or result')
            require(gen==generation,'Successful generation differs from build')
            require(not obj or obj==ref['object'],'Different 020D source object')
            successful+=1
    require(successful==1 and denied==1,'Expected one correlated successful 020D submission')
    print('PASS historical 020D submission correlated. Prior permission denials',denied)


def history(owner):
    # Never infer vacancy from an HTTP denial. Cross-check project-wide admin events.
    started=c.cloud('projects','describe',P)['createTime']
    age=datetime.now(timezone.utc)-datetime.fromisoformat(started.replace('Z','+00:00'))
    require(timedelta(0)<age<timedelta(days=395),'Project outside audit retention window')
    names=sorted(x+'.googleapis.com' for x in EXTRA|{'run'})
    expr='log_id("cloudaudit.googleapis.com/activity") AND protoPayload.serviceName=(' + ' OR '.join(
        '"'+n+'"' for n in names)+')'
    t = datetime.fromisoformat(started.replace('Z','+00:00')).replace(microsecond=0)
    end = datetime.now(timezone.utc)
    events = []
    days = 7
    while t < end:
        u = min(t + timedelta(days=days), end)
        print('Checking', t.date(), 'to', u.date(), flush=True)
        query = f'({expr}) AND timestamp >= "{t.isoformat()}" AND timestamp < "{u.isoformat()}"'
        try:
            batch = c.cloud('logging','read',query,'--limit=301')
        except c.Stop as e:
            if days == 1 or 'TimeoutExpired' not in str(e):
                raise
            days = 1
            continue
        c.require(isinstance(batch,list) and len(events)+len(batch)<301,'Incomplete history')
        events.extend(batch)
        t = u
    require(isinstance(events,list) and len(events)<301,'Admin Activity coverage incomplete')
    submissions=[]
    confirmed=False
    other=set()
    for e in events:
        payload=e['protoPayload']
        service=payload['serviceName']
        method=payload['methodName'].split('.')[-1]
        require(service in names and method and e['logName']=='projects/'+P+'/logs/cloudaudit.googleapis.com%2Factivity',
                'Unexpected Admin Activity record')
        label=method if re.fullmatch('[a-zA-Z0-9_]{1,70}',method) else 'unknown'
        if service!='run.googleapis.com':
            # Even an enabled API with no deployed compute may have configured tasks.
            # Review every admin event from the six additional services.
            other.add(service.split('.')[0]+' '+label)
            continue
        labels=e.get('resource',{}).get('labels',{})
        name=payload.get('resourceName','')
        locations=set(payload.get('resourceLocation',{}).get('currentLocations',[]))
        if labels.get('location'):
            locations.add(labels['location'])
        locations.update(re.findall(r'/locations/([^/]+)',name))
        targets=set(re.findall(r'/services/([^/]+)',name))
        if labels.get('service_name'):
            targets.add(labels['service_name'])
        if method=='SubmitBuild':
            submissions.append((e,locations,targets))
            continue
        known=targets=={c.SVC}
        if method not in ('CreateService','ReplaceService','UpdateService','SetIamPolicy') or not known or locations!={R}:
            other.add('Run '+label+' expected service='+str(known)+' Singapore only='+str(locations=={R}))
        elif method=='CreateService' and not payload.get('status',{}).get('code'):
            confirmed=True
    print('Project age in days',age.days,'| Admin events checked',len(events),'| known Singapore creation',confirmed)
    for label in sorted(other): print('REVIEW activity',label)
    check_submissions(submissions,owner)
    require(confirmed and not other,'Review project-wide workload history before any IAM change')

def regional_error(status,data,region,kind):
    if status==403 and region==RESTRICTED and kind in RUN_KINDS:
        details=json.loads(data).get('error',{}).get('details',[])
        reasons=[d.get('reason') for d in details if d.get('@type')=='type.googleapis.com/google.rpc.ErrorInfo']
        if reasons==['LOCATION_POLICY_VIOLATED']:
            raise LocationDenied('Location policy')
    raise c.Stop('HTTP '+str(status))

def rows(token,region,kind):
    require(re.fullmatch('[a-z0-9-]+',region),'Invalid location')
    build=kind in ('triggers','builds')
    host='cloudbuild.googleapis.com' if build else 'run.googleapis.com'
    version='v1' if build else 'v2'
    path='/'+version+'/projects/'+P+'/locations/'+region+'/'+kind
    fields={'services':'services(name,template/serviceAccount,latestReadyRevision),unreachable',
            'jobs':'jobs(name)','workerPools':'workerPools(name)','triggers':'triggers(id)',
            'builds':'builds(id,status,serviceAccount,createTime)'}[kind]
    for attempt in range(2):
        conn=http.client.HTTPSConnection(host,timeout=18)
        try:
            conn.request('GET',path+'?fields=nextPageToken,'+fields,
                         headers={'Authorization':'Bearer '+token})
            r=conn.getresponse()
            data=r.read()
            if r.status in (429,500,502,503,504) and not attempt:
                time.sleep(2)
                continue
            if r.status!=200:
                regional_error(r.status,data,region,kind)
            body=json.loads(data)
            require(isinstance(body,dict) and not body.get('nextPageToken') and not body.get('unreachable')
                    and isinstance(body.get(kind,[]),list),'Incomplete inventory')
            return body.get(kind,[])
        finally:
            conn.close()

def evaluate(result):
    svc=[]
    known=set()
    for (reg,kind),items in result.items():
        if kind=='services':
            svc.extend((reg,x) for x in items)
        elif kind=='builds':
            for x in items:
                account=x.get('serviceAccount','').split('/')[-1]
                require(reg==R and x['status'] in ('SUCCESS','FAILURE'),'Other or unfinished build')
                if x['id'] in (previous.ID,'aa9527a5-1236-4f05-b4a5-8257805a7212'):
                    require(account==c.SA,'Builder mismatch')
                else:
                    require(account==c.DEFAULT and x['status']=='SUCCESS' and
                        x['id']==OLD_BUILD,'Additional build dependency')
                known.add(x['id'])
        else:
            require(not items,'Review '+kind+' in '+reg)
    require(previous.ID in known and len(known)==3,'Build history incomplete')
    require(len(svc)==1 and svc[0][0]==R,'Unexpected Run services')
    s=svc[0][1]
    require(s['name'].endswith('/services/'+c.SVC) and s['template']['serviceAccount']==c.RUNTIME
        and s['latestReadyRevision'].endswith(c.SVC+'-00001-p9b'),'Unexpected runtime')

def inventory():
    regions={(r.get('locationId') or r['name'].split('/')[-1]) for r in c.cloud('run','regions','list')}
    require(R in regions and len(regions)>=30,'Run region discovery incomplete')
    regions.add(RESTRICTED)
    tasks=[(r,k) for r in sorted(regions) for k in RUN_KINDS]
    tasks.extend((r,k) for r in BUILD_REGIONS for k in ('triggers','builds'))
    print('Checking',len(regions),'Run and',len(BUILD_REGIONS),'Build locations. This can take several minutes.',flush=True)
    # Short-lived local credential, used only for fixed Google HTTPS GETs. Never written or printed.
    token=c.cli('auth','print-access-token','--project='+P)
    results={}
    errors={}
    denied=set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futures={pool.submit(rows,token,*t):t for t in tasks}
        for i,f in enumerate(concurrent.futures.as_completed(futures),1):
            task=futures[f]
            try:
                results[task]=f.result()
            except LocationDenied:
                denied.add(task)
            except Exception as e:
                msg=str(e) if isinstance(e,c.Stop) else type(e).__name__
                errors.setdefault((task[1],msg),[]).append(task[0])
            if i%50==0:
                print('Checked',i,'of',len(tasks),flush=True)
    print('Objects returned', {k:sum(len(v) for (_,kind),v in results.items() if kind==k)
            for k in ('services','jobs','workerPools','triggers','builds')})
    for (kind,msg),locations in errors.items():
        print('Incomplete',kind,msg,len(locations),'regions',','.join(sorted(locations)[:4]))
    if denied:
        require(denied=={(RESTRICTED,k) for k in RUN_KINDS},'Inconsistent regional policy')
        print('LIMIT Dammam denied by location policy. No direct visibility. Admin history required.')
    require(not errors and len(results)+len(denied)==len(tasks),'Partial inventory')
    evaluate(results)

def apply(p):
    q=change(p)
    latest=c.policy()
    require(p!=q and latest['etag']==p['etag'] and c.normalized(latest)==c.normalized(p),'Policy changed or already absent')
    with tempfile.NamedTemporaryFile(mode='w',suffix='.json') as f:
        json.dump(q,f)
        f.flush()
        print('Removing only direct default compute Editor, using policy etag.',flush=True)
        c.cloud('projects','set-iam-policy',P,f.name)
    # Read back only. Never retry a policy write, even on a timeout.
    for delay in (0,2,5,10):
        if delay:
            time.sleep(delay)
        observed=c.policy()
        if c.normalized(observed)==c.normalized(q):
            break
        require(c.normalized(observed)==c.normalized(p),'Unrelated policy drift. Audit before further action.')
    else:
        raise c.Stop('Updated policy not visible. Audit before further action.')
    print('PASS direct Editor removed. Other project bindings preserved.')
    c.preflight()

def main():
    os.umask(0o077)
    require(sys.argv[1:] in ([],['audit'],['apply']),'Use audit or apply')
    print('020F.3 v5',P,'| No deployment, infrastructure creation or delivery.',flush=True)
    hold.clear()
    p,owner=c.guard()
    present=direct(p)
    print('Direct default compute Editor present',present)
    check('020F.2 validated build identity and commands',build)
    check('IAM dependencies',lambda:context(p,owner))
    check('private runtime and secrets policy',c.preflight)
    check('enabled service screen',services)
    check('available audit sample',logs)
    check('regional inventory screen',inventory)
    check('independent project Admin Activity screen',lambda:history(owner))
    print('Delivery remains on hold. No verified dedicated outbound route. Website delivery remains disabled.')
    if hold:
        print('HOLD. No IAM write. Review:',', '.join(hold))
        return 2
    if present and sys.argv[1:]==['apply']:
        c.preflight()
        apply(p)
    else:
        print('No write. Audit mode or direct Editor already absent.')
    remaining=direct(c.policy())
    print('Direct Editor after review:',remaining)
    require(sys.argv[1:]!=['apply'] or not remaining,'Editor still present. Audit only.')
    print('DONE. Future staging builds must explicitly select the dedicated builder.')
    return 0

if __name__=='__main__':
    try:
        sys.exit(main())
    except (Exception,KeyboardInterrupt) as e:
        print('STOP',str(e) if isinstance(e,c.Stop) else type(e).__name__)
        sys.exit('Verify state with python3 ~/mbd-020f3-v5.zip audit. No automatic retry.')
