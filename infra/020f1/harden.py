"""PHASE1-020F.1. Staging only. No deployment or Editor removal."""
import argparse
import copy
from datetime import datetime, timezone
import json
import os
import subprocess
import tempfile
import time

PROJECT = 'mybizdigital-staging'
NUMBER = '421680894014'
REGION = 'asia-southeast1'
NAME = 'mbd-staging-builder'
LABEL = 'MyBizDigital staging builder 020F1'
DESCRIPTION = 'PHASE1-020F.1 staging Cloud Run source builds only'
SA = NAME + '@' + PROJECT + '.iam.gserviceaccount.com'
RUNTIME = 'mbd-newsletter@' + PROJECT + '.iam.gserviceaccount.com'
MEMBER = 'serviceAccount:' + SA
DEFAULT = NUMBER + '-compute@developer.gserviceaccount.com'
OLD = 'serviceAccount:' + DEFAULT
ROLE = 'roles/run.builder'
EXPIRES = '2026-12-25T07:58:54Z'
OLD_TITLE = 'Temporary020DBuild'
SVC = 'mbd-newsletter-020d'
PERMS = {'artifactregistry.repositories.' + x for x in
         ('downloadArtifacts', 'uploadArtifacts', 'deleteArtifacts')} | {
             'logging.logEntries.create', 'source.repos.get', 'storage.objects.get'}
REGION_ARG = '--region=' + REGION

write_attempted = False

class Stop(Exception):
    pass

def require(ok, reason):
    if not ok:
        raise Stop(reason)

def cli(*args):
    global write_attempted
    if args[:3] == ('iam','service-accounts','create') or args[:2] == ('projects','set-iam-policy'):
        write_attempted = True
    try:
        return subprocess.run(['gcloud', *args, '--quiet'], capture_output=True, text=True,
                              check=True, timeout=100).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        # Only print fixed labels. CLI errors can contain account details and URLs.
        label = ' '.join(args[:3] if args[0] in ('iam','run','compute') else args[:2])
        if args[:3] == ('iam','service-accounts','keys'):
            label += ' list'
        raw = (getattr(exc, 'stderr', '') or '')
        raw = raw.decode(errors='replace') if isinstance(raw, bytes) else raw
        category = next((x for x in ('SERVICE_DISABLED','PERMISSION_DENIED','UNAUTHENTICATED',
                         'NOT_FOUND','ALREADY_EXISTS','ABORTED','INVALID_ARGUMENT','INVALID VALUE',
                         'UNRECOGNIZED ARGUMENTS','FAILED_PRECONDITION','RESOURCE_EXHAUSTED',
                         'UNAVAILABLE','FORBIDDEN') if x in raw.upper()),type(exc).__name__)
        raise Stop('gcloud '+label+' failed ('+category+', exit '+
                   str(getattr(exc,'returncode','unknown'))+'). No API activation requested.') from None

def cloud(*args):
    return json.loads(cli(*args, '--project='+PROJECT, '--format=json') or 'null')

def policy():
    p = cloud('projects','get-iam-policy',PROJECT)
    require(p.get('etag') and p.get('version') == 3 and p.get('bindings'), 'Expected IAM v3 with etag')
    return p

def grants(p, member):
    return [b for b in p['bindings'] if member in b['members']]

def check_policy(p, owner):
    require(any(b['role']=='roles/owner' and not b.get('condition') for b in grants(p,owner)),
            'Use the direct staging project owner in Cloud Shell')
    require(not any(set(b['members']) & {'allUsers','allAuthenticatedUsers'} for b in p['bindings']),
            'Review public project grants')
    role = grants(p,'serviceAccount:'+RUNTIME)
    require(len(role)==1 and role[0]['role']=='projects/'+PROJECT+'/roles/mbdNewsletterBackend'
            and role[0].get('condition',{}).get('expression','').replace(' ','') ==
            'resource.name=="projects/'+PROJECT+'/databases/(default)"', 'Runtime IAM drift')
    new = grants(p,MEMBER)
    require(not new or (len(new)==1 and new[0]['role']==ROLE and not new[0].get('condition')),
            'Unexpected existing builder grants')
    for b in grants(p,OLD):
        if b['role']=='roles/editor' and not b.get('condition'):
            continue
        cond=b.get('condition',{})
        require(b['role']==ROLE and cond.get('title')==OLD_TITLE and
                cond.get('expression','').strip() in (
                    'request.time < timestamp("'+EXPIRES+'")','request.time<timestamp("'+EXPIRES+'")') and
                datetime.now(timezone.utc)>datetime.fromisoformat(EXPIRES.replace('Z','+00:00')),
                'Unexpected default-account grant or condition. No automatic cleanup.')

def remove(p, binding, member):
    binding['members'].remove(member)
    if not binding['members']:
        p['bindings'].remove(binding)

