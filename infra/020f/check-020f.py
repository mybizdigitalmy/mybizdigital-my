"""Read-only staging metadata audit. No values, email, deploy, edits or invocations."""
import json
import subprocess

PROJECT = 'mybizdigital-staging'
REGION = 'asia-southeast1'
SA = 'mbd-newsletter@' + PROJECT + '.iam.gserviceaccount.com'
MEMBER = 'serviceAccount:' + SA
ROLE = 'mbdNewsletterBackend'
SERVICE = 'mbd-newsletter-020d'
BUILDER = 'serviceAccount:421680894014-compute@developer.gserviceaccount.com'
FLAGS = ['--region=' + REGION, '--platform=managed']

def run(*args):
    return subprocess.check_output(['gcloud', *args, '--quiet'], stderr=subprocess.PIPE,
                                   text=True, timeout=60).strip()

def read(*args):
    return json.loads(run(*args,'--project='+PROJECT,'--format=json'))

def check(label, ok):
    print('PASS' if ok else 'REVIEW', label)

def private(bindings):
    return all(not {'allUsers','allAuthenticatedUsers'}.intersection(b['members']) for b in bindings)

def main():
    if run('config','get-value','project') != PROJECT:
        raise SystemExit('Stop. Select mybizdigital-staging.')
    print('020F read-only audit of direct bindings in', PROJECT)
    bindings = read('projects','get-iam-policy',PROJECT)['bindings']
    check('no public project grants',private(bindings))
    direct = [b for b in bindings if MEMBER in b['members']]
    check('runtime role and default database condition',len(direct)==1 and
          direct[0]['role']==f'projects/{PROJECT}/roles/{ROLE}' and
          direct[0].get('condition',{}).get('expression','').replace(' ','')==
          f'resource.name=="projects/{PROJECT}/databases/(default)"')
    role = read('iam','roles','describe',ROLE)
    check('four expected permissions',role.get('stage')=='GA' and not role.get('deleted') and
          set(role['includedPermissions'])=={'datastore.entities.get','datastore.entities.update',
          'datastore.entities.create','datastore.databases.get'})
    grants = [b for b in bindings if BUILDER in b['members'] and b['role']=='roles/run.builder']
    check('temporary direct builder grant removed',not grants)
    for b in grants:
        print('Builder binding present. Review expiry in IAM. Conditional =',bool(b.get('condition')))
    check('no direct Owner or Editor on builder',not any(BUILDER in b['members'] and
          b['role'] in ('roles/editor','roles/owner') for b in bindings))
    for suffix in ('BREVO_KEY','RECIPIENT','TURNSTILE_KEY','QUOTA_KEY'):
        name='MBD_STAGING_'+suffix
        items=read('secrets','get-iam-policy',name).get('bindings',[])
        check('direct accessor only for '+suffix,len(items)==1 and
              items[0]['role']=='roles/secretmanager.secretAccessor' and
              items[0]['members']==[MEMBER] and not items[0].get('condition'))
    service=read('run','services','describe',SERVICE,*FLAGS)
    access=read('run','services','get-iam-policy',SERVICE,*FLAGS)
    check('020D invoker check and no direct public grants',
          service['metadata'].get('annotations',{}).get('run.googleapis.com/invoker-iam-disabled','false')=='false'
          and private(access.get('bindings',[])))
    spec=service['spec']['template']['spec']
    check('020D expected revision and identity',spec['serviceAccountName']==SA and
          service['status']['latestReadyRevisionName']==SERVICE+'-00001-p9b')
    services=read('run','services','list',*FLAGS)
    check('020F name still unused',all(s['metadata']['name']!='mbd-newsletter-020f' for s in services))
    print('Done. Direct IAM only. Inherited permissions and Brevo network access require separate review.')

if __name__=='__main__':
    try:
        main()
    except (subprocess.SubprocessError,OSError,ValueError,KeyError,TypeError):
        raise SystemExit('Incomplete. Review console access for the next check. No changes made.')
