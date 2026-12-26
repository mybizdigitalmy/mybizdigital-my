import subprocess,sys,runpy,tempfile,unittest,json
from unittest.mock import patch,Mock
from pathlib import Path
from copy import deepcopy

class Gate(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        p=Path(t.name)/'check.zip'
        subprocess.run([sys.executable,'infra/020f3/pack.py',str(p)],check=True)
        with patch.dict(sys.modules):
            for name in ('checks','review'):
                sys.modules.pop(name,None)
            m=self.m=runpy.run_path(str(p))['main'].__globals__
        c=self.c=m['c']
        self.p=dict(version=3,etag='one',bindings=[dict(role='roles/editor',members=[c.OLD,'user:test']),
                dict(role='roles/owner',members=['user:test'])],auditConfigs=[dict(service='allServices')])
        self.records={(c.REGION,'services'):[dict(name='projects/p/services/'+c.SVC,
            latestReadyRevision=c.SVC+'-00001-p9b',template=dict(serviceAccount=c.RUNTIME))],
            (c.REGION,'builds'):[dict(id=k,status=status,serviceAccount='projects/p/serviceAccounts/'+who)
                for k,status,who in [(m['previous'].ID,'SUCCESS',c.SA),('aa9527a5-1236-4f05-b4a5-8257805a7212','FAILURE',c.SA),
                ('cbe7c95b-32b2-4764-b6de-90b2256469a2','SUCCESS',c.DEFAULT)]]}
    def test_surgical(self):
        before=deepcopy(self.p)
        q=self.m['change'](self.p)
        self.assertEqual(before,self.p)
        before['bindings'][0]['members'].remove(self.c.OLD)
        self.assertEqual(before,q)
        self.assertEqual(q,self.m['change'](q))
    def test_other_grant(self):
        self.p['bindings'][0]['role']='roles/owner'
        with self.assertRaises(self.c.Stop):
            self.m['change'](self.p)
    def test_conflict(self):
        self.c.policy=Mock(return_value=dict(self.p,etag='two'))
        self.c.cloud=Mock()
        with self.assertRaises(self.c.Stop):
            self.m['apply'](self.p)
        self.c.cloud.assert_not_called()
    def test_verified_write(self):
        q=self.m['change'](self.p)
        self.c.policy=Mock(side_effect=[self.p,q])
        self.c.preflight=Mock()
        def fake(*args):
            self.assertEqual(args[:3],('projects','set-iam-policy',self.c.PROJECT))
            self.assertEqual(json.loads(Path(args[3]).read_text()),q)
        self.c.cloud=Mock(side_effect=fake)
        self.m['apply'](self.p)
        self.c.cloud.assert_called_once()
    def test_unknown_workload(self):
        self.m['evaluate'](self.records)
        for kind in ('triggers','jobs','workerPools','services'):
            with self.assertRaises(self.c.Stop):
                self.m['evaluate']({**self.records,('other',kind):[{}]})
    def test_extra_build(self):
        self.records[(self.c.REGION,'builds')].append(dict(id='unknown',status='SUCCESS'))
        with self.assertRaises(self.c.Stop):
            self.m['evaluate'](self.records)
    def test_pagination(self):
        response=Mock(status=200)
        response.read.return_value=b'{"nextPageToken":"more"}'
        with patch.object(self.m['http'].client,'HTTPSConnection') as conn:
            conn.return_value.getresponse.return_value=response
            with self.assertRaises(self.c.Stop):
                self.m['rows']('dummy',self.c.REGION,'builds')
    def test_modes(self):
        self.c.policy=Mock(side_effect=[self.p,self.m['change'](self.p)])
        self.c.guard=Mock(return_value=(self.p,'user:test'))
        self.c.preflight=Mock()
        for name in ('build','context','services','logs','inventory','history','apply'):
            self.m[name]=Mock()
        with patch.object(sys,'argv',['run','audit']):
            self.assertEqual(self.m['main'](),0)
            self.m['apply'].assert_not_called()
        with patch.object(sys,'argv',['run','apply']):
            self.m['inventory'].side_effect=self.c.Stop('Incomplete')
            self.assertEqual(self.m['main'](),2)
            self.m['apply'].assert_not_called()
            self.m['inventory'].side_effect=None
            self.assertEqual(self.m['main'](),0)
            self.m['apply'].assert_called_once()

    def test_policy_exception_is_specific(self):
        m=self.m
        def body(reason):
            return json.dumps({'error':{'details':[{'@type':'type.googleapis.com/google.rpc.ErrorInfo',
                                                    'reason':reason}]}})
        data=body('LOCATION_POLICY_VIOLATED')
        for kind in m['RUN_KINDS']:
            with self.assertRaises(m['LocationDenied']):
                m['regional_error'](403,data,'me-central2',kind)
        for args in [(403,data,'asia-southeast1','jobs'),(403,data,'me-central2','builds'),
                     (401,data,'me-central2','jobs'),(403,body('IAM_PERMISSION_DENIED'),'me-central2','jobs')]:
            with self.assertRaises(self.c.Stop) as ex:
                m['regional_error'](*args)
            self.assertNotIsInstance(ex.exception,m['LocationDenied'])

    def history(self,change=None,days=20):
        m=self.m
        e=dict(logName='projects/'+self.c.PROJECT+'/logs/cloudaudit.googleapis.com%2Factivity',
               protoPayload=dict(serviceName='run.googleapis.com',resourceName='namespaces/p/services/'+self.c.SVC,
                                 methodName='google.cloud.run.v1.Services.CreateService'),
               resource=dict(labels=dict(location=self.c.REGION)))
        records=change(e) if change else [e]
        records=records+[self.submission(),self.submission(True)]
        started=m['datetime'].now(m['timezone'].utc)-m['timedelta'](days=days)
        self.c.cloud=Mock(side_effect=[dict(createTime=started.isoformat()),records,[],[],self.build_record()])
        m['history']('user:test')

    def test_positive_history(self):
        self.history()

    def test_bad_history(self):
        for f in [lambda e:[],lambda e:[e]*301,lambda e:[e,dict(e,resource=dict(labels=dict(location='me-central2')))],
                  lambda e:[e,dict(e,protoPayload=dict(e['protoPayload'],methodName='CreateWorkerPool'))],
                  lambda e:[e,dict(e,protoPayload=dict(e['protoPayload'],serviceName='appengine.googleapis.com'))],
                  lambda e:[dict(e,protoPayload=dict(e['protoPayload'],status=dict(code=7)))]]:
            with self.assertRaises(self.c.Stop):
                self.history(f)
        with self.assertRaises(self.c.Stop):
            self.history(days=396)

    def test_history_failure_blocks_apply(self):
        self.c.guard=Mock(return_value=(self.p,'user:test'))
        self.c.preflight=Mock()
        for name in ('build','context','services','logs','inventory','history','apply'):
            self.m[name]=Mock()
        self.m['history']=Mock(side_effect=self.c.Stop('Missing evidence'))
        with patch.object(sys,'argv',['run','apply']):
            self.assertEqual(self.m['main'](),2)
        self.m['apply'].assert_not_called()

    def test_contiguous_history(self):
        self.history()
        queries=[call.args[2] for call in self.c.cloud.call_args_list if call.args[0]=='logging']
        self.assertEqual(len(queries),3)
        for left,right in zip(queries,queries[1:]):
            self.assertEqual(left.split('timestamp < ')[1],right.split('timestamp >= ')[1].split(' AND')[0])

    def test_admin_timeout_retry(self):
        m=self.m
        start=m['datetime'].now(m['timezone'].utc)-m['timedelta'](days=10)
        self.c.cloud=Mock(side_effect=[dict(createTime=start.isoformat()),self.c.Stop('TimeoutExpired'),self.c.Stop('TimeoutExpired')])
        with self.assertRaisesRegex(self.c.Stop,'TimeoutExpired'):
            m['history']('user:test')
        first,retry=[x.args[2] for x in self.c.cloud.call_args_list[1:]]
        self.assertEqual(first.split('timestamp <')[0],retry.split('timestamp <')[0])
        self.assertLess(retry,first)

    def build_record(self):
        m=self.m
        return dict(sourceProvenance=dict(resolvedStorageSource=dict(bucket=m['previous'].ORIGINAL,
                    object='services/'+self.c.SVC+'/original.zip',generation='8002')),
                    id=m['OLD_BUILD'],projectId=m['P'],createTime=m['OLD_TIME'].isoformat(),
                    serviceAccount='projects/p/serviceAccounts/'+self.c.DEFAULT,status='SUCCESS',
                    images=[m['R']+'-docker.pkg.dev/'+m['P']+'/cloud-run-source-deploy/'+self.c.SVC+':latest'])

    def submission(self,denied=False):
        m=self.m
        return dict(logName='projects/'+m['P']+'/logs/cloudaudit.googleapis.com%2Factivity',
                    timestamp='2026-12-25T06:55:31.294806Z' if denied else '2026-12-25T07:02:49.179867Z',
                    protoPayload=dict(serviceName='run.googleapis.com',
                        resourceName='projects/'+m['P']+'/locations/'+m['R'],
                        methodName='google.cloud.run.v2.Builds.SubmitBuild',
                        request=dict(storageSource=dict(generation='8001' if denied else '8002'),
                                     imageUri=self.build_record()['images'][0]),
                        authenticationInfo=dict(principalEmail='test'),status=dict(code=7 if denied else 0)))

    def test_no_label_and_previous_denial(self):
        self.history(lambda e:[e,e,e])

    def test_unmatched_submission(self):
        m=self.m
        for key,value in [('request',{'imageUri':'other'}),('status',{'code':7}),
                          ('response',{'buildId':'wrong'}),('authenticationInfo',{'principalEmail':'other'}),
                          ('request',{'parent':'projects/other/locations/'+m['R']}),
                          ('request',{'serviceAccount':self.c.SA}),('methodName','unrelated.SubmitBuild')]:
            e=self.submission()
            e['protoPayload'][key]=value
            self.c.cloud=Mock(return_value=self.build_record())
            with self.assertRaises(self.c.Stop):
                m['check_submissions']([(e,{m['R']},set()),(self.submission(True),{m['R']},set())],'user:test')

    def test_missing_duplicate_or_wrong_region(self):
        m=self.m
        event=(self.submission(),{m['R']},set())
        for items in [[],[event,event],[(self.submission(),{'me-central2'},set())],
                      [(self.submission(True),{m['R']},set())],[(self.submission(),{m['R']},{'other'})]]:
            self.c.cloud=Mock(return_value=self.build_record())
            with self.assertRaises(self.c.Stop):
                m['check_submissions'](items,'user:test')

    def test_wrong_historical_build(self):
        for field,value in [('status','FAILURE'),('images',['foreign']),('id','unknown'),
                            ('serviceAccount',self.c.SA),('createTime',self.m['DENIED_TIME'].isoformat())]:
            self.c.cloud=Mock(return_value={**self.build_record(),field:value})
            with self.assertRaises(self.c.Stop):
                self.m['original_build']()

    def pair(self,success=None,denied=None,build=None):
        m=self.m
        self.c.cloud=Mock(return_value=build or self.build_record())
        m['check_submissions']([(e,{m['R']},set()) for e in
            (success or self.submission(),denied or self.submission(True))],'user:test')

    def test_generation_only_and_full_source(self):
        self.pair()
        e=self.submission()
        e['protoPayload']['request']['storageSource']=self.build_record()['sourceProvenance']['resolvedStorageSource']
        self.pair(e)

    def test_bad_source_evidence(self):
        for key,val in [('generation','8001'),('generation',''),('bucket','unexpected'),
                        ('object','services/'+self.c.SVC+'/different.zip')]:
            e=self.submission()
            e['protoPayload']['request']['storageSource'][key]=val
            with self.assertRaises(self.c.Stop):
                self.pair(e)

    def test_denial_cannot_explain_success(self):
        d=self.submission(True)
        d['protoPayload']['request']['storageSource']['generation']='8002'
        with self.assertRaises(self.c.Stop):
            self.pair(denied=d)

    def test_conflicting_build_source(self):
        with self.assertRaises(self.c.Stop):
            self.pair(build=dict(self.build_record(),source=dict(storageSource=dict(generation=8001))))

    def test_delayed_readback_single_write(self):
        self.c.policy=Mock(side_effect=[self.p,self.p,self.m['change'](self.p)])
        self.c.cloud=Mock()
        self.c.preflight=Mock()
        with patch.object(self.m['time'],'sleep'):
            self.m['apply'](self.p)
        self.c.cloud.assert_called_once()