def proposed(p, mode):
    q=copy.deepcopy(p)
    if mode=='rollback':
        for b in grants(q,MEMBER):
            require(b['role']==ROLE and not b.get('condition'),'Unexpected rollback target')
            remove(q,b,MEMBER)
        return q
    for b in grants(q,OLD):
        if b['role']==ROLE:
            remove(q,b,OLD)
    if not grants(q,MEMBER):
        targets=[b for b in q['bindings'] if b['role']==ROLE and not b.get('condition')]
        if targets:
            targets[0]['members'].append(MEMBER)
        else:
            q['bindings'].append({'role':ROLE,'members':[MEMBER]})
    return q

def normalized(p):
    # IAM may return members and bindings in a different order.
    q=copy.deepcopy(p)
    q.pop('etag',None)
    for b in q['bindings']:
        b['members'].sort()
    q['bindings'].sort(key=lambda b:json.dumps(b,sort_keys=True))
    return q

def apply_policy(before, after):
    if before==after:
        print('IAM already matches the requested state.')
        return
    require(before['etag']==after['etag'] and before['etag']==policy()['etag'], 'Policy changed. Run audit again.')
    # One optimistic-concurrency-checked update. Discard the private local file.
    with tempfile.NamedTemporaryFile(mode='w',suffix='.json') as f:
        json.dump(after,f)
        f.flush()
        print('Applying narrowly scoped builder changes with current policy etag.',flush=True)
        cloud('projects','set-iam-policy',PROJECT,f.name)
    require(normalized(policy())==normalized(after),'Post-write policy mismatch. Inspect IAM.')
    print('PASS Verified policy update and preservation of unrelated bindings.')

def find_sa():
    return next((a for a in cloud('iam','service-accounts','list') if a['email']==SA),None)

def validate_sa(a):
    require(a['email']==SA and a['projectId']==PROJECT and not a.get('disabled')
            and a.get('displayName')==LABEL and a.get('description')==DESCRIPTION,
            'Unexpected or disabled service account. Refusing to reuse it.')
    require(cloud('iam','service-accounts','keys','list','--iam-account='+SA,'--managed-by=user')==[],
            'Builder has user-managed keys')
    require(not cloud('iam','service-accounts','get-iam-policy',SA).get('bindings'),
            'Review direct account impersonation grants')
    print('PASS Dedicated builder, no user-managed keys or direct account grants.')

def guard():
    require(cli('config','get-value','project')==PROJECT,'Select mybizdigital-staging')
    require(cli('config','get-value','auth/impersonate_service_account') in ('','(unset)'),
            'Use a non-impersonated session')
    owner='user:'+cli('config','get-value','account')
    info=cloud('projects','describe',PROJECT)
    require(str(info['projectNumber'])==NUMBER and info['projectId']==PROJECT
            and info['lifecycleState']=='ACTIVE','Project identity mismatch')
    p=policy()
    check_policy(p,owner)
    return p,owner

def preflight():
    # Predefined role names are global. An explicit --project selects a custom role.
    role=json.loads(cli('iam','roles','describe',ROLE,'--format=json'))
    require(role.get('name')==ROLE and not role.get('deleted'), 'Unexpected predefined role')
    require(set(role['includedPermissions'])==PERMS,'Cloud Run Builder definition changed. Review first.')
    svc=cloud('run','services','describe',SVC,REGION_ARG,'--platform=managed')
    access=cloud('run','services','get-iam-policy',SVC,REGION_ARG,'--platform=managed')
    require(svc['status']['latestReadyRevisionName']==SVC+'-00001-p9b' and
            svc['spec']['template']['spec']['serviceAccountName']==RUNTIME and
            svc['metadata'].get('annotations',{}).get('run.googleapis.com/invoker-iam-disabled','false')=='false'
            and not any(set(b['members']) & {'allUsers','allAuthenticatedUsers'}
                        for b in access.get('bindings',[])), '020D identity or access changed')
    for suffix in ('BREVO_KEY','RECIPIENT','QUOTA_KEY','TURNSTILE_KEY'):
        bindings=cloud('secrets','get-iam-policy','MBD_STAGING_'+suffix).get('bindings',[])
        require(len(bindings)==1 and bindings[0]['role']=='roles/secretmanager.secretAccessor' and
                bindings[0]['members']==['serviceAccount:'+RUNTIME] and not bindings[0].get('condition'),
                'Secret accessor policy drift')
    print('PASS Expected builder permissions, 020D identity, direct service and secret grants.')

