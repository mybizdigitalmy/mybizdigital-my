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
        self.c.policy=Mock(return_value=self.p)
        self.c.guard=Mock(return_value=(self.p,'user:test'))
        self.c.preflight=Mock()
        for name in ('build','context','services','logs','inventory','apply'):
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
