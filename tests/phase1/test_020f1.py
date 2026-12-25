"""No network. Mutation and evidence tests for the Cloud Shell handoff."""
import contextlib, copy, io, json, sys, unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'infra'/'020f1'))
import harden as h

class TestIAM(unittest.TestCase):
    def setUp(self):
        h.write_attempted=False
        self.owner='owner@example.invalid'
        self.cond={'title':'Temporary020DBuild','expression':'request.time < timestamp("2026-12-25T07:58:54Z")'}
        self.other='serviceAccount:other@example.invalid'
        self.build={'role':h.ROLE,'members':[h.OLD,self.other],'condition':self.cond}
        self.policy={'version':3,'etag':'original','auditConfigs':[{'service':'allServices'}],'bindings':[
          {'role':'roles/owner','members':['user:'+self.owner]},
          {'role':'roles/editor','members':[h.OLD]},
          self.build,
          {'role':'projects/'+h.PROJECT+'/roles/mbdNewsletterBackend','members':['serviceAccount:'+h.RUNTIME],
           'condition':{'expression':'resource.name == "projects/mybizdigital-staging/databases/(default)"'}}]}
        self.new={'email':h.SA,'projectId':h.PROJECT,'displayName':h.LABEL,'description':h.DESCRIPTION}
        self.project='mybizdigital-staging'
        self.created=False
        self.ops=[]
        self.keys=[]
        self.perms=list(h.PERMS)
        self.conflict=False
        self.runtime=h.RUNTIME
        self.number=h.NUMBER
        self.secret='serviceAccount:'+h.RUNTIME

    def cli(self,*args):
        if args[:2]==('config','get-value'):
            return {'project':self.project,'auth/impersonate_service_account':'','account':self.owner}[args[2]]
        if args[:3]==('iam','roles','describe'):
            self.assertEqual(args, ('iam','roles','describe','roles/run.builder','--format=json'))
            return json.dumps({'name':'roles/run.builder','includedPermissions':self.perms})
        assert args[-2:]==('--project=mybizdigital-staging','--format=json')
        return json.dumps(self.dispatch(*args[:-2]))

    def dispatch(self,*a):
        if a[:2]==('projects','describe'):
            return {'projectNumber':self.number,'projectId':self.project,'lifecycleState':'ACTIVE'}
        if a[:2]==('projects','get-iam-policy'):return self.policy
        if a[:2]==('projects','set-iam-policy'):
            file=Path(a[3])
            self.assertEqual(file.stat().st_mode & 0o777,0o600)
            p=json.loads(file.read_text())
            self.assertEqual(self.policy['etag'],p['etag'])
            self.assertEqual(p['version'],3)
            self.assertEqual(p['auditConfigs'],self.policy['auditConfigs'])
            p['etag']='replaced'
            self.policy=p
            self.ops.append('policy')
            return p
        if a[:2]==('iam','service-accounts'):
            if a[2]=='list':return [self.new] if self.created else []
            if a[2]=='create':
                self.assertEqual(a[3],h.NAME)
                self.ops.append('create')
                self.created=True
                if self.conflict:self.policy['etag']='independent edit'
                return self.new
            if a[2]=='describe':return self.new
            if a[2:4]==('keys','list'):return self.keys
            if a[2]=='get-iam-policy':return {}
        if a[:3]==('run','services','describe'):
            return {'spec':{'template':{'spec':{'serviceAccountName':self.runtime}}},
                    'status':{'latestReadyRevisionName':h.SVC+'-00001-p9b'},'metadata':{}}
        if a[:3]==('run','services','get-iam-policy'):return {}
        if a[:2]==('secrets','get-iam-policy'):return {'bindings':[{'role':'roles/secretmanager.secretAccessor','members':[self.secret]}]}
        if a[:2]==('services','list'):return [{'config':{'name':s+'.googleapis.com'}} for s in ['compute','run','cloudbuild','logging']]
        if a[:2]==('builds','list'):return [{'serviceAccount':'projects/mock/serviceAccounts/'+h.DEFAULT}]
        if a[:2]==('logging','read'):return [{'protoPayload':{'serviceName':'cloudbuild.googleapis.com','sensitive':'never-show'}}]
        if a[0] in ('compute','run') and a[2]=='list':return []
        raise AssertionError(a)

    def execute(self,mode='apply'):
        with patch.object(h,'cli',self.cli),patch.object(h.time,'sleep'),contextlib.redirect_stdout(io.StringIO()) as out:
            h.main(mode)
        return out.getvalue()

    def test_literal_role_arguments(self):
        with patch.object(h,'cli',self.cli):
            self.assertRaises(AssertionError,h.cloud,'iam','roles','describe',h.ROLE)
            h.preflight()
    def test_sanitized_error(self):
        error=h.subprocess.CalledProcessError(2,[],stderr='PERMISSION_DENIED fake@example.invalid raw-personal-data')
        with patch.object(h.subprocess,'run',side_effect=error):
            with self.assertRaises(h.Stop) as caught:
                h.cli('iam','roles','describe',h.ROLE,'--format=json')
            self.assertIn('iam roles describe failed (PERMISSION_DENIED',str(caught.exception))
            self.assertNotIn('fake@',str(caught.exception))
            self.assertFalse(h.write_attempted)
    def test_write_tracking(self):
        with patch.object(h.subprocess,'run',side_effect=h.subprocess.TimeoutExpired([],100)):
            self.assertRaises(h.Stop,h.cloud,'iam','service-accounts','create',h.NAME)
            self.assertTrue(h.write_attempted)
    def test_read_only(self):
        result=self.execute('audit')
        self.assertFalse(self.ops)
        self.assertIn('cloudbuild.googleapis.com',result)
        self.assertNotIn('never-show',result)
    def test_tight_scope(self):
        self.execute()
        self.assertEqual(self.ops,['create','policy'])
        self.assertEqual(h.grants(self.policy,h.OLD),[{'role':'roles/editor','members':[h.OLD]}])
        self.assertEqual(h.grants(self.policy,h.MEMBER),[{'role':h.ROLE,'members':[h.MEMBER]}])
        self.assertEqual(h.grants(self.policy,self.other)[0]['condition'],self.cond)
        self.execute()
        self.assertEqual(self.ops,['create','policy'])
        self.execute('rollback')
        self.assertEqual(self.ops,['create','policy','policy'])
        self.assertFalse(h.grants(self.policy,h.MEMBER))
        self.assertEqual(len(h.grants(self.policy,h.OLD)),1)
    def test_wrong_project(self):
        self.project='production'
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_number_changed(self):
        self.number='999'
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_collision(self):
        self.created=True
        self.new['description']='unrelated'
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_unexpected_permission(self):
        self.perms.append('secretmanager.versions.access')
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_changed_condition(self):
        self.cond['expression']='true'
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_unsafe_builder(self):
        self.created=True
        self.keys=[{'keyType':'USER_MANAGED'}]
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_concurrent_change(self):
        self.conflict=True
        self.assertRaises(h.Stop,self.execute)
        self.assertEqual(self.ops,['create'])
    def test_overprivileged(self):
        self.policy['bindings'].append({'role':'roles/owner','members':[h.MEMBER]})
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_runtime_drift(self):
        self.runtime=h.DEFAULT
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_secret_drift(self):
        self.secret=h.MEMBER
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_missing_etag(self):
        del self.policy['etag']
        self.assertRaises(h.Stop,self.execute)
        self.assertFalse(self.ops)
    def test_existing_unconditional(self):
        self.policy['bindings'].append({'role':h.ROLE,'members':[self.other]})
        self.execute()
        self.assertEqual(h.grants(self.policy,h.MEMBER)[0]['members'],[self.other,h.MEMBER])
        self.execute('rollback')
        self.assertEqual(len(h.grants(self.policy,self.other)),2)
    def test_clean_default(self):
        self.policy['bindings']=[b for b in self.policy['bindings'] if h.OLD not in b['members']]
        self.execute()
        self.assertFalse(h.grants(self.policy,h.OLD))

if __name__=='__main__':unittest.main()