def inventory():
    # Optional evidence only. Absence of log entries never proves absence of use.
    try:
        enabled={s['config']['name'] for s in cloud('services','list','--enabled')}
    except (Stop,KeyError,TypeError):
        print('REVIEW Service inventory unavailable.')
        return
    for api,args,title,match in [
        ('compute',('compute','instances','list'),'VMs using default',
         lambda x:any(a.get('email')==DEFAULT for a in x.get('serviceAccounts',[]))),
        ('compute',('compute','routers','list'),'regional manual NAT candidates',
         lambda x:x.get('region','').endswith('/'+REGION) and any(
             n.get('natIpAllocateOption')=='MANUAL_ONLY' and n.get('natIps') for n in x.get('nats',[]))),
        ('run',('run','services','list','--platform=managed',REGION_ARG),'regional services using default',
         lambda x:x['spec']['template']['spec'].get('serviceAccountName',DEFAULT)==DEFAULT),
        ('run',('run','jobs','list',REGION_ARG),'regional Run jobs to review',lambda x:True),
        ('cloudbuild',('builds','list',REGION_ARG,'--limit=30'),'recent regional builds using default or implicit',
         lambda x:not x.get('serviceAccount') or x['serviceAccount'].endswith('/'+DEFAULT)),
        ('cloudbuild',('builds','list',REGION_ARG,'--limit=30'),'successful regional builds with new builder',
         lambda x:x.get('status')=='SUCCESS' and x.get('serviceAccount','').endswith('/'+SA)),
    ]:
        if api+'.googleapis.com' not in enabled:
            print('SKIP',title,'API not listed as enabled')
            continue
        try:
            items=cloud(*args)
            print('COUNT', title, sum(bool(match(x)) for x in items))
        except (Stop,KeyError,TypeError,ValueError):
            print('REVIEW',title,'unavailable')
    if 'logging.googleapis.com' in enabled:
        try:
            events=cloud('logging','read','protoPayload.authenticationInfo.principalEmail="'+DEFAULT+'"',
                         '--freshness=30d','--limit=100')
            services={e['protoPayload']['serviceName'] for e in events}
            print('Default account audit sample, up to 100 events, 30 days:',len(events))
            print('Google APIs observed:',', '.join(sorted(s for s in services if s.endswith('.googleapis.com'))) or 'none in sample')
        except (Stop,KeyError,TypeError,ValueError):
            print('REVIEW Logging sample unavailable.')

def main(mode):
    os.umask(0o077)
    print('020F.1 v2',mode,PROJECT,REGION,flush=True)
    p,owner=guard()
    a=find_sa()
    if mode=='rollback':
        require(a and a.get('description')==DESCRIPTION and a.get('displayName')==LABEL,'Unexpected rollback identity')
        apply_policy(p,proposed(p,mode))
        print('Rollback leaves the identity without the dedicated project grant. Expired grant stays removed.')
        return
    preflight()
    if not a and mode=='apply':
        require(not grants(p,MEMBER),'Orphaned project binding')
        print('Creating the dedicated staging builder with no key.',flush=True)
        cloud('iam','service-accounts','create',NAME,'--display-name='+LABEL,'--description='+DESCRIPTION)
        print('Created builder. Waiting for IAM propagation.',flush=True)
        for delay in (5,10,15,30,30):
            time.sleep(delay)
            a=find_sa()
            if a: break
        require(a,'New account not yet visible. Recheck before rerunning.')
    if a:
        validate_sa(a)
    else:
        print('Builder account not created yet.')
    if mode=='apply':
        require(p['etag']==policy()['etag'],'Concurrent policy update. Check IAM before retrying.')
        apply_policy(p,proposed(p,mode))
        p=policy()
        check_policy(p,owner)
        validate_sa(cloud('iam','service-accounts','describe',SA))
    ready=bool(a and grants(p,MEMBER) and not any(b['role']==ROLE for b in grants(p,OLD)))
    print('PASS' if ready else 'PENDING','builder binding and expired grant cleanup')
    print('Expired default builder binding remaining:',any(b['role']==ROLE for b in grants(p,OLD)))
    if any(b['role']=='roles/editor' for b in grants(p,OLD)):
        print('REVIEW Default compute Editor still present. No Editor changes in this program.')
    else:
        print('No direct Editor role on default compute account.')
    inventory()
    print('Direct bindings only. Other regions, inherited roles and unlogged usage require review.')
    print('No deployment, build, secret payload reads or email requests.')
    if mode=='apply':
        require(ready,'Review final policy in IAM')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['audit','apply','rollback'],nargs='?',default='audit')
    try:
        main(parser.parse_args().mode)
    except (Stop,KeyError,TypeError,ValueError,AttributeError,OSError,KeyboardInterrupt) as e:
        print('STOP',str(e) if isinstance(e,Stop) else 'Incomplete metadata check.')
        if write_attempted:
            raise SystemExit('A write was attempted. Check staging with audit before any retry.')
        raise SystemExit('Stopped before any write. No changes made by this run.')
