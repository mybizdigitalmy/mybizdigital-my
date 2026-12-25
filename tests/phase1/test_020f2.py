import json, runpy, subprocess, sys, tarfile, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout
from io import StringIO

class Validation(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.archive=str(self.root/'runner.zip')
        subprocess.run([sys.executable,'infra/020f2/pack.py',self.archive],check=True)
        self.m=runpy.run_path(self.archive)['main'].__globals__
        self.m['STAMP']=self.root/'marker'
        self.m['audit']=lambda:None
        self.m['cloud']=self.cloud
        self.m['cli']=self.copy
        self.submits=0
        self.bid='1'*36
        self.b=None
        self.mismatch=False
        self.public=False
        self.prior_status='FAILURE'

    def copy(self,*args):
        self.assertEqual(args[:3],('storage','cp','--if-generation-match=0'))
        self.assertEqual(Path(args[3]).stat().st_mode & 0o777,0o600)
        with tarfile.open(args[3]) as t:
            self.assertEqual(set(t.getnames()),set(json.loads(Path('infra/020f1/sha256.json').read_text())))
            for entry in t:
                self.assertTrue(entry.isfile())
                self.assertEqual(entry.mode,0o644,entry.name)

    def cloud(self,*args):
        m=self.m
        if args[:2]==('builds','list'):
            return [self.b] if self.b else []
        if args[:3]==('storage','buckets','describe'):
            return dict(projectNumber=m['NUMBER'],location=m['REGION'],name=m['BUCKET'],
                        iamConfiguration=dict(uniformBucketLevelAccess=dict(enabled=True)))
        if args[:3]==('storage','buckets','get-iam-policy'):
            return dict(bindings=[dict(members=['allUsers'])] if self.public else [])
        if args[:2]==('builds','submit'):
            self.submits+=1
            self.assertIn('--service-account='+m['ACCOUNT'],args)
            cfg=json.loads(Path(args[5].split('=',1)[1]).read_text())
            self.assertEqual(set(cfg),{'steps','options','tags','timeout'})
            self.assertIn('--network=none',cfg['steps'][1]['args'])
            for step in cfg['steps']:
                step['status']='SUCCESS'
            self.b=dict(cfg,id=self.bid,projectId=m['PROJECT'],status='SUCCESS',
                serviceAccount='wrong' if self.mismatch else m['ACCOUNT'],
                source=dict(storageSource=dict(bucket=m['BUCKET'],object=args[2].split('/',3)[3])))
            return dict(id=self.bid)
        self.assertEqual(args[:2],('builds','describe'))
        if args[2]==m['PRIOR_ID']:
            return dict(id=m['PRIOR_ID'],projectId=m['PROJECT'],status=self.prior_status,
                        tags=['mbd-020f2-d0044105'])
        return self.b

    def test_requires_failed_prior_build(self):
        self.prior_status='SUCCESS'
        with self.assertRaises(self.m['Stop']):
            self.execute()
        self.assertEqual(self.submits,0)

    def test_original_marker_preserved(self):
        old=self.root/'.mbd-020f2-d0044105.submitted'
        old.write_text('original')
        self.m['STAMP']=self.root/('.'+self.m['TAG']+'.submitted')
        self.execute()
        self.execute('check')
        self.assertEqual(old.read_text(),'original')
        self.assertEqual(self.submits,1)

    def execute(self,*args):
        with patch.object(sys,'argv',[self.archive,*args]),redirect_stdout(StringIO()) as out:
            self.m['main']()
            self.assertIn('PASS 020F.2',out.getvalue())

    def test_reconnect(self):
        self.execute()
        self.execute('check')
        self.execute()
        self.assertEqual(self.submits,1)

    def test_check_only(self):
        with self.assertRaises(self.m['Stop']):
            self.execute('check')
        self.assertEqual(self.submits,0)

    def test_wrong_builder(self):
        self.mismatch=True
        with self.assertRaises(self.m['Stop']):
            self.execute()

    def test_public_bucket(self):
        self.public=True
        with self.assertRaises(self.m['Stop']):
            self.execute()
        self.assertEqual(self.submits,0)

    def test_uncertain_submission(self):
        self.m['STAMP'].touch()
        with self.assertRaises(self.m['Stop']):
            self.execute()
        self.assertEqual(self.submits,0)

    def test_unexpected_push(self):
        self.execute()
        self.b['images']=['unexpected']
        with self.assertRaises(self.m['Stop']):
            self.execute('check')
